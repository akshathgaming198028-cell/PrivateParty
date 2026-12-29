#!/usr/bin/env python3
"""Correlate 1.39 TCP match-found notifications with subsequent UDP sessions.

Reports packet tuples, timestamps, request lengths and unnamed protobuf metadata.
Never emits opaque session-token or TEA-secret contents.
"""
from __future__ import annotations

import argparse
import json
import hashlib
import socket
import struct
import zipfile
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docs" / "server"))

from extract_139_udp_stream import parse_header
from matchmaking_protocol import parse_client_match_start, parse_matchmaking_success, parse_fields
from mode_routing import mode_from_metadata, udp_stage_for_mode
from test_matchmaking_protocol import CLASSIC, CLASH_SQUAD


def read_packets(data):
    magic = data[:4]
    formats = {
        bytes.fromhex("d4c3b2a1"): ("<", 1_000_000),
        bytes.fromhex("a1b2c3d4"): (">", 1_000_000),
        bytes.fromhex("4d3cb2a1"): ("<", 1_000_000_000),
        bytes.fromhex("a1b23c4d"): (">", 1_000_000_000),
    }
    if magic not in formats:
        raise ValueError("unsupported PCAP magic")
    endian, divisor = formats[magic]
    linktype = struct.unpack(endian + "HHIIII", data[4:24])[5]
    if linktype not in (1, 101):
        raise ValueError("unsupported PCAP link type %d" % linktype)
    rows = []
    pos = 24
    while pos + 16 <= len(data):
        sec, frac, included, _ = struct.unpack_from(endian + "IIII", data, pos)
        pos += 16
        frame = data[pos:pos + included]
        pos += included
        if len(frame) != included:
            raise ValueError("truncated PCAP record")
        ts = sec + frac / divisor
        if linktype == 1:
            if len(frame) < 14 or frame[12:14] != b"\x08\x00":
                continue
            frame = frame[14:]
        if len(frame) < 20 or frame[0] >> 4 != 4:
            continue
        ihl = (frame[0] & 15) * 4
        if len(frame) < ihl or int.from_bytes(frame[6:8], "big") & 0x1fff:
            continue
        src = socket.inet_ntoa(frame[12:16])
        dst = socket.inet_ntoa(frame[16:20])
        proto = frame[9]
        if proto == 17 and len(frame) >= ihl + 8:
            sport, dport, size, _ = struct.unpack("!HHHH", frame[ihl:ihl + 8])
            payload = frame[ihl + 8:ihl + size]
            if len(payload) == size - 8:
                rows.append((ts, "udp", src, sport, dst, dport, payload))
        elif proto == 6 and len(frame) >= ihl + 20:
            total = min(int.from_bytes(frame[2:4], "big"), len(frame))
            tcp = frame[ihl:total]
            if len(tcp) < 20:
                continue
            sport, dport, seq = struct.unpack("!HHI", tcp[:8])
            offset = (tcp[12] >> 4) * 4
            if offset < 20 or len(tcp) < offset:
                continue
            payload = tcp[offset:]
            if payload:
                syn = 1 if tcp[13] & 0x02 else 0
                rows.append((ts, "tcp", src, sport, dst, dport,
                             (seq + syn) & 0xffffffff, payload))
    return rows


def tcp_stream(segments):
    segments.sort(key=lambda row: row[0])
    base = segments[0][0]
    pieces = []
    for seq, ts, payload in segments:
        offset = (seq - base) & 0xffffffff
        if offset > 4 * 1024 * 1024:
            continue
        pieces.append((offset, ts, payload))
    end = max(offset + len(payload) for offset, _, payload in pieces)
    data = bytearray(end)
    present = bytearray(end)
    for offset, ts, payload in sorted(pieces):
        for i, value in enumerate(payload):
            at = offset + i
            if not present[at]:
                data[at] = value
                present[at] = 1
    if not all(present):
        # Keep only the contiguous prefix; do not fabricate bytes across gaps.
        first_gap = present.find(0)
        data = data[:first_gap]
    def timestamp_at(offset):
        candidates = [(ts, start) for start, ts, payload in pieces
                      if start <= offset < start + len(payload)]
        return min(candidates)[0] if candidates else segments[0][1]
    return bytes(data), timestamp_at


