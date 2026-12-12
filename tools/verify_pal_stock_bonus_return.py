#!/usr/bin/env python3
"""Observe both *original* PAL bonus-room exits using ordinary controller input.

Only the original first-route pointer is temporarily selected in memory;
no 6502 hook, teleport, forced win, prize or music patch is used. This proves
that the stock game can leave its two intact bonus rooms and resume its own
next route config. It does NOT prove return to the added 12-level campaign.
"""
import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys

from music_stock_rooms import BONUS_SLOTS, stock_config
from nes_core_smoke import run
from restaurant_layout import TABLE
from rom_patch import validate_rom

FRAMES = {BONUS_SLOTS[0]: 4400, BONUS_SLOTS[1]: 2600}
RESUME_CUE = 0x03  # Stock next-room config in original PAL route (not a universal music ID).


def controller(frame):
    if 120 <= frame <= 640 and frame % 90 < 12:
        return {3}  # START
    if frame >= 730:
        phase = (frame - 730) // 120 % 4
        return ({7, 8}, {6, 0}, {8}, set())[phase]
    return ()


def verify(core, source):
    validate_rom(source)
    results = {}
    for slot in BONUS_SLOTS:
        room_config = stock_config(source, slot)
        original_first = source[TABLE:TABLE + 2]
        selected = bytearray(source)
        selected[TABLE:TABLE + 2] = source[TABLE + slot * 2:TABLE + slot * 2 + 2]
        # Exactly one pointer swap: no original room payload modified.
        assert selected[:TABLE] == source[:TABLE] and selected[TABLE + 2:] == source[TABLE + 2:]
        states, pcm = [], []

        def observe(frame, ram):
            snapshot = (ram[0x40], ram[0x72], ram[0x73], ram[0xB6])
            if not states or states[-1][1] != snapshot:
                states.append((frame, snapshot))

        run(core, bytes(selected), FRAMES[slot], False,
            input_schedule=controller, observe_ram=observe,
            observe_audio=lambda frame, data: pcm.append(any(data)))
        entry = next((f for f, state in states if state == (4, 0, 0, 0x1C)), None)
        step = next((f for f, state in states if state == (4, 0, 1, 0x1C)), None)
        resume = next((f for f, state in states if state == (4, 0, 1, RESUME_CUE)), None)
        if entry is None or step is None or resume is None or not entry < step < resume:
            raise RuntimeError(f"Slot {slot}: native return sequence missing: {states}")
        if room_config[19] != 0x1C or len(pcm) != FRAMES[slot]:
            raise RuntimeError(f"Slot {slot}: native soundtrack/PCM observation failed")
        if not any(pcm[entry + 2:step]) or not any(pcm[resume + 2:resume + 100]):
            raise RuntimeError(f"Slot {slot}: room or restored stage music was silent")
        if original_first == selected[TABLE:TABLE + 2]:
            raise RuntimeError("The direct stock route selector was not changed")
        results[slot] = {"room_entry": entry, "original_exit_step": step,
                         "restored_stock_cue": RESUME_CUE, "stage_music_frame": resume,
                         "pcm_nonzero_after_resume": sum(pcm[resume:]),
                         "frames": FRAMES[slot]}
    return {"routes": results,
            "scope": "native stock bonus return to original next route, NOT expansion continuation/rewards"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rom", type=Path, required=True)
    p.add_argument("--core", type=Path, required=True)
    a = p.parse_args()
    with redirect_stdout(sys.stderr):
        report = verify(a.core, a.rom.read_bytes())
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
