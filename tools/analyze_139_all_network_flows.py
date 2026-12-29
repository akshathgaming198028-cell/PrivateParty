#!/usr/bin/env python3
"""Inventory all captured 1.39 network flows without emitting packet bodies."""
import argparse
import collections
import hashlib
import json
import zipfile
from pathlib import Path

from correlate_139_matchmaking import read_packets, tcp_stream


def tls_sni(data):
    try:
        if len(data) < 9 or data[0] != 0x16 or data[1] != 0x03:
            return None
        record_len = int.from_bytes(data[3:5], "big")
        record = data[5:5 + record_len]
        if len(record) < 4 or record[0] != 1:
            return None
        hello_len = int.from_bytes(record[1:4], "big")
        hello = record[4:4 + hello_len]
        pos = 2 + 32
        session_len = hello[pos]
        pos += 1 + session_len
        cipher_len = int.from_bytes(hello[pos:pos + 2], "big")
        pos += 2 + cipher_len
        compression_len = hello[pos]
        pos += 1 + compression_len
        if pos + 2 > len(hello):
            return None
        extensions_len = int.from_bytes(hello[pos:pos + 2], "big")
        pos += 2
        end = min(len(hello), pos + extensions_len)
        while pos + 4 <= end:
            ext_type = int.from_bytes(hello[pos:pos + 2], "big")
            ext_len = int.from_bytes(hello[pos + 2:pos + 4], "big")
            pos += 4
            ext = hello[pos:pos + ext_len]
            pos += ext_len
            if ext_type != 0 or len(ext) < 5:
                continue
            list_len = int.from_bytes(ext[:2], "big")
            cursor = 2
            while cursor + 3 <= min(len(ext), 2 + list_len):
                name_type = ext[cursor]
                name_len = int.from_bytes(ext[cursor + 1:cursor + 3], "big")
                cursor += 3
                name = ext[cursor:cursor + name_len]
                cursor += name_len
                if name_type == 0:
                    return name.decode("ascii", "replace")
    except Exception:
        return None
    return None


def classify_tcp(stream):
    if not stream:
        return {"kind": "empty"}
    for method in (b"GET ", b"POST ", b"PUT ", b"HEAD ", b"OPTIONS ", b"CONNECT "):
        if stream.startswith(method):
            line = stream.split(b"\r\n", 1)[0].decode("latin1", "replace")
            parts = line.split(" ")
            result = {"kind": "http", "method": parts[0] if parts else None}
            if len(parts) > 1:
                result["path"] = parts[1].split("?", 1)[0][:160]
            for header in stream.split(b"\r\n")[1:30]:
                if header.lower().startswith(b"host:"):
                    result["host"] = header.split(b":", 1)[1].decode("latin1", "replace").strip()[:120]
                    break
            return result
    sni = tls_sni(stream)
    if sni:
        return {"kind": "tls_client_hello", "sni": sni}
    if len(stream) >= 3 and stream[0] in (0x14, 0x15, 0x16, 0x17) and stream[1] == 0x03:
        return {"kind": "tls_record", "content_type": stream[0], "record_version": stream[1:3].hex()}
    return {"kind": "binary_or_unknown", "prefix_bytes": min(len(stream), 8)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pcap-zip", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    reports = []
    port_pairs = collections.Counter()
    with zipfile.ZipFile(args.pcap_zip) as archive:
        for member in archive.namelist():
            if not member.lower().endswith((".pcap", ".pcapng")):
                continue
            packets = read_packets(archive.read(member))
            tcp_flows = {}
            udp_flows = {}
            for row in packets:
                ts, proto, src, sport, dst, dport = row[:6]
                key = (src, sport, dst, dport)
                port_pairs[(proto, sport, dport)] += 1
                if proto == "tcp":
                    seq, payload = row[6], row[7]
                    if payload:
                        tcp_flows.setdefault(key, []).append((seq, ts, payload))
                elif proto == "udp":
                    payload = row[6]
                    item = udp_flows.setdefault(key, {
                        "first": ts, "last": ts, "packets": 0, "bytes": 0,
                        "min_datagram": None, "max_datagram": 0,
                        "first_payload_sha256": None,
                    })
                    item["first"] = min(item["first"], ts)
                    item["last"] = max(item["last"], ts)
                    item["packets"] += 1
                    item["bytes"] += len(payload)
                    item["min_datagram"] = len(payload) if item["min_datagram"] is None else min(item["min_datagram"], len(payload))
                    item["max_datagram"] = max(item["max_datagram"], len(payload))
                    if payload and item["first_payload_sha256"] is None:
                        item["first_payload_sha256"] = hashlib.sha256(payload).hexdigest()

            for key, segments in tcp_flows.items():
                src, sport, dst, dport = key
                stream, ts_at = tcp_stream(segments)
                times = [x[1] for x in segments]
                reports.append({
                    "capture": member, "protocol": "tcp",
                    "source": "%s:%d" % (src, sport),
                    "destination": "%s:%d" % (dst, dport),
                    "packets_with_payload": len(segments),
                    "stream_bytes": len(stream),
                    "first": min(times), "last": max(times),
                    "duration_ms": round((max(times) - min(times)) * 1000, 2),
                    "classification": classify_tcp(stream),
                })
            for key, item in udp_flows.items():
                src, sport, dst, dport = key
                reports.append({
                    "capture": member, "protocol": "udp",
                    "source": "%s:%d" % (src, sport),
                    "destination": "%s:%d" % (dst, dport),
                    **item,
                    "duration_ms": round((item["last"] - item["first"]) * 1000, 2),
                })

    reports.sort(key=lambda x: (x["capture"], x["protocol"], x["source"], x["destination"]))
    output = {
        "flows": reports,
        "top_port_pairs": [
            {"protocol": k[0], "source_port": k[1], "destination_port": k[2], "packets": v}
            for k, v in port_pairs.most_common(80)
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "flow_count": len(reports),
        "tcp_classifications": dict(collections.Counter(
            x["classification"]["kind"] for x in reports if x["protocol"] == "tcp"
        )),
        "top_port_pairs": output["top_port_pairs"][:20],
    }, indent=2))


if __name__ == "__main__":
    main()
