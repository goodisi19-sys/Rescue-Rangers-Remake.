"""ROM-free Metro/Express geometry and stock-background contracts.

Synthetic ROM bytes are NOT evidence of PAL rendering or sprite compatibility.
"""
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from pal_metro_stock_art import compile_art, SHA, SCENES
from stage_art_manifests_1_3 import ROOT, STAGES, validate_compiled

ROM_SIZE = 16 + 8 * 16384 + 32 * 4096


class TestMetroExpressStockArt(unittest.TestCase):
    def test_synthetic_geometry_and_individual_rooms(self):
        source = bytes(ROM_SIZE)
        cases = [entry for entry in STAGES if entry[0] in ("3-1", "3-2")]
        self.assertEqual(len(cases), 2)
        for stage, filename, _ in cases:
            with self.subTest(stage=stage):
                bp = json.loads((ROOT / "design" / "blueprints" / filename).read_text())
                self.assertEqual(len(bp["screens"]), len(SCENES[stage]))
                with patch("pal_metro_stock_art.sha256",
                           return_value=SimpleNamespace(hexdigest=lambda: SHA)):
                    cart, pages, stats = compile_art(source, bp)
                guards = validate_compiled(source, bp, cart, pages, stage=stage)
                self.assertTrue(guards["original_item_metatiles_preserved"])
                self.assertEqual(guards["changed_chr_pages"], [])
                self.assertEqual(stats["new_chr"], 0)
                self.assertEqual(set(pages), {room["id"] for room in bp["screens"]})
                self.assertGreater(len(set(pages.values())), 1)
                for room in bp["screens"]:
                    with self.subTest(room=room["id"]):
                        page = pages[room["id"]]
                        for char, mid in zip("".join(room["rows"]), page):
                            if char == "#":
                                self.assertEqual(mid, 0xD3)
                            elif char == "=":
                                self.assertEqual(mid, 0xC0)
                            elif char == "~":
                                self.assertEqual(mid, 0x93)
                            else:
                                self.assertNotIn(mid, (0xC0, 0xD3, 0xD8))


if __name__ == "__main__":
    unittest.main()
