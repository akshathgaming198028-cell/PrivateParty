#!/usr/bin/env python3
import unittest

from matchmaking_protocol import (
    parse_client_match_start, parse_matchmaking_success, parse_fields,
)


CLASSIC = bytes.fromhex(
    "0301000000630801125f0a010110012001324130393836383034333030413738"
    "4446413031303130303030303030303030343730303443303030353030303030"
    "303046344336343346313030303030303030003a110a044944433110ffffffff"
    "ffffffffff014001"
)
CLASH_SQUAD = bytes.fromhex(
    "0301000000630801125f0a0101100f2001324130393836383034333030413738"
    "4446413031303130303030303030303030343730303443303030353030303030"
    "303046344336343346313030303030303030003a110a044944433110ffffffff"
    "ffffffffff014001"
)


def vi(value):
    out = bytearray()
    while value > 0x7f:
        out.append((value & 0x7f) | 0x80)
        value >>= 7
    out.append(value)
    return bytes(out)


def fld_varint(number, value):
    return vi(number << 3) + vi(value)


def fld_bytes(number, value):
    return vi((number << 3) | 2) + vi(len(value)) + value


class MatchmakingProtocolTests(unittest.TestCase):
    def test_real_classic_and_clash_requests_expose_mode_field(self):
        classic = parse_client_match_start(CLASSIC)
        clash = parse_client_match_start(CLASH_SQUAD)
        self.assertEqual(classic["mode_value"], 1)
        self.assertEqual(clash["mode_value"], 15)
        self.assertEqual(len(CLASSIC), 105)
        self.assertEqual(len(CLASH_SQUAD), 105)

    def test_client_and_server_envelopes_are_not_interchangeable(self):
        with self.assertRaisesRegex(ValueError, "client frame length"):
            parse_client_match_start(CLASSIC[:5] + CLASSIC[6:])

    def test_notification_extracts_endpoint_secret_and_unnamed_metadata(self):
        inner = (
            fld_varint(1, 93199)
            + fld_bytes(2, b"127.0.0.1:10112")
            + fld_bytes(3, b"8f9a2b3c4d5e6f7a8b9c0d1e2f3a4b5c")
            + fld_bytes(4, b"opaque-token")
            + fld_varint(5, 16)
            + fld_varint(6, 1)
            + fld_varint(7, 1)
            + fld_varint(8, 1)
            + fld_varint(11, 2)
        )
        body = (
            fld_varint(1, 10980858)
            + fld_varint(2, 3)
            + fld_varint(4, 5)
            + fld_bytes(5, inner)
        )
        frame = b"\x03\x00" + len(body).to_bytes(3, "big") + body
        decoded = parse_matchmaking_success(frame)
        self.assertEqual(decoded["endpoint"], "127.0.0.1:10112")
        self.assertEqual(decoded["secret"].hex(),
                         "8f9a2b3c4d5e6f7a8b9c0d1e2f3a4b5c")
        self.assertEqual(decoded["metadata_fields"], {6: 1, 7: 1, 8: 1})
        self.assertEqual(decoded["opaque_token_length"], 12)
        self.assertNotIn("token", decoded)

    def test_rejects_wrong_server_frame_length(self):
        body = fld_bytes(5, b"")
        frame = b"\x03\x00" + (len(body) + 1).to_bytes(3, "big") + body
        with self.assertRaisesRegex(ValueError, "server frame length"):
            parse_matchmaking_success(frame)


if __name__ == "__main__":
    unittest.main()
