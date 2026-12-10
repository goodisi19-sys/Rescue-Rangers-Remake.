"""Campaign compilation regressions using the first two authoring maps."""
import copy
import json
from pathlib import Path
import unittest

from compile_campaign import build


class CampaignBuildTest(unittest.TestCase):
    def setUp(self):
        blueprints = Path(__file__).resolve().parents[1] / "design" / "blueprints"
        self.bakery = json.loads((blueprints / "1-1-bakery.json").read_text(encoding="utf-8"))
        self.cellar = json.loads((blueprints / "1-2-cellar.json").read_text(encoding="utf-8"))

    def test_incomplete_build_is_explicit(self):
        with self.assertRaisesRegex(ValueError, "Missing next level: 2-1"):
            build([self.bakery, self.cellar], "1-1")
        _, catalog = build([self.bakery, self.cellar], "1-1", allow_incomplete=True)
        self.assertEqual(catalog["unresolvedNext"], "2-1")

    def test_closed_route_is_deterministic(self):
        self.cellar["exitTo"] = None
        sources = [self.bakery, self.cellar]
        banks, catalog = build(sources, "1-1")
        self.assertEqual((banks, catalog), build(reversed(sources), "1-1"))
        self.assertEqual(catalog["order"], ["1-1", "1-2"])
        self.assertIsNone(catalog["unresolvedNext"])

    def test_rejects_bad_routes(self):
        self.cellar["exitTo"] = "1-1"
        with self.assertRaisesRegex(ValueError, "route cycles"):
            build([self.bakery, self.cellar], "1-1")
        with self.assertRaisesRegex(ValueError, "duplicate stage"):
            build([self.bakery, copy.deepcopy(self.bakery)], "1-1")

    def test_object_assignments_are_checked(self):
        self.cellar["exitTo"] = None
        self.bakery["assignments"] = {"objects": {"S01": [{"x": 5, "y": 12, "id": "crate"}]}}
        _, catalog = build([self.bakery, self.cellar], "1-1")
        self.assertEqual(catalog["stages"]["1-1"]["assignments"], self.bakery["assignments"])
        self.bakery["assignments"]["objects"]["S01"].append({"x": 5, "y": 12, "id": "other"})
        with self.assertRaisesRegex(ValueError, "invalid or repeated object"):
            build([self.bakery, self.cellar], "1-1")


if __name__ == "__main__":
    unittest.main()
