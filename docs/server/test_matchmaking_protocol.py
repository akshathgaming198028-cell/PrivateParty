#!/usr/bin/env python3
import unittest

from matchmaking_protocol import parse_client_match_start, parse_matchmaking_success


CLASSIC = bytes.fromhex(
    "0301000000630801125f0a010110012001324130393836383034333030413738444641303130313030303030303030303034373030344330303035303030303030303046344336343346313030303030303030003a110a044944433110ffffffffffffffffff014001"
)
CLASH_SQUAD = CLASSIC.replace(bytes.fromhex("1001"), bytes.fromhex("100f"), 1)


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
        self.assertEqual(len(CLASSIC), 105)
        self.assertEqual(len(CLASH_SQUAD), 105)
        self.assertEqual(parse_client_match_start(CLASSIC)["mode_value"], 1)
        self.assertEqual(parse_client_match_start(CLASH_SQUAD)["mode_value"], 15)

    def test_client_frame_length_is_strict(self):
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
        self.assertEqual(decoded["secret"].hex(), "8f9a2b3c4d5e6f7a8b9c0d1e2f3a4b5c")
        self.assertEqual(decoded["metadata_fields"], {6: 1, 7: 1, 8: 1})
        self.assertEqual(decoded["mode_metadata"], {"map_id": 1, "game_mode": 1, "match_mode": 1})
        self.assertEqual(decoded["opaque_token_length"], 12)
        self.assertEqual(len(decoded["opaque_token_sha256"]), 64)
        self.assertNotIn("token", decoded)
        self.assertNotIn(b"opaque-token", repr(decoded).encode("utf-8"))


    def test_client_mode_101_is_decoded(self):
        nested = (
            fld_bytes(1, b"\x01")
            + fld_varint(2, 101)
            + fld_varint(4, 1)
            + fld_bytes(6, b"opaque-id")
        )
        body = fld_varint(1, 1) + fld_bytes(2, nested)
        frame = b"\x03\x01" + len(body).to_bytes(4, "big") + body
        self.assertEqual(parse_client_match_start(frame)["mode_value"], 101)

    def test_notification_fields_6_7_8_map_to_mode_tuple(self):
        for expected in ((1, 1, 1), (1, 15, 1), (6, 101, 1)):
            with self.subTest(metadata=expected):
                inner = (
                    fld_varint(1, 93199)
                    + fld_bytes(2, b"127.0.0.1:10112")
                    + fld_bytes(3, b"8f9a2b3c4d5e6f7a8b9c0d1e2f3a4b5c")
                    + fld_bytes(4, b"opaque-token")
                    + fld_varint(5, 16)
                    + fld_varint(6, expected[0])
                    + fld_varint(7, expected[1])
                    + fld_varint(8, expected[2])
                )
                body = fld_bytes(5, inner)
                frame = b"\x03\x00" + len(body).to_bytes(3, "big") + body
                decoded = parse_matchmaking_success(frame)
                self.assertEqual(
                    (decoded["mode_metadata"]["map_id"],
                     decoded["mode_metadata"]["game_mode"],
                     decoded["mode_metadata"]["match_mode"]),
                    expected,
                )

    def test_server_frame_length_is_strict(self):
        body = fld_bytes(5, b"")
        frame = b"\x03\x00" + (len(body) + 1).to_bytes(3, "big") + body
        with self.assertRaisesRegex(ValueError, "server frame length"):
            parse_matchmaking_success(frame)


if __name__ == "__main__":
    unittest.main()
