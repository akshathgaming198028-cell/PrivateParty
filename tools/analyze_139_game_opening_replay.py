#!/usr/bin/env python3
"""Inspect captured GameOpeningInfoRes notifications without exposing account data."""
import argparse
import base64
import json
import zlib
from pathlib import Path


def read_varint(data, pos):
    value = 0
    shift = 0
    while pos < len(data) and shift < 70:
        byte = data[pos]
        pos += 1
        value |= (byte & 0x7f) << shift
        if byte < 0x80:
            return value, pos
        shift += 7
    raise ValueError("invalid varint")


def parse_fields(data):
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
            value = data[pos:pos + 8]
            pos += 8
        elif wire == 2:
            size, pos = read_varint(data, pos)
            value = data[pos:pos + size]
            pos += size
        elif wire == 5:
            value = data[pos:pos + 4]
            pos += 4
        else:
            raise ValueError("unsupported wire type")
        if pos > len(data):
            raise ValueError("truncated field")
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


def field_shape(raw):
    return [
        {
            "number": number,
            "wire": wire,
            "length": len(value) if isinstance(value, bytes) else None,
        }
        for number, wire, value in parse_fields(raw)
    ]


def safe_text(raw):
    if not isinstance(raw, bytes):
        return None
    try:
        value = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if len(value) > 80 or any(ord(ch) < 32 for ch in value):
        return None
    return value


def inspect_game_mode_names(raw):
    rows = []
    for record in many(parse_fields(raw), 1):
        fields = parse_fields(record)
        rows.append({
            "field1_varint_candidate": one(fields, 1, 0),
            "field2_length": len(one(fields, 2, 2) or b""),
            "field3_text_candidate": safe_text(one(fields, 3, 2)),
            "field_shape": field_shape(record),
        })
    return rows


def inspect_opening_records(raw):
    rows = []
    for record in many(parse_fields(raw), 1):
        fields = parse_fields(record)
        rows.append({
            "field1_varint_candidate": one(fields, 1, 0),
            "field_count": len(fields),
            "field_shape": field_shape(record),
        })
    return rows


def inspect_notification(payload):
    envelope = parse_fields(payload)
    # Captured TCP notification envelope stores the typed payload in field 5.
    typed_payload = one(envelope, 5, 2)
    if typed_payload is None:
        return None
    response = parse_fields(typed_payload)
    opening_list = one(response, 1, 2)
    mode_names = one(response, 3, 2)
    if opening_list is None or mode_names is None:
        return None
    return {
        "envelope_field_shape": field_shape(payload),
        "response_field_shape": field_shape(typed_payload),
        "opening_record_count": len(inspect_opening_records(opening_list)),
        "opening_records": inspect_opening_records(opening_list),
        "mode_names": inspect_game_mode_names(mode_names),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    conversations = json.loads(
        zlib.decompress(base64.b64decode(args.input.read_text())).decode("utf-8")
    )
    candidates = []
    for conversation_index, entry in enumerate(conversations):
        for reply_index, reply_hex in enumerate(entry.get("replies", [])):
            try:
                frame = bytes.fromhex(reply_hex)
                if len(frame) < 5 or frame[:2] != b"\x03\x00":
                    continue
                body_length = int.from_bytes(frame[2:5], "big")
                if body_length != len(frame) - 5:
                    continue
                parsed = inspect_notification(frame[5:])
                if parsed is None:
                    continue
                candidates.append({
                    "conversation_index": conversation_index,
                    "reply_index": reply_index,
                    "frame_command": frame[0],
                    "region": frame[1],
                    "body_bytes": body_length,
                    **parsed,
                })
            except Exception:
                continue

    result = {
        "schema_note": (
            "Opening-record property tags are not assumed from declaration order; "
            "the ValueMember runtime probe is required to name those fields. "
            "Field-1/field-3 mode-name values are candidates, not final schema claims."
        ),
        "candidate_count": len(candidates),
        "candidates": candidates,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
