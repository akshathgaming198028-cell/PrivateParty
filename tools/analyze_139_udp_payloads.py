#!/usr/bin/env python3
"""Decode selected 1.39 UDP game messages for spawn-path research.

Only structural summaries and selected gameplay payload bytes are emitted.
Known captured account UID byte sequences are zeroed before payload hex is reported.
"""
import argparse
import base64
import hashlib
import importlib.util
import json
import struct
import zlib
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docs" / "server"))
from matchmaking_protocol import parse_fields, parse_matchmaking_success

# Every command observed in the retained 1.39 BR, Clash Squad, and PvE
# streams is sampled structurally. Payload bytes and token contents are never emitted.
TARGET_COMMANDS = {
    2, 3, 100, 101, 102, 103, 104, 105, 106, 107, 108, 110, 111, 112,
    114, 115, 116, 117, 118, 121, 124, 125, 128, 129, 130, 133, 134,
    135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 146, 148, 150,
    152, 155, 156, 157, 158, 162, 163, 164, 165, 168, 170, 180, 189,
    192, 195, 198, 207, 212, 215, 219, 220, 221, 222, 227, 232, 234,
    237, 241, 246, 247, 278, 327, 417, 419, 420, 422, 424, 431, 432,
    435, 448, 449, 455, 456, 457, 500, 501, 533, 583, 658, 1000, 1001,
    1002, 1003, 1005, 1009, 1010, 1011,
}

COMMAND_NAMES = {
    103: "RUDP_MATCH_END",
    104: "RUDP_START_FIRE",
    105: "RUDP_STOP_FIRE",
    106: "RUDP_TAKE_DAMAGE",
    107: "RUDP_DEAD",
    133: "RUDP_START_RELOAD",
    134: "RUDP_STOP_RELOAD",
    207: "RUDP_WEAPON_AMMO_IN_CLIP_SYNC",
    248: "RUDP_FULL_AMMO",
    253: "RUDP_PVE_TAKE_DAMAGE",
    419: "RUDP_AI_DEAD",
    431: "RUDP_PVE_ROUND_NOTIFY",
    432: "RUDP_PVE_PLAYER_DAMAGE",
    433: "RUDP_REQUESTREVIVE",
    435: "RUDP_NOTIFYREVIVE",
}
PAYLOAD_HEX_COMMANDS = set(COMMAND_NAMES)


def _redacted_payload_hex(payload, captured_uids):
    redacted = bytearray(payload)
    for uid in (captured_uids or {}).values():
        try:
            needle = struct.pack("<Q", int(uid))
        except (TypeError, ValueError, struct.error):
            continue
        start = 0
        while True:
            index = redacted.find(needle, start)
            if index < 0:
                break
            redacted[index:index + 8] = b"\\x00" * 8
            start = index + 8
    return bytes(redacted).hex()


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def decode_capture_stream(encoded, expected_count=None):
    raw = zlib.decompress(base64.b64decode(encoded))
    stream = []
    pos = 0
    while pos < len(raw):
        if pos + 6 > len(raw):
            raise ValueError("truncated stream record")
        delta_ms, packet_len = struct.unpack_from("<IH", raw, pos)
        pos += 6
        packet = raw[pos:pos + packet_len]
        if len(packet) != packet_len:
            raise ValueError("truncated stream packet")
        pos += packet_len
        stream.append((delta_ms, packet))
    if expected_count is not None and len(stream) != expected_count:
        raise ValueError("stream count mismatch")
    return stream


def tea_decrypt_block(block, key):
    v0, v1 = struct.unpack("<2I", block)
    k0, k1, k2, k3 = struct.unpack("<4I", key)
    mask = 0xffffffff
    delta = 0x9e3779b9
    total = (delta * 16) & mask
    for _ in range(16):
        v1 = (v1 - ((((v0 << 4) + k2) & mask) ^ ((v0 + total) & mask) ^ ((v0 >> 5) + k3))) & mask
        v0 = (v0 - ((((v1 << 4) + k0) & mask) ^ ((v1 + total) & mask) ^ ((v1 >> 5) + k1))) & mask
        total = (total - delta) & mask
    return struct.pack("<2I", v0, v1)


def tea_decrypt(ciphertext, key):
    if len(key) != 16 or not ciphertext or len(ciphertext) % 8:
        raise ValueError("invalid TEA key or ciphertext length")
    output = bytearray()
    previous_cipher = b"\x00" * 8
    previous_intermediate = b"\x00" * 8
    for offset in range(0, len(ciphertext), 8):
        cipher_block = ciphertext[offset:offset + 8]
        mixed = bytes(a ^ b for a, b in zip(cipher_block, previous_intermediate))
        intermediate = tea_decrypt_block(mixed, key)
        output.extend(bytes(a ^ b for a, b in zip(intermediate, previous_cipher)))
        previous_cipher = cipher_block
        previous_intermediate = intermediate
    if len(output) < 10 or output[-7:] != b"\x00" * 7:
        raise ValueError("invalid Tencent TEA padding")
    padding = (output[0] & 7) + 2
    return bytes(output[padding + 1:-7])


