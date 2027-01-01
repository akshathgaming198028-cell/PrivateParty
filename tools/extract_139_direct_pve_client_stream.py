#!/usr/bin/env python3
"""Extract client-to-server UDP packets from the retained direct Zombie PvE PCAP.

This is a research-only companion stream. It is kept separate from the server
replay stream so it is never embedded into the app's runtime replay data.
"""
import argparse
import collections
import json
import pprint
import zipfile
from pathlib import Path

from extract_139_udp_stream import (
    SERVER_PORT, crc7, encode_stream, parse_header, read_udp_packets,
)


def extract_client_stream(pcap_data):
    packets = read_udp_packets(pcap_data)
    requests = []
    for ts, src, sport, dst, dport, payload in packets:
        if dport != SERVER_PORT:
            continue
        header = parse_header(payload)
        if header and header[1] == 100 and len(payload) == 868:
            requests.append((ts, src, sport, dst, dport, payload))
    if not requests:
        raise ValueError("could not locate direct PvE 868-byte command-100 request")

    request_time, client_ip, client_port, server_ip = requests[0][:4]
    stream = []
    for ts, src, sport, dst, dport, payload in packets:
        if not (src == client_ip and sport == client_port and
                dst == server_ip and dport == SERVER_PORT):
            continue
        if ts < request_time:
            continue
        header = parse_header(payload)
        if not header:
            continue
        if crc7(payload[2:]) != payload[1]:
            raise ValueError("client-to-server direct PvE UDP CRC7 mismatch")
        stream.append((round((ts - request_time) * 1000), payload))
    if not stream:
        raise ValueError("direct PvE client-to-server UDP stream is empty")

    counts = collections.Counter(parse_header(packet)[1] for _, packet in stream)
    times = collections.defaultdict(list)
    for delta_ms, packet in stream:
        times[parse_header(packet)[1]].append(delta_ms)
    summary = {
        "client_ip": client_ip,
        "server_ip": server_ip,
        "client_udp_port": client_port,
        "server_udp_port": SERVER_PORT,
        "client_packets": len(stream),
        "client_duration_ms": max(delta for delta, _ in stream),
        "client_command_counts": dict(sorted(counts.items())),
        "client_first_commands": [parse_header(packet)[1] for _, packet in stream[:40]],
        "client_last_commands": [parse_header(packet)[1] for _, packet in stream[-60:]],
        "client_sparse_command_events": {
            str(command): [round(value / 1000.0, 3) for value in values]
            for command, values in sorted(times.items())
            if counts[command] <= 100
        },
    }
    module = "\n".join([
        '"""Generated direct-PvE client-to-server stream; research only."""',
        "DIRECT_CLIENT_STREAM_B64 = %r" % encode_stream(stream),
        "DIRECT_CLIENT_STREAM_COUNT = %d" % len(stream),
        "DIRECT_CLIENT_STREAM_DURATION_MS = %d" % summary["client_duration_ms"],
        "",
    ])
    return module, summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pcap-zip", required=True, type=Path)
    parser.add_argument("--pcap-name", default="zbi.pcap")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--summary", required=True, type=Path)
    args = parser.parse_args()
    with zipfile.ZipFile(args.pcap_zip) as archive:
        member = next((name for name in archive.namelist()
                       if name.endswith(args.pcap_name)), None)
        if not member:
            raise SystemExit("direct PvE PCAP not found in retained capture ZIP")
        module, summary = extract_client_stream(archive.read(member))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.summary.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(module, encoding="utf-8")
    args.summary.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
