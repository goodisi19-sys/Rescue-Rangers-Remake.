#!/usr/bin/env python3
"""Read-only PAL fixture trace; no hook or global slot assignment."""
import argparse
from pathlib import Path
from verify_pal_enemy_impact_audio import replay, impact_frames

def verify(core, source):
    hit, _ = replay(core, source, True, True)
    empty, _ = replay(core, source, False, True)
    held, _ = replay(core, source, True, False)
    assert impact_frames(hit) == [821]
    assert not impact_frames(empty) and not impact_frames(held)
    assert [hit[f][0x318] for f in range(815, 821)] == [130,134,138,142,146,150]
    assert hit[820][0x3cc] == 1 and hit[821][0x3cc] == 0
    assert hit[820][0x3cb] == 1 and hit[821][0x3cb] == 0
    assert hit[820][0x347] == 0 and hit[821][0x347] == 4
    for f in range(813,824):
        print(f, {hex(a):hit[f][a] for a in (0x318,0x347,0x3cb,0x3cc,0x3ef,0x3f0)})
    print("PASS: fixture slot transitions; collision PC and slot semantics not proven")

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rom",type=Path,required=True)
    p.add_argument("--core",type=Path,required=True)
    a=p.parse_args()
    verify(a.core,a.rom.read_bytes())
