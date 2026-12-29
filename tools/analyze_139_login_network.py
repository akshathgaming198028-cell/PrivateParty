#!/usr/bin/env python3
"""Check whether captured client traffic uses the region endpoint in GetLoginData."""
import argparse
import collections
import json
import zipfile
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from correlate_139_matchmaking import read_packets

TARGET_IP = "93.127.212.2"
TARGET_PORT = 8080


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pcap-zip", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    reports = []
    port_counts = collections.Counter()
    with zipfile.ZipFile(args.pcap_zip) as archive:
        for member in archive.namelist():
            if not member.lower().endswith((".pcap", ".pcapng")):
                continue
            packets = read_packets(archive.read(member))
            flows = {}
            for row in packets:
                ts, proto, src, sport, dst, dport = row[:6]
                if proto == "tcp":
                    _seq, payload = row[6], row[7]
                elif proto == "udp":
                    payload = row[6]
                else:
                    continue
                port_counts[(proto, sport, dport)] += 1
                if src == TARGET_IP or dst == TARGET_IP or sport == TARGET_PORT or dport == TARGET_PORT:
                    key = (proto, src, sport, dst, dport)
                    item = flows.setdefault(key, {"first": ts, "last": ts, "packets": 0, "bytes": 0, "payload_prefix_hashes": []})
                    item["first"] = min(item["first"], ts)
                    item["last"] = max(item["last"], ts)
                    item["packets"] += 1
                    item["bytes"] += len(payload)
                    if payload and len(item["payload_prefix_hashes"]) < 3:
                        import hashlib
                        item["payload_prefix_hashes"].append(hashlib.sha256(payload[:24]).hexdigest())
            for key, value in flows.items():
                proto, src, sport, dst, dport = key
                reports.append({
                    "capture": member,
                    "protocol": proto,
                    "source": "%s:%d" % (src, sport),
                    "destination": "%s:%d" % (dst, dport),
                    **value,
                    "duration_ms": round((value["last"] - value["first"]) * 1000, 2),
                })

    output = {
        "target": "%s:%d" % (TARGET_IP, TARGET_PORT),
        "flows": reports,
        "top_port_pairs": [
            {"protocol": k[0], "source_port": k[1], "destination_port": k[2], "packets": v}
            for k, v in port_counts.most_common(40)
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "target_flows": len(reports),
        "target_packet_count": sum(x["packets"] for x in reports),
        "port_pairs": output["top_port_pairs"][:15],
    }, indent=2))


if __name__ == "__main__":
    main()
