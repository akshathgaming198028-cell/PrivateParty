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

DRY_RUN_SESSION_UID = 123456789
EXPECTED_CAPTURED_UID = 10980858
EXPECTED_QWI = 16777217

def _load_server_module(root, mode_streams_path, tcp_schedules_path):
    import sys
    import types
    sys.path.insert(0, str(root / "docs" / "server"))
    sys.path.insert(0, str(mode_streams_path.parent))
    sys.path.insert(0, str(tcp_schedules_path.parent))
    fake = types.ModuleType("replies_data")
    fake.DATA = json.loads((root / "docs" / "server" / "replies.json").read_text(encoding="utf-8"))
    fake.LOGIN_DATA_B64 = (root / "docs" / "server" / "login_data_local.b64").read_text().strip()
    fake.TCP_CONV_B64 = (root / "docs" / "server" / "tcp_conv.b64").read_text().strip()
    sys.modules["replies_data"] = fake
    import srv_139
    return srv_139


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode-streams", required=True, type=Path)
    ap.add_argument("--tcp-schedules", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()

    root = Path(__file__).resolve().parents[1]
    modes = udp.load_module(args.mode_streams, "rewrite_mode_streams").MODE_STREAMS
    schedules = udp.load_module(args.tcp_schedules, "rewrite_tcp_schedules").MODE_TCP_SCHEDULES
    row = modes["zombie_pve"]
    key = udp.notification_secret(schedules[row["game_mode"]])
    captured = udp.captured_login_uids()["captured_major_login_uid"]
    if captured != EXPECTED_CAPTURED_UID:
        raise AssertionError("captured MajorLogin UID changed; stop and re-review")

    srv = _load_server_module(root, args.mode_streams, args.tcp_schedules)
    srv.UDP_SECRET = key
    srv.log = lambda _message: None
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
                raise AssertionError("command %d payload too short for QWi" % command)
            qwi = int.from_bytes(payload[:4], "little")
            compact_counts[command][qwi] = compact_counts[command].get(qwi, 0) + 1

    if len(matches) != 1:
        raise AssertionError("expected exactly one direct-PvE command 101, got %d" % len(matches))

    delta_ms, original_packet = matches[0]
    original = udp.parse_udp_packet(original_packet, key)
    payload = original["payload"]
    if original["command"] != 101 or len(payload) < 12:
        raise AssertionError("unexpected command-101 packet shape")
    original_uid = int.from_bytes(payload[:8], "little")
    qwi = int.from_bytes(payload[8:12], "little")
    if original_uid != EXPECTED_CAPTURED_UID:
        raise AssertionError("command-101 UID mismatch: %d" % original_uid)
    if qwi != EXPECTED_QWI:
        raise AssertionError("command-101 QWi mismatch: %d" % qwi)
    if original["flags"] & 1 == 0:
        raise AssertionError("command-101 packet is not TEA-encrypted")
    if compact_counts[107] != {qwi: command_counts.get(107, 0)}:
        raise AssertionError("command-107 QWi mismatch: %s" % compact_counts[107])
    if compact_counts[143] != {qwi: command_counts.get(143, 0)}:
        raise AssertionError("command-143 QWi mismatch: %s" % compact_counts[143])

    captured_profile = srv._command101_parse_profile_payload(payload)
    local_profile = {
        "nickname": "LocalGuest",
        "avatar_id": 102000004,
        "skin_color": 5,
        "equipment": {"clothes_ids": [0, 0, 0, 0]},
    }
    prepared = srv._prepare_direct_pve_replay_stream(
        stream, DRY_RUN_SESSION_UID, local_profile
    )
    if len(prepared) != len(stream):
        raise AssertionError("prepared stream packet count changed")
    candidate_packet = None
    movement_packets_rewritten = 0
    for (original_delta, original_raw), (candidate_delta, candidate_raw) in zip(stream, prepared):
        if original_delta != candidate_delta:
            raise AssertionError("replay packet timing changed")
        command = int.from_bytes(original_raw[3:5], "little")
        if command == 101:
            if candidate_packet is not None:
                raise AssertionError("more than one command-101 packet was rewritten")
            candidate_packet = candidate_raw
        elif candidate_raw != original_raw:
            if command in (107, 143):
                movement_packets_rewritten += 1
            raise AssertionError("non-command-101 packet %d was modified" % command)
    if candidate_packet is None:
        raise AssertionError("candidate command-101 packet is missing")
    candidate = udp.parse_udp_packet(candidate_packet, key)
    candidate_profile = srv._command101_parse_profile_payload(candidate["payload"])
    if candidate_profile["uid"] != DRY_RUN_SESSION_UID:
        raise AssertionError("candidate session UID mismatch")
    if candidate_profile["qwi"] != qwi:
        raise AssertionError("candidate QWi changed")
    if candidate_profile["nickname"] != local_profile["nickname"]:
        raise AssertionError("candidate nickname was not rewritten")
    if candidate_profile["avatar_id"] != local_profile["avatar_id"]:
        raise AssertionError("candidate avatar was not rewritten")
    if candidate_profile["clothes_ids"] != local_profile["equipment"]["clothes_ids"]:
        raise AssertionError("candidate clothing selection was not rewritten")
    if candidate_profile["skills_ids"] != captured_profile["skills_ids"]:
        raise AssertionError("candidate unexpectedly changed avatar skill data")
    if candidate["payload"][8:12] != payload[8:12]:
        raise AssertionError("candidate QWi bytes changed")
    if udp.crc7(candidate_packet[2:]) != candidate_packet[1]:
        raise AssertionError("candidate CRC7 invalid")
    if candidate["sequence_id"] != original["sequence_id"] or candidate["order_id"] != original["order_id"]:
        raise AssertionError("candidate sequence/order changed")
    if candidate["flags"] != original["flags"] or candidate["send_option"] != original["send_option"]:
        raise AssertionError("candidate transport flags changed")
    if movement_packets_rewritten != 0:
        raise AssertionError("movement packets were modified")

    report = {
        "status": "PROFILE_REWRITE_DRY_RUN_VALIDATED",
        "mode": "zombie_pve",
        "phase": "direct_pve",
        "stream_packet_count": len(stream),
        "command101_packet_count": 1,
        "rewritten_packet_count": 1,
        "rewritten_packet_counts_by_command": {"101": 1},
        "movement_command": 143,
        "movement_packet_count": command_counts.get(143, 0),
        "movement_packets_rewritten": movement_packets_rewritten,
        "match_player_registration_command": 107,
        "match_player_registration_packet_count": command_counts.get(107, 0),
        "compact_player_id": {
            "decimal": qwi,
            "hex": "0x%08X" % qwi,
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
            "original_uid_decimal": original_uid,
            "new_uid_decimal": DRY_RUN_SESSION_UID,
            "qwi": qwi,
            "profile_before": {
                "nickname": captured_profile["nickname"],
                "avatar_id": captured_profile["avatar_id"],
                "skin_color": captured_profile["skin_color"],
                "clothes_ids": captured_profile["clothes_ids"],
                "skills_ids_unchanged": captured_profile["skills_ids"],
            },
            "profile_after": {
                "nickname": candidate_profile["nickname"],
                "avatar_id": candidate_profile["avatar_id"],
                "skin_color": candidate_profile["skin_color"],
                "clothes_ids": candidate_profile["clothes_ids"],
                "skills_ids_unchanged": candidate_profile["skills_ids"],
            },
            "changed_fields": ["UID", "nickname", "avatar_id", "clothes_ids"],
            "payload_bytes_before": len(payload),
            "payload_bytes_after": len(candidate["payload"]),
            "wire_packet_bytes_before": len(original_packet),
            "wire_packet_bytes_after": len(candidate_packet),
            "original_crc7": original_packet[1],
            "candidate_crc7": candidate_packet[1],
            "original_packet_sha256": hashlib.sha256(original_packet).hexdigest(),
            "candidate_packet_sha256": hashlib.sha256(candidate_packet).hexdigest(),
            "candidate_ciphertext_sha256": hashlib.sha256(candidate_packet[12:]).hexdigest(),
            "crc7_valid": True,
            "tea_roundtrip_valid": candidate["payload"] == srv.parse_udp_packet(candidate_packet)["payload"],
            "step1_timing_ms": 3000,
        },
        "build_performed": False,
        "injection_performed": False,
        "server_source_modified": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))




if __name__ == "__main__":
    main()
