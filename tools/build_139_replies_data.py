#!/usr/bin/env python3
"""Build the runtime reply module without replayable captured OAuth/session tokens."""
from __future__ import annotations

import argparse
import base64
import importlib.util
import json
from pathlib import Path


def read_varint(data: bytes, offset: int):
    value = 0
    shift = 0
    while True:
        if offset >= len(data) or shift >= 70:
            raise ValueError("invalid protobuf varint")
        byte = data[offset]
        offset += 1
        value |= (byte & 0x7F) << shift
        if byte < 0x80:
            return value, offset
        shift += 7


def clear_protobuf_length_field(message: bytes, field_number: int):
    """Replace one length-delimited field's payload with empty bytes."""

    out = bytearray()
    pos = 0
    removed = 0
    while pos < len(message):
        start = pos
        tag, pos = read_varint(message, pos)
        tag_end = pos
        field, wire = tag >> 3, tag & 7
        if wire == 0:
            _, pos = read_varint(message, pos)
        elif wire == 1:
            pos += 8
        elif wire == 2:
            size, pos = read_varint(message, pos)
            pos += size
        elif wire == 5:
            pos += 4
        else:
            raise ValueError("unsupported protobuf wire type %d" % wire)
        if pos > len(message):
            raise ValueError("truncated protobuf field")
        if field == field_number:
            if wire != 2:
                raise ValueError("field %d is not length-delimited" % field_number)
            out.extend(message[start:tag_end])
            out.extend(b"\x00")
            removed += 1
        else:
            out.extend(message[start:pos])
    if removed != 1:
        raise ValueError("expected exactly one field %d, removed %d" % (field_number, removed))
    return bytes(out)


def build_replies_data(replies_path: Path, login_data_path: Path,
                       tcp_conv_path: Path, output_path: Path):
    data = json.loads(replies_path.read_text(encoding="utf-8"))
    removed_routes = []
    for key in list(data):
        parts = key.split(" ", 1)
        if len(parts) == 2 and parts[1].split("?", 1)[0].startswith("/oauth/"):
            removed_routes.append(key)
            del data[key]

    major_key = "POST /MajorLogin"
    if major_key not in data or "b64" not in data[major_key]:
        raise ValueError("missing captured MajorLogin response template")
    major = base64.b64decode(data[major_key]["b64"])
    major_without_captured_jwt = clear_protobuf_length_field(major, 8)
    data[major_key]["b64"] = base64.b64encode(major_without_captured_jwt).decode("ascii")

    for route, entry in data.items():
        payload = base64.b64decode(entry["b64"])
        if b"eyJ" in payload:
            raise ValueError("JWT-like token remains in runtime reply fixture: " + route)

    lines = [
        "DATA = " + repr(data),
        "LOGIN_DATA_B64 = " + repr(login_data_path.read_text(encoding="utf-8").strip()),
        "TCP_CONV_B64 = " + repr(tcp_conv_path.read_text(encoding="utf-8").strip()),
    ]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    spec = importlib.util.spec_from_file_location("privateparty_runtime_replies", output_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if any("oauth/" in key.lower() for key in module.DATA):
        raise RuntimeError("OAuth fixture route leaked into runtime data module")
    major_runtime = base64.b64decode(module.DATA[major_key]["b64"])
    if major_runtime == major:
        raise RuntimeError("captured MajorLogin session JWT was not removed")
    return removed_routes, len(module.DATA)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--replies", type=Path, required=True)
    parser.add_argument("--login-data", type=Path, required=True)
    parser.add_argument("--tcp-conv", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    removed, count = build_replies_data(
        args.replies, args.login_data, args.tcp_conv, args.output
    )
    print("Runtime reply entries:", count)
    print("Filtered captured OAuth routes:", len(removed))
    for route in removed:
        print("  filtered:", route)
    print("Cleared captured MajorLogin JWT field 8; runtime inserts per-account JWT.")


if __name__ == "__main__":
    main()
