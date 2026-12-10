"""Regression tests for the authored campaign's native layout binding."""
import json
from pathlib import Path
import unittest

from campaign_prg import pack_records
from compile_campaign import build
from pal_campaign_layout import bind_campaign_layout


class NativeLayoutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = Path(__file__).resolve().parents[1] / "design" / "blueprints"
        _, cls.catalog = build(
            [json.loads(path.read_text(encoding="utf-8")) for path in directory.glob("*.json")],
            "1-1",
        )
        cls.bindings = {
            stage: {screen: index + 1 for index, screen in enumerate(record["screens"])}
            for stage, record in cls.catalog["stages"].items()
        }

    def test_campaign_records_fit_reserved_banks(self):
        records, stages = bind_campaign_layout(self.catalog, self.bindings)
        self.assertEqual(set(stages), set(self.catalog["order"]))
        self.assertTrue(all(len(record) == 128 for record in records.values()))
        banks, placements = pack_records(records)
        self.assertEqual(set(records), set(placements))
        self.assertLessEqual(len(banks), 7)
        for stage, manifest in stages.items():
            covered = {screen for row in manifest["rows"] for screen in row["slots"]}
            self.assertEqual(covered, set(self.bindings[stage]))

    def test_missing_stage_binding_fails(self):
        bindings = dict(self.bindings)
        bindings.pop(self.catalog["entry"])
        with self.assertRaises(ValueError):
            bind_campaign_layout(self.catalog, bindings)


if __name__ == "__main__":
    unittest.main()
