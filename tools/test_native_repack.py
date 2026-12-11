"""Regression coverage for native screen-ID and event records."""
import unittest

from native_repack import page_for
from native_stage_records import encode_screens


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


if __name__ == "__main__":
    unittest.main()
