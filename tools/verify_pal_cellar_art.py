#!/usr/bin/env python3
"""Real PAL cellar art regression: matching native physics with/without art.

Private exact Europe ROM, pinned Nestopia. No original ROM or art is exported.
Single-room diagnostics intentionally omit native item/enemy streams and route
transitions. Not a complete campaign run.
"""
import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys
from pal_cellar_art import compile_art, make_room
from nes_core_smoke import run

FIELDS = (0x40,0x72,0x73,0x13,0x14,0xc0,0xc2,0x314,0x320,0xb6)
FRAMES = 1000

def controller(f):
    if 120<=f<=640 and f%90<12:
        return {3}
    if 750<=f<1000:
        return {7,8} if (f-750)%95<28 else {7}
    return ()

def trace(core,cart):
    rows=[]
    run(core,cart,FRAMES,False,input_schedule=controller,
        observe_ram=lambda f,ram:rows.append(tuple(ram[i] for i in FIELDS)))
    return rows

def verify(core,source,blueprint):
    compiled=compile_art(source,blueprint)
    report={}
    for name in compiled[1]:
        a=trace(core,make_room(source,blueprint,name,False,compiled))
        b=trace(core,make_room(source,blueprint,name,True,compiled))
        if len(a)!=FRAMES or len(b)!=FRAMES or b[720][0]!=4:
            raise RuntimeError(f"{name}: incomplete native gameplay trace")
        diff=[f for f in range(700,FRAMES) if a[f]!=b[f]]
        if diff:
            raise RuntimeError(f"{name}: art changed observed gameplay at frame {diff[0]}")
        report[name]={"matched_gameplay_frames":FRAMES-700}
    return {"art":compiled[2],"rooms":report,"scope":"isolated PAL geometry and rendering, not integrated release"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rom",type=Path,required=True)
    p.add_argument("--core",type=Path,required=True)
    p.add_argument("--blueprint",type=Path,default=Path(__file__).resolve().parents[1]/"design/blueprints/1-2-cellar.json")
    a=p.parse_args()
    with redirect_stdout(sys.stderr):
        result=verify(a.core,a.rom.read_bytes(),json.loads(a.blueprint.read_text(encoding="utf-8")))
    print(json.dumps(result,indent=2))
