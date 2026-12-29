#!/usr/bin/env python3
"""Inspect non-match TCP service ports using headers and redacted packet summaries only."""
import argparse
import hashlib
import json
import zipfile
from pathlib import Path

from correlate_139_matchmaking import read_packets, tcp_stream

PORTS = {6674, 8012, 8006, 10006, 11006, 12006, 13006, 18080}


def classify(stream):
    if not stream:
        return "empty"
    if stream.startswith((b"GET ", b"POST ", b"PUT ", b"HEAD ")):
        return "http_request"
    if stream.startswith(b"HTTP/"):
        return "http_response"
    if len(stream) >= 6 and stream[:2] == b"\x03\x01":
        length = int.from_bytes(stream[2:6], "big")
        return "main_tcp_6byte_envelope" if length <= 1024 * 1024 else "unknown"
    if len(stream) >= 5 and stream[:2] == b"\x03\x00":
        length = int.from_bytes(stream[2:5], "big")
        return "server_5byte_envelope" if length <= 1024 * 1024 else "unknown"
    if stream.startswith(b"\x02\x01"):
        return "keepalive_or_aux_control"
    if len(stream) >= 6:
        length = int.from_bytes(stream[2:6], "big")
        if length <= 1024 * 1024 and 6 + length <= len(stream):
            return "cmd_region_length4_candidate"
    if len(stream) >= 4:
        length = int.from_bytes(stream[:4], "big")
        if length == len(stream) - 4:
            return "length4_be_body"
    return "binary_unknown"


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
                if sport in PORTS or dport in PORTS:
                    if payload:
                        flows.setdefault((src, sport, dst, dport), []).append((seq, ts, payload))
            for key, segments in flows.items():
                src, sport, dst, dport = key
                stream, ts_at = tcp_stream(segments)
                first_time = min(x[1] for x in segments)
                samples = []
                for seq, ts, payload in sorted(segments, key=lambda x: x[1])[:12]:
                    samples.append({
                        "delta_ms": round((ts - first_time) * 1000, 2),
                        "payload_bytes": len(payload),
                        "prefix_hex": payload[:8].hex(),
                        "sha256": hashlib.sha256(payload).hexdigest(),
                    })
                start_line = None
                if stream.startswith((b"GET ", b"POST ", b"PUT ", b"HEAD ", b"HTTP/")):
                    start_line = stream.split(b"\r\n", 1)[0].decode("latin1", "replace")[:180]
                    if "?" in start_line:
                        before, after = start_line.split("?", 1)
                        tail = after.split(" ", 1)
                        start_line = before + "?<redacted>" + ((" " + tail[1]) if len(tail) > 1 else "")
                reports.append({
                    "capture": member,
                    "source": "%s:%d" % (src, sport),
                    "destination": "%s:%d" % (dst, dport),
                    "server_port": sport if sport in PORTS else dport,
                    "packets_with_payload": len(segments),
                    "stream_bytes": len(stream),
                    "stream_prefix_hex": stream[:32].hex(),
                    "framing_guess": classify(stream),
                    "start_line": start_line,
                    "packet_samples": samples,
                })

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(reports, indent=2) + "\n", encoding="utf-8")
    print(json.dumps([
        {"capture": x["capture"], "source": x["source"],
         "destination": x["destination"], "stream_bytes": x["stream_bytes"],
         "framing_guess": x["framing_guess"], "start_line": x["start_line"]}
        for x in reports
    ], indent=2))


if __name__ == "__main__":
    main()
