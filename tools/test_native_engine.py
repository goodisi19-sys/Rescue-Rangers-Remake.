#!/usr/bin/env python3
"""Regression tests for the native campaign engine toolchain.

Covers the 6502 assembler, the campaign packer, engine placement, the guarded
private installer and the synthetic end-to-end campaign execution.  No
commercial ROM is used.
"""
import json
import unittest
from pathlib import Path

import asm6502
import build_engine
import engine_pack
import native_campaign_build
import sim_engine

ROOT = Path(__file__).resolve().parents[1]


class AssemblerTest(unittest.TestCase):
    def test_self_test(self):
        asm6502.self_test()
        self.assertTrue(True)


class PackerTest(unittest.TestCase):
    def test_self_test(self):
        engine_pack.self_test()
        self.assertTrue(True)


class PlacementTest(unittest.TestCase):
    def test_engine_fits_fixed_and_bank_windows(self):
        campaign = {"total": 46, "stages": [{"stage": f"1-{i}"} for i in range(12)]}
        result = build_engine.build(campaign, ROOT)
        manifest = result["manifest"]
        self.assertLessEqual(manifest["fixedCode"]["end"], 0xFFFA)
        self.assertGreaterEqual(manifest["fixedCode"]["end"], manifest["fixedCode"]["origin"])
        self.assertGreaterEqual(manifest["bankCode"]["origin"], 0xA000)
        self.assertLess(manifest["bankCode"]["origin"] + manifest["bankCode"]["size"], 0xC000)


class SegmentRouteTest(unittest.TestCase):
    def test_shared_route_table_matches_packed_segments(self):
        from pal_segment_routes import resolve_segments
        from pal_segment_table import decode_routes, encode_routes
        catalog, layouts, bindings, bundles = sim_engine.load_campaign()
        image = sim_engine.build_campaign_image(catalog, layouts, bindings, bundles, dialogue=False)
        routes = resolve_segments(catalog["order"], layouts)
        decoded = decode_routes(encode_routes(routes))
        self.assertEqual(len(decoded), 34)
        by_stage = {}
        for segment in image["segments"]:
            by_stage.setdefault(segment["stage"], []).append(segment)
        door_edges = 0
        for route in routes:
            segments = by_stage[route["stage"]]
            for edge in route["edges"]:
                if edge["kind"] not in {"door", "return"}:
                    continue
                door_edges += 1
                targets = [s for s in segments if edge["target"] in s["screens"]]
                self.assertTrue(targets, edge)
        self.assertEqual(door_edges, 24)
        bonus = [s for s in image["segments"] if s["kind"] == "bonus"]
        self.assertEqual(len(bonus), 12)
        self.assertEqual([stage["checkpoint"] for stage in image["stages"]],
                         [stage["first"] for stage in image["stages"]])
        config = image["configs"][:32]
        self.assertEqual(config[13:15], config[15:17])
        pointer = int.from_bytes(config[13:15], "little")
        self.assertEqual(image["banks"][11][pointer - 0x8000], 0xFF)


class SimulationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        catalog, layouts, bindings, bundles = sim_engine.load_campaign()
        cls.image = sim_engine.build_campaign_image(catalog, layouts, bindings, bundles, dialogue=False)
        cls.engine = build_engine.build(
            {"total": cls.image["total"], "stages": cls.image["stages"]}, ROOT)

    def test_stock_music_bytes(self):
        import stock_music
        blueprints = [json.loads(path.read_text(encoding="utf-8"))
                      for path in sorted((ROOT / "design/blueprints").glob("*.json"))]
        music = stock_music.resolve(blueprints)
        for stage in self.image["stages"]:
            first = stage["first"]
            self.assertEqual(self.image["configs"][first * 32 + 19], music[stage["stage"]],
                             stage["stage"])

    def test_main_route_skips_bonus_rooms(self):
        result = sim_engine.verify(self.image, self.engine, 0)
        self.assertGreater(result["steps"], 15)
        self.assertEqual(result["bonus_rooms"], 0)

    def test_door_route_visits_every_bonus_room(self):
        result = sim_engine.verify(self.image, self.engine, 1)
        self.assertEqual(result["bonus_rooms"], 12)
        self.assertEqual(result["steps"], self.image["total"])
        self.assertGreater(result["steps"], sim_engine.verify(self.image, self.engine, 0)["steps"])


class InstallerTest(unittest.TestCase):
    def test_guarded_install(self):
        native_campaign_build.self_test()
        self.assertTrue(True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
