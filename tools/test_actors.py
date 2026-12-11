#!/usr/bin/env python3
"""Regression tests for the actor, mechanism and boss runtime."""
import unittest

import actor_pack
import sim_actors


class ActorPackTest(unittest.TestCase):
    def test_self_test(self):
        actor_pack.self_test()
        self.assertTrue(True)


class ActorRuntimeTest(unittest.TestCase):
    def test_mechanisms(self):
        result = sim_actors.run_mechanism_tests()
        self.assertEqual(set(result), {
            "steam_valve", "moving_platform", "rising_water", "conveyor",
            "press", "electric_trap", "gear", "magnetic_crane", "wind_gust",
        })

    def test_boss_fights(self):
        for boss, name, hp in (("mole", "mole", 5), ("mepps", "mepps", 5),
                               ("robo_cat", "robo_cat", 7), ("fat_cat", "fat_cat", 8)):
            result = sim_actors.run_boss_tests(boss, name, hp)
            self.assertTrue(result["exit_open"])
            self.assertGreaterEqual(result["hits"], hp)
            self.assertEqual(result["boss_hit_sfx"] + result["simultaneous_player_hit"], result["hits"])

    def test_no_music_in_ordinary_mechanism_segment(self):
        sim = sim_actors.Harness(sim_actors.config([
            sim_actors.mechanism("conveyor", [0, 2])]))
        for _ in range(120):
            sim.frame()
        self.assertEqual(sim.machine.bus.ram[0x0750], 0)

    def test_player_damage_and_death(self):
        result = sim_actors.run_player_tests()
        self.assertTrue(result["death"])
        self.assertEqual(result["damage_sfx_calls"], result["hits"])

    def test_boss_exit_gate(self):
        self.assertEqual(sim_actors.run_boss_exit_gate_test(),
                         {"closed": True, "opened": True})


if __name__ == "__main__":
    unittest.main(verbosity=2)
