#!/usr/bin/env python3
"""Regression tests for the Russian dialogue runtime and its memory map."""
import unittest

import campaign_memory
import dialogue_assets
import dialogue_story
import sim_dialogue


class DialogueDataTest(unittest.TestCase):
    def test_memory_map(self):
        campaign_memory.self_test()
        self.assertTrue(True)

    def test_assets_fit(self):
        dialogue_assets.self_test()
        self.assertTrue(True)

    def test_story_bindings(self):
        dialogue_story.self_test()
        self.assertTrue(True)


class DialogueRuntimeTest(unittest.TestCase):
    def test_full_story_flow(self):
        harness = sim_dialogue.Harness()
        self.assertEqual(sim_dialogue.test_intro_and_render(harness)["scene"], "intro")
        self.assertEqual(
            sim_dialogue.test_stage_entry_and_one_shot(harness)["scene"], "bakery_trail")
        exit_scene = sim_dialogue.test_exit_scene_and_transition(harness)
        self.assertEqual(exit_scene["scene"], "cellar_exit")
        self.assertEqual(exit_scene["target"], 7)
        rescue = sim_dialogue.test_mepps_rescue(harness)
        self.assertTrue(rescue["flags"] & 4, "Zipper must be free after the rescue")
        self.assertEqual(sim_dialogue.test_finale_gate(harness)["scene"], "finale")
        self.assertTrue(sim_dialogue.test_pause_and_bounds(harness)["pause"])

    def test_scene_music_lifecycle(self):
        harness = sim_dialogue.Harness()
        ram = harness.ram
        ram[0xB6] = 3
        self.assertTrue(harness.frame(0))
        self.assertEqual((ram[0x0750], ram[0xB6]), (1, 0x0F))
        for _ in range(25):
            harness.frame(0)
        self.assertEqual(ram[0x0750], 1)
        harness.run_to_completion()
        self.assertEqual((ram[0x0750], ram[0xB6]), (2, 3))
        sim_dialogue.test_stage_entry_and_one_shot(harness)
        self.assertEqual((ram[0x0750], ram[0xB6]), (2, 3))
        sim_dialogue.test_mepps_rescue(harness)
        self.assertEqual((ram[0x0750], ram[0xB6]), (3, 0x17))
        sim_dialogue.test_finale_gate(harness)
        self.assertEqual((ram[0x0750], ram[0xB6]), (4, 0x18))

    def test_dialogue_confirmation_one_shot(self):
        harness = sim_dialogue.Harness()
        ram = harness.ram
        ram[0xB6] = 3
        self.assertTrue(harness.frame(0))
        for _ in range(25):
            harness.frame(0)
        self.assertEqual(ram[0x0752],0)
        harness.frame(1)
        self.assertEqual((ram[0x0752],ram[0x0753]),(1,0x32))
        for _ in range(30):
            harness.frame(1)
        self.assertEqual(ram[0x0752],1)
        harness.frame(0)
        harness.frame(1)
        self.assertEqual(ram[0x0752],2)
        self.assertEqual(ram[0xB6],0x0F)

    def test_fx_tick_pause_preserves_state(self):
        harness = sim_dialogue.Harness()
        result = sim_dialogue.test_fx_tick_pause(harness)
        self.assertTrue(result["paused"])
        self.assertTrue(result["registers"])
        self.assertEqual(result["bank"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
