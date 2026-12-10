"""Regression tests for the authored campaign's native layout binding."""
import json
from pathlib import Path
import unittest

from campaign_prg import pack_records
from compile_campaign import build
from pal_campaign_layout import bind_campaign_layout
from pal_segment_routes import resolve_segments
from pal_segment_table import encode_routes, decode_routes


class NativeLayoutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = Path(__file__).resolve().parents[1] / "design" / "blueprints"
        cls.blueprints = [json.loads(path.read_text(encoding="utf-8")) for path in directory.glob("*.json")]
        _, cls.catalog = build(cls.blueprints, "1-1")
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

    def test_campaign_build_packs_layouts_with_authoring_records(self):
        banks, catalog = build(self.blueprints, "1-1", native_screen_ids=self.bindings)
        records, layouts = bind_campaign_layout(self.catalog, self.bindings)
        route_id = catalog["segmentRoutes"]["record"]
        routes = resolve_segments(catalog["order"], layouts)
        records[route_id] = encode_routes(routes)
        self.assertEqual(len(decode_routes(records[route_id])),
                         sum(len(route["edges"]) for route in routes))
        self.assertEqual(set(catalog["records"]), self.catalog["records"].keys() | records.keys())
        self.assertEqual(
            {stage: data["nativeLayout"] for stage, data in catalog["stages"].items()},
            layouts,
        )
        for record_id, data in records.items():
            slot = catalog["records"][record_id]
            start = slot["offset"]
            self.assertEqual(banks[slot["bank"]][start:start + slot["size"]], data)


if __name__ == "__main__":
    unittest.main()
