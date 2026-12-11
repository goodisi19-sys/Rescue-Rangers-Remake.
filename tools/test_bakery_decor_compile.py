import json
import unittest
from pathlib import Path
from bakery_decor_compile import compile_overlay

ROOT = Path(__file__).resolve().parents[1]

class BakeryDecorTest(unittest.TestCase):
    def setUp(self):
        self.blueprint = json.loads((ROOT / "design/blueprints/1-1-bakery.json").read_text())
        self.decor = json.loads((ROOT / "design/bakery_background_layout.json").read_text())
        self.bindings = {}
        for items in self.decor["screens"].values():
            for item in items:
                w, h = item["w"], item["h"]
                self.bindings.setdefault(item["motif"], {"variants": {}})["variants"][f"{w}x{h}"] = {
                    "collision": "verified_empty", "tiles": [[147]*w for _ in range(h)]}
    def test_all_screens_and_protected_cells(self):
        result = compile_overlay(self.blueprint, self.decor, self.bindings)
        self.assertEqual(len(result), 10)
        for screen in self.blueprint["screens"]:
            overlay = result[screen["id"]]
            self.assertEqual(len(overlay), 240)
            self.assertTrue(any(v is not None for v in overlay))
            for i, cell in enumerate("".join(screen["rows"])):
                if cell != ".":
                    self.assertIsNone(overlay[i])
    def test_unverified_binding_rejected(self):
        self.bindings["window"]["variants"]["4x4"]["collision"] = "unknown"
        with self.assertRaises(ValueError):
            compile_overlay(self.blueprint, self.decor, self.bindings)
    def test_out_of_bounds_rejected(self):
        self.decor["screens"]["S01"][0]["x"] = 15
        with self.assertRaises(ValueError):
            compile_overlay(self.blueprint, self.decor, self.bindings)

if __name__ == "__main__":
    unittest.main()
