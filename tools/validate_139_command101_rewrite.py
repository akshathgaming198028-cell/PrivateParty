#!/usr/bin/env python3
"""Dry-run validation for the one-packet direct-PvE command-101 UID rewrite.

This creates a candidate packet only in memory, verifies TEA/CRC/length
round-trip properties, and emits hashes/metadata. It never sends packets,
patches the server, or builds an APK.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
import sys
sys.path.insert(0, str(HERE))
import analyze_139_udp_payloads as udp

LOCAL_UID = 897059078
EXPECTED_CAPTURED_UID = 10980858
EXPECTED_QWI = 16777217


def tea_encrypt_block(block, key):
    v0, v1 = struct.unpack("<2I", block)
    k0, k1, k2, k3 = struct.unpack("<4I", key)
    total = 0
    mask = 0xffffffff
    delta = 0x9e3779b9
    for _ in range(16):
        total = (total + delta) & mask
        v0 = (v0 + ((((v1 << 4) + k0) & mask) ^ ((v1 + total) & mask) ^ ((v1 >> 5) + k1))) & mask
        v1 = (v1 + ((((v0 << 4) + k2) & mask) ^ ((v0 + total) & mask) ^ ((v0 >> 5) + k3))) & mask
    return struct.pack("<2I", v0, v1)


def tea_encrypt(plaintext, key):
    if len(key) != 16:
        raise ValueError("TEA key must be 16 bytes")
    fill_count = (8 - ((len(plaintext) + 2) % 8)) % 8 + 2
    first = (os.urandom(1)[0] & 0xf8) | (fill_count - 2)
    padded = bytes([first]) + os.urandom(fill_count) + plaintext + b"\x00" * 7
    output = bytearray()
    previous_cipher = b"\x00" * 8
    previous_intermediate = b"\x00" * 8
    for offset in range(0, len(padded), 8):
        plain_block = padded[offset:offset + 8]
        intermediate = bytes(a ^ b for a, b in zip(plain_block, previous_cipher))
        encrypted = tea_encrypt_block(intermediate, key)
        cipher_block = bytes(a ^ b for a, b in zip(encrypted, previous_intermediate))
        output.extend(cipher_block)
        previous_cipher = cipher_block
        previous_intermediate = intermediate
    return bytes(output)


def build_replacement_packet(original_packet, ciphertext):
    if len(original_packet) < 12 or original_packet[2] not in (1, 2, 5):
        raise ValueError("expected a reliable UDP header")
    packet = bytearray(original_packet[:12])
    packet[1] = 0
    packet[10:12] = struct.pack("<H", len(ciphertext))
    packet.extend(ciphertext)
    packet[1] = udp.crc7(packet[2:])
    return bytes(packet)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode-streams", required=True, type=Path)
    ap.add_argument("--tcp-schedules", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()

    modes = udp.load_module(args.mode_streams, "rewrite_mode_streams").MODE_STREAMS
    schedules = udp.load_module(args.tcp_schedules, "rewrite_tcp_schedules").MODE_TCP_SCHEDULES
    row = modes["zombie_pve"]
    key = udp.notification_secret(schedules[row["game_mode"]])
    captured = udp.captured_login_uids()["captured_major_login_uid"]
    if captured != EXPECTED_CAPTURED_UID:
        raise AssertionError("captured MajorLogin UID changed; stop and re-review")

    stream = udp.decode_capture_stream(row["DIRECT_STREAM_B64"], row["DIRECT_STREAM_COUNT"])
    matches = []
    command_counts = {}
    compact_counts = {107: {}, 143: {}}
    for delta_ms, raw in stream:
        if len(raw) < 5:
            continue
        command = int.from_bytes(raw[3:5], "little")
        command_counts[command] = command_counts.get(command, 0) + 1
        if command == 101:
            matches.append((delta_ms, raw))
        elif command in (107, 143):
            parsed = udp.parse_udp_packet(raw, key)
            payload = parsed["payload"]
            if len(payload) < 4:
                raise AssertionError(f"command {command} payload too short for QWi")
            qwi = int.from_bytes(payload[:4], "little")
            compact_counts[command][qwi] = compact_counts[command].get(qwi, 0) + 1

    if len(matches) != 1:
        raise AssertionError(f"expected exactly one direct-PvE command 101, got {len(matches)}")

    delta_ms, original_packet = matches[0]
    original = udp.parse_udp_packet(original_packet, key)
    payload = original["payload"]
    if original["command"] != 101 or len(payload) < 12:
        raise AssertionError("unexpected command-101 packet shape")
    original_uid = int.from_bytes(payload[:8], "little")
    qwi = int.from_bytes(payload[8:12], "little")
    if original_uid != EXPECTED_CAPTURED_UID:
        raise AssertionError(f"command-101 UID mismatch: {original_uid}")
    if qwi != EXPECTED_QWI:
        raise AssertionError(f"command-101 QWi mismatch: {qwi}")
    if original["flags"] & 1 == 0:
        raise AssertionError("command-101 packet is not TEA-encrypted")
    if compact_counts[107] != {qwi: command_counts.get(107, 0)}:
        raise AssertionError(f"command-107 QWi mismatch: {compact_counts[107]}")
    if compact_counts[143] != {qwi: command_counts.get(143, 0)}:
        raise AssertionError(f"command-143 QWi mismatch: {compact_counts[143]}")

    rewritten_payload = bytearray(payload)
    rewritten_payload[:8] = struct.pack("<Q", LOCAL_UID)
    ciphertext = tea_encrypt(bytes(rewritten_payload), key)
    candidate_packet = build_replacement_packet(original_packet, ciphertext)
    candidate = udp.parse_udp_packet(candidate_packet, key)

    expected_payload = bytes(rewritten_payload)
    if candidate["payload"] != expected_payload:
        raise AssertionError("candidate TEA decrypt did not reproduce the expected payload")
    if len(candidate_packet) != len(original_packet):
        raise AssertionError("wire packet length changed")
    if len(candidate["payload"]) != len(payload):
        raise AssertionError("decrypted payload length changed")
    if candidate["payload"][8:] != payload[8:]:
        raise AssertionError("bytes after the 64-bit UID changed")
    if candidate["command"] != original["command"]:
        raise AssertionError("command changed")
    if candidate["sequence_id"] != original["sequence_id"] or candidate["order_id"] != original["order_id"]:
        raise AssertionError("sequence/order header changed")
    if candidate["flags"] != original["flags"] or candidate["send_option"] != original["send_option"]:
        raise AssertionError("transport header fields changed")
    if udp.crc7(candidate_packet[2:]) != candidate_packet[1]:
        raise AssertionError("candidate CRC7 invalid")

    report = {
        "status": "DRY_RUN_VALIDATED",
        "captured_command101_payload_hex": payload.hex(),
        "captured_command101_payload_sha256": hashlib.sha256(payload).hexdigest(),
        "captured_nickname_ascii_offset": payload.find(b"Neymar bbjr"),
        "mode": "zombie_pve",
        "phase": "direct_pve",
        "stream_packet_count": len(stream),
        "command101_packet_count": 1,
        "rewritten_packet_count": 1,
        "rewritten_packet_counts_by_command": {"101": 1},
        "movement_command": 143,
        "movement_packet_count": command_counts.get(143, 0),
        "movement_packets_rewritten": 0,
        "match_player_registration_command": 107,
        "match_player_registration_packet_count": command_counts.get(107, 0),
        "compact_player_id": {
            "decimal": qwi,
            "hex": f"0x{qwi:08X}",
            "command101_count": 1,
            "command107_counts": compact_counts[107],
            "command143_counts": compact_counts[143],
            "unchanged": True,
        },
        "rewrite": {
            "command": 101,
            "time_ms": delta_ms,
            "sequence_id": original["sequence_id"],
            "order_id": original["order_id"],
            "send_option": original["send_option"],
            "flags": original["flags"],
            "original_uid_decimal": original_uid,
            "original_uid_le_hex": payload[:8].hex(),
            "new_uid_decimal": LOCAL_UID,
            "new_uid_le_hex": struct.pack("<Q", LOCAL_UID).hex(),
            "payload_offset": 0,
            "changed_payload_byte_offsets": list(range(8)),
            "payload_bytes": len(payload),
            "ciphertext_bytes": len(ciphertext),
            "wire_packet_bytes": len(candidate_packet),
            "original_crc7": original_packet[1],
            "candidate_crc7": candidate_packet[1],
            "original_packet_sha256": hashlib.sha256(original_packet).hexdigest(),
            "candidate_packet_sha256": hashlib.sha256(candidate_packet).hexdigest(),
            "original_ciphertext_sha256": hashlib.sha256(original_packet[12:]).hexdigest(),
            "candidate_ciphertext_sha256": hashlib.sha256(candidate_packet[12:]).hexdigest(),
            "crc7_valid": True,
            "tea_roundtrip_valid": True,
            "wire_length_preserved": True,
            "payload_length_preserved": True,
            "all_bytes_after_uid_unchanged": True,
        },
        "step1_timing_ms": 3000,
        "build_performed": False,
        "injection_performed": False,
        "server_source_modified": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
