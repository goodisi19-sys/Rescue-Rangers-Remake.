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

    def test_mechanism_audio_edges(self):
        cases = (("steam_valve",[64,24,32],0x24,0,180),
                 ("moving_platform",[0,1,31],0x32,0,180),
                 ("rising_water",[200,1],0x24,120,190),
                 ("conveyor",[0,2],0x32,136,192),
                 ("press",[64,24],0x2d,0,180),
                 ("electric_trap",[64,24],0x32,0,180),
                 ("gear",[1,31],0x2d,0,180),
                 ("magnetic_crane",[1,31],0x32,0,180),
                 ("wind_gust",[64,32,1],0x24,0,180))
        for name, params, cue, x, y in cases:
            with self.subTest(mechanism=name):
                sim = sim_actors.Harness(sim_actors.config([sim_actors.mechanism(name,params)]))
                events=[]
                ram=sim.machine.bus.ram
                for frame in range(128):
                    # No player damage: test the mechanism path independently.
                    sim.machine.bus.write(sim_actors.ACT["iframe"],90)
                    before=ram[0x0752]
                    sim.frame(player_x=x,player_y=y)
                    if ram[0x0752]!=before:
                        self.assertEqual(ram[0x0752], before+1)
                        self.assertEqual(ram[0x0753],cue)
                        events.append(frame)
                self.assertTrue(events, name)
                self.assertTrue(all(b-a>=12 for a,b in zip(events,events[1:])), name)
                self.assertEqual(ram[0x0750],0)

    def test_boss_initial_position_uses_current_screen_row(self):
        boss = {"boss": "mole", "hp": 5, "row": 1, "cell": [8, 12],
                "phases": [{"attack": "emerge", "duration": 40,
                            "vulnerable": 20, "telegraph": 10}]}
        sim = sim_actors.Harness(sim_actors.config([], boss), screen_row=1)
        # S_ROW is initially zero even though the newly entered arena is row 1.
        state = sim.frame()
        self.assertEqual(state["row"], 1)
        self.assertEqual((state["boss_base_x"], state["boss_base_y"]), (136, 200))

    def test_platform_carry_only_when_actually_riding(self):
        for name, params, axis in (("moving_platform", [0, 1, 31], "force_x"),
                                   ("moving_platform", [1, 1, 31], "force_y"),
                                   ("magnetic_crane", [1, 31], "force_y")):
            with self.subTest(mechanism=name, params=params):
                moving = sim_actors.Harness(sim_actors.config([
                    sim_actors.mechanism(name, params, cell=(8, 12))]))
                far = sim_actors.Harness(sim_actors.config([
                    sim_actors.mechanism(name, params, cell=(8, 12))]))
                carried = set()
                for _ in range(70):
                    # Use the last frame's platform height as rider contact.
                    snapshot = moving.state()
                    sdict = dict(zip(sim_actors.ACT, snapshot))
                    surface = next((r for r in sdict["rects"] if r[2] == 2), None)
                    y = surface[1] if surface else 200
                    state = moving.frame(player_x=144, player_y=y)
                    carried.add(state[axis])
                    outside = far.frame(player_x=24, player_y=y)
                    self.assertEqual(outside["force_x"], 0)
                    self.assertEqual(outside["force_y"], 0)
                self.assertTrue(any(value for value in carried), (name, carried))

    def test_actor_pool_high_offset_and_page_crossing(self):
        for offset in (252, 276, 396):
            with self.subTest(offset=offset):
                sim = sim_actors.Harness(sim_actors.config([
                    sim_actors.mechanism("conveyor", [0, 2])]))
                # Rebuild synthetic ROM with the record at a later pool offset.
                rom = bytearray(sim.rom)
                base = 16 + sim_actors.ENGINE_BANK * 0x4000
                table = base + sim_actors.ACT_TABLE - 0x8000
                pool = base + sim_actors.ACT_POOL - 0x8000
                record = bytes(rom[pool:pool + 12])
                rom[pool:pool + 12] = bytes(12)
                rom[pool + offset:pool + offset + 12] = record
                rom[table:table + 2] = offset.to_bytes(2, "little")
                sim.machine = sim_actors.Machine(bytes(rom))
                state = sim.frame(player_x=144, player_y=200)
                self.assertEqual(state["force_x"], 2)
                self.assertEqual(state["rects"], [(136, 200, 2, 1)])

    def test_water_does_not_reset_at_frame_256(self):
        sim = sim_actors.Harness(sim_actors.config([
            sim_actors.mechanism("rising_water", [208, 2])]))
        levels = [sim.frame(player_x=144, player_y=230)["water"]
                  for _ in range(1100)]
        self.assertTrue(all(a >= b for a, b in zip(levels, levels[1:])))
        self.assertEqual(levels[-1], 0)

    def test_wind_period_across_frame_byte_wrap(self):
        sim = sim_actors.Harness(sim_actors.config([
            sim_actors.mechanism("wind_gust", [90, 25, 0])]))
        for frame in range(1, 601):
            state = sim.frame(player_x=144, player_y=180)
            self.assertEqual(bool(state["force_x"]), frame % 90 >= 65, frame)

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
