#!/usr/bin/env python3
"""Summarize retained lobby HAR request/response schemas without emitting values."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docs" / "server"))
from matchmaking_protocol import parse_fields
from urllib.parse import urlsplit


def json_shape(raw):
    if not raw:
        return {"bytes": 0, "parse": "empty"}
    try:
        obj = json.loads(raw)
        if isinstance(obj, dict):
            return {"bytes": len(raw), "parse": "json", "keys": sorted(obj.keys())}
        if isinstance(obj, list):
            return {"bytes": len(raw), "parse": "json-array", "items": len(obj)}
    except Exception:
        pass
    try:
        fields = parse_fields(raw)
        return {"bytes": len(raw), "parse": "protobuf-like", "fields": [
            {"number": number, "wire": wire,
             "value_bytes": len(value) if wire in (2, 5) else None}
            for number, wire, value in fields
        ]}
    except Exception:
        return {"bytes": len(raw), "parse": "non-json-or-encoded"}


def nested_protobuf_shape(raw, depth=0, max_depth=3):
    """Describe nested protobuf structure only; never emit scalar or byte values."""
    fields = parse_fields(raw)
    if len(fields) > 128:
        return {"field_count": len(fields), "truncated": True}
    rows = []
    for number, wire, value in fields:
        row = {
            "number": number,
            "wire": wire,
            "value_bytes": len(value) if wire in (2, 5) else None,
        }
        if wire == 2 and depth < max_depth:
            try:
                nested = parse_fields(value)
                if nested and len(nested) <= 128:
                    row["nested"] = nested_protobuf_shape(value, depth + 1, max_depth)
            except Exception:
                pass
        rows.append(row)
    return {"field_count": len(rows), "fields": rows}


def body_bytes(post):
    if not isinstance(post, dict):
        return b""
    text = post.get("text")
    if isinstance(text, str):
        if post.get("encoding") == "base64":
            try:
                return base64.b64decode(text)
            except Exception:
                return b""
        return text.encode("utf-8", "replace")
    return b""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--har", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    har = json.loads(args.har.read_text(encoding="utf-8"))
    entries = har.get("log", {}).get("entries", [])
    rows = []
    for entry in entries:
        req = entry.get("request", {})
        resp = entry.get("response", {})
        parsed = urlsplit(req.get("url", ""))
        post = req.get("postData", {})
        raw = body_bytes(post)
        response_content = resp.get("content", {})
        response_raw = (
            base64.b64decode(response_content.get("text") or "")
            if response_content.get("encoding") == "base64"
            else (response_content.get("text") or "").encode("utf-8")
        )
        rows.append({
            "startedDateTime": entry.get("startedDateTime"),
            "method": req.get("method"),
            "host": parsed.hostname,
            "path": parsed.path,
            "query_parameter_names": sorted({p.split("=", 1)[0] for p in parsed.query.split("&") if p}),
            "request_header_names": sorted({h.get("name", "").lower() for h in req.get("headers", []) if h.get("name")}),
            "request_body_size": req.get("bodySize"),
            "post_data_field_names": sorted(post.keys()) if isinstance(post, dict) else [],
            "post_data_size": post.get("size") if isinstance(post, dict) else None,
            "request_mime_type": post.get("mimeType") if isinstance(post, dict) else None,
            "request_post_parameter_names": sorted({
                p.get("name") for p in post.get("params", [])
                if isinstance(p, dict) and p.get("name")
            }) if isinstance(post, dict) else [],
            "request_body_sha256": hashlib.sha256(raw).hexdigest() if raw else None,
            "request_body_shape": json_shape(raw),
            "response_status": resp.get("status"),
            "response_mime_type": response_content.get("mimeType"),
            "response_body_sha256": hashlib.sha256(response_raw).hexdigest() if response_raw else None,
            "response_body_shape": json_shape(response_raw),
            "response_nested_shape": (
                nested_protobuf_shape(response_raw)
                if parsed.path in ("/LoginGetProfile", "/GetLoginData", "/GetGachaInfo")
                and response_raw else None
            ),
        })
    counts = {}
    for row in rows:
        key = (row["method"], row["path"])
        counts[key] = counts.get(key, 0) + 1
    report = {
        "entry_count": len(rows),
        "route_counts": [
            {"method": method, "path": path, "count": count}
            for (method, path), count in sorted(counts.items())
        ],
        "entries": rows,
        "privacy": "Only URL paths, header names, parameter names, JSON key names, status and sizes are emitted; values and credentials are excluded.",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"entry_count": len(rows), "route_counts": report["route_counts"]}, indent=2))


if __name__ == "__main__":
    main()
