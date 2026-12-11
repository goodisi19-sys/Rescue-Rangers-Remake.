#!/usr/bin/env python3
"""Execute the Russian dialogue runtime on a synthetic cartridge.

Builds the same engine bank used by the campaign (dialogue payload, event and
story tables, font CHR metadata), calls ``dlg_update`` frame by frame from a
fixed-bank service stub, drives the controller through the NES bus model and
checks: boot/intro, stage entry, boss-victory rescue, Zipper flag, finale gate,
one-shot seen bits, pause carry, CHR/PPU state, VRAM text, and RAM bounds.

This is synthetic verification of native 6502 code.  It does not replace a PAL
emulator replay with the real CHR bank and PPU timing.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import dialogue_assets
import engine_pack
import sim_engine
from build_engine import FIXED_BASE
from campaign_memory import ACTOR_STATE, DIALOGUE_STATE, DIALOGUE_STATE_END, WRAM_BASE
from nes_cpu import Machine

ROOT = Path(__file__).resolve().parents[1]
HEADER = sim_engine.HEADER
SERVICE = 0x0700
DLG = DIALOGUE_STATE - WRAM_BASE
D_FLAGS = DLG + 2
D_SEEN = DLG + 3
D_ACTIVE = DLG + 5
D_SCENE = DLG + 6
D_STATUS = DLG + 15
D_PAGE = DLG + 19
D_DELAY = DLG + 20
ACT_EXIT = ACTOR_STATE - WRAM_BASE + 13


class DialogueSimError(RuntimeError):
    """Raised when a dialogue scenario does not behave as specified."""


def build_rom(image, engine):
    banks = [bytearray(b"\xff" * 0x4000) for _ in range(16)]
    for bank, data in image["banks"].items():
        banks[bank] = bytearray(data)
    code = engine["bank"].data
    banks[13][engine_pack.CODE_BASE - 0x8000:
              engine_pack.CODE_BASE - 0x8000 + len(code)] = code
    banks[14] = bytearray(b"\xff" * 0x4000)
    config_offset = engine_pack.CONFIG_BASE - 0x8000
    banks[14][config_offset:config_offset + len(image["configs"])] = image["configs"]
    fixed = bytearray(b"\xff" * 0x4000)
    mapper = sim_engine.assemble(
        """        .org $C2C5
start:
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
    # Synthetic event recorder only: no APU or proprietary driver emulation.
    sound = sim_engine.assemble(".org $CE20\n inc $0750\n sta $0751\n sta $B6\n rts\n", 0xCE20)
    fixed[0x0E20:0x0E20 + len(sound.data)] = sound.data
    sfx = sim_engine.assemble(".org $CE31\n inc $0752\n sta $0753\n rts\n", 0xCE31)
    fixed[0x0E31:0x0E31 + len(sfx.data)] = sfx.data
    stub = sim_engine.assemble(f"""
        .org $C000
stub:
        lda $0706
        beq .notrans
        lda #13
        jsr $C2C5
        lda $0709
        jsr ${engine['manifest']['entryPoints']['ENG_DIALOGUE_TRIGGER']:04X}
        php
        pla
        sta $070A
        jmp .done
.notrans:
        lda $0705
        beq .dlg
        lda #0
        jsr $C2C5
        lda #$11
        ldx #$22
        ldy #$33
        jsr ${engine['manifest']['fixedStubs']['fx_tick']:04X}
        sta $0710
        stx $0711
        sty $0712
        php
        pla
        sta $0713
        lda $26
        sta $0714
        jmp .done
.dlg:
        lda #13
        jsr $C2C5
        jsr ${engine['manifest']['entryPoints']['ENG_DIALOGUE_UPDATE']:04X}
        php
        pla
        sta $0703
.done:
        lda #0
        jsr $C2C5
        inc ${SERVICE:04X}
        jmp $C000
""", 0xC000)
    fixed[0:len(stub.data)] = stub.data
    complete = sim_engine.assemble("""
        .org $D5D7
complete:
        inc $73
        inc $0648
        lda #0
        sta $0706
        inc $0700
        jmp $C000
""", 0xD5D7)
    fixed[0x15D7:0x15D7 + len(complete.data)] = complete.data
    for bank in (0, 2):
        tick = sim_engine.assemble(".org $B508\n inc $0647\n rts\n", 0xB508)
        banks[bank][0x3508:0x3508 + len(tick.data)] = tick.data
    fixed_engine = engine["fixed"].data
    fixed[FIXED_BASE - 0xC000:FIXED_BASE - 0xC000 + len(fixed_engine)] = fixed_engine
    fixed[0x3FFA:0x4000] = bytes.fromhex("00c0 00c0 00c0")
    banks[15] = fixed
    return HEADER + b"".join(bytes(bank) for bank in banks)


