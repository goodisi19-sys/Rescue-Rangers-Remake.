"""Regression cases for native bindings across PAL route coordinates."""

import json
from pathlib import Path
import unittest

from pal_level_mechanics import encode_route


TEST_BLUEPRINT = Path(__file__).resolve().parents[1] / "design" / "blueprints" / "1-1-bakery.json"
DEFAULTS = {"b": ["prizes", 4], "e": ["objects", 39], "*": ["prizes", 3]}
SLOTS = {"S01": (4, 2, 0), "S02": (5, 2, 1)}


class RouteMechanicsTest(unittest.TestCase):
    def setUp(self):
        self.blueprint = json.loads(TEST_BLUEPRINT.read_text(encoding="utf-8"))

    def test_separate_layout_and_prize_coordinates(self):
        result = encode_route(self.blueprint, SLOTS, DEFAULTS, {})
        screens = {screen["id"]: screen for screen in self.blueprint["screens"]}
        enemies = sum(row.count("e") for row in screens["S01"]["rows"]) + \
            sum(row.count("e") for row in screens["S02"]["rows"])
        prizes = sum(row.count("b") + row.count("*")
                     for screen in ("S01", "S02") for row in screens[screen]["rows"])
        self.assertEqual(len(result["objects"]), enemies)
        for x, y, _ in result["objects"]:
            self.assertIn((x >> 4, y >> 4), {(4, 2), (5, 2)})
        self.assertEqual(len(result["prizes"]), prizes)
        self.assertTrue(all(row[0] >> 4 in (0, 1) for row in result["prizes"]))

    def test_named_binding_overrides_marker(self):
        screen = next(screen for screen in self.blueprint["screens"] if screen["id"] == "S02")
        positions = [(x, y) for y, row in enumerate(screen["rows"])
                     for x, tile in enumerate(row) if tile == "e"]
        x, y = positions[0]
        self.blueprint["assignments"]["objects"] = {"S02": [{"x": x, "y": y, "id": "test-enemy"}]}
        with self.assertRaisesRegex(ValueError, "unbound variant"):
            encode_route(self.blueprint, SLOTS, DEFAULTS, {})
        result = encode_route(self.blueprint, SLOTS, DEFAULTS, {"test-enemy": ["objects", 40]})
        self.assertEqual(len(result["objects"]), len(positions))
        self.assertIn((16 * 5 + x, 16 * 2 + y, 40), result["objects"])
        self.assertEqual(sum(1 for row in result["objects"] if row[2] == 40), 1)

    def test_repeated_layout_rejected_even_without_objects(self):
        with self.assertRaisesRegex(ValueError, "repeated layout"):
            encode_route(self.blueprint, {"S01": (0, 2, 0), "S02": (0, 2, 1)}, DEFAULTS, {})


if __name__ == "__main__":
    unittest.main()
