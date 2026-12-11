#!/usr/bin/env python3
"""PAL crate pickup/throw PCM regression, using the existing native prize fixture.

No ROM or PCM exported. PCM differences are action-associated, not proof of
an isolated SFX command or of correct channel priority in the expansion.
"""
import argparse
from contextlib import redirect_stdout
import hashlib
import json
from pathlib import Path
import sys
import unittest

FRAMES = 870
PICK = 780
THROW = 815


def compare(no_pick, carry, thrown, repeat):
    traces = (no_pick, carry, thrown, repeat)
    if any(len(t) != FRAMES for t in traces):
        raise ValueError("Incomplete trace")
    if carry != repeat or no_pick[:PICK] != carry[:PICK] or carry[:THROW] != thrown[:THROW]:
        raise ValueError("Non-deterministic control")
    # Row: gameplay state, X, carry marker, crate cell, music, queue, PCM size,
    # PCM digest, nonzero PCM. These RAM markers are fixture-specific.
    if any(t[779][:4:3] != (4, 0xF4) for t in traces):
        raise ValueError("Crate not observed before action")
    if not (no_pick[814][1:4] == (58, 0, 0xF4)
            and carry[814][1:4] == (124, 12, 0x93)
            and carry[869][2] == 12 and thrown[814][2] == 12
            and thrown[820][2] == thrown[869][2] == 0):
        raise ValueError("Pickup or throw not observed")
    reports = {}
    for name, a, b, start, end in (
            ("pickup", no_pick, carry, PICK, THROW),
            ("throw", carry, thrown, THROW, FRAMES)):
        pairs = list(zip(a[start:end], b[start:end]))
        if any(x[0] != 4 or y[0] != 4 or x[4] != y[4] or x[4] != a[start-1][4] for x,y in pairs):
            raise ValueError(f"{name}: game state or music changed")
        # Nestopia may shift one stereo sample across a frame boundary.
        # Reject malformed samples, large per-frame differences or cumulative drift.
        if any(x[6] <= 0 or y[6] <= 0 or x[6] % 4 or y[6] % 4 for x,y in pairs):
            raise ValueError(f"{name}: PCM pacing or alignment changed")
        drift = 0
        for x,y in pairs:
            delta = x[6] - y[6]
            drift += delta
            if abs(delta) > 4 or abs(drift) > 4:
                raise ValueError(f"{name}: PCM pacing or alignment changed")
        if not any(x[8] for x,y in pairs) or not any(y[8] for x,y in pairs):
            raise ValueError(f"{name}: silent PCM")
        changed = [start+i for i,(x,y) in enumerate(pairs) if x[7] != y[7]]
        if not changed:
            raise ValueError(f"{name}: no distinguishable PCM")
        reports[name] = {"first_changed_frame": changed[0],
                         "changed_pcm_frames": len(changed),
                         "queue_changed": any(x[5] != y[5] for x,y in pairs)}
    return reports


def replay(core, image, pick, throw):
    from nes_core_smoke import run
    from verify_pal_native_prizes import CARRY, X, GAME_STATE, CELL
    rows, audio = [], []
    def controller(frame):
        if 120 <= frame <= 640 and frame % 90 < 12:
            return {3}
        if 750 <= frame < THROW:
            return {7, 0} if pick and PICK <= frame < 795 else {7}
        return {0} if throw and THROW <= frame < 820 else ()
    def observe(frame, ram):
        rows.append((ram[GAME_STATE], ram[X], ram[CARRY], ram[CELL], ram[0xB6], ram[0xF0]))
    def pcm(frame, data):
        audio.append((len(data), hashlib.sha256(data).hexdigest(), any(data)))
    run(core, image, FRAMES, False, input_schedule=controller,
        observe_ram=observe, observe_audio=pcm)
    if len(rows) != len(audio):
        raise ValueError("RAM/PCM capture mismatch")
    return [r+p for r,p in zip(rows,audio)]


def verify(core, source):
    from verify_pal_native_prizes import make_probe
    from native_stage_records import encode_screens
    bundle = {"screens": [{"id": "probe", "markers": [{"kind": "b", "x": 4, "y": 12}]}]}
    records = encode_screens(bundle, {"probe": (0,2,0)}, {"b": ("prizes",4)})["prizes"]
    if records != [(4, 0x4C)]:
        raise ValueError("Prize encoder changed")
    image = make_probe(source, records)
    return compare(replay(core,image,False,False), replay(core,image,True,False),
                   replay(core,image,True,True), replay(core,image,True,False))


class ComparisonTest(unittest.TestCase):
    def setUp(self):
        self.no_pick = [(4,58,0,0xF4,3,0,3840,"idle",True)]*FRAMES
        self.carry = self.no_pick[:]
        for i in range(PICK,FRAMES):
            self.carry[i] = (4,124,12,0x93,3,1,3840,"carry",True)
        self.thrown = self.carry[:]
        for i in range(820,FRAMES):
            self.thrown[i] = (4,124,0,0x93,3,2,3840,"throw",True)
    def check(self):
        return compare(self.no_pick,self.carry,self.thrown,self.carry[:])
    def test_valid(self):
        self.assertEqual(self.check()["pickup"]["first_changed_frame"], PICK)
        self.assertEqual(self.check()["throw"]["first_changed_frame"],820)
    def test_missing_pickup(self):
        self.carry[814] = self.no_pick[814]
        self.thrown[814] = self.no_pick[814]
        with self.assertRaisesRegex(ValueError,"Pickup or throw"):
            self.check()
    def test_missing_throw_audio(self):
        self.thrown = [x[:7]+(self.carry[i][7],x[8]) for i,x in enumerate(self.thrown)]
        with self.assertRaisesRegex(ValueError,"throw: no distinguishable PCM"):
            self.check()
    def test_music_change(self):
        self.thrown[820] = self.thrown[820][:4]+(7,)+self.thrown[820][5:]
        with self.assertRaisesRegex(ValueError,"music changed"):
            self.check()
    def test_silence(self):
        for i in range(THROW,FRAMES):
            self.thrown[i] = self.thrown[i][:8]+(False,)
        with self.assertRaisesRegex(ValueError,"silent PCM"):
            self.check()
    def test_pacing(self):
        self.thrown[820] = self.thrown[820][:6]+(3848,)+self.thrown[820][7:]
        with self.assertRaisesRegex(ValueError,"pacing"):
            self.check()
    def test_one_sample_boundary_jitter(self):
        self.thrown[820] = self.thrown[820][:6]+(3844,)+self.thrown[820][7:]
        self.thrown[821] = self.thrown[821][:6]+(3836,)+self.thrown[821][7:]
        self.assertIn("throw", self.check())
    def test_cumulative_drift(self):
        for i in (820,821):
            self.thrown[i] = self.thrown[i][:6]+(3844,)+self.thrown[i][7:]
        with self.assertRaisesRegex(ValueError,"pacing"):
            self.check()
    def test_repeat(self):
        repeat = self.carry[:]
        repeat[0] = self.no_pick[0][:7]+("different",True)
        with self.assertRaisesRegex(ValueError,"Non-deterministic"):
            compare(self.no_pick,self.carry,self.thrown,repeat)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--core", type=Path)
    p.add_argument("--rom", type=Path)
    p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    if a.self_test:
        unittest.main(argv=[sys.argv[0]])
    else:
        if not a.core or not a.rom:
            p.error("Supply exact local PAL ROM and pinned Nestopia core")
        with redirect_stdout(sys.stderr):
            result = verify(a.core,a.rom.read_bytes())
        print(json.dumps(result, indent=2))
