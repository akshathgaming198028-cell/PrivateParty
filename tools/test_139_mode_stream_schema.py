#!/usr/bin/env python3
import base64
import struct
import sys
import unittest
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_139_mode_streams import validate_mode_streams


def encoded_stream(count=1):
    record = struct.pack('<IH', 0, 1) + b'X'
    return base64.b64encode(zlib.compress(record * count)).decode('ascii')


class ModeFlowSchemaTests(unittest.TestCase):
    def test_pvp_requires_waiting_and_battle_streams(self):
        row = {
            "map_id": 1, "game_mode": 1, "match_mode": 1,
            "flow_type": "pvp_waiting_island",
            "WAIT_WELCOME_HEX": "0011223344556677", "BATTLE_WELCOME_HEX": "0011223344556677",
            "WAIT_STREAM_B64": encoded_stream(), "BATTLE_STREAM_B64": encoded_stream(),
            "WAIT_STREAM_COUNT": 1, "BATTLE_STREAM_COUNT": 1,
            "WAIT_STREAM_DURATION_MS": 1000, "BATTLE_STREAM_DURATION_MS": 2000,
        }
        self.assertTrue(validate_mode_streams({"classic_br": row}))

    def test_direct_pve_does_not_require_or_accept_waiting_island(self):
        row = {
            "map_id": 6, "game_mode": 101, "match_mode": 1,
            "flow_type": "direct_pve",
            "DIRECT_WELCOME_HEX": "0011223344556677", "DIRECT_STREAM_B64": encoded_stream(),
            "DIRECT_JOIN_REQUEST_HEX": "0011223344556677",
            "DIRECT_STREAM_COUNT": 1, "DIRECT_STREAM_DURATION_MS": 1000,
        }
        self.assertTrue(validate_mode_streams({"zombie_pve": row}))

    def test_direct_pve_rejects_pvp_waiting_stream(self):
        row = {
            "map_id": 6, "game_mode": 101, "match_mode": 1,
            "flow_type": "direct_pve",
            "DIRECT_WELCOME_HEX": "aa", "DIRECT_STREAM_B64": encoded_stream(),
            "DIRECT_JOIN_REQUEST_HEX": "0011223344556677",
            "DIRECT_STREAM_COUNT": 1, "DIRECT_STREAM_DURATION_MS": 1000,
            "WAIT_STREAM_B64": encoded_stream(),
        }
        with self.assertRaisesRegex(ValueError, "incompatible flow data"):
            validate_mode_streams({"zombie_pve": row})

    def test_pvp_rejects_missing_waiting_stream(self):
        row = {
            "map_id": 1, "game_mode": 15, "match_mode": 1,
            "flow_type": "pvp_waiting_island",
            "BATTLE_WELCOME_HEX": "0011223344556677", "BATTLE_STREAM_B64": encoded_stream(),
            "WAIT_STREAM_COUNT": 1, "BATTLE_STREAM_COUNT": 1,
            "WAIT_STREAM_DURATION_MS": 1000, "BATTLE_STREAM_DURATION_MS": 2000,
        }
        with self.assertRaisesRegex(ValueError, "missing required"):
            validate_mode_streams({"clash_squad": row})


    def test_pvp_requires_positive_durations(self):
        row = {
            "map_id": 1, "game_mode": 1, "match_mode": 1,
            "flow_type": "pvp_waiting_island",
            "WAIT_WELCOME_HEX": "0011223344556677",
            "BATTLE_WELCOME_HEX": "0011223344556677",
            "WAIT_STREAM_B64": encoded_stream(), "BATTLE_STREAM_B64": encoded_stream(),
            "WAIT_STREAM_COUNT": 2, "BATTLE_STREAM_COUNT": 3,
            "WAIT_STREAM_DURATION_MS": 0, "BATTLE_STREAM_DURATION_MS": 2000,
        }
        with self.assertRaisesRegex(ValueError, "WAIT_STREAM_DURATION_MS"):
            validate_mode_streams({"classic_br": row})

    def test_boolean_metadata_is_not_accepted_as_integer(self):
        row = {
            "map_id": True, "game_mode": 1, "match_mode": 1,
            "flow_type": "direct_pve",
            "DIRECT_WELCOME_HEX": "0011223344556677",
            "DIRECT_JOIN_REQUEST_HEX": "0011223344556677",
            "DIRECT_STREAM_B64": encoded_stream(), "DIRECT_STREAM_COUNT": 10,
            "DIRECT_STREAM_DURATION_MS": 1000,
        }
        with self.assertRaisesRegex(ValueError, "invalid map_id"):
            validate_mode_streams({"zombie_pve": row})

    def test_direct_pve_rejects_invalid_welcome_hex(self):
        row = {
            "map_id": 6, "game_mode": 101, "match_mode": 1,
            "flow_type": "direct_pve",
            "DIRECT_WELCOME_HEX": "not-hex",
            "DIRECT_JOIN_REQUEST_HEX": "0011223344556677",
            "DIRECT_STREAM_B64": "eA==", "DIRECT_STREAM_COUNT": 10,
            "DIRECT_STREAM_DURATION_MS": 1000,
        }
        with self.assertRaisesRegex(ValueError, "invalid hexadecimal"):
            validate_mode_streams({"zombie_pve": row})


    def test_pvp_requires_duration_fields(self):
        row = {
            "map_id": 1, "game_mode": 1, "match_mode": 1,
            "flow_type": "pvp_waiting_island",
            "WAIT_WELCOME_HEX": "0011223344556677",
            "BATTLE_WELCOME_HEX": "0011223344556677",
            "WAIT_STREAM_B64": encoded_stream(),
            "BATTLE_STREAM_B64": encoded_stream(),
            "WAIT_STREAM_COUNT": 1, "BATTLE_STREAM_COUNT": 1,
        }
        with self.assertRaisesRegex(ValueError, "WAIT_STREAM_DURATION_MS"):
            validate_mode_streams({"classic_br": row})

    def test_stream_count_must_match_decoded_records(self):
        row = {
            "map_id": 6, "game_mode": 101, "match_mode": 1,
            "flow_type": "direct_pve",
            "DIRECT_WELCOME_HEX": "0011223344556677",
            "DIRECT_JOIN_REQUEST_HEX": "0011223344556677",
            "DIRECT_STREAM_B64": encoded_stream(),
            "DIRECT_STREAM_COUNT": 2, "DIRECT_STREAM_DURATION_MS": 1000,
        }
        with self.assertRaisesRegex(ValueError, "count mismatch"):
            validate_mode_streams({"zombie_pve": row})

    def test_malformed_compressed_stream_is_rejected(self):
        row = {
            "map_id": 6, "game_mode": 101, "match_mode": 1,
            "flow_type": "direct_pve",
            "DIRECT_WELCOME_HEX": "0011223344556677",
            "DIRECT_JOIN_REQUEST_HEX": "0011223344556677",
            "DIRECT_STREAM_B64": "eA==",
            "DIRECT_STREAM_COUNT": 1, "DIRECT_STREAM_DURATION_MS": 1000,
        }
        with self.assertRaisesRegex(ValueError, "invalid compressed stream"):
            validate_mode_streams({"zombie_pve": row})


if __name__ == "__main__":
    unittest.main()