def decode_tcp_frames(stream, direction):
    frames = []
    pos = 0
    while pos < len(stream):
        if stream[pos:pos + 2] == b"\x02\x01":
            pos += 2
            continue
        if direction == "client":
            if pos + 6 > len(stream):
                break
            size = int.from_bytes(stream[pos + 2:pos + 6], "big")
            header = 6
        else:
            if pos + 5 > len(stream):
                break
            size = int.from_bytes(stream[pos + 2:pos + 5], "big")
            header = 5
        if size > 2 * 1024 * 1024 or pos + header + size > len(stream):
            break
        frame = stream[pos:pos + header + size]
        frames.append((pos, frame))
        pos += header + size
    return frames



def safe_field_shape(data, depth=0):
    try:
        result = []
        for number, wire, value in parse_fields(data):
            if wire == 0:
                shown = value
            elif number == 5 and depth < 2 and len(value) <= 32:
                nested = safe_field_shape(value, depth + 1)
                shown = {"bytes": len(value), "nested": nested} if nested else {"bytes": len(value)}
            else:
                shown = {"bytes": len(value)}
            result.append({"field": number, "wire": wire, "value": shown})
        return result
    except Exception:
        return []


def normalized_client_request_shape(frame):
    """Return request fields while masking the per-session opaque identifier."""
    parsed = parse_client_match_start(frame)
    normalized = []
    for number, wire, value in parsed["nested_fields"]:
        if number == 6 and wire == 2:
            value = ("<opaque-session-id>", len(value))
        normalized.append((number, wire, value))
    return parsed["mode_value"], tuple(normalized)


def notification_static_fingerprint(frame):
    """Hash invariant notification fields while excluding match ID, token and mode tuple."""
    outer = parse_fields(frame[5:])
    canonical = []
    for number, wire, value in outer:
        if number == 1 and wire == 0:
            continue
        if number == 5 and wire == 2:
            inner = parse_fields(value)
            stable_inner = [
                (field, field_wire, field_value)
                for field, field_wire, field_value in inner
                if field not in (1, 4, 6, 7, 8)
            ]
            canonical.append((number, wire, stable_inner))
        else:
            canonical.append((number, wire, value))
    return hashlib.sha256(repr(canonical).encode("utf-8")).hexdigest()


