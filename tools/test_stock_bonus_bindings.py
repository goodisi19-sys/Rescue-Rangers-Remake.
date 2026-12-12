"""ROM-free contract tests; the private PAL test is a separate command."""
import unittest
from unittest.mock import patch
from stock_bonus_bindings import StockBonusError, bind_config, ROOM_SLOTS


class StockBonusBindingsTest(unittest.TestCase):
    def setUp(self):
        self.stock = bytearray(25)
        self.stock[2:4] = bytes((0, 2))
        self.stock[19] = 0x1c
        self.entries = [{"step": 0, "kind": "entry"},
                        {"step": 1, "kind": "bonus"},
                        {"step": 2, "kind": "main"}]
        self.configs = bytes(range(96))

    def bind(self, **kw):
        with patch("stock_bonus_bindings.validate_rom"), patch(
                "stock_bonus_bindings.stock_config", return_value=bytes(self.stock)):
            return bind_config(b"synthetic", self.configs, self.entries, 1, "red_ball", **kw)

    def test_exact_native_config_and_preserved_metadata(self):
        result = self.bind()
        self.assertEqual(len(result), len(self.configs))
        self.assertEqual(result[:32], self.configs[:32])
        self.assertEqual(result[32:57], bytes(self.stock))
        self.assertEqual(result[57:64], self.configs[57:64])
        self.assertEqual(result[64:], self.configs[64:])

    def test_invalid_music_rejected(self):
        self.stock[19] = 0x10  # Results/transition != original room BGM.
        with self.assertRaisesRegex(StockBonusError, "music/config"):
            self.bind()

    def test_bad_segment_rejected(self):
        with patch("stock_bonus_bindings.validate_rom"), patch(
                "stock_bonus_bindings.stock_config", return_value=bytes(self.stock)):
            for step in (0, 2):
                with self.assertRaisesRegex(StockBonusError, "bonus segment"):
                    bind_config(b"synthetic", self.configs, self.entries, step, "red_ball")

    def test_unrecognized_room_rejected(self):
        with self.assertRaisesRegex(StockBonusError, "Unknown"):
            bind_config(b"synthetic", self.configs, self.entries, 1, "unknown")

    def test_room_choices_are_distinct(self):
        self.assertEqual(set(ROOM_SLOTS.values()), {9, 10})


if __name__ == "__main__":
    unittest.main()
