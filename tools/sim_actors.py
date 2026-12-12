#!/usr/bin/env python3
"""Execute the actor, mechanism and boss runtime on a synthetic cartridge.

The harness assembles the same ``engine/campaign.s`` + ``engine/actors.s`` used
by the campaign, builds a one-stage engine bank with a generated actor table and
calls ``eng_actors_update`` frame by frame from a fixed-bank service stub.  It
then observes the published state block: HP, hit flags, rects, forces, water
level, boss phases and the exit latch.

This is synthetic engine verification; it does not prove native collision,
sprite allocation or the original boss behaviour on the PAL cartridge.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from actor_pack import (ACT_BOSS, ACT_POOL, ACT_ROWS, ACT_TABLE, ACTOR_RECORD,
                        build as build_actors)
from asm6502 import assemble
from build_engine import FIXED_BASE, constants
from campaign_memory import ACTOR_STATE as ACT_STATE, WRAM_BASE
from engine_pack import CODE_BASE, ENGINE_BANK, TABLE_BASE
from nes_cpu import Machine
from sim_engine import HEADER

ROOT = Path(__file__).resolve().parents[1]
ACT = {
    "magic": ACT_STATE,
    "frame": ACT_STATE + 2,
    "hp": ACT_STATE + 4,
    "iframe": ACT_STATE + 5,
    "hit": ACT_STATE + 6,
    "effect": ACT_STATE + 7,
    "boss_hp": ACT_STATE + 8,
    "boss_phase": ACT_STATE + 9,
    "boss_timer": ACT_STATE + 10,
    "boss_state": ACT_STATE + 11,
    "boss_flags": ACT_STATE + 12,
    "exit": ACT_STATE + 13,
    "ammo": ACT_STATE + 14,
    "input": ACT_STATE + 16,
    "force_x": ACT_STATE + 17,
    "force_y": ACT_STATE + 18,
    "count": ACT_STATE + 19,
    "rects": ACT_STATE + 20,
    "water": ACT_STATE + 50,
    "boss_x": ACT_STATE + 51,
    "boss_y": ACT_STATE + 52,
    "boss_base_x": ACT_STATE + 55,
    "boss_base_y": ACT_STATE + 56,
    "row": ACT_STATE + 58,
}
SERVICE = 0x0700
ROM_SIZE = 16


class ActorSimError(RuntimeError):
    """Raised when an actor scenario does not behave as specified."""


def _bank_offset(bank):
    return 16 + bank * 0x4000


def build_rom(actor_config, screen_row=0):
    """Return (rom, manifest) for one synthetic stage at step 0, row 0."""
    campaign = {"total": 1, "stages": [{"stage": "1-1", "first": 0, "count": 1,
                                        "checkpoint": 0, "boss": 0, "music": 0}]}
    prefix = constants(campaign)
    source = ((ROOT / "engine/campaign.s").read_text(encoding="utf-8") + "\n"
              + (ROOT / "engine/actors.s").read_text(encoding="utf-8"))
    try:
        code = assemble(prefix + source, CODE_BASE)
    except Exception as error:  # noqa: BLE001 - surface assembler context
        raise ActorSimError(f"actor assembly: {error}") from error
    order = ["1-1"]
    tables, actor_manifest = build_actors(order, actor_config)
    banks = [bytearray(b"\xff" * 0x4000) for _ in range(ROM_SIZE)]
    engine = bytearray(b"\xff" * 0x4000)
    # stage table: first, count, checkpoint, boss step, flags, music, next
    engine[0x0000:0x0008] = bytes((0, 1, 0, 0, 0, 0, 0, 0))
    # boss-exit trigger for step 0: kind 4, threshold 248, target 255, camera 0
    engine[0x8100 - 0x8000] = 4
    engine[0x8300 - 0x8000] = 248
    engine[0x8400 - 0x8000] = 255
    engine[0x8500 - 0x8000] = 0
    engine[TABLE_BASE["screen"] - 0x8000:ACT_TABLE - 0x8000] = b"\x00" * (
        ACT_TABLE - TABLE_BASE["screen"])
    engine[ACT_TABLE - 0x8000:ACT_ROWS - 0x8000] = tables["pool"]
    engine[ACT_ROWS - 0x8000:ACT_ROWS - 0x8000 + 1] = bytes((screen_row,))
    engine[ACT_BOSS - 0x8000:0xA000 - 0x8000] = tables["boss"]
    engine[CODE_BASE - 0x8000:CODE_BASE - 0x8000 + len(code.data)] = code.data
    banks[ENGINE_BANK] = engine
    # fixed bank 15: mapper routine, service stub, vectors
    fixed = bytearray(0xFF for _ in range(0x4000))
    mapper = assemble("""
        .org $C2C5
        sta $26
        sta $E000
        lsr a
        sta $E000
        lsr a
        sta $E000
        lsr a
        sta $E000
        lsr a
        sta $E000
        rts
    """, 0xC2C5)
    fixed[0x2C5:0x2C5 + len(mapper.data)] = mapper.data
    sound = assemble(".org $CE20\n inc $0750\n sta $0751\n rts\n", 0xCE20)
    fixed[0x0E20:0x0E20 + len(sound.data)] = sound.data
    sfx = assemble(".org $CE31\nsfx_stub:\n inc $0752\n sta $0753\n cmp #$25\n bne .done\n inc $0754\n.done:\n rts\n", 0xCE31)
    fixed[0x0E31:0x0E31 + len(sfx.data)] = sfx.data
    stub = assemble(f"""
        .org $C000
