#!/usr/bin/env python3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_139_mode_streams import validate_mode_streams


class ModeFlowSchemaTests(unittest.TestCase):
    def test_pvp_requires_waiting_and_battle_streams(self):
        row = {
            "map_id": 1, "game_mode": 1, "match_mode": 1,
            "flow_type": "pvp_waiting_island",
            "WAIT_WELCOME_HEX": "aa", "BATTLE_WELCOME_HEX": "bb",
            "WAIT_STREAM_B64": "x", "BATTLE_STREAM_B64": "y",
            "WAIT_STREAM_COUNT": 2, "BATTLE_STREAM_COUNT": 3,
        }
        self.assertTrue(validate_mode_streams({"classic_br": row}))

    def test_direct_pve_does_not_require_or_accept_waiting_island(self):
        row = {
            "map_id": 6, "game_mode": 101, "match_mode": 1,
            "flow_type": "direct_pve",
            "DIRECT_WELCOME_HEX": "aa", "DIRECT_STREAM_B64": "x",
            "DIRECT_STREAM_COUNT": 10, "DIRECT_STREAM_DURATION_MS": 1000,
        }
        self.assertTrue(validate_mode_streams({"zombie_pve": row}))

    def test_direct_pve_rejects_pvp_waiting_stream(self):
        row = {
            "map_id": 6, "game_mode": 101, "match_mode": 1,
            "flow_type": "direct_pve",
            "DIRECT_WELCOME_HEX": "aa", "DIRECT_STREAM_B64": "x",
            "DIRECT_STREAM_COUNT": 10, "DIRECT_STREAM_DURATION_MS": 1000,
            "WAIT_STREAM_B64": "wrong-flow",
        }
        with self.assertRaisesRegex(ValueError, "incompatible flow data"):
            validate_mode_streams({"zombie_pve": row})

    def test_pvp_rejects_missing_waiting_stream(self):
        row = {
            "map_id": 1, "game_mode": 15, "match_mode": 1,
            "flow_type": "pvp_waiting_island",
            "BATTLE_WELCOME_HEX": "bb", "BATTLE_STREAM_B64": "y",
            "WAIT_STREAM_COUNT": 2, "BATTLE_STREAM_COUNT": 3,
        }
        with self.assertRaisesRegex(ValueError, "missing required"):
            validate_mode_streams({"clash_squad": row})


if __name__ == "__main__":
    unittest.main()