def crc7(data, initial=0):
    crc = initial & 0x7f
    for byte in data:
        for bit_position in range(7, -1, -1):
            bit = (byte >> bit_position) & 1
            top = (crc >> 6) & 1
            crc = (crc << 1) & 0x7f
            if top ^ bit:
                crc ^= 0x09
    return crc


def parse_udp_packet(packet, key):
    if len(packet) < 8 or packet[0] != 0x6c:
        raise ValueError("invalid UDP header")
    send_option = packet[2]
    reliable = send_option in (1, 2, 5)
    header_size = 12 if reliable else 8
    if len(packet) < header_size:
        raise ValueError("truncated UDP header")
    command = int.from_bytes(packet[3:5], "little")
    if reliable:
        sequence_id = int.from_bytes(packet[5:7], "little")
        order_id = int.from_bytes(packet[7:9], "little")
        flags = packet[9]
        payload_len = int.from_bytes(packet[10:12], "little")
    else:
        sequence_id = order_id = None
        flags = packet[5]
        payload_len = int.from_bytes(packet[6:8], "little")
    if payload_len != len(packet) - header_size:
        raise ValueError("UDP payload length mismatch")
    if crc7(packet[2:]) != packet[1]:
        raise ValueError("UDP CRC7 mismatch")
    payload = packet[header_size:]
    if flags & 1:
        payload = tea_decrypt(payload, key)
    if flags & 2:
        payload = zlib.decompress(payload, 16 + zlib.MAX_WBITS)
    return {
        "command": command,
        "send_option": send_option,
        "sequence_id": sequence_id,
        "order_id": order_id,
        "flags": flags,
        "payload": payload,
    }


def safe_proto_shape(data, depth=0):
    try:
        fields = parse_fields(data)
    except Exception:
        return None
    result = []
    for number, wire, value in fields:
        if wire == 0:
            shown = value if value <= 1000 else "<large-varint>"
        elif wire == 2 and depth < 2 and len(value) <= 64:
            nested = safe_proto_shape(value, depth + 1)
            shown = {"bytes": len(value), "nested": nested} if nested else {"bytes": len(value)}
        else:
            shown = {"bytes": len(value)}
        result.append({"field": number, "wire": wire, "value": shown})
    return result


def notification_secret(schedule):
    for _delay, frame in schedule:
        try:
            parsed = parse_matchmaking_success(frame)
            return parsed["secret"]
        except Exception:
            continue
    raise ValueError("no MatchmakingSussNtf in mode TCP schedule")


def captured_login_uids():
    """Read only the captured login UIDs needed for equality checks; never emit them."""
    replies_path = Path(__file__).resolve().parents[1] / "docs" / "server" / "replies.json"
    replies = json.loads(replies_path.read_text(encoding="utf-8"))
    result = {}
    major = base64.b64decode(replies["POST /MajorLogin"]["b64"])
    for number, wire, value in parse_fields(major):
        if number == 1 and wire == 0:
            result["captured_major_login_uid"] = int(value)
            break
    grant = json.loads(base64.b64decode(replies["POST /oauth/guest/token/grant"]["b64"]))
    if isinstance(grant.get("uid"), int):
        result["captured_guest_grant_uid"] = int(grant["uid"])
    return result


def find_proto_shape(data):
    for offset in range(min(9, len(data))):
        shape = safe_proto_shape(data[offset:])
        if shape:
            return {"offset": offset, "fields": shape}
    return None


def binary_identity_probe(payload, captured_uids):
    """Return redacted checks for the leading UInt64/QWi fields in DTO payloads."""
    result = {}
    if len(payload) >= 12:
        leading_uid = int.from_bytes(payload[:8], "little")
        leading_qwi = payload[8:12]
        result["leading_u64_zero"] = leading_uid == 0
        result["leading_qwi_zero"] = int.from_bytes(leading_qwi, "little") == 0
        result["leading_qwi_sha256"] = hashlib.sha256(leading_qwi).hexdigest()
    for label, uid in (captured_uids or {}).items():
        needle = struct.pack("<Q", uid)
        offsets = [i for i in range(max(0, len(payload) - 7)) if payload[i:i + 8] == needle]
        result.setdefault("captured_uid_offsets", {})[label] = offsets
        if offsets:
            qwi = payload[offsets[0] + 8:offsets[0] + 12]
            if len(qwi) == 4:
                result.setdefault("qwi_after_captured_uid_sha256", {})[label] = hashlib.sha256(qwi).hexdigest()
                result.setdefault("qwi_after_captured_uid_zero", {})[label] = int.from_bytes(qwi, "little") == 0
    return result


