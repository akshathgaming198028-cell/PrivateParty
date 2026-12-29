#!/usr/bin/env python3
"""Summarize the captured local HTTP login sequence without exposing credentials."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from correlate_139_matchmaking import read_packets, tcp_stream


def parse_chunked(stream, pos):
    total = 0
    while True:
        line_end = stream.find(b"\\r\\n", pos)
        if line_end < 0:
            return None
        try:
            size = int(stream[pos:line_end].split(b";", 1)[0], 16)
        except ValueError:
            return None
        pos = line_end + 2
        if size == 0:
            trailer_end = stream.find(b"\\r\\n\\r\\n", pos)
            return (pos + 2 if trailer_end < 0 else trailer_end + 4) - (line_end + 2), total
        if pos + size + 2 > len(stream):
            return None
        total += size
        pos += size + 2


def parse_http_messages(stream, is_response, ts_at):
    messages = []
    pos = 0
    while pos < len(stream):
        header_end = stream.find(b"\\r\\n\\r\\n", pos)
        if header_end < 0:
            break
        raw_header = stream[pos:header_end]
        lines = raw_header.split(b"\\r\\n")
        try:
            start_line = lines[0].decode("latin1")
        except Exception:
            break
        headers = {}
        for line in lines[1:]:
            if b":" not in line:
                continue
            key, value = line.split(b":", 1)
            headers[key.decode("latin1").strip().lower()] = value.decode("latin1").strip()
        body_start = header_end + 4
        transfer = headers.get("transfer-encoding", "").lower()
        if "chunked" in transfer:
            parsed = parse_chunked(stream, body_start)
            if parsed is None:
                break
            consumed, body_len = parsed
            end = body_start + consumed
        else:
            try:
                body_len = int(headers.get("content-length", "0"))
            except ValueError:
                break
            end = body_start + body_len
            if end > len(stream):
                break
        if is_response:
            parts = start_line.split(" ", 2)
            status = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None
            method = None
            path = None
        else:
            parts = start_line.split(" ", 2)
            method = parts[0] if parts else None
            path = parts[1] if len(parts) > 1 else None
            status = None
        messages.append({
            "offset": pos,
            "time": ts_at(pos),
            "start_line": start_line,
            "method": method,
            "path": path,
            "status": status,
            "headers": headers,
            "body_bytes": body_len,
            "body": stream[body_start:end],
        })
        pos = end
    return messages


def safe_response_summary(message):
    body = message["body"]
    summary = {
        "status": message["status"],
        "content_type": message["headers"].get("content-type"),
        "body_bytes": message["body_bytes"],
    }
    try:
        obj = json.loads(body.decode("utf-8"))
        if isinstance(obj, dict):
            summary["json_keys"] = sorted(obj.keys())
            for key in ("expires_in", "expiry_time", "refresh_expiry_time", "create_time"):
                value = obj.get(key)
                if isinstance(value, (int, float)):
                    summary[key] = int(value)
    except Exception:
        pass
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pcap-zip", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    import zipfile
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
            for key, segments in flows.items():
                src, sport, dst, dport = key
                if dport == 8088:
                    direction = "client"
                elif sport == 8088:
                    direction = "server"
                else:
                    continue
                stream, ts_at = tcp_stream(segments)
                if direction == "client":
                    requests = parse_http_messages(stream, False, ts_at)
                    server_key = (dst, dport, src, sport)
                    server_segments = flows.get(server_key, [])
                    if not server_segments:
                        responses = []
                    else:
                        server_stream, server_ts = tcp_stream(server_segments)
                        responses = parse_http_messages(server_stream, True, server_ts)
                    timeline = []
                    for index, req in enumerate(requests):
                        resp = responses[index] if index < len(responses) else None
                        item = {
                            "index": index,
                            "time": req["time"],
                            "method": req["method"],
                            "path": req["path"].split("?", 1)[0] if req["path"] else None,
                            "request_body_bytes": req["body_bytes"],
                            "request_content_type": req["headers"].get("content-type"),
                            "response": safe_response_summary(resp) if resp else None,
                            "response_delay_ms": round((resp["time"] - req["time"]) * 1000, 2) if resp else None,
                        }
                        timeline.append(item)
                    reports.append({
                        "capture": member,
                        "client": "%s:%d" % (src, sport),
                        "server": "%s:%d" % (dst, dport),
                        "request_count": len(requests),
                        "response_count": len(responses),
                        "timeline": timeline,
                    })
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(reports, indent=2) + "\n", encoding="utf-8")
    print(json.dumps([
        {"capture": r["capture"], "requests": r["request_count"],
         "responses": r["response_count"],
         "paths": [x["path"] for x in r["timeline"]]}
        for r in reports
    ], indent=2))


if __name__ == "__main__":
    main()
