#!/usr/bin/env python3
"""Regression test for the captured 1.39 GameOpeningInfo mode labels."""
import base64
import json
import sys
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from analyze_139_game_opening_replay import inspect_notification


class GameOpeningModeLabelTests(unittest.TestCase):
    def test_captured_opening_notifications_repeat_the_three_139_mode_labels(self):
        encoded = (ROOT / "docs/server/tcp_conv.b64").read_text(encoding="utf-8").strip()
        conversations = json.loads(zlib.decompress(base64.b64decode(encoded)).decode("utf-8"))
        candidates = []
        for entry in conversations:
            for reply_hex in entry.get("replies", []):
                frame = bytes.fromhex(reply_hex)
                if len(frame) < 5 or frame[:2] != b"\\x03\\x00":
                    continue
                body_size = int.from_bytes(frame[2:5], "big")
                if body_size != len(frame) - 5:
                    continue
                parsed = inspect_notification(frame[5:])
                if parsed is not None:
                    candidates.append(parsed)

        self.assertEqual(len(candidates), 2)
        expected = [
            (1, "MODO CLASSICO"),
            (15, "Contra Squad"),
            (101, "Revolta Mortal"),
        ]
        for candidate in candidates:
            actual = [
                (row["field1_varint_candidate"], row["field3_text_candidate"])
                for row in candidate["mode_names"]
            ]
            self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
