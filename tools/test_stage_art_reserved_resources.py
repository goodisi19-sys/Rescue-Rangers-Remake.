"""ROM-dependent static resource guard; not an active actor compatibility test."""
import importlib
import json
import os
from pathlib import Path
import unittest
from stage_art_manifests import MODULES
from verify_pal_native_prizes import stock_prize_tile_ids

@unittest.skipUnless(os.environ.get("PAL_ROM"), "Private PAL ROM required")
class ReservedResources(unittest.TestCase):
    def test_six_recipes(self):
        source = Path(os.environ["PAL_ROM"]).read_bytes()
        root = Path(__file__).resolve().parents[1]
        for stage, module in MODULES.items():
            with self.subTest(stage=stage):
                blueprint = json.loads(next((root / "design/blueprints").glob(stage+"-*.json")).read_text())
                cart, pages, _ = importlib.import_module(module).compile_art(source, blueprint)
                self.assertEqual(cart[16+0x20000:], source[16+0x20000:])
                self.assertEqual(cart[0xc010:0xc410], source[0xc010:0xc410])
                self.assertFalse(any(v >= 0xf0 or v == 0xcf for page in pages.values() for v in page))
        self.assertEqual(len(stock_prize_tile_ids(source)), 21)

if __name__ == "__main__":
    unittest.main()
