#!/usr/bin/env python3
"""ROM-free checks for the campaign capacity and guard logic."""
import unittest

from pal_campaign import _assign_screen_ids, _check_spans_are_data, _spawn, FIRST_SCREEN_ID, MAX_SCREEN_ID
from pal_engine import EngineError


class CampaignTest(unittest.TestCase):
    def test_screen_ids_fit_safe_window(self):
        bundles = {"x": {"screens": [{"id": f"S{i:03d}"} for i in range(121)]}}
        mapping = _assign_screen_ids(bundles, ["x"])
        self.assertEqual(mapping["x"]["S000"], FIRST_SCREEN_ID)
        self.assertEqual(mapping["x"]["S120"], MAX_SCREEN_ID)

    def test_too_many_screens_rejected(self):
        bundles = {"x": {"screens": [{"id": f"S{i:03d}"} for i in range(122)]}}
        with self.assertRaises(EngineError):
            _assign_screen_ids(bundles, ["x"])

    def test_spawn_marker(self):
        screen = {"id": "S01", "markers": [{"kind": "P", "x": 4, "y": 12}],
                  "terrain_hex": "00" * 240}
        self.assertEqual(_spawn(screen), (72, 208))

    def test_guard_rejects_code_change(self):
        source = bytes(64)
        image = bytearray(source)
        image[10] = 1
        with self.assertRaises(EngineError):
            _check_spans_are_data(source, bytes(image), [(0, 8)])
        _check_spans_are_data(source, bytes(image), [(10, 11)])

    def test_guard_accepts_data_spans(self):
        source = bytes(32)
        image = bytearray(source)
        image[4:8] = b"\x01\x02\x03\x04"
        _check_spans_are_data(source, bytes(image), [(4, 8)])


if __name__ == "__main__":
    unittest.main()
