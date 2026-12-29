#!/usr/bin/env python3
"""Summarize 1.39 local HTTP request shapes without printing request values or credentials."""
import argparse
import collections
import gzip
import json
import zipfile
from pathlib import Path

from correlate_139_matchmaking import read_packets, tcp_stream
from analyze_139_http_login import parse_http_messages
from matchmaking_protocol import parse_fields


def request_body_shape(body, encoding):
    raw = body
    if encoding and "gzip" in encoding.lower():
        try:
            raw = gzip.decompress(body)
        except Exception:
            return {"encoding": encoding, "bytes": len(body), "parse": "gzip-decode-failed"}
    try:
        value = json.loads(raw.decode("utf-8"))
        if isinstance(value, dict):
            return {"parse": "json", "bytes": len(raw), "keys": sorted(value.keys())}
        if isinstance(value, list):
            return {"parse": "json-array", "bytes": len(raw), "items": len(value)}
    except Exception:
        pass
    try:
        fields = parse_fields(raw)
        return {
            "parse": "protobuf-like",
            "bytes": len(raw),
            "fields": [
                {"number": number, "wire": wire,
                 "value_bytes": len(value) if wire in (2, 5) else None}
                for number, wire, value in fields
            ],
        }
    except Exception:
        return {"parse": "opaque-or-empty", "bytes": len(raw)}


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
                if sport == 8088 or dport == 8088:
                    flows.setdefault((src, sport, dst, dport), []).append((seq, ts, payload))

            for (src, sport, dst, dport), segments in flows.items():
                if dport != 8088:
                    continue
                stream, ts_at = tcp_stream(segments)
                requests = parse_http_messages(stream, False, ts_at)
                response_segments = flows.get((dst, dport, src, sport), [])
                responses = []
                if response_segments:
                    response_stream, response_ts = tcp_stream(response_segments)
                    responses = parse_http_messages(response_stream, True, response_ts)

                timeline = []
                for index, request in enumerate(requests):
                    headers = request["headers"]
                    response = responses[index] if index < len(responses) else None
                    timeline.append({
                        "index": index,
                        "time": request["time"],
                        "method": request["method"],
                        "path": request["path"].split("?", 1)[0] if request["path"] else None,
                        "content_type": headers.get("content-type"),
                        "content_encoding": headers.get("content-encoding"),
                        "body_shape": request_body_shape(
                            request["body"], headers.get("content-encoding")
                        ),
                        "response_status": response["status"] if response else None,
                        "response_bytes": response["body_bytes"] if response else None,
                    })
                reports.append({
                    "capture": member,
                    "client_port": sport,
                    "server_port": dport,
                    "request_count": len(requests),
                    "response_count": len(responses),
                    "timeline": timeline,
                })

    counts = collections.Counter(
        item["path"] for flow in reports for item in flow["timeline"]
    )
    output = {
        "flows": reports,
        "request_path_counts": dict(sorted(counts.items())),
        "credential_policy": "No request values, token text, device IDs or player IDs are emitted.",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "http_flows": len(reports),
        "requests": sum(x["request_count"] for x in reports),
        "responses": sum(x["response_count"] for x in reports),
        "path_counts": dict(sorted(counts.items())),
    }, indent=2))


if __name__ == "__main__":
    main()