class Harness:
    def __init__(self):
        catalog, layouts, bindings, bundles = sim_engine.load_campaign()
        self.assets = dialogue_assets.load_defaults(catalog["order"])
        self.image = sim_engine.build_campaign_image(
            catalog, layouts, bindings, bundles, dialogue=True)
        self.engine = sim_engine.build_engine(
            {"total": self.image["total"], "stages": self.image["stages"]}, ROOT)
        self.machine = Machine(build_rom(self.image, self.engine))
        ram = self.machine.bus.ram
        ram[0x72] = 0
        ram[0x40] = 4
        ram[0x73] = 0
        self.wram[ACT_EXIT] = 0

    @property
    def ram(self):
        return self.machine.bus.ram

    @property
    def wram(self):
        return self.machine.bus.prg_ram

    def frame(self, controller=0):
        ram = self.ram
        self.machine.bus.controller = controller & 0xFF
        ram[SERVICE] = 0
        for _ in range(400_000):
            self.machine.cpu.step()
            if ram[SERVICE]:
                return ram[0x0703] & 1
        raise DialogueSimError("dialogue frame did not complete")

    def transition(self, target):
        ram = self.ram
        ram[0x0706] = 1
        ram[0x0709] = target
        ram[0x070A] = 0
        self.frame(0)
        ram[0x0706] = 0
        return ram[0x070A] & 1

    def fx_frame(self):
        ram = self.ram
        ram[0x0705] = 1
        ram[0x0647] = 0
        self.frame(0)
        ram[0x0705] = 0
        return {"a": ram[0x0710], "x": ram[0x0711], "y": ram[0x0712],
                "p": ram[0x0713], "bank": ram[0x0714], "tick": ram[0x0647]}

    def state(self):
        wram = self.wram
        return {
            "flags": wram[D_FLAGS], "seen": wram[D_SEEN] | (wram[D_SEEN + 1] << 8),
            "active": wram[D_ACTIVE], "scene": wram[D_SCENE],
            "status": wram[D_STATUS], "page": wram[D_PAGE], "delay": wram[D_DELAY],
        }

    def run_to_completion(self):
        """Advance pages with A until the current scene's seen bit is committed."""
        target = self.state()["scene"]
        bit = 1 << target
        for _ in range(16):
            for _ in range(30):
                self.frame(0)
                if self.state()["seen"] & bit:
                    return
            self.frame(1)
            if self.state()["seen"] & bit:
                return
            self.frame(0)
            if self.state()["seen"] & bit:
                return
        raise DialogueSimError("scene did not complete")

    def vram_row(self, row):
        base = row * 32
        return list(self.machine.bus.vram[base:base + 32])


def expected_rows(assets, scene_index, page):
    manifest = assets["manifest"]["scenes"][scene_index]
    payload = assets["payload"]
    offset = manifest["offset"]
    rows = []
    cursor = offset + 1
    for _ in range(page * 4):
        length = payload[cursor]
        cursor += 1 + length
    for _ in range(4):
        if cursor >= offset + manifest["length"]:
            rows.append([])
            continue
        length = payload[cursor]
        cursor += 1
        rows.append(list(payload[cursor:cursor + length]))
        cursor += length
    return rows


