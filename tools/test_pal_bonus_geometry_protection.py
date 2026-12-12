"""Protect stock PAL bonus dependencies while allocating authored rows."""
import os
from pathlib import Path
import unittest

from pal_native_geometry import _apply_geometry, _eligible_layout_rows, _overlaps_bonus


class BonusRowReservationTest(unittest.TestCase):
    def test_overlapping_shared_layout_scroll_are_reserved(self):
        protected = [("red_ball", "layout", 0x100, 0x140),
                     ("choose_box", "scroll", 0x200, 0x240)]
        slots = _eligible_layout_rows([(0x100, 0x200), (0x300, 0x400)], protected)
        self.assertEqual(len(slots), 8)
        self.assertTrue(all(pair == (0x300, 0x400) for pair, _ in slots))
        self.assertEqual({y for _, y in slots}, set(range(8)))

    def test_overlap_checker_covers_half_open_boundaries(self):
        protected = [("red_ball", "layout", 16, 24)]
        self.assertEqual(_overlaps_bonus(8, 16, protected), [])
        self.assertEqual(_overlaps_bonus(24, 32, protected), [])
        self.assertEqual(_overlaps_bonus(23, 25, protected), ["red_ball/layout"])

    def test_incomplete_protection_is_rejected_by_final_guard(self):
        source = bytes(96)
        image = bytearray(source)
        with self.assertRaisesRegex(ValueError, "overwrite stock bonus resources"):
            _apply_geometry(source, image, {15: b"\x10"},
                            [("red_ball", "layout", 12, 24)])
        self.assertEqual(image, source)


@unittest.skipUnless(os.environ.get("PAL_ROM"), "Set PAL_ROM for private original cartridge")
class OriginalBonusIntegrationTest(unittest.TestCase):
    def test_geometry_preserves_both_original_bonus_rooms(self):
        from verify_pal_runtime_route import blueprints
        from pal_campaign_geometry_image import build_private_image
        from stock_bonus_bindings import ROOM_SLOTS, check_preserved, StockBonusError, dependencies
        source = Path(os.environ["PAL_ROM"]).read_bytes()
        image, manifest = build_private_image(source, blueprints(), diagnostic_pits=True)
        self.assertEqual(manifest["configured_segments"], 46)
        for room in ROOM_SLOTS:
            check_preserved(source, image, room)
            damaged = bytearray(image)
            damaged[dependencies(source, room)["layout"][0]] ^= 1
            with self.assertRaises(StockBonusError):
                check_preserved(source, bytes(damaged), room)


if __name__ == "__main__":
    unittest.main()
