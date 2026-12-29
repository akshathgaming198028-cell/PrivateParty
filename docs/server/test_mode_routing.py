#!/usr/bin/env python3
import unittest
from mode_routing import (mode_from_metadata, mode_from_request_value,
                          validate_request_notification_mode, udp_stage_for_mode,
                          PvpStageTracker)

class ModeRoutingTests(unittest.TestCase):

    def test_client_request_mode_values(self):
        self.assertEqual(mode_from_request_value(1), "classic_br")
        self.assertEqual(mode_from_request_value(15), "clash_squad")
        self.assertEqual(mode_from_request_value(101), "zombie_pve")
        with self.assertRaisesRegex(ValueError, "unverified client request mode"):
            mode_from_request_value(999)

    def test_request_and_notification_modes_must_agree(self):
        self.assertEqual(
            validate_request_notification_mode(15, 1, 15, 1),
            "clash_squad",
        )
        with self.assertRaisesRegex(ValueError, "conflicts"):
            validate_request_notification_mode(15, 1, 1, 1)

    def test_verified_metadata_maps_to_three_modes(self):
        self.assertEqual(mode_from_metadata(1, 1, 1), "classic_br")
        self.assertEqual(mode_from_metadata(1, 15, 1), "clash_squad")
        self.assertEqual(mode_from_metadata(6, 101, 1), "zombie_pve")

    def test_boolean_is_not_valid_integer_metadata(self):
        with self.assertRaisesRegex(ValueError, "integer"):
            mode_from_metadata(True, 1, 1)

    def test_unknown_metadata_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "unsupported"):
            mode_from_metadata(99, 99, 1)

    def test_pvp_780_and_868_sizes_are_mode_scoped(self):
        self.assertEqual(udp_stage_for_mode("classic_br", 780), "waiting_island")
        self.assertEqual(udp_stage_for_mode("clash_squad", 868), "battle")

    def test_zombie_868_is_direct_pve_not_pvp_battle(self):
        self.assertEqual(udp_stage_for_mode("zombie_pve", 868), "direct_pve")
        with self.assertRaisesRegex(ValueError, "direct PvE"):
            udp_stage_for_mode("zombie_pve", 780)

    def test_pvp_stage_advances_only_after_waiting_stream_completes(self):
        tracker = PvpStageTracker()
        generation = tracker.begin_match("127.0.0.1")
        self.assertEqual(tracker.current_stage("127.0.0.1"), "waiting")
        self.assertEqual(tracker.current_stage("127.0.0.1"), "waiting")
        self.assertTrue(tracker.mark_stream_complete("127.0.0.1", generation, "waiting"))
        self.assertEqual(tracker.current_stage("127.0.0.1"), "battle")
        self.assertTrue(tracker.mark_stream_complete("127.0.0.1", generation, "battle"))
        self.assertEqual(tracker.current_stage("127.0.0.1"), "battle")

    def test_old_match_completion_cannot_advance_new_match(self):
        tracker = PvpStageTracker()
        old_generation = tracker.begin_match("127.0.0.1")
        new_generation = tracker.begin_match("127.0.0.1")
        self.assertGreater(new_generation, old_generation)
        self.assertFalse(
            tracker.mark_stream_complete("127.0.0.1", old_generation, "waiting")
        )
        self.assertEqual(tracker.current_stage("127.0.0.1"), "waiting")

    def test_unknown_pvp_size_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "unrecognized"):
            udp_stage_for_mode("classic_br", 900)

if __name__ == "__main__":
    unittest.main()