def scene_index(assets, scene_id):
    for index, scene in enumerate(assets["manifest"]["scenes"]):
        if scene["id"] == scene_id:
            return index
    raise DialogueSimError(f"unknown scene {scene_id}")


def test_intro_and_render(harness):
    if not harness.frame(0):
        raise DialogueSimError("intro did not activate")
    state = harness.state()
    if state["scene"] != scene_index(harness.assets, "intro"):
        raise DialogueSimError(f"wrong intro scene {state}")
    rows = expected_rows(harness.assets, state["scene"], 0)
    for line in range(4):
        observed = harness.vram_row(9 + line * 2)[3:3 + len(rows[line])]
        if observed != rows[line]:
            raise DialogueSimError(f"intro line {line} VRAM differs")
    if harness.machine.bus.mapper.chr0 != 30:
        raise DialogueSimError(f"font CHR bank not selected: {harness.machine.bus.mapper.chr0}")
    harness.run_to_completion()
    state = harness.state()
    if state["active"] or state["status"] != 1:
        raise DialogueSimError(f"intro did not complete: {state}")
    if not state["seen"] & (1 << scene_index(harness.assets, "intro")):
        raise DialogueSimError("intro seen bit not committed")
    if harness.machine.bus.mapper.chr0 != 0:
        raise DialogueSimError("CHR bank not restored")
    return {"scene": "intro", "pages": 3}


def test_stage_entry_and_one_shot(harness):
    # after the intro the first stage-entry scene (1-1) must start
    for _ in range(3):
        harness.frame(0)
        if harness.state()["active"]:
            break
    state = harness.state()
    if not state["active"] or state["scene"] != scene_index(harness.assets, "bakery_trail"):
        raise DialogueSimError(f"1-1 entry scene missing: {state}")
    harness.run_to_completion()
    # no repeat on the next frame
    harness.frame(0)
    if harness.state()["active"]:
        raise DialogueSimError("one-shot scene repeated")
    return {"scene": "bakery_trail"}


def test_mepps_rescue(harness):
    ram, wram = harness.ram, harness.wram
    ram[0x73] = 21                     # 3-2 boss segment
    wram[ACT_EXIT] = 1
    harness.frame(0)
    state = harness.state()
    if not state["active"] or state["scene"] != scene_index(harness.assets, "zipper_rescue"):
        raise DialogueSimError(f"Zipper rescue did not start: {state}")
    if not state["flags"] & 2:         # mepps_defeated
        raise DialogueSimError("mepps_defeated flag not set by the boss")
    harness.run_to_completion()
    if not harness.state()["flags"] & 4:
        raise DialogueSimError("zipper_free was not committed")
    return {"scene": "zipper_rescue", "flags": harness.state()["flags"]}


def test_finale_gate(harness):
    ram, wram = harness.ram, harness.wram
    # Premature finale: Fat Cat flag set, Zipper not free.
    ram[0x73] = 45
    wram[ACT_EXIT] = 1
    wram[DLG + 2] = 1
    wram[DLG + 5] = 0
    wram[DLG + 16] = 45                 # pretend this step's entry was handled
    wram[DLG + 24] = 1                  # D_ENTRY treated as handled
    harness.frame(0)
    state = harness.state()
    if state["active"]:
        raise DialogueSimError(f"premature finale started: {state}")
    # With both conditions the finale must start; re-arm the boss edge.
    wram[DLG + 2] = 1 | 4
    wram[DLG + 17] = 0xFF
    harness.frame(0)
    state = harness.state()
    if not state["active"] or state["scene"] != scene_index(harness.assets, "finale"):
        raise DialogueSimError(f"finale did not start with all conditions: {state}")
    harness.run_to_completion()
    return {"scene": "finale"}


