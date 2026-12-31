#!/usr/bin/env python3
"""Extract timed, mode-specific lobby TCP response schedules from retained PCAPs.

The generated Python module contains opaque captured prepare tokens. Keep it in
the build workspace only; never print it or upload it as a diagnostic artifact.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docs" / "server"))
from matchmaking_protocol import parse_client_match_start, parse_matchmaking_success, parse_fields
from mode_routing import REQUEST_MODE_METADATA
from correlate_139_matchmaking import read_packets, tcp_stream, decode_tcp_frames

CAPTURES = {
    1: "SENT 1.39 waitin island and modes fix.pcap",
    15: "clash squad.pcap",
    101: "zbi.pcap",
}


def scalar(fields, number, default=None):
    values = [value for field, wire, value in fields
              if field == number and wire == 0]
    return values[0] if values else default


def classify_server_frame(frame):
    if len(frame) < 5 or frame[1] != 0:
        return None
    command = frame[0]
    body = frame[5:]
    try:
        fields = parse_fields(body)
    except ValueError:
        return None
    if scalar(fields, 1) != 10980858 or scalar(fields, 2) != command:
        return None
    subtype = scalar(fields, 4)
    if command == 3 and subtype == 5:
        try:
            parsed = parse_matchmaking_success(frame)
            return "notification", parsed
        except ValueError:
            return None
    if command == 3 and subtype == 1:
        return "ack", None
    if command == 8 and subtype == 2:
        return "status", None
    return None


def extract_mode_schedule(pcap_bytes, mode_value, tail_seconds):
    packets = read_packets(pcap_bytes)
    flows = {}
    for row in packets:
        if row[1] != "tcp":
            continue
        ts, proto, src, sport, dst, dport, seq, payload = row
        if sport == 10701 or dport == 10701:
            flows.setdefault((src, sport, dst, dport), []).append((seq, ts, payload))

    candidates = []
    for key, segments in flows.items():
        src, sport, dst, dport = key
        if dport != 10701:
            continue
        client_stream, client_ts = tcp_stream(segments)
        scan = 0
        while True:
            offset = client_stream.find(b"\x03\x01", scan)
            if offset < 0 or offset + 6 > len(client_stream):
                break
            body_size = int.from_bytes(client_stream[offset + 2:offset + 6], "big")
            end = offset + 6 + body_size
            scan = offset + 2
            if body_size > 2 * 1024 * 1024 or end > len(client_stream):
                continue
            frame = client_stream[offset:end]
            try:
                parsed = parse_client_match_start(frame)
            except ValueError:
                continue
            if parsed["mode_value"] == mode_value:
                candidates.append((client_ts(offset), key, offset, frame))
            scan = end


    if not candidates:
        raise ValueError("no client request for mode %d" % mode_value)
    # Use the latest matching request in this capture; the paired notification
    # must follow it on the same TCP tuple.
    request_time, client_key, request_offset, request_frame = max(candidates, key=lambda x: x[0])
    client_ip, client_port, server_ip, server_port = client_key
    server_key = (server_ip, server_port, client_ip, client_port)
    server_segments = flows.get(server_key)
    if not server_segments:
        raise ValueError("no reverse TCP stream for mode %d" % mode_value)
    server_stream, server_ts = tcp_stream(server_segments)

    frames = []
    notification = None
    cursor = 0
    while cursor + 5 <= len(server_stream):
        command, region = server_stream[cursor], server_stream[cursor + 1]
        if region != 0 or command not in (3, 8):
            cursor += 1
            continue
        body_len = int.from_bytes(server_stream[cursor + 2:cursor + 5], "big")
        end = cursor + 5 + body_len
        if body_len > 2048 or end > len(server_stream):
            cursor += 1
            continue
        frame = server_stream[cursor:end]
        classified = classify_server_frame(frame)
        if not classified:
            cursor += 1
            continue
        kind, parsed = classified
        timestamp = server_ts(cursor)
        if timestamp >= request_time:
            if kind == "notification":
                metadata = parsed["mode_metadata"]
                actual_metadata = (
                    metadata["map_id"], metadata["game_mode"], metadata["match_mode"]
                )
                expected_metadata = REQUEST_MODE_METADATA.get(mode_value)
                if expected_metadata is None or actual_metadata != expected_metadata:
                    raise ValueError(
                        "notification metadata %r does not match request mode %d (%r)" %
                        (actual_metadata, mode_value, expected_metadata)
                    )
                if notification is None:
                    notification = {"time": timestamp, "frame": frame,
                                    "metadata": metadata}
            frames.append((cursor, timestamp, kind, frame))
            cursor = end
        else:
            cursor += 1

    if notification is None:
        raise ValueError("no matching notification for mode %d" % mode_value)
    end_time = notification["time"] + tail_seconds
    selected = [(off, ts, kind, frame) for off, ts, kind, frame in frames
                if ts <= end_time]
    schedule = []
    previous_delay = 0
    for offset, timestamp, kind, frame in selected:
        delay = max(previous_delay, round((timestamp - request_time) * 1000))
        previous_delay = delay
        schedule.append({
            "delay_ms": delay,
            "kind": kind,
            "cmd": frame[0],
            "frame_bytes": len(frame),
            "body_bytes": len(frame) - 5,
            "sha256": hashlib.sha256(frame).hexdigest(),
            "frame_hex": frame.hex(),
        })
    notification_item = next(x for x in schedule if x["kind"] == "notification")
    captured_notification_delay_ms = notification_item["delay_ms"]

    # Zombie PvE's captured server holds MatchmakingSussNtf for ~73 seconds,
    # while the client receives one ACK and eight identical cmd=8 queue-status
    # replies during that wait. Preserve every captured frame and its order,
    # compress only the pre-notification timeline to a 3-second match start,
    # then preserve the original post-notification relative timing.
    if mode_value == 101:
        target_notification_ms = 3000
        scale = target_notification_ms / captured_notification_delay_ms
        previous_scaled = 0
        for item in schedule:
            original_delay = item["delay_ms"]
            if original_delay <= captured_notification_delay_ms:
                scaled_delay = round(original_delay * scale)
                item["delay_ms"] = max(previous_scaled, scaled_delay)
                previous_scaled = item["delay_ms"]
            else:
                item["delay_ms"] = (
                    target_notification_ms
                    + original_delay - captured_notification_delay_ms
                )
        notification_item = next(x for x in schedule if x["kind"] == "notification")
        if notification_item["delay_ms"] != target_notification_ms:
            raise AssertionError("Zombie PvE notification did not land at target delay")
        if len(schedule) != len(selected):
            raise AssertionError("Zombie PvE schedule lost captured frames")
        if [x["kind"] for x in schedule] != [x[2] for x in selected]:
            raise AssertionError("Zombie PvE schedule order changed")

    summary = {
        "mode_value": mode_value,
        "capture": CAPTURES[mode_value],
        "request_time": request_time,
        "request_bytes": len(request_frame),
        "request_sha256": hashlib.sha256(request_frame).hexdigest(),
        "notification_delay_ms": notification_item["delay_ms"],
        "captured_notification_delay_ms": captured_notification_delay_ms,
        "timeline_compression": (
            "pre-notification scaled to 3000ms; post-notification deltas preserved"
            if mode_value == 101 else "none"
        ),
        "notification_bytes": notification_item["frame_bytes"],
        "notification_metadata": notification["metadata"],
        "ack_frames": sum(x["kind"] == "ack" for x in schedule),
        "status_frames": sum(x["kind"] == "status" for x in schedule),
        "schedule": [{k: x[k] for k in ("delay_ms", "kind", "cmd",
                                        "frame_bytes", "body_bytes", "sha256")}
                     for x in schedule],
    }
    return schedule, summary


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--pcap-zip", required=True, type=Path)
    p.add_argument("--output-py", required=True, type=Path)
    p.add_argument("--summary", required=True, type=Path)
    p.add_argument("--tail-seconds", type=float, default=160.0)
    args = p.parse_args()

    schedules = {}
    summaries = []
    with zipfile.ZipFile(args.pcap_zip) as archive:
        names = archive.namelist()
        for mode_value, wanted in CAPTURES.items():
            member = next((n for n in names if n.endswith(wanted)), None)
            if not member:
                raise ValueError("capture not found: " + wanted)
            schedule, summary = extract_mode_schedule(
                archive.read(member), mode_value, args.tail_seconds)
            schedules[mode_value] = schedule
            summaries.append(summary)

    args.output_py.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Generated from private 1.39 PCAP captures. Contains opaque prepare tokens.",
        "# Do not print, publish, or commit this file.",
        "MODE_TCP_SCHEDULES = {",
    ]
    for mode_value, schedule in schedules.items():
        lines.append("    %d: [" % mode_value)
        for item in schedule:
            lines.append("        (%d, bytes.fromhex('%s'))," %
                         (item["delay_ms"], item["frame_hex"]))
        lines.append("    ],")
    lines.append("}")
    args.output_py.write_text("\n".join(lines) + "\n", encoding="utf-8")
    args.summary.write_text(json.dumps(summaries, indent=2) + "\n", encoding="utf-8")
    print(json.dumps([
        {k: s[k] for k in ("mode_value", "notification_delay_ms",
                           "notification_bytes", "ack_frames", "status_frames")}
        for s in summaries
    ], indent=2))


if __name__ == "__main__":
    main()
