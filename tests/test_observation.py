"""Regression tests for the dependency-free observation model."""

from datetime import UTC, datetime, timedelta
import math
import unittest

from custom_components.pebble_connect.const import RECENT_SECONDS
from custom_components.pebble_connect.observation import (
    Observation, ObservationTracker, is_pebble_candidate, normalize_address,
)


class AddressTests(unittest.TestCase):
    def test_normalization(self):
        self.assertEqual(normalize_address(" aa:bb:cc:dd:ee:ff "), "AA:BB:CC:DD:EE:FF")

    def test_invalid_addresses(self):
        for value in ("", "AABBCCDDEEFF", "AA:BB:CC:DD:EE", "AA:BB:CC:DD:EE:GG",
                      "AA:BB:CC:DD:EE:FF:00", "AA-BB-CC-DD-EE-FF", None, 123):
            with self.subTest(value=value), self.assertRaises(ValueError):
                normalize_address(value)

    def test_name_heuristic(self):
        for name in ("Pebble", "Pebble Time 2", "Pebble anything"):
            with self.subTest(name=name):
                self.assertTrue(is_pebble_candidate(name))
        for name in (None, "", "Other Pebble", "pebble", "Pebb", 123):
            with self.subTest(name=name):
                self.assertFalse(is_pebble_candidate(name))


class ObservationTests(unittest.TestCase):
    def setUp(self):
        self.tracker = ObservationTracker()
        self.start = datetime(2026, 12, 28, 12, tzinfo=UTC)

    def update(self, observation=None, now=1000, scanners=True, wall_offset=0):
        return self.tracker.update(
            observation,
            monotonic_now=now,
            utc_now=self.start + timedelta(seconds=now - 1000 + wall_offset),
            scanners_available=scanners,
        )

    def packet(self, timestamp=995, rssi=-60, source="proxy-1"):
        return Observation(timestamp, rssi, source)

    def test_no_packet_and_scanner(self):
        state = self.update()
        self.assertFalse(state.recently_advertising)
        self.assertIsNone(state.last_seen)
        self.assertIsNone(state.rssi)
        self.assertIsNone(state.source)

    def test_no_scanner_initial(self):
        state = self.update(scanners=False)
        self.assertIsNone(state.recently_advertising)
        self.assertFalse(state.scanners_available)

    def test_recent_packet(self):
        state = self.update(self.packet())
        self.assertTrue(state.recently_advertising)
        self.assertEqual(state.rssi, -60)
        self.assertEqual(state.source, "proxy-1")
        self.assertEqual(state.last_seen, self.start - timedelta(seconds=5))

    def test_duplicates_do_not_refresh_timestamp(self):
        first = self.update(self.packet())
        for now in range(1001, 1100, 9):
            with self.subTest(now=now):
                state = self.update(self.packet(), now=now)
                self.assertEqual(first.last_seen, state.last_seen)
        stale = self.update(self.packet(), now=995 + RECENT_SECONDS + 1)
        self.assertFalse(stale.recently_advertising)

    def test_boundary_inclusive(self):
        self.assertTrue(self.update(self.packet(), now=995 + RECENT_SECONDS).recently_advertising)
        self.assertFalse(self.update(self.packet(), now=996 + RECENT_SECONDS).recently_advertising)

    def test_stale_first_packet_not_fresh(self):
        state = self.update(self.packet(timestamp=10))
        self.assertFalse(state.recently_advertising)
        self.assertEqual(state.last_seen, self.start - timedelta(seconds=990))
        self.assertIsNone(state.rssi)

    def test_missing_cache_is_not_recent(self):
        first = self.update(self.packet())
        missing = self.update(now=1015)
        self.assertFalse(missing.recently_advertising)
        self.assertEqual(first.last_seen, missing.last_seen)
        self.assertIsNone(missing.rssi)
        self.assertIsNone(missing.source)

    def test_scanner_loss_unknown_not_away(self):
        first = self.update(self.packet())
        lost = self.update(self.packet(), now=1015, scanners=False)
        self.assertIsNone(lost.recently_advertising)
        self.assertEqual(first.last_seen, lost.last_seen)
        self.assertIsNone(lost.source)
        self.assertIsNone(lost.rssi)

    def test_recovery_with_new_packet(self):
        self.update(self.packet())
        self.update(now=1200, scanners=False)
        state = self.update(self.packet(timestamp=1201, rssi=-45, source="proxy-2"), now=1202)
        self.assertTrue(state.recently_advertising)
        self.assertEqual(state.source, "proxy-2")
        self.assertEqual(state.last_seen, self.start + timedelta(seconds=201))

    def test_older_packet_cannot_regress_timestamp_or_source(self):
        first = self.update(self.packet(timestamp=1000))
        state = self.update(self.packet(timestamp=998, source="old"), now=1001)
        self.assertEqual(first.last_seen, state.last_seen)
        self.assertEqual(state.source, "proxy-1")

    def test_new_packet_updates_source_and_signal(self):
        self.update(self.packet())
        state = self.update(self.packet(timestamp=1005, source="proxy-2", rssi=-72), now=1005)
        self.assertEqual(state.rssi, -72)
        self.assertEqual(state.source, "proxy-2")
        self.assertEqual(state.last_seen, self.start + timedelta(seconds=5))

    def test_same_timestamp_source_change_does_not_change_last_seen(self):
        first = self.update(self.packet())
        state = self.update(self.packet(rssi=-75, source="proxy-2"), now=1010)
        self.assertEqual(first.last_seen, state.last_seen)
        self.assertEqual(state.source, "proxy-2")
        self.assertEqual(state.rssi, -75)

    def test_invalid_timestamps_not_recent(self):
        for value in (-1, 1001, math.nan, math.inf, -math.inf):
            with self.subTest(value=value):
                tracker = ObservationTracker()
                state = tracker.update(self.packet(timestamp=value), monotonic_now=1000,
                                       utc_now=self.start, scanners_available=True)
                self.assertFalse(state.recently_advertising)
                self.assertIsNone(state.last_seen)

    def test_invalid_timestamp_after_valid_packet(self):
        first = self.update(self.packet())
        state = self.update(self.packet(timestamp=math.nan))
        self.assertFalse(state.recently_advertising)
        self.assertEqual(state.last_seen, first.last_seen)

    def test_invalid_rssi_does_not_invent_signal(self):
        for value in (None, 127, -128, 21, True, "-60"):
            with self.subTest(value=value):
                state = self.update(self.packet(rssi=value))
                self.assertTrue(state.recently_advertising)
                self.assertIsNone(state.rssi)

    def test_valid_rssi_boundaries(self):
        for value in (-127, -60, 0, 20):
            with self.subTest(value=value):
                self.assertEqual(self.update(self.packet(rssi=value)).rssi, value)

    def test_clock_jump_does_not_refresh_duplicate(self):
        first = self.update(self.packet())
        state = self.update(self.packet(), now=1015, wall_offset=3600)
        self.assertEqual(first.last_seen, state.last_seen)
        self.assertTrue(state.recently_advertising)

    def test_independent_watch_trackers(self):
        first = self.update(self.packet())
        second = ObservationTracker().update(None, monotonic_now=1000, utc_now=self.start,
                                             scanners_available=True)
        self.assertTrue(first.recently_advertising)
        self.assertFalse(second.recently_advertising)
        self.assertIsNone(second.last_seen)


if __name__ == "__main__":
    unittest.main()
