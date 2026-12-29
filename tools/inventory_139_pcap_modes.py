#!/usr/bin/env python3
"""Inventory 1.39 UDP match captures without decrypting or logging payload contents."""
from __future__ import annotations

import argparse
import collections
import json
import socket
import struct
import zipfile
from pathlib import Path

def read_pcap(data: bytes):
    magic = data[:4]
    if magic == bytes.fromhex("d4c3b2a1"):
        endian = "<"
    elif magic == bytes.fromhex("a1b2c3d4"):
        endian = ">"
    elif magic == bytes.fromhex("4d3cb2a1"):
        endian = "<"
    elif magic == bytes.fromhex("a1b23c4d"):
        endian = ">"
    else:
        raise ValueError("unsupported PCAP magic")
    if len(data) < 24:
        raise ValueError("truncated PCAP global header")
    _, _, _, _, _, linktype = struct.unpack(endian + "HHIIII", data[4:24])
    packets = []
    pos = 24
    while pos + 16 <= len(data):
        _, _, included, _ = struct.unpack_from(endian + "IIII", data, pos)
        pos += 16
        frame = data[pos:pos + included]
        pos += included
        if len(frame) != included:
            raise ValueError("truncated PCAP packet")
        if linktype == 101:
            ip = frame
        elif linktype == 1:
            if len(frame) < 14 or int.from_bytes(frame[12:14], "big") != 0x0800:
                continue
            ip = frame[14:]
        else:
            raise ValueError("unsupported PCAP link type %d" % linktype)
        if len(ip) < 20 or ip[0] >> 4 != 4:
            continue
        ihl = (ip[0] & 15) * 4
        if ip[9] != 17 or len(ip) < ihl + 8:
            continue
        frag = int.from_bytes(ip[6:8], "big")
        if frag & 0x1fff:
            continue
        src, dst = socket.inet_ntoa(ip[12:16]), socket.inet_ntoa(ip[16:20])
        sport, dport, udp_len, _ = struct.unpack("!HHHH", ip[ihl:ihl + 8])
        payload = ip[ihl + 8:ihl + udp_len]
        if len(payload) == udp_len - 8:
            packets.append((src, sport, dst, dport, payload))
    return packets

def header(packet: bytes):
    if len(packet) < 8 or packet[0] != 0x6c:
        return None
    opt = packet[2]
    hs = 12 if opt in (1, 2, 5) else 8
    if len(packet) < hs:
        return None
    cmd = int.from_bytes(packet[3:5], "little")
    n = int.from_bytes(packet[10:12], "little") if hs == 12 else int.from_bytes(packet[6:8], "little")
    if n != len(packet) - hs:
        return None
    return cmd

def inventory_zip(path: Path):
    report = []
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            if not name.lower().endswith(".pcap"):
                continue
            try:
                packets = read_pcap(archive.read(name))
                commands = collections.Counter()
                joins = collections.Counter()
                flows = collections.Counter()
                for src, sport, dst, dport, payload in packets:
                    cmd = header(payload)
                    if cmd is None:
                        continue
                    direction = "to_server" if dport == 10112 else "from_server" if sport == 10112 else "other"
                    commands[direction + ":" + str(cmd)] += 1
                    if direction == "to_server" and cmd == 100:
                        joins[str(len(payload))] += 1
                    if direction != "other":
                        flows[direction + ":" + str(sport if direction == "to_server" else dport)] += 1
                report.append({
                    "capture": name,
                    "udp_packets": len(packets),
                    "match_commands": dict(sorted(commands.items())),
                    "cmd100_request_packet_lengths": dict(sorted(joins.items())),
                    "match_flows": dict(sorted(flows.items())),
                    "has_waiting_candidate": joins.get("780", 0) > 0,
                    "has_battle_candidate": joins.get("868", 0) > 0,
                })
            except Exception as exc:
                report.append({"capture": name, "error": str(exc)})
    return report

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pcap-zip", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = inventory_zip(args.pcap_zip)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\\n")
    print(json.dumps({
        "captures": len(report),
        "with_waiting_candidate": sum(bool(x.get("has_waiting_candidate")) for x in report),
        "with_battle_candidate": sum(bool(x.get("has_battle_candidate")) for x in report),
        "errors": [x for x in report if "error" in x],
    }, sort_keys=True))

if __name__ == "__main__":
    main()