def _summarize_last_packets(stream, key, captured_uids=None, limit=60):
    result = []
    for delta_ms, raw in stream[-limit:]:
        item = {
            "time_ms": delta_ms,
            "packet_bytes": len(raw),
            "command": int.from_bytes(raw[3:5], "little") if len(raw) >= 5 else None,
            "packet_sha256": hashlib.sha256(raw).hexdigest(),
        }
        try:
            parsed = parse_udp_packet(raw, key)
            item.update({
                "payload_bytes": len(parsed["payload"]),
                "flags": parsed["flags"],
                "sequence_id": parsed["sequence_id"],
                "order_id": parsed["order_id"],
                "protobuf_shape": find_proto_shape(parsed["payload"]),
                "command_name": COMMAND_NAMES.get(parsed["command"]),
            })
            if parsed["command"] in PAYLOAD_HEX_COMMANDS and len(parsed["payload"]) <= 256:
                item["payload_hex_redacted"] = _redacted_payload_hex(parsed["payload"], captured_uids)
        except Exception as exc:
            item["decode_error"] = str(exc)
        result.append(item)
    return result


def analyze_phase(stream, key, captured_uids=None):
    counts = {}
    samples = {}
    decode_errors = {}
    identity_matches = {}
    identity_any_offset_matches = {}
    identity_any_offset_positions = {}
    identity_decode_errors = {}
    captured_uid = (captured_uids or {}).get("captured_major_login_uid")
    captured_uid_bytes = struct.pack("<Q", captured_uid) if captured_uid is not None else None
    identity_match_total = 0
    identity_any_offset_total = 0
    compact_id_counts = {}
    compact_id_packet_counts = {}
    for delta_ms, raw in stream:
        if len(raw) < 5:
            continue
        command = int.from_bytes(raw[3:5], "little")
        counts[command] = counts.get(command, 0) + 1

        # Full-stream audit: decrypt every packet, not only the three structural
        # samples retained below. Count only exact leading UInt64 byte matches.
        if captured_uid_bytes is not None or command in (101, 107, 143):
            try:
                audited = parse_udp_packet(raw, key)
                payload = audited["payload"]
                compact_id = None
                if command == 101 and len(payload) >= 12:
                    compact_id = int.from_bytes(payload[8:12], "little")
                elif command in (107, 143) and len(payload) >= 4:
                    compact_id = int.from_bytes(payload[:4], "little")
                if compact_id is not None:
                    by_command = compact_id_counts.setdefault(str(command), {})
                    key_text = str(compact_id)
                    by_command[key_text] = by_command.get(key_text, 0) + 1
                    compact_id_packet_counts[str(command)] = compact_id_packet_counts.get(str(command), 0) + 1
                if payload[:8] == captured_uid_bytes:
                    identity_matches[command] = identity_matches.get(command, 0) + 1
                    identity_match_total += 1
                # Supplementary check: state messages may serialize the same
                # UInt64 after a message header or nested field, not at offset 0.
                pos = 0
                packet_positions = []
                while True:
                    pos = payload.find(captured_uid_bytes, pos)
                    if pos < 0:
                        break
                    packet_positions.append(pos)
                    pos += 1
                if packet_positions:
                    identity_any_offset_matches[command] = identity_any_offset_matches.get(command, 0) + 1
                    identity_any_offset_total += 1
                    hist = identity_any_offset_positions.setdefault(command, {})
                    for offset in packet_positions:
                        hist[str(offset)] = hist.get(str(offset), 0) + 1
            except Exception as exc:
                identity_decode_errors[command] = identity_decode_errors.get(command, 0) + 1

        if len(samples.get(command, [])) >= 3:
            continue
        try:
            parsed = parse_udp_packet(raw, key)
            payload = parsed["payload"]
            sample = {
                "time_ms": delta_ms,
                "packet_bytes": len(raw),
                "command_name": COMMAND_NAMES.get(int.from_bytes(raw[3:5], "little")) if len(raw) >= 5 else None,
                "payload_bytes": len(payload),
                "send_option": parsed["send_option"],
                "flags": parsed["flags"],
                "sequence_id": parsed["sequence_id"],
                "order_id": parsed["order_id"],
                "payload_sha256": hashlib.sha256(payload).hexdigest(),
                "protobuf_shape": find_proto_shape(payload),
                "command_name": COMMAND_NAMES.get(command),
            }
            if command in PAYLOAD_HEX_COMMANDS and len(payload) <= 256:
                sample["payload_hex_redacted"] = _redacted_payload_hex(payload, captured_uids)
            if command in (100, 101, 150):
                # Identity probes remain boolean/hash-only; the targeted QWi audit
                # below emits only the compact 32-bit player ID fields.
                sample["binary_identity_probe"] = binary_identity_probe(payload, captured_uids)
            if command == 101 and len(payload) >= 12:
                sample["join_uid_matches_captured"] = payload[:8] == struct.pack(
                    "<Q", (captured_uids or {}).get("captured_major_login_uid", 0)
                )
                sample["join_compact_player_id_u32"] = int.from_bytes(payload[8:12], "little")
            elif command in (107, 143) and len(payload) >= 4:
                sample["compact_player_id_u32"] = int.from_bytes(payload[:4], "little")
        except Exception as exc:
            decode_errors[command] = str(exc)
            sample = {
                "time_ms": delta_ms,
                "packet_bytes": len(raw),
                "decode_error": str(exc),
                "packet_sha256": hashlib.sha256(raw).hexdigest(),
            }
        samples.setdefault(command, []).append(sample)
    return {
        "packet_count": len(stream),
        "command_counts": dict(sorted(counts.items())),
        "command_names": {str(command): COMMAND_NAMES[command] for command in sorted(counts) if command in COMMAND_NAMES},
        "captured_major_login_uid_leading8_match_counts": dict(sorted(identity_matches.items())),
        "captured_major_login_uid_leading8_match_total": identity_match_total,
        "captured_major_login_uid_any_offset_packet_counts": dict(sorted(identity_any_offset_matches.items())),
        "captured_major_login_uid_any_offset_packet_total": identity_any_offset_total,
        "captured_major_login_uid_any_offset_position_counts": {
            str(command): dict(sorted(positions.items(), key=lambda item: int(item[0])))
            for command, positions in sorted(identity_any_offset_positions.items())
        },
        "identity_audit_decode_error_counts": dict(sorted(identity_decode_errors.items())),
        "compact_player_id_counts": {
            command: dict(sorted(values.items(), key=lambda item: int(item[0])))
            for command, values in sorted(compact_id_counts.items(), key=lambda item: int(item[0]))
        },
        "compact_player_id_packet_counts": dict(sorted(compact_id_packet_counts.items(), key=lambda item: int(item[0]))),
        "samples": {str(k): v for k, v in sorted(samples.items())},
        "last_packets": _summarize_last_packets(stream, key, captured_uids),
        "decode_errors": {str(k): v for k, v in sorted(decode_errors.items())},
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode-streams", required=True, type=Path)
    parser.add_argument("--tcp-schedules", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--direct-client-stream", type=Path)
    args = parser.parse_args()

    modes = load_module(args.mode_streams, "mode_streams_data").MODE_STREAMS
    schedules = load_module(args.tcp_schedules, "mode_tcp_schedule_data").MODE_TCP_SCHEDULES
    captured_uids = captured_login_uids()
    report = []
    for mode_name, row in modes.items():
        mode_value = row["game_mode"]
        key = notification_secret(schedules[mode_value])
        result = {
            "mode_name": mode_name,
            "mode_value": mode_value,
            "flow_type": row["flow_type"],
            "secret_sha256": hashlib.sha256(key).hexdigest(),
            "phases": {},
        }
        if row["flow_type"] == "pvp_waiting_island":
            phases = {
                "waiting": decode_capture_stream(row["WAIT_STREAM_B64"], row["WAIT_STREAM_COUNT"]),
                "battle": decode_capture_stream(row["BATTLE_STREAM_B64"], row["BATTLE_STREAM_COUNT"]),
            }
        else:
            phases = {
                "server_to_client": decode_capture_stream(row["DIRECT_STREAM_B64"], row["DIRECT_STREAM_COUNT"]),
            }
            if args.direct_client_stream:
                client_module = load_module(args.direct_client_stream, "direct_pve_client_stream")
                phases["client_to_server"] = decode_capture_stream(
                    client_module.DIRECT_CLIENT_STREAM_B64,
                    client_module.DIRECT_CLIENT_STREAM_COUNT,
                )
            if row.get("DIRECT_JOIN_REQUEST_HEX"):
                phases["client_join_request"] = [(0, bytes.fromhex(row["DIRECT_JOIN_REQUEST_HEX"]))]
        for phase_name, stream in phases.items():
            result["phases"][phase_name] = analyze_phase(stream, key, captured_uids)
        report.append(result)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps([
        {"mode": row["mode_name"], "phases": {
            phase: {"packets": data["packet_count"],
                    "decoded_samples": sum(len(x) for x in data["samples"].values()),
                    "commands": len(data["command_counts"])}
            for phase, data in row["phases"].items()
        }}
        for row in report
    ], indent=2))


if __name__ == "__main__":
    main()