stub:
        lda #13
        jsr $C2C5
        jsr ${code.symbols['eng_actors_update']:04X}
        lda $0701
        beq .no_tick
        jsr ${code.symbols['eng_tick']:04X}
        sta $0702
        php
        pla
        sta $0703
.no_tick:
        lda #0
        jsr $C2C5
        inc ${SERVICE:04X}
        jmp $C000
    """, 0xC000)
    fixed[0:len(stub.data)] = stub.data
    vectors = bytes.fromhex("00c0 00c0 00c0")
    fixed[0x3FFA:0x4000] = vectors
    banks[15] = fixed
    rom = HEADER + b"".join(bytes(bank) for bank in banks)
    return rom, actor_manifest


class Harness:
    def __init__(self, actor_config, screen_row=0):
        self.rom, self.manifest = build_rom(actor_config, screen_row=screen_row)
        self.machine = Machine(self.rom)
        self.machine.bus.ram[0x73] = 0      # step
        self.machine.bus.ram[0x72] = 0      # area

    def tick(self, player_x=255, player_y=200, camera=0, exit_open=0):
        ram = self.machine.bus.ram
        ram[0x0701] = 1
        ram[0x0702] = 0
        ram[0x0703] = 0
        ram[0x0013] = camera
        self.machine.bus.write(ACT["exit"], exit_open)
        self.frame(player_x=player_x, player_y=player_y)
        ram[0x0701] = 0
        return ram[0x0702], ram[0x0703] & 1

    def frame(self, player_x=120, player_y=200, hit=0):
        ram = self.machine.bus.ram
        ram[0x00C0] = player_x & 0xFF
        ram[0x00C2] = player_y & 0xFF
        self.machine.bus.write(ACT["input"], hit)
        ram[SERVICE] = 0
        limit = 200_000
        for _ in range(limit):
            self.machine.cpu.step()
            if ram[SERVICE]:
                return dict(zip(ACT, self.state()))
        raise ActorSimError("actor frame did not complete")

    def state(self):
        wram = self.machine.bus.prg_ram
        values = []
        for name, address in ACT.items():
            offset = address - WRAM_BASE
            if name == "rects":
                count = wram[ACT["count"] - WRAM_BASE]
                rects = [tuple(wram[offset + index * 4:offset + index * 4 + 4])
                         for index in range(min(count, 4))]
                values.append(rects)
            else:
                values.append(wram[offset])
        return values


def mechanism(behavior, params, cell=(8, 12), row=0):
    return {"type": "mechanism", "behavior": behavior, "row": row,
            "cell": list(cell), "params": params}


def config(actors=(), boss=None):
    body = {"schema": 1, "stages": {"1-1": list(actors)}, "bosses": {}}
    if boss:
        body["bosses"]["1-1"] = boss
    return body


def assert_rect(state, kind, label):
    rects = state["rects"]
    if not any(rect[2] == kind for rect in rects):
        raise ActorSimError(f"{label}: no rect of type {kind} in {rects}")


def run_mechanism_tests():
    results = {}

    # steam valve: warning, then an open vent that damages the player
    sim = Harness(config([mechanism("steam_valve", [64, 24, 32], cell=(8, 10))]))
    warning = hazard = False
    hp = None
    for frame in range(80):
        state = sim.frame(player_x=8 * 16 + 8, player_y=10 * 16 + 8)
        if state["effect"] & 1:
            warning = True
        if any(rect[2] == 3 for rect in state["rects"]):
            hazard = True
        hp = state["hp"]
    if not warning or not hazard or hp >= 3:
        raise ActorSimError(f"steam valve: warning={warning} hazard={hazard} hp={hp}")
    results["steam_valve"] = {"hp": hp, "warning": True, "hazard": True}

    # moving platform: a platform rect whose position changes
    sim = Harness(config([mechanism("moving_platform", [0, 1, 31], cell=(8, 10))]))
    positions = set()
    for _ in range(16):
        state = sim.frame()
        assert_rect(state, 2, "moving_platform")
        positions.add(next(rect[0] for rect in state["rects"] if rect[2] == 2))
    if len(positions) < 3:
        raise ActorSimError(f"moving platform did not move: {sorted(positions)}")
    results["moving_platform"] = {"positions": sorted(positions)}

    # rising water: level descends and damages a player below it
    sim = Harness(config([mechanism("rising_water", [200, 1], cell=(8, 12))]))
    levels = []
    damage = False
    for _ in range(40):
        state = sim.frame(player_x=120, player_y=200)
        levels.append(state["water"])
        damage = damage or bool(state["hit"] & 1)
    if levels[-1] >= levels[0] or not damage:
        raise ActorSimError(f"rising water: levels={levels[:3]}..{levels[-3:]} hit={damage}")
    results["rising_water"] = {"start": levels[0], "end": levels[-1]}

    # conveyor: forward force while standing on the belt
    sim = Harness(config([mechanism("conveyor", [0, 2], cell=(8, 12))]))
    state = sim.frame(player_x=8 * 16 + 8, player_y=12 * 16 + 6)
    if state["force_x"] != 2:
        raise ActorSimError(f"conveyor force {state['force_x']}")
    results["conveyor"] = {"force_x": state["force_x"]}

    # press: closed crusher is a hazard and damages
    sim = Harness(config([mechanism("press", [64, 24], cell=(8, 12))]))
    hazard = damage = False
    for _ in range(80):
        state = sim.frame(player_x=8 * 16 + 8, player_y=12 * 16)
        hazard = hazard or any(rect[2] == 3 for rect in state["rects"])
        damage = damage or bool(state["hit"] & 1)
    if not hazard or not damage:
        raise ActorSimError(f"press: hazard={hazard} damage={damage}")
    results["press"] = {"hazard": True, "damage": True}

    # electric trap: on window damages
    sim = Harness(config([mechanism("electric_trap", [64, 24], cell=(8, 12))]))
    hazard = damage = False
    for _ in range(80):
        state = sim.frame(player_x=8 * 16 + 8, player_y=12 * 16)
        hazard = hazard or any(rect[2] == 3 for rect in state["rects"])
        damage = damage or bool(state["hit"] & 1)
    if not hazard or not damage:
        raise ActorSimError(f"electric trap: hazard={hazard} damage={damage}")
    results["electric_trap"] = {"hazard": True, "damage": True}

    # gear: hazard position moves
    sim = Harness(config([mechanism("gear", [1, 31], cell=(8, 12))]))
    xs = set()
    for _ in range(10):
        state = sim.frame()
        xs.add(next(rect[0] for rect in state["rects"] if rect[2] == 3))
    if len(xs) < 3:
        raise ActorSimError(f"gear did not move: {sorted(xs)}")
    results["gear"] = {"positions": sorted(xs)}

    # magnetic crane: platform moves vertically and lifts the player
    sim = Harness(config([mechanism("magnetic_crane", [1, 31], cell=(8, 12))]))
    ys = set()
    force = 0
    platform_y = 12 * 16
    for _ in range(24):
        state = sim.frame(player_x=8 * 16 + 8, player_y=platform_y)
        platform_y = next(rect[1] for rect in state["rects"] if rect[2] == 2)
        ys.add(platform_y)
        force = force or state["force_y"]
    if len(ys) < 3 or not force:
        raise ActorSimError(f"crane: y={sorted(ys)} force={force}")
    results["magnetic_crane"] = {"positions": sorted(ys), "force_y": force}

    # wind gust: periodic push in the authored direction
    sim = Harness(config([mechanism("wind_gust", [64, 32, 1], cell=(8, 10))]))
    forces = {sim.frame()["force_x"] for _ in range(80)}
    if forces != {0, 0xFE}:
        raise ActorSimError(f"wind forces {forces}")
    results["wind_gust"] = {"forces": sorted(forces)}
    return results


def run_boss_tests(boss_id, name, hp):
    boss = {"boss": boss_id, "hp": hp, "row": 0, "cell": [8, 12],
            "phases": [{"attack": "emerge", "duration": 40, "vulnerable": 20,
                        "telegraph": 10, "speed": 1},
                       {"attack": "emerge", "duration": 30, "vulnerable": 16,
                        "telegraph": 8, "speed": 2}]}
    sim = Harness(config([], boss))
    attack = vulnerable = exit_open = 0
    hits = 0
    phase2 = False
    ammo_start = None
    last_hp = hp
    sound_events = []
    previous_calls = 0
    previous_sfx_calls = 0
    boss_hit_sfx = 0
    simultaneous = 0
    for frame in range(4000):
        state = sim.frame(player_x=8 * 16 + 8, player_y=12 * 16, hit=1)
        ram = sim.machine.bus.ram
        if ram[0x0750] != previous_calls:
            if ram[0x0750] != previous_calls + 1:
                raise ActorSimError(f"{name}: more than one sound call in a frame")
            previous_calls = ram[0x0750]
            sound_events.append((frame, ram[0x0751]))
        if state["boss_state"] == 2:
            attack += 1
        if state["boss_flags"] & 2:
            vulnerable += 1
        if ammo_start is None and state["boss_hp"]:
            ammo_start = state["ammo"]
        accepted_hit = state["boss_hp"] < last_hp
        player_hit = bool(state["hit"] & 1)
        calls = ram[0x0752]
        if calls != (previous_sfx_calls + int(accepted_hit or player_hit)) & 0xFF:
            raise ActorSimError(f"{name}: incorrect one-shot SFX count at frame {frame}")
        previous_sfx_calls = calls
        if player_hit:
            if ram[0x0753] != 0x25:
                raise ActorSimError(f"{name}: player damage priority lost")
            simultaneous += int(accepted_hit)
        elif accepted_hit:
            if ram[0x0753] != 0x2D:
                raise ActorSimError(f"{name}: wrong boss impact cue")
            boss_hit_sfx += 1
        if accepted_hit:
            hits += 1
            last_hp = state["boss_hp"]
        if state["boss_phase"] == 2:
            phase2 = True
        if state["exit"]:
            exit_open = True
            break
    if not attack or not vulnerable or not exit_open:
        raise ActorSimError(
            f"{name}: attack={attack} vuln={vulnerable} exit={exit_open} hits={hits}")
    if hits < hp:
        raise ActorSimError(f"{name}: only {hits} accepted hits for hp {hp}")
    if boss_hit_sfx + simultaneous != hits:
        raise ActorSimError(f"{name}: lost boss hit SFX accounting")
    if hp >= 5 and not phase2:
        raise ActorSimError(f"{name}: second phase was not reached")
    expected = {"mole":0x1e, "mepps":0x1e, "robo_cat":0x0e, "fat_cat":0x1f}[boss_id]
    if sound_events != [(0, 0x0d), (45, expected)]:
        raise ActorSimError(f"{name}: wrong sound event sequence {sound_events}")
    for _ in range(10):
        sim.frame(hit=1)
    if sim.machine.bus.ram[0x0750] != 2:
        raise ActorSimError(f"{name}: cue repeated after victory")
    return {"sound_events": sound_events, "boss": name, "hp": hp, "attack_frames": attack,
            "vulnerable_frames": vulnerable, "hits": hits,
            "boss_hit_sfx": boss_hit_sfx, "simultaneous_player_hit": simultaneous,
            "phase2": phase2, "exit_open": True, "ammo_end": state["ammo"]}


def run_boss_exit_gate_test():
    sim = Harness(config([]))
    target, carry = sim.tick(exit_open=0)
    if target or carry:
        raise ActorSimError(f"boss exit opened without victory: A={target} C={carry}")
    target, carry = sim.tick(exit_open=1)
    if target != 255 or not carry:
        raise ActorSimError(f"boss exit did not open after victory: A={target} C={carry}")
    return {"closed": True, "opened": True}


def run_player_tests():
    # repeated hazard hits respect iframes and eventually kill
    sim = Harness(config([mechanism("steam_valve", [64, 24, 32], cell=(8, 10))]))
    hits = 0
    death = False
    for _ in range(600):
        state = sim.frame(player_x=8 * 16 + 8, player_y=10 * 16 + 8)
        if state["hit"] & 1:
            hits += 1
        if state["hit"] & 0x80:
            death = True
            break
    if hits < 2 or not death:
        raise ActorSimError(f"player death: hits={hits} death={death}")
    ram = sim.machine.bus.ram
    if ram[0x0754] != hits:
        raise ActorSimError(f"Damage SFX not one-shot: {hits=} calls={ram[0x0752]}")
    if ram[0x0750] != 0:
        raise ActorSimError("Damage unexpectedly requested a music command")
    return {"hits": hits, "death": death, "damage_sfx_calls": ram[0x0754]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    results = {"mechanisms": run_mechanism_tests(),
               "bosses": [run_boss_tests(boss, name, hp) for boss, name, hp in (
                   ("mole", "mole", 5), ("mepps", "mepps", 5),
                   ("robo_cat", "robo_cat", 7), ("fat_cat", "fat_cat", 8))],
               "player": run_player_tests(),
               "boss_exit_gate": run_boss_exit_gate_test()}
    print(json.dumps(results, indent=2))
    print("PASS: 9 mechanisms, 4 boss fights, damage/iframes/death and exit latch")


if __name__ == "__main__":
    main()
