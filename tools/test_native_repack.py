"""Regression coverage for native screen-ID and event records."""
import unittest
from unittest.mock import patch

from native_repack import page_for
from native_stage_records import allocate_segment_streams, encode_screens


class NativeRepackTest(unittest.TestCase):
    def test_native_screen_pointer_is_one_based(self):
        image = bytearray(0x210)
        image[0x10:0x12] = bytes((0x20, 0x40))
        image[0x110:0x112] = bytes((0x42, 0x05))
        self.assertEqual(page_for(image, 1), (1, 0x8220))
        self.assertEqual(page_for(image, 2), (0, 0x8540))
        for value in (0, 256, True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                page_for(image, value)

    def test_native_prize_record_packs_type_above_y(self):
        # PAL runtime probe: 04 4C is a floor crate at x=4, y=12.
        bundle = {"screens": [{"id": "test", "markers": [
            {"x": 4, "y": 12, "kind": "b"},
            {"x": 10, "y": 9, "kind": "*"},
        ]}]}
        bindings = {"b": ("prizes", 4), "*": ("prizes", 9)}
        self.assertEqual(
            encode_screens(bundle, {"test": (0, 2, 0)}, bindings)["prizes"],
            [(0x04, 0x4C), (0x0A, 0x99)],
        )
        self.assertEqual(
            encode_screens(bundle, {"test": (3, 5, 2)}, bindings)["prizes"],
            [(0x24, 0x4C), (0x2A, 0x99)],
        )
        # Asymmetric second record catches swapped nibbles.
        bundle["screens"][0]["markers"][1]["y"] = 3
        self.assertEqual(
            encode_screens(bundle, {"test": (0, 2, 0)}, bindings)["prizes"],
            [(0x04, 0x4C), (0x0A, 0x93)],
        )

    def test_only_explicit_event_objects_enter_the_native_stream(self):
        bundle = {"screens": [{"id": "test", "markers": [
            {"x": 4, "y": 2, "kind": "D"},
            {"x": 9, "y": 12, "kind": "X"},
        ]}]}
        slots = {"test": (2, 1, 0)}
        bindings = {"D": ("objects", 51), "X": ("objects", 52)}
        self.assertEqual(encode_screens(bundle, slots, bindings)["objects"], [])
        self.assertEqual(
            encode_screens(bundle, slots, bindings, include_events=True)["objects"],
            [(0x24, 0x12, 51), (0x29, 0x1C, 52)],
        )
        with self.assertRaisesRegex(ValueError, "requires a native object"):
            encode_screens(bundle, slots, {"X": ("prizes", 1)}, include_events=True)

    @patch("native_stage_records.stock_stream_regions")
    def test_native_stream_allocator_shares_identical_payloads_and_guards_capacity(self, regions):
        regions.return_value = {"objects": [(10, 15)], "prizes": [(20, 21)]}
        source = b""
        exit_streams = {"objects": [(1, 2, 33)], "prizes": []}
        blank_streams = {"objects": [], "prizes": []}
        segments = {"a": exit_streams, "b": exit_streams, "c": blank_streams}
        pointers, patches = allocate_segment_streams(source, segments)
        self.assertEqual(pointers["a"], pointers["b"])
        self.assertEqual(pointers["a"]["prizes"], pointers["c"]["prizes"])
        self.assertEqual(patches, {10: b"\x01\x02\x21\xff", 14: b"\xff", 20: b"\xff"})
        segments["d"] = {"objects": [(4, 5, 33)], "prizes": []}
        with self.assertRaisesRegex(ValueError, "no contiguous native space"):
            allocate_segment_streams(source, segments)


if __name__ == "__main__":
    unittest.main()
