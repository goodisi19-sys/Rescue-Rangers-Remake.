#!/usr/bin/env python3
"""Execute the native campaign engine end to end on a synthetic cartridge.

This is the engine acceptance test.  It compiles the real twelve-stage
authoring campaign, packs it with ``engine_pack``, assembles the 6502 engine
with ``build_engine`` and runs a mapper-1 cartridge on the project-local
6502/MMC1 simulator (``nes_cpu``).  The driver in ``engine/sim_driver.s``
reproduces the two native contracts the engine depends on:

* ``$C2C5`` - five serial MMC1 writes and the bank shadow;
* ``$D5D7`` - sublevel completion: increment the step cursor and reload.

No commercial ROM is read.  The test proves the dispatcher, config selection,
bank switching, trigger routing, door round-trip, screen page mapping and the
finish path; it does not prove original-game frame timing, physics or rendering.
"""
from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path

import actor_pack
import dialogue_assets
import stock_music
from asm6502 import AssemblyError, assemble
from bind_level_metatiles import bind_metatiles
from build_engine import FIXED_BASE, build as build_engine
from campaign_memory import ACTOR_STATE, DIALOGUE_STATE, DIALOGUE_STATE_END, WRAM_BASE
from compile_campaign import build as build_catalog
from compile_level_blueprint import compile_blueprint
import engine_pack
from engine_pack import (CODE_BASE, CONFIG_BASE, FLAG_FINAL, KIND_CELL, KIND_FINISH,
                         build as build_image, screen_address)
from nes_cpu import Machine
from pal_campaign_layout import bind_campaign_layout

TOOL_DIR = Path(__file__).resolve().parent
ROOT = TOOL_DIR.parent
PROFILE = {
    ".": (0x93, "empty"),
    "#": (0xD3, "solid"),
    "=": (0xC0, "platform"),
    "~": (0xA7, "hazard"),
}
HEADER = b"NES\x1a" + bytes([16, 0, 0x10, 0x08, 0, 0, 7, 0, 0, 0, 0, 0])
LOG = {"step": 0x0400, "flags": 0x0440, "screens": 0x0480,
       "sum_lo": 0x04C0, "sum_hi": 0x0520}
DONE = 0x0501


class SimulationError(RuntimeError):
    """Raised when the synthetic cartridge does not follow the campaign."""


def load_actors(order):
    config = json.loads((ROOT / "design/actors/campaign_actors.json").read_text(encoding="utf-8"))
    return actor_pack.build(order, config)


def build_campaign_image(catalog, layouts, bindings, bundles, music=None,
                         dialogue=True):
    tables, manifest = load_actors(catalog["order"])
    if music is None:
        blueprints = [json.loads(Path(path).read_text(encoding="utf-8"))
                      for path in sorted((ROOT / "design/blueprints").glob("*.json"))]
        music = stock_music.resolve(blueprints)
    assets = dialogue_assets.load_defaults(catalog["order"]) if dialogue else None
    return engine_pack.build(catalog, layouts, bindings, bundles, bytes(25),
                             music=music, actor_tables=tables,
                             boss_rows=manifest["rows"], dialogue=assets)


def load_campaign():
    blueprints = [json.loads(Path(path).read_text(encoding="utf-8"))
                  for path in sorted(glob.glob(str(ROOT / "design/blueprints/*.json")))]
    if len(blueprints) != 12:
        raise SimulationError(f"Expected 12 blueprints, found {len(blueprints)}")
    ids = {bp["stage"]: {screen["id"]: index + 1 for index, screen in enumerate(bp["screens"])}
           for bp in blueprints}
    _, catalog = build_catalog(blueprints, "1-1", native_screen_ids=ids)
    _, layouts = bind_campaign_layout(catalog, ids)
    profile = {symbol: {"metatile": tile, "collision": kind}
               for symbol, (tile, kind) in PROFILE.items()}
    bundles = {bp["stage"]: compile_blueprint(bp) for bp in blueprints}
    bindings = {stage: bind_metatiles(bundle, profile) for stage, bundle in bundles.items()}
    return catalog, layouts, bindings, bundles


