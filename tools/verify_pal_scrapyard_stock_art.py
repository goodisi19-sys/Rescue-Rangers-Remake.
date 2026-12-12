#!/usr/bin/env python3
"""Verify stock metatile art for 4-1 in the actual pinned PAL Nestopia core.

This is an isolated room probe, NOT consecutive scroll or playthrough.
No ROM, screenshot, savestate or original commercial tile bytes are emitted.
"""
import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys
from pal_scrapyard_stock_art import compile_art, make_room
from nes_core_smoke import run

# Game state, screen and player coordinates; exclude PPU art and sprite OAM.
FIELDS = (0x40, 0x72, 0x73, 0x13, 0x14, 0xc0, 0xc2, 0x314, 0x320, 0xb6)
FRAMES = 1000


def controller(f):
    if 120 <= f <= 640 and f % 90 < 12:
        return {3}  # Start on title screen
    if 750 <= f < 1000:
        return {7, 8} if (f - 750) % 90 < 25 else {7}  # Right + jump
    return ()


def trace(core, cart):
    frames = []
    with redirect_stdout(sys.stderr):
        proof = run(core, cart, FRAMES, False, True,
                    observe_ram=lambda f, ram: frames.append(tuple(ram[i] for i in FIELDS)))
    if len(frames) != FRAMES or any(v[0] != 4 for v in frames[720:]):
        raise RuntimeError('Native PAL room did not load into gameplay')
    return frames, proof['frames']


def verify(core, rom, blueprint):
    compiled = compile_art(rom, blueprint)
    palette_start = 0xF12E
    if any((left != right) and not (palette_start <= i < palette_start+16)
           for i,(left,right) in enumerate(zip(rom,compiled[0]))):
        raise RuntimeError('Diagnostic art changed more than local palette')
    result = {}
    for screen in blueprint['screens']:
        room = screen['id']
        plain_ram, plain_hashes = trace(core, make_room(compiled[0], blueprint, room, False, compiled))
        art_ram, art_hashes = trace(core, make_room(rom, blueprint, room, True, compiled))
        if art_ram[700:] != plain_ram[700:]:
            raise RuntimeError(room + ': original stock tiles modified gameplay RAM')
        changed = sorted(int(f) for f in plain_hashes if plain_hashes[f] != art_hashes[f])
        if not any(f >= 750 for f in changed):
            raise RuntimeError(room + ': no visible original-PAL art difference')
        result[room] = {'matched_gameplay_frames': FRAMES-700,
                        'changed_video_checkpoints': changed}
    return {'rooms':result,'art':compiled[2],
            'scope':'ten separately loaded PAL rooms; no continuous campaign, enemies, boss or dynamic mechanisms'}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',required=True,type=Path)
    p.add_argument('--core',required=True,type=Path)
    p.add_argument('--blueprint',type=Path,
                   default=Path(__file__).resolve().parents[1]/'design/blueprints/4-1-scrapyard.json')
    args = p.parse_args()
    result = verify(args.core, args.rom.read_bytes(),
                    json.loads(args.blueprint.read_text(encoding='utf-8')))
    print(json.dumps(result,ensure_ascii=False,indent=2))
