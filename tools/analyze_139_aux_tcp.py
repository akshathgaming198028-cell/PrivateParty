#!/usr/bin/env python3
"""Summarize captured 1.39 auxiliary TCP (10702) conversations."""
import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from correlate_139_matchmaking import read_packets, tcp_stream


def parse_aux_frames(stream, ts_at, direction):
    events = []
    pos = 0
    while pos < len(stream):
        if direction == "client" and pos + 2 <= len(stream) and stream[pos:pos + 2] == b"\x02\x01":
            events.append({
                "offset": pos,
                "time": ts_at(pos),
                "kind": "keepalive_request",
                "frame_bytes": 2,
                "sha256": hashlib.sha256(stream[pos:pos + 2]).hexdigest(),
            })
            pos += 2
            continue
        if direction == "server" and stream[pos:pos + 6] == b"\x02\x01\x00\x00\x00\x00":
            events.append({
                "offset": pos,
                "time": ts_at(pos),
                "kind": "empty_ack_frame",
                "cmd": 2,
                "region": 1,
                "body_bytes": 0,
                "frame_bytes": 6,
                "sha256": hashlib.sha256(stream[pos:pos + 6]).hexdigest(),
            })
            pos += 6
            continue
        if direction == "server" and stream[pos:pos + 1] == b"\x02":
            events.append({
                "offset": pos,
                "time": ts_at(pos),
                "kind": "keepalive_ack",
                "frame_bytes": 1,
                "sha256": hashlib.sha256(stream[pos:pos + 1]).hexdigest(),
            })
            pos += 1
            continue
        if pos + 6 > len(stream):
            break
        command = stream[pos]
        region = stream[pos + 1]
        body_len = int.from_bytes(stream[pos + 2:pos + 6], "big")
        end = pos + 6 + body_len
        if body_len > 1024 * 1024 or end > len(stream):
            break
        frame = stream[pos:end]
        events.append({
            "offset": pos,
            "time": ts_at(pos),
            "kind": "frame",
            "cmd": command,
            "region": region,
            "body_bytes": body_len,
            "frame_bytes": len(frame),
            "sha256": hashlib.sha256(frame).hexdigest(),
        })
        pos = end
    return events


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pcap-zip", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    reports = []
    with zipfile.ZipFile(args.pcap_zip) as archive:
        for member in archive.namelist():
            if not member.lower().endswith((".pcap", ".pcapng")):
                continue
            packets = read_packets(archive.read(member))
            flows = {}
            for row in packets:
                if row[1] != "tcp":
                    continue
                ts, proto, src, sport, dst, dport, seq, payload = row
                if sport == 10702 or dport == 10702:
                    flows.setdefault((src, sport, dst, dport), []).append((seq, ts, payload))
            for key, segments in flows.items():
                src, sport, dst, dport = key
                direction = "client" if dport == 10702 else "server"
                stream, ts_at = tcp_stream(segments)
                events = parse_aux_frames(stream, ts_at, direction)
                reports.append({
                    "capture": member,
                    "direction": direction,
                    "client": ("%s:%d" % (src, sport)) if direction == "client" else ("%s:%d" % (dst, dport)),
                    "server": ("%s:%d" % (dst, dport)) if direction == "client" else ("%s:%d" % (src, sport)),
                    "stream_bytes": len(stream),
                    "events": events,
                })

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(reports, indent=2) + "\n", encoding="utf-8")
    print(json.dumps([
        {"capture": r["capture"], "direction": r["direction"],
         "events": len(r["events"]),
         "frames": sum(x["kind"] == "frame" for x in r["events"]),
         "keepalives": sum(x["kind"] == "keepalive" for x in r["events"])}
        for r in reports
    ], indent=2))


if __name__ == "__main__":
    main()