def assemble_driver(engine_manifest):
    values = {
        "ACT_STATE": ACTOR_STATE,
        "ENG_SCREEN_PAGE": engine_manifest["entryPoints"]["ENG_SCREEN_PAGE"],
        "ENG_SCREEN_SLOT": engine_manifest["entryPoints"]["ENG_SCREEN_SLOT"],
        "fx_selector": engine_manifest["fixedStubs"]["fx_selector"],
        "fx_config_bank": engine_manifest["fixedStubs"]["fx_config_bank"],
        "fx_tick": engine_manifest["fixedStubs"]["fx_tick"],
        "TRIGGER0_KIND": 0x8100, "TRIGGER0_X": 0x8200, "TRIGGER0_Y": 0x8300,
        "TRIGGER0_TARGET": 0x8400, "TRIGGER0_CAMERA": 0x8500,
        "TRIGGER1_KIND": 0x8600, "TRIGGER1_X": 0x8700, "TRIGGER1_Y": 0x8800,
        "TRIGGER1_TARGET": 0x8900, "TRIGGER1_CAMERA": 0x8A00,
        **{f"SLOT{slot}": screen_address(slot) for slot in range(8)},
        "FX_SCREEN": engine_manifest["fixedStubs"]["fx_screen"],
        "FX_TICK": engine_manifest["fixedStubs"]["fx_tick"],
    }
    prefix = "".join(f"{name} = ${value:04X}\n" for name, value in values.items())
    source = prefix + (ROOT / "engine/sim_driver.s").read_text(encoding="utf-8")
    try:
        return assemble(source, 0xC000)
    except AssemblyError as error:
        raise SimulationError(f"driver assembly: {error}") from error


def build_rom(image, engine, driver):
    banks = [bytearray(b"\xff" * 0x4000) for _ in range(16)]
    for bank, data in image["banks"].items():
        banks[bank] = bytearray(data)
    code = engine["bank"].data
    banks[13][CODE_BASE - 0x8000:CODE_BASE - 0x8000 + len(code)] = code
    configs = image["configs"]
    if len(configs) > 0x1000:
        raise SimulationError("Config page exceeds one bank")
    banks[14] = bytearray(b"\xff" * 0x4000)
    config_offset = CONFIG_BASE - 0x8000
    banks[14][config_offset:config_offset + len(configs)] = configs
    banks[2][0x1000:0x1010] = bytes(range(0x40, 0x50))
    stub = assemble(".org $B508\n inc $0640\n rts\n", 0xB508)
    banks[2][0x3508:0x3508 + len(stub.data)] = stub.data
    fallback = assemble(".org $B508\n inc $0647\n rts\n", 0xB508)
    banks[0][0x3508:0x3508 + len(fallback.data)] = fallback.data
    banks[15] = bytearray(0x4000)
    banks[15][:len(driver.data)] = driver.data
    sound = assemble(".org $CE20\n sta $B6\n rts\n", 0xCE20)
    banks[15][0x0E20:0x0E20 + len(sound.data)] = sound.data
    banks[15][0x0E31] = 0x60  # synthetic SFX return, not a sound driver
    fixed = engine["fixed"].data
    banks[15][FIXED_BASE - 0xC000:FIXED_BASE - 0xC000 + len(fixed)] = fixed
    return HEADER + b"".join(bytes(bank) for bank in banks)


def expected_route(image, scenario):
    steps = []
    step = 0
    seen = 0
    while True:
        steps.append(step)
        segment = image["segments"][step]
        triggers = segment["triggers"]
        trigger = triggers[0]
        if scenario and len(triggers) > 1 and triggers[1][0] == KIND_CELL:
            trigger = triggers[1]
        if trigger[0] == KIND_FINISH or trigger[3] == 255:
            return steps
        step = trigger[3]
        seen += 1
        if seen > image["total"]:
            raise SimulationError("Expected route loops")


def expected_screen_sum(image, step):
    total = 0
    for _page, data in image["segments"][step]["pages"]:
        total = (total + sum(data)) & 0xFFFF
    return total


def run(rom, limit=4_000_000, scenario=0):
    machine = Machine(rom)
    machine.bus.ram[0x0500] = scenario
    machine.bus.write(DIALOGUE_STATE - 1, 0xA5)
    machine.bus.write(DIALOGUE_STATE_END - 1, 0x5A)
    machine.bus.write(DIALOGUE_STATE_END, 0x3C)
    for executed in range(limit):
        if machine.bus.ram[DONE]:
            return machine, executed
        machine.cpu.step()
    raise SimulationError(f"Simulation did not finish in {limit} instructions")


