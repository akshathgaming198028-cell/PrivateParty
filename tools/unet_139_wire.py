"""Unity UNet wire helpers recovered from the Free Fire 1.39 client.

Only the packed UInt32 primitive and OwnerMessage body are implemented here.
The outer transport framing is intentionally not guessed.
"""

from __future__ import annotations


def encode_packed_uint32(value: int) -> bytes:
    if not isinstance(value, int) or value < 0 or value > 0xFFFFFFFF:
        raise ValueError("value must be an unsigned 32-bit integer")
    if value <= 0xF0:
        return bytes((value,))
    if value <= 0x8EF:
        adjusted = value - 0xF0
        return bytes((0xF1 + (adjusted >> 8), adjusted & 0xFF))
    if value <= 0x18EF:
        adjusted = value - 0x8F0
        return bytes((0xF9, adjusted & 0xFF, (adjusted >> 8) & 0xFF))
    if value <= 0xFFFFFF:
        return bytes((0xFA,)) + value.to_bytes(3, "little")
    return bytes((0xFB,)) + value.to_bytes(4, "little")


def decode_packed_uint32(data: bytes, offset: int = 0) -> tuple[int, int]:
    if offset < 0 or offset >= len(data):
        raise ValueError("missing packed UInt32")
    first = data[offset]
    if first < 0xF1:
        return first, offset + 1
    if first <= 0xF8:
        if offset + 2 > len(data):
            raise ValueError("truncated two-byte packed UInt32")
        second = data[offset + 1]
        return (((first << 8) | second) - 0xF010), offset + 2
    if first == 0xF9:
        if offset + 3 > len(data):
            raise ValueError("truncated three-byte packed UInt32")
        adjusted = data[offset + 1] | (data[offset + 2] << 8)
        return adjusted + 0x8F0, offset + 3
    if first == 0xFA:
        if offset + 4 > len(data):
            raise ValueError("truncated four-byte packed UInt32")
        return int.from_bytes(data[offset + 1:offset + 4], "little"), offset + 4
    if first == 0xFB:
        if offset + 5 > len(data):
            raise ValueError("truncated five-byte packed UInt32")
        return int.from_bytes(data[offset + 1:offset + 5], "little"), offset + 5
    raise ValueError("invalid packed UInt32 prefix")


def encode_owner_message_body(net_id: int, player_controller_id: int) -> bytes:
    """Encode OwnerMessage body: packed netId then packed controller ID."""
    if not isinstance(player_controller_id, int) or not -32768 <= player_controller_id <= 32767:
        raise ValueError("player_controller_id must fit Int16")
    controller_u32 = player_controller_id & 0xFFFFFFFF
    return encode_packed_uint32(net_id) + encode_packed_uint32(controller_u32)


def decode_owner_message_body(data: bytes) -> tuple[int, int]:
    net_id, offset = decode_packed_uint32(data, 0)
    controller_u32, offset = decode_packed_uint32(data, offset)
    if offset != len(data):
        raise ValueError("unexpected trailing OwnerMessage bytes")
    controller_id = controller_u32 & 0xFFFF
    if controller_id & 0x8000:
        controller_id -= 0x10000
    return net_id, controller_id
