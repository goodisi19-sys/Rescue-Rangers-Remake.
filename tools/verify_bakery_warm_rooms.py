#!/usr/bin/env python3
"""Real PAL warm Bakery room and populated-row regression, private inputs."""
import argparse
import json
from pathlib import Path
from contextlib import redirect_stdout
import sys
from bakery_warm_rooms import build
from nes_core_smoke import run

NAMES = tuple(f"S{i:02}" for i in range(1,10))+("B01",)

def room_input(f):
    if 120<=f<=640 and f%90<12:
        return {3}
    if 750<=f<810:
        return {7,8} if f<780 else {7}
    return ()

def row_input(f):
    if 120<=f<=640 and f%90<12:
        return {3}
    if f<750:
        return ()
    return {7}|({0} if (f-750)%37<14 else set())|({8} if (f-750)%65<32 else set())

def trace(core,image,frames,controller):
    out=[]
    run(core,image,frames,False,input_schedule=controller,
        observe_ram=lambda f,ram:out.append(tuple(ram[i] for i in (0x40,0x13,0xc0,0xc2,0x347))))
    return out

def verify(core,source,blueprint):
    rooms={}
    for name in NAMES:
        image,stats=build(source,blueprint,(name,))
        states=trace(core,image,850,room_input)
        if states[720][0]!=4:
            raise RuntimeError(f"{name} did not enter gameplay")
        rooms[name]={"stats":stats,"entry":states[720],"frame800":states[800],"last":states[-1]}
    image,stats=build(source,blueprint,NAMES[:8])
    if len(stats["prizes"])!=14 or len(stats["enemies"])!=8 or stats["art_tiles"]>205:
        raise RuntimeError("Unexpected populated row or graphics allocation")
    row=trace(core,image,2400,row_input)
    reached={}
    for f,state in enumerate(row):
        if state[0]==4:
            reached.setdefault(state[1],f)
    if max(reached)<6:
        raise RuntimeError("Populated row failed the partial route regression")
    return {"rooms":rooms,"row":stats,"camera_first_frames":reached,
            "scope":"independent entry checks and partial first-row replay; no full stage completion"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("rom",type=Path)
    p.add_argument("core",type=Path)
    p.add_argument("blueprint",type=Path)
    a=p.parse_args()
    with redirect_stdout(sys.stderr):
        result=verify(a.core,a.rom.read_bytes(),json.loads(a.blueprint.read_text(encoding="utf-8")))
    print(json.dumps(result,indent=2))
