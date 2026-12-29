#!/usr/bin/env python3
"""Extract mode/map IDs from captured GameOpeningInfoRes notifications only."""
from __future__ import annotations
import argparse
import base64
import json
import zlib
from pathlib import Path


def read_varint(data: bytes, pos: int):
    value = 0
    shift = 0
    while pos < len(data) and shift < 70:
        byte = data[pos]
        pos += 1
        value |= (byte & 0x7F) << shift
        if byte < 0x80:
            return value, pos
        shift += 7
    raise ValueError("invalid varint")


def parse_fields(data: bytes):
    fields = []
    pos = 0
    while pos < len(data):
        tag, pos = read_varint(data, pos)
        number, wire = tag >> 3, tag & 7
        if number <= 0:
            raise ValueError("invalid field number")
        if wire == 0:
            value, pos = read_varint(data, pos)
        elif wire == 1:
            if pos + 8 > len(data):
                raise ValueError("truncated fixed64")
            value = data[pos:pos + 8]
            pos += 8
        elif wire == 2:
            size, pos = read_varint(data, pos)
            if pos + size > len(data):
                raise ValueError("truncated length-delimited field")
            value = data[pos:pos + size]
            pos += size
        elif wire == 5:
            if pos + 4 > len(data):
                raise ValueError("truncated fixed32")
            value = data[pos:pos + 4]
            pos += 4
        else:
            raise ValueError(f"unsupported wire type {wire}")
        fields.append((number, wire, value))
    return fields


def one(fields, number, wire=None):
    for field, field_wire, value in fields:
        if field == number and (wire is None or field_wire == wire):
            return value
    return None


def many(fields, number, wire=2):
    return [value for field, field_wire, value in fields
            if field == number and field_wire == wire]


def decode_text(value):
    if not isinstance(value, bytes):
        return None
    try:
        return value.decode("utf-8")
    except UnicodeDecodeError:
        return None


def parse_mode_name_list(raw):
    fields = parse_fields(raw)
    rows = []
    for record in many(fields, 1):
        props = parse_fields(record)
        mode_id = one(props, 1, 0)
        translation = decode_text(one(props, 3, 2))
        rows.append({
            "mode_id": mode_id,
            "translation": translation,
            "language_length": len(one(props, 2, 2) or b""),
        })
    return rows


def parse_opening_info_list(raw):
    fields = parse_fields(raw)
    rows = []
    for record in many(fields, 1):
        props = parse_fields(record)
        rows.append({
            "map_id": one(props, 1, 0),
            "enabled": bool(one(props, 9, 0)) if one(props, 9, 0) is not None else None,
            "game_mode": one(props, 10, 0),
            "match_mode": one(props, 11, 0),
            "is_new": bool(one(props, 12, 0)) if one(props, 12, 0) is not None else None,
            "level_visual_style": one(props, 16, 0),
            "pve_force_mm": bool(one(props, 18, 0)) if one(props, 18, 0) is not None else None,
            "sort_id": one(props, 20, 0),
            "name_length": len(one(props, 2, 2) or b""),
            "difficulty_length": len(one(props, 17, 2) or b""),
            "weekday_length": len(one(props, 19, 2) or b""),
        })
    return rows


def inspect_response(payload: bytes):
    outer = parse_fields(payload)
    # Captured TCP MessageNotify envelope carries the serialized payload in field 5.
    inner_bytes = one(outer, 5, 2)
    if inner_bytes is None:
        return None
    inner = parse_fields(inner_bytes)
    opening_bytes = one(inner, 1, 2)
    mode_names_bytes = one(inner, 3, 2)
    if opening_bytes is None or mode_names_bytes is None:
        return None
    return {
        "timezone_field_present": one(inner, 2, 0) is not None,
        "opening_records": parse_opening_info_list(opening_bytes),
        "mode_names": parse_mode_name_list(mode_names_bytes),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    conv = json.loads(zlib.decompress(base64.b64decode(args.input.read_text())).decode())
    matches = []
    for conv_index, entry in enumerate(conv):
        for reply_index, reply_hex in enumerate(entry.get("replies", [])):
            try:
                frame = bytes.fromhex(reply_hex)
                if len(frame) < 5 or frame[:2] != b"\x03\x00":
                    continue
                body_len = int.from_bytes(frame[2:5], "big")
                if body_len != len(frame) - 5:
                    continue
                result = inspect_response(frame[5:])
                if result is None:
                    continue
                matches.append({
                    "conversation_index": conv_index,
                    "reply_index": reply_index,
                    "frame_command": frame[0],
                    "region": frame[1],
                    "body_bytes": body_len,
                    **result,
                })
            except Exception:
                continue

    output = {
        "schema_note": (
            "GameOpeningInfoDesc property tags are interpreted from the exact 1.39 "
            "property order; runtime ValueMember tag probe is still the final confirmation."
        ),
        "candidate_count": len(matches),
        "candidates": matches,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
