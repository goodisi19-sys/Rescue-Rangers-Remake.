#!/usr/bin/env python3
"""Compare jump audio to identical idle control in a guarded PAL fixture.
No cartridge or PCM is written. This demonstrates action-associated audio,
not an isolated SFX ID or full campaign audio acceptance.
"""
import argparse
from contextlib import redirect_stdout
import hashlib
import json
from pathlib import Path
import sys
import unittest

START = 800
FRAMES = 880

def compare(idle, repeat, jump):
    if any(len(trace) != FRAMES for trace in (idle, repeat, jump)):
        raise ValueError("Incomplete trace")
    if idle != repeat or idle[:START] != jump[:START]:
        raise ValueError("Non-deterministic control")
    a, b = idle[START:], jump[START:]
    if any(x[0] != 4 or y[0] != 4 or x[2] != y[2] for x,y in zip(a,b)):
        raise ValueError("Stage or music latch changed")
    if min(x[1] for x in b) >= min(x[1] for x in a):
        raise ValueError("Jump not observed")
    if not any(x[5] for x in a) or not any(x[5] for x in b):
        raise ValueError("Silent PCM")
    changed = [START+i for i,(x,y) in enumerate(zip(a,b)) if x[4] != y[4]]
    if not changed:
        raise ValueError("Jump produced no distinguishable PCM")
    return {"first_changed_frame":changed[0],"changed_pcm_frames":len(changed),
            "idle_min_foot_y":min(x[1] for x in a),
            "jump_min_foot_y":min(x[1] for x in b),
            "queue_changed":any(x[3]!=y[3] for x,y in zip(a,b))}

def replay(core, image, jumping):
    from nes_core_smoke import run
    from pal_collision_profile import PLAYER_FOOT_Y, PLAYER_X, SPAWN
    rows, audio, positions = [], [], []
    def controller(frame):
        if 120 <= frame <= 640 and frame % 90 < 12:
            return {3}
        return {8} if jumping and START <= frame < START+25 else ()
    def observe(frame, ram):
        rows.append((ram[0x40], ram[PLAYER_FOOT_Y], ram[0xb6], ram[0xf0]))
        positions.append((ram[PLAYER_X],ram[PLAYER_FOOT_Y]))
    def pcm(frame, data):
        audio.append((hashlib.sha256(data).hexdigest(), any(data)))
    run(core, image, FRAMES, False, input_schedule=controller,
        observe_ram=observe, observe_audio=pcm)
    if positions[700] != SPAWN or len(rows) != len(audio):
        raise ValueError("Fixture spawn/capture mismatch")
    return [r+p for r,p in zip(rows,audio)]

def verify(core, source):
    from rom_patch import validate_rom
    from restaurant_layout import first_stage
    from pal_collision_profile import make_probe, SOLID
    validate_rom(source)
    image = make_probe(source, first_stage(source), SOLID)
    return compare(replay(core,image,False), replay(core,image,False),
                   replay(core,image,True))

class ComparisonTest(unittest.TestCase):
    def setUp(self):
        self.idle = [(4,208,3,0,"idle",True)]*FRAMES
        self.jump = self.idle[:]
        self.jump[START] = (4,192,3,7,"jump",True)
    def test_valid(self):
        self.assertEqual(compare(self.idle,self.idle[:],self.jump)["changed_pcm_frames"],1)
    def test_no_jump(self):
        with self.assertRaisesRegex(ValueError,"Jump not observed"):
            compare(self.idle,self.idle[:],self.idle[:])
    def test_no_effect(self):
        self.jump[START] = (4,192,3,7,"idle",True)
        with self.assertRaisesRegex(ValueError,"no distinguishable PCM"):
            compare(self.idle,self.idle[:],self.jump)
    def test_mismatch(self):
        repeat = self.idle[:]
        repeat[0] = (4,208,3,0,"different",True)
        with self.assertRaisesRegex(ValueError,"Non-deterministic"):
            compare(self.idle,repeat,self.jump)
    def test_changed_music(self):
        self.jump[START] = (4,192,7,7,"jump",True)
        with self.assertRaisesRegex(ValueError,"music latch changed"):
            compare(self.idle,self.idle[:],self.jump)
    def test_silent(self):
        idle = [(4,208,3,0,"silent",False)]*FRAMES
        jump = idle[:]
        jump[START] = (4,192,3,7,"silent",False)
        with self.assertRaisesRegex(ValueError,"Silent PCM"):
            compare(idle,idle[:],jump)

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--core",type=Path)
    p.add_argument("--rom",type=Path)
    p.add_argument("--self-test",action="store_true")
    args=p.parse_args()
    if args.self_test:
        unittest.main(argv=[sys.argv[0]])
    else:
        if not args.core or not args.rom:
            p.error("Supply exact local ROM and pinned Nestopia core")
        with redirect_stdout(sys.stderr):
            report=verify(args.core,args.rom.read_bytes())
        print(json.dumps(report,indent=2))
