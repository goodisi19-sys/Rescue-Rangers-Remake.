#!/usr/bin/env python3
"""Verify the ten-room art pilot on a private PAL ROM and pinned Nestopia."""
import argparse
import json
from pathlib import Path
from contextlib import redirect_stdout
import sys
from native_repack import pack, page_for
from pal_bakery_art_v5 import compile_art, make_room
from nes_core_smoke import run
from pal_collision_profile import EMPTY

FIELDS = (0x40,0x72,0x73,0x13,0x14,0xc0,0xc2,0x314,0x320,0xb6)
GAP_JUMPS = ((1155,1185),(1268,1301),(1530,1555),(1565,1595),(1670,1700),(1725,1755))

def room_controller(f):
    if 120<=f<=640 and f%90<12:
        return {3}
    if f>=750:
        return {7,8} if (f-750)%95<28 else {7}
    return ()

def row_controller(f):
    if 120<=f<=640 and f%90<12:
        return {3}
    if 1135<=f<1770:
        return {7,8} if any(a<=f<b for a,b in GAP_JUMPS) else {7}
    if 730<=f<1770:
        return {7,8} if (f-730)%55<27 else {7}
    return ()

def trace(core,cart,frames,controller):
    result=[]
    run(core,cart,frames,False,input_schedule=controller,
        observe_ram=lambda f,ram:result.append(tuple(ram[i] for i in FIELDS)))
    return result

def verify(core,source,blueprint):
    compiled=compile_art(source,blueprint)
    base,pages,counts=compiled
    results={}
    for name in pages:
        control=trace(core,make_room(source,blueprint,name,False,compiled),1000,room_controller)
        art=trace(core,make_room(source,blueprint,name,True,compiled),1000,room_controller)
        if art[720][0]!=4:
            raise RuntimeError(f"{name}: no active gameplay")
        diffs=[i for i in range(700,1000) if control[i]!=art[i]]
        results[name]={"match_after_700":not diffs,"first_difference":min(diffs,default=None),"different_frames":diffs}
    neutral,plan=pack(source,blueprint,screens=8,hazard_tile=EMPTY)
    themed=bytearray(base)
    themed[:16+8*16384]=neutral[:16+8*16384]
    for lo,hi in ((0xc010,0xc450),(0xf12e,0xf13e),(0xb9c5,0xb9c6)):
        themed[lo:hi]=base[lo:hi]
    for name,native_id in plan["screens"].items():
        bank,address=page_for(source,native_id)
        offset=16+bank*16384+address-0x8000
        themed[offset:offset+240]=pages[name]
    a=trace(core,neutral,1770,row_controller)
    b=trace(core,bytes(themed),1770,row_controller)
    camera=max(x[3] for x in b if x[0]==4)
    if a!=b or camera!=7:
        raise RuntimeError("The first eight-screen route changed")
    return {"art":counts,"rooms":results,"row_frames":len(b),"max_camera":camera,
            "scope":"diagnostic art only; isolated pit respawn timing remains; no real exit, objects or bonus routing"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("rom",type=Path)
    p.add_argument("blueprint",type=Path)
    p.add_argument("--core",type=Path)
    p.add_argument("--room",choices=[f"S{i:02}" for i in range(1,10)]+["B01"])
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    source=a.rom.read_bytes()
    blueprint=json.loads(a.blueprint.read_text(encoding="utf-8"))
    if a.out:
        if not a.room or a.out.suffix.lower()!=".nes" or a.out.resolve()==a.rom.resolve():
            p.error("Choose --room and a new private .nes path")
        with a.out.open("xb") as f:
            f.write(make_room(source,blueprint,a.room))
    if a.core:
        with redirect_stdout(sys.stderr):
            result=verify(a.core,source,blueprint)
        print(json.dumps(result,indent=2))
    if not a.core and not a.out:
        p.error("Provide --core or --out")