def verify(image, engine, scenario, *, verbose=False):
    driver = assemble_driver(engine["manifest"])
    rom = build_rom(image, engine, driver)
    machine, executed = run(rom, scenario=scenario)
    route = expected_route(image, scenario)
    ram = machine.bus.ram
    if ram[0x0649] != 2:
        raise SimulationError("Area-zero stock config was routed to an expansion bank")
    slots = [ram[0x0620 + index] for index in range(8)]
    if slots != list(range(8)):
        raise SimulationError(f"scenario {scenario}: screen slot decode {slots}")
    page = image["segments"][0]["pages"][3][0]
    bank = 8 + (page >> 6)
    expected = image["banks"][bank][(page & 0x3F) * 256 + 5]
    if ram[0x0630] != expected or ram[0x0631] != expected or ram[0x0634] != 5:
        raise SimulationError(
            f"scenario {scenario}: screen hook returned "
            f"{ram[0x0630]:#04x}/{ram[0x0631]:#04x} Y={ram[0x0634]}, expected {expected:#04x}/Y=5")
    if ram[0x0632] != 0x43 or ram[0x0633] != 0x43 or ram[0x0635] != 3:
        raise SimulationError(
            f"scenario {scenario}: screen hook fallback "
            f"{ram[0x0632]:#04x}/{ram[0x0633]:#04x} Y={ram[0x0635]}")
    # No-trigger tick path: bank 2 restored, registers and step preserved, and
    # the original tick actually ran in bank 2.
    if ram[0x0640] != 1:
        raise SimulationError(f"scenario {scenario}: original tick ran {ram[0x0640]} times")
    if (ram[0x0641], ram[0x0642], ram[0x0643]) != (0x11, 0x22, 0x33):
        raise SimulationError(
            f"scenario {scenario}: tick clobbered A/X/Y "
            f"{(ram[0x0641], ram[0x0642], ram[0x0643])}")
    if ram[0x0645] != 2 or ram[0x0646] != 0:
        raise SimulationError(
            f"scenario {scenario}: tick left bank {ram[0x0645]} step {ram[0x0646]}")
    visited = [value for value in ram[LOG["step"]:LOG["step"] + len(route) + 4] if value]
    # The log is dense; compare the first len(route) entries exactly.
    for index, step in enumerate(route):
        if ram[LOG["step"] + index] != step:
            raise SimulationError(
                f"scenario {scenario}: step {index} was {ram[LOG['step'] + index]}, expected {step}")
        if ram[LOG["flags"] + index] != image["segments"][step]["flags"]:
            raise SimulationError(f"scenario {scenario}: config flags differ at step {step}")
        screens = len(image["segments"][step]["screens"])
        if ram[LOG["screens"] + index] != screens:
            raise SimulationError(f"scenario {scenario}: screen count differs at step {step}")
        observed = ram[LOG["sum_lo"] + index] | (ram[LOG["sum_hi"] + index] << 8)
        expected = expected_screen_sum(image, step)
        if observed != expected:
            raise SimulationError(
                f"scenario {scenario}: screen checksum {observed:#06x} != {expected:#06x} at step {step}")
    if ram[LOG["step"] + len(route)]:
        raise SimulationError(f"scenario {scenario}: campaign continued past the finish")
    start = ACTOR_STATE - WRAM_BASE
    end = DIALOGUE_STATE_END - WRAM_BASE
    if any(machine.bus.prg_ram[start:end]) or machine.bus.read(DIALOGUE_STATE_END) != 0x3C:
        raise SimulationError("Campaign finish must clear exactly the private WRAM state")
    return {
        "scenario": scenario,
        "steps": len(route),
        "instructions": executed,
        "bonus_rooms": sum(1 for step in route if image["segments"][step]["kind"] == "bonus"),
        "route": route,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    catalog, layouts, bindings, bundles = load_campaign()
    image = build_campaign_image(catalog, layouts, bindings, bundles, dialogue=False)
    engine = build_engine({"total": image["total"], "stages": image["stages"]}, ROOT)
    results = [verify(image, engine, scenario) for scenario in (0, 1)]
    for result in results:
        print(f"scenario {result['scenario']}: {result['steps']} segments, "
              f"{result['bonus_rooms']} bonus rooms, {result['instructions']} instructions")
    assert results[1]["steps"] > results[0]["steps"]
    assert results[0]["bonus_rooms"] == 0 and results[1]["bonus_rooms"] > 0
    print("PASS: selector, config banks, triggers, doors, screen pages, finish path")


if __name__ == "__main__":
    main()
