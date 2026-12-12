#!/usr/bin/env python3
"""ROM-anchored native stock actors: validates compatibility, no bundled ROM."""
import copy
import json
import os
from pathlib import Path
import unittest
from stock_actor_bindings import PROFILE, audit, bind_stage, blueprint_for_stage


class StockBindingsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rom_path = os.environ.get("PAL_ROM")
        if not rom_path:
            raise unittest.SkipTest("Set PAL_ROM to the private user-owned cartridge")
        cls.rom = Path(rom_path).read_bytes()
        cls.profile = json.loads(PROFILE.read_text(encoding="utf-8"))

    def test_twelve_bank_anchored_profiles(self):
        found = audit(self.profile, self.rom)
        self.assertEqual(len(found), 12)
        self.assertTrue(all(len(item["native_enemy_ids"]) >= 2 for item in found.values()))

    def test_wrong_area_actor_rejected(self):
        profile = copy.deepcopy(self.profile)
        profile["stages"]["1-1"]["native_enemy_ids"] = [0x25, 0x2d]
        with self.assertRaisesRegex(ValueError, "foreign bank"):
            audit(profile, self.rom)

    def test_exit_actor_never_in_enemy_pool(self):
        profile = copy.deepcopy(self.profile)
        profile["stages"]["1-1"]["native_enemy_ids"] = [0x25, 33]
        with self.assertRaises(ValueError):
            audit(profile, self.rom)

    def test_native_prefix_rows_and_bonus_gate(self):
        bp = blueprint_for_stage("1-1")
        slots = {"S01": (0, 2, 0), "S02": (1, 2, 1)}
        with self.assertRaisesRegex(ValueError, "opt-in"):
            bind_stage("1-1", bp, slots, self.profile, self.rom)
        result = bind_stage("1-1", bp, slots, self.profile, self.rom,
                            allow_candidate_bonus=True)
        self.assertEqual({r[2] for r in result["objects"]}, {0x25, 0x27})
        self.assertIn((0x15, 0x2C), [(r[0], r[1]) for r in result["objects"]])
        self.assertEqual(len(result["prizes"]), sum(
            row.count("b") + row.count("*") for sc in bp["screens"][:2]
            for row in sc["rows"]))
        self.assertTrue(result["candidate_bonus_unverified"])
        self.assertEqual(result["native_crate_types"], [4, 5])
        self.assertNotIn("objects", bp.get("assignments", {}))

    def test_all_twelve_streams_compile_with_explicit_runtime_slots(self):
        for stage in self.profile["stages"]:
            with self.subTest(stage=stage):
                bp = blueprint_for_stage(stage)
                slots = {screen["id"]: (i % 8, i // 8, i)
                         for i, screen in enumerate(bp["screens"])}
                result = bind_stage(stage, bp, slots, self.profile, self.rom,
                                    allow_candidate_bonus=True)
                enemy_count = sum(row.count("e") for screen in bp["screens"]
                                  for row in screen["rows"])
                prize_count = sum(row.count("b") + row.count("*") for screen in bp["screens"]
                                  for row in screen["rows"])
                self.assertEqual(len(result["objects"]), enemy_count)
                self.assertEqual(len(result["prizes"]), prize_count)
                self.assertTrue(set(r[2] for r in result["objects"]) <=
                                set(self.profile["stages"][stage]["native_enemy_ids"]))
                self.assertNotIn(33, (r[2] for r in result["objects"]))

    def test_no_slots_no_implicit_memory_allocation(self):
        with self.assertRaisesRegex(ValueError, "Runtime owner"):
            bind_stage("1-2", blueprint_for_stage("1-2"), {}, self.profile, self.rom)


if __name__ == "__main__":
    unittest.main()