def inspect_capture(name, data):
    packets = read_packets(data)
    tcp_flows = {}
    for row in packets:
        if row[1] != "tcp":
            continue
        ts, _, src, sport, dst, dport, seq, payload = row
        if sport in (10701, 13006) or dport in (10701, 13006):
            key = (src, sport, dst, dport)
            tcp_flows.setdefault(key, []).append((seq, ts, payload))
    events = []
    debug_flows = []
    for key, segments in tcp_flows.items():
        src, sport, dst, dport = key
        direction = "server" if sport in (10701, 13006) else "client"
        stream, ts_at = tcp_stream(segments)
        decoded_frames = decode_tcp_frames(stream, direction)
        heartbeat_frames = []
        server_frame_timeline = []
        if direction == "server":
            for frame_offset in range(max(0, len(stream) - 5)):
                command, region = stream[frame_offset], stream[frame_offset + 1]
                if region != 0 or command not in (3, 8, 10):
                    continue
                body_size = int.from_bytes(stream[frame_offset + 2:frame_offset + 5], "big")
                frame_end = frame_offset + 5 + body_size
                if body_size > 2048 or frame_end > len(stream):
                    continue
                frame_bytes = stream[frame_offset:frame_end]
                server_frame_timeline.append({
                    "cmd": command,
                    "offset": frame_offset,
                    "time": ts_at(frame_offset),
                    "bytes": len(frame_bytes),
                    "body_bytes": body_size,
                    "sha256": hashlib.sha256(frame_bytes).hexdigest(),
                    "field_shape": safe_field_shape(frame_bytes[5:]),
                })
            for heartbeat_offset in range(max(0, len(stream) - 20)):
                if stream[heartbeat_offset:heartbeat_offset + 2] != b"\x08\x00":
                    continue
                heartbeat_size = int.from_bytes(stream[heartbeat_offset + 2:heartbeat_offset + 5], "big")
                if heartbeat_size == 16 and heartbeat_offset + 21 <= len(stream):
                    heartbeat_frames.append({
                        "offset": heartbeat_offset,
                        "time": ts_at(heartbeat_offset),
                        "bytes": 21,
                    })
        client_key = (dst, dport, src, sport)
        client_segments = tcp_flows.get(client_key, [])
        client_keepalives = [ts for seq, ts, payload in client_segments
                             if payload == b"\x02\x01"]
        server_keepalive_acks = [ts for seq, ts, payload in segments
                                 if payload == b"\x02"]
        keepalive_pairs = []
        for client_time in client_keepalives:
            next_ack = next((ack for ack in server_keepalive_acks
                             if client_time <= ack <= client_time + 1.0), None)
            keepalive_pairs.append({
                "client_time": client_time,
                "ack_delay_ms": round((next_ack - client_time) * 1000, 2)
                    if next_ack is not None else None,
            })
        debug_flows.append({"src":src,"sport":sport,"dst":dst,"dport":dport,
            "direction":direction,"tcp_segments":len(segments),"stream_bytes":len(stream),
            "keepalive_stats":{"client_0201_packets":len(client_keepalives),
                               "server_02_packets":len(server_keepalive_acks),
                               "pairs":keepalive_pairs},
            "stream_prefix_hex":stream[:12].hex(),
            "frame_count":len(decoded_frames),
            "frame_prefixes":[{"offset":off,"bytes":len(frame),"prefix_hex":frame[:8].hex()}
                              for off,frame in decoded_frames[:12]],
            "cmd8_heartbeat_frames":heartbeat_frames,
            "server_frame_timeline":server_frame_timeline})
        if direction == "client":
            for offset, frame in decoded_frames:
                if len(frame) < 6 or frame[:2] != b"\x03\x01":
                    continue
                try:
                    parsed = parse_client_match_start(frame)
                    expected_fixture = {
                        1: CLASSIC,
                        15: CLASH_SQUAD,
                    }.get(parsed["mode_value"])
                    mismatch_offsets = []
                    if expected_fixture is not None and len(frame) == len(expected_fixture):
                        mismatch_offsets = [
                            {"offset": i, "captured": frame[i], "fixture": expected_fixture[i]}
                            for i in range(len(frame)) if frame[i] != expected_fixture[i]
                        ]
                    events.append({
                        "kind": "request", "time": ts_at(offset),
                        "client_ip": src, "server_ip": dst,
                        "mode_value": parsed["mode_value"],
                        "frame_bytes": len(frame),
                        "frame_sha256": hashlib.sha256(frame).hexdigest(),
                        "tcp_src_port": sport, "tcp_dst_port": dport,
                        "fixture_compared": expected_fixture is not None,
                        "fixture_exact": frame == expected_fixture if expected_fixture is not None else None,
                        "fixture_length_bytes": len(expected_fixture) if expected_fixture is not None else None,
                        "fixture_mismatch_count": len(mismatch_offsets) if expected_fixture is not None and len(frame) == len(expected_fixture) else None,
                        "fixture_mismatch_offsets": mismatch_offsets[:32],
                        "fixture_match_ignoring_opaque_field6": (
                            normalized_client_request_shape(frame) ==
                            normalized_client_request_shape(expected_fixture)
                            if expected_fixture is not None else None
                        ),
                    })
                except ValueError:
                    continue
        else:
            # Search the full reassembled stream: the server may prepend other
            # response families before the 5-byte cmd=3 notification envelope.
            scan = 0
            while True:
                offset = stream.find(b"\x03\x00", scan)
                if offset < 0 or offset + 5 > len(stream):
                    break
                size = int.from_bytes(stream[offset + 2:offset + 5], "big")
                end = offset + 5 + size
                scan = offset + 2
                if size > 2 * 1024 * 1024 or end > len(stream):
                    continue
                frame = stream[offset:end]
                try:
                    parsed = parse_matchmaking_success(frame)
                    events.append({"kind": "notification", "time": ts_at(offset),
                                   "client_ip": dst, "server_ip": src,
                                   "endpoint": parsed["endpoint"],
                                   "metadata_fields": parsed["metadata_fields"],
                                   "mode_metadata": parsed["mode_metadata"],
                                   "frame_bytes": len(frame), "tcp_src_port": sport, "tcp_dst_port": dport,
                                   "opaque_token_length": parsed["opaque_token_length"],
                                   "opaque_token_sha256": parsed["opaque_token_sha256"],
                                   "secret_sha256": hashlib.sha256(parsed["secret"]).hexdigest(),
                                   "static_fields_sha256": notification_static_fingerprint(frame)})
                    scan = end
                except ValueError:
                    continue
    # Attach request/notification-relative timing to every server TCP frame.
    for flow in debug_flows:
        if flow["direction"] != "server":
            continue
        timeline = flow.get("server_frame_timeline", [])
        for notification in [e for e in events if e["kind"] == "notification"]:
            mode = notification["metadata_fields"].get(7)
            matching = [e for e in events if e["kind"] == "request"
                        and e["mode_value"] == mode and e["time"] <= notification["time"]]
            request_time = max((e["time"] for e in matching), default=None)
            for frame in timeline:
                frame["ms_from_notification"] = round(
                    (frame["time"] - notification["time"]) * 1000, 2)
                frame["ms_from_mode_request"] = (
                    round((frame["time"] - request_time) * 1000, 2)
                    if request_time is not None else None
                )

    notifications = [e for e in events if e["kind"] == "notification"]
    output = {"capture": name, "tcp_debug_flows": debug_flows, "tcp_match_events": events, "udp_candidates": []}
    for notification in notifications:
        host, port_text = notification["endpoint"].rsplit(":", 1)
        mode_metadata = notification["mode_metadata"]
        mode_name = mode_from_metadata(mode_metadata["map_id"], mode_metadata["game_mode"], mode_metadata["match_mode"])
        server_port = int(port_text)
        client_ip = notification["client_ip"]
        candidates = {}
        for row in packets:
            if row[1] != "udp":
                continue
            ts, proto, src, sport, dst, dport, payload = row
            if src != client_ip or dst != host or dport != server_port:
                continue
            header = parse_header(payload)
            if not header:
                continue
            _, cmd, _, _, _ = header
            key = (src, sport, dst, dport)
            item = candidates.setdefault(key, {"client_ip":src,"client_port":sport,
                "server_ip":dst,"server_port":dport,"hello_time":None,
                "first_cmd100_time":None,"cmd100_bytes":None,
                "hello_bytes":None,"hello_sha256":None,"first_server_response_time":None,
                "first_server_response_bytes":None})
            if cmd == 1 and len(payload) == 28 and item["hello_time"] is None:
                item["hello_time"] = ts
                item["hello_bytes"] = len(payload)
                item["hello_sha256"] = hashlib.sha256(payload).hexdigest()
            if cmd == 100 and item["hello_time"] is not None and ts >= item["hello_time"] and item["first_cmd100_time"] is None:
                item["first_cmd100_time"] = ts
                item["cmd100_bytes"] = len(payload)
        for item in candidates.values():
            if item["hello_time"] is None or item["hello_time"] < notification["time"] - 2:
                continue
            reverse_key = (host, server_port, client_ip, item["client_port"])
            server_udp = [
                row for row in packets
                if row[1] == "udp" and row[2] == host and row[3] == server_port
                and row[4] == client_ip and row[5] == item["client_port"]
                and row[0] >= item["hello_time"]
            ]
            if server_udp:
                first_response = min(server_udp, key=lambda row: row[0])
                item["first_server_response_time"] = first_response[0]
                item["first_server_response_bytes"] = len(first_response[6])
            item["mode_name"] = mode_name
            try:
                stage = udp_stage_for_mode(mode_name, item["cmd100_bytes"])
                item["classification"] = {
                    "waiting_island": "pvp_waiting_island_session",
                    "battle": "pvp_later_battle_session_candidate",
                    "direct_pve": "direct_pve_session",
                }[stage]
            except ValueError:
                item["classification"] = "unclassified"
            item["hello_after_notification_ms"] = round(
                (item["hello_time"] - notification["time"]) * 1000, 2)
            if item["first_cmd100_time"] is not None:
                item["cmd100_after_hello_ms"] = round(
                    (item["first_cmd100_time"] - item["hello_time"]) * 1000, 2)
            output["udp_candidates"].append(item)
    output["udp_candidates"].sort(key=lambda x:x["hello_time"] or 0)
    return output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pcap-zip", required=True, type=Path)
    parser.add_argument("--capture", action="append", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    reports = []
    with zipfile.ZipFile(args.pcap_zip) as archive:
        names = archive.namelist()
        for wanted in args.capture:
            member = next((n for n in names if n.endswith(wanted)), None)
            if not member:
                reports.append({"capture": wanted, "error": "not found"})
                continue
            reports.append(inspect_capture(wanted, archive.read(member)))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(reports, indent=2) + "\n")
    print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    main()
