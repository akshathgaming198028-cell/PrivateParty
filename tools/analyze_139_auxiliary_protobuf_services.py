#!/usr/bin/env python3
"""Decode length-prefixed protobuf shapes on captured 1.39 auxiliary TCP services."""
import argparse
import hashlib
import ipaddress
import json
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docs" / "server"))
from matchmaking_protocol import parse_fields
from correlate_139_matchmaking import read_packets, tcp_stream

PORTS = {6674, 8012, 8006, 10006, 11006, 12006, 13006}


def ipv4_text(value):
    try:
        text = value.decode("ascii")
        ipaddress.ip_address(text)
        return text
    except Exception:
        return None


def endpoint_text(value):
    try:
        text = value.decode("ascii")
        host, port = text.rsplit(":", 1)
        ipaddress.ip_address(host)
        number = int(port)
        if 0 < number <= 65535:
            return text
    except Exception:
        pass
    return None


def shape(data, depth=0):
    try:
        fields = parse_fields(data)
    except Exception:
        return None
    result = []
    for index, (number, wire, value) in enumerate(fields):
        if wire == 0:
            shown = value if value <= 100000 else "<large-varint>"
        elif wire == 2:
            endpoint = endpoint_text(value)
            ip_text = ipv4_text(value)
            if endpoint:
                shown = {"endpoint": endpoint}
            elif ip_text:
                shown = {"ipv4": ip_text}
            elif depth < 2 and len(value) <= 512:
                nested = shape(value, depth + 1)
                shown = {"bytes": len(value), "nested": nested} if nested else {"bytes": len(value)}
            else:
                shown = {"bytes": len(value), "sha256": hashlib.sha256(value).hexdigest()}
        else:
            shown = {"bytes": len(value)}
        result.append({"field": number, "wire": wire, "value": shown})
    # Common endpoint response shape: field 1 is IPv4 bytes, field 2 is port.
    for i in range(len(fields) - 1):
        n1, w1, v1 = fields[i]
        n2, w2, v2 = fields[i + 1]
        if n1 == 1 and w1 == 2 and n2 == 2 and w2 == 0:
            try:
                host = v1.decode("ascii")
                ipaddress.ip_address(host)
                if 0 < v2 <= 65535:
                    result.append({"endpoint_pair": host + ":" + str(v2)})
            except Exception:
                pass
    return result


def parse_length4_stream(stream):
    frames = []
    pos = 0
    while pos + 4 <= len(stream):
        length = int.from_bytes(stream[pos:pos + 4], "big")
        end = pos + 4 + length
        if length > 1024 * 1024 or end > len(stream):
            break
        body = stream[pos + 4:end]
        frames.append({
            "offset": pos,
            "frame_bytes": length + 4,
            "body_bytes": length,
            "sha256": hashlib.sha256(body).hexdigest(),
            "protobuf_shape": shape(body),
        })
        pos = end
    return frames, len(stream) - pos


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
                if (sport in PORTS or dport in PORTS) and payload:
                    flows.setdefault((src, sport, dst, dport), []).append((seq, ts, payload))
            for key, segments in flows.items():
                src, sport, dst, dport = key
                stream, _ = tcp_stream(segments)
                frames, remainder = parse_length4_stream(stream)
                reports.append({
                    "capture": member,
                    "source": "%s:%d" % (src, sport),
                    "destination": "%s:%d" % (dst, dport),
                    "service_port": sport if sport in PORTS else dport,
                    "stream_bytes": len(stream),
                    "framed_messages": len(frames),
                    "unparsed_tail_bytes": remainder,
                    "messages": frames[:8],
                })
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(reports, indent=2) + "\n", encoding="utf-8")
    print(json.dumps([
        {"capture": x["capture"], "source": x["source"],
         "destination": x["destination"], "service_port": x["service_port"],
         "framed_messages": x["framed_messages"],
         "endpoints": [
             field["endpoint_pair"]
             for message in x["messages"]
             for field in (message.get("protobuf_shape") or [])
             if "endpoint_pair" in field
         ]}
        for x in reports
    ], indent=2))


if __name__ == "__main__":
    main()
