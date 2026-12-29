"""Strict parsers for the captured 1.39 matchmaking TCP envelopes.

Client cmd=3 requests use a 6-byte header (2-byte prefix + uint32 length).
Server cmd=3 notifications use a 5-byte header (2-byte prefix + uint24 length).
Unknown protobuf fields are retained as wire-level tuples; token contents are
never returned or logged.
"""
from __future__ import annotations

import hashlib


def read_varint(data: bytes, pos: int):
    value = 0
    shift = 0
    while True:
        if pos >= len(data) or shift >= 70:
            raise ValueError("invalid or truncated protobuf varint")
        byte = data[pos]
        pos += 1
        value |= (byte & 0x7f) << shift
        if byte < 0x80:
            return value, pos
        shift += 7


def parse_fields(data: bytes):
    fields = []
    pos = 0
    while pos < len(data):
        tag, pos = read_varint(data, pos)
        number, wire = tag >> 3, tag & 7
        if number == 0:
            raise ValueError("protobuf field number zero")
        if wire == 0:
            value, pos = read_varint(data, pos)
        elif wire == 1:
            end = pos + 8
            if end > len(data):
                raise ValueError("truncated protobuf fixed64")
            value, pos = data[pos:end], end
        elif wire == 2:
            size, pos = read_varint(data, pos)
            end = pos + size
            if end > len(data):
                raise ValueError("truncated protobuf length-delimited field")
            value, pos = data[pos:end], end
        elif wire == 5:
            end = pos + 4
            if end > len(data):
                raise ValueError("truncated protobuf fixed32")
            value, pos = data[pos:end], end
        else:
            raise ValueError("unsupported protobuf wire type %d" % wire)
        fields.append((number, wire, value))
    return fields


def _one(fields, number, wire):
    found = [value for field, wt, value in fields
             if field == number and wt == wire]
    if len(found) != 1:
        raise ValueError("expected exactly one field %d with wire type %d" %
                         (number, wire))
    return found[0]


def parse_client_match_start(frame: bytes):
    """Decode observed client cmd=3 frame and its selected mode value."""
    if len(frame) < 6 or frame[:2] != b"\x03\x01":
        raise ValueError("not a client cmd=3 frame")
    body_len = int.from_bytes(frame[2:6], "big")
    if body_len != len(frame) - 6:
        raise ValueError("client frame length mismatch")
    outer = parse_fields(frame[6:])
    nested = parse_fields(_one(outer, 2, 2))
    mode = _one(nested, 2, 0)
    return {
        "command": frame[0],
        "region": frame[1],
        "mode_value": mode,
        "nested_fields": nested,
    }


def parse_matchmaking_success(frame: bytes):
    """Decode observed server cmd=3 notification without exposing its token."""
    if len(frame) < 5 or frame[:2] != b"\x03\x00":
        raise ValueError("not a server cmd=3 notification")
    body_len = int.from_bytes(frame[2:5], "big")
    if body_len != len(frame) - 5:
        raise ValueError("server frame length mismatch")
    outer = parse_fields(frame[5:])
    nested = parse_fields(_one(outer, 5, 2))
    endpoint_raw = _one(nested, 2, 2)
    secret_hex_raw = _one(nested, 3, 2)
    try:
        endpoint = endpoint_raw.decode("ascii")
        secret_hex = secret_hex_raw.decode("ascii")
        secret = bytes.fromhex(secret_hex)
    except (UnicodeDecodeError, ValueError) as exc:
        raise ValueError("invalid endpoint or secret encoding") from exc
    if len(secret) != 16:
        raise ValueError("match secret must decode to exactly 16 bytes")
    # Fields 6-8 are returned as unnamed wire values. Their semantics are
    # deliberately not asserted until cross-mode evidence confirms them.
    metadata = {}
    for number in (6, 7, 8):
        values = [value for field, wire, value in nested
                  if field == number and wire == 0]
        if len(values) > 1:
            raise ValueError("duplicate metadata field %d" % number)
        metadata[number] = values[0] if values else None
    token_values = [value for field, wire, value in nested
                    if field == 4 and wire == 2]
    if len(token_values) != 1:
        raise ValueError("expected exactly one opaque token field")
    if any(metadata[number] is None for number in (6, 7, 8)):
        raise ValueError("notification is missing verified mode metadata fields 6-8")
    mode_metadata = {
        "map_id": metadata[6],
        "game_mode": metadata[7],
        "match_mode": metadata[8],
    }
    return {
        "command": frame[0],
        "region": frame[1],
        "endpoint": endpoint,
        "secret": secret,
        "metadata_fields": metadata,
        "mode_metadata": mode_metadata,
        "opaque_token_length": len(token_values[0]),
        "opaque_token_sha256": hashlib.sha256(token_values[0]).hexdigest(),
    }