def test_pause_and_bounds(harness):
    ram, wram = harness.ram, harness.wram
    ram[0x73] = 42
    wram[ACT_EXIT] = 0
    wram[DLG + 5] = 0
    wram[DLG + 23] = 0                  # boot already consumed
    wram[DLG + 24] = 0
    boundary = DIALOGUE_STATE_END - WRAM_BASE
    wram[DLG - 2:DLG] = b"\xa5\x5a"
    wram[boundary:boundary + 2] = b"\x5a\xa5"
    ram[0x06C0:0x0700] = b"\x6b" * 64
    harness.frame(0)
    active = harness.state()["active"]
    if not active:
        raise DialogueSimError("pause scenario did not start a scene")
    if not harness.frame(0):
        raise DialogueSimError("dialogue did not report a pause")
    if wram[DLG - 2:DLG] != b"\xa5\x5a" or wram[boundary:boundary + 2] != b"\x5a\xa5":
        raise DialogueSimError("dialogue wrote outside its state block")
    if any(wram[:2]):
        raise DialogueSimError("actor state was clobbered by dialogue")
    if ram[0x06C0:0x0700] != b"\x6b" * 64:
        raise DialogueSimError("dialogue wrote to its former internal RAM block")
    harness.run_to_completion()
    if harness.frame(0):
        raise DialogueSimError("dialogue still paused after completion")
    return {"pause": True, "bounds": True}


def test_fx_tick_pause(harness):
    # Start the 1-2 entry scene (not yet seen) and call fx_tick while it is active.
    harness.wram[DLG + 3] = 0
    harness.wram[DLG + 4] = 0
    harness.ram[0x73] = 42
    harness.wram[DLG + 23] = 0
    harness.wram[DLG + 24] = 0
    harness.frame(0)
    if not harness.state()["active"]:
        raise DialogueSimError("no active scene for the pause test")
    result = harness.fx_frame()
    if (result["a"], result["x"], result["y"]) != (0x11, 0x22, 0x33):
        raise DialogueSimError(f"fx_tick clobbered registers while paused: {result}")
    if result["bank"] != 0:
        raise DialogueSimError(f"fx_tick left bank {result['bank']} while paused")
    if result["tick"]:
        raise DialogueSimError("original tick ran during a dialogue pause")
    harness.run_to_completion()
    return {"paused": True, "registers": True, "bank": result["bank"]}


def test_exit_scene_and_transition(harness):
    # 1-2 exit scene must play before the step advances to 2-1.
    ram, wram = harness.ram, harness.wram
    ram[0x73] = 6
    wram[DLG + 3] = 0
    wram[DLG + 4] = 0
    wram[DLG + 23] = 0
    wram[DLG + 24] = 1
    started = harness.transition(7)
    if not started or not harness.state()["active"]:
        raise DialogueSimError("exit scene did not start at the level transition")
    if harness.state()["scene"] != scene_index(harness.assets, "cellar_exit"):
        raise DialogueSimError(f"wrong exit scene: {harness.state()}")
    harness.run_to_completion()
    if ram[0x73] != 7 or ram[0x0648] != 1:
        raise DialogueSimError(
            f"pending transition did not complete: step {ram[0x73]} count {ram[0x0648]}")
    return {"scene": "cellar_exit", "target": ram[0x73]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    harness = Harness()
    results = {
        "intro": test_intro_and_render(harness),
        "entry": test_stage_entry_and_one_shot(harness),
        "rescue": test_mepps_rescue(harness),
        "finale": test_finale_gate(harness),
        "pause": test_pause_and_bounds(harness),
        "fx_tick_pause": test_fx_tick_pause(harness),
        "exit_transition": test_exit_scene_and_transition(harness),
    }
    print(json.dumps(results, ensure_ascii=False, indent=2))
    print("PASS: dialogue render, input, pause, flags, one-shot and memory bounds")


if __name__ == "__main__":
    main()
