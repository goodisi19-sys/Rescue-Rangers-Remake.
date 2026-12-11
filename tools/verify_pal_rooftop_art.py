#!/usr/bin/env python3
"""Private PAL rooftop art and gap regression; isolated rooms, no ROM output."""
import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys
from pal_rooftop_art import compile_art, make_room
from nes_core_smoke import run

FIELDS = (0x40,0x72,0x73,0x13,0x14,0xc0,0xc2,0x314,0x320,0xb6)
FRAMES = 1000


def controller(f, room, jump=753):
    if 120<=f<=640 and f%90<12:
        return {3}
    if room=='S02':
        if 750<=f<910:
            return {7,8} if jump<=f<jump+40 else {7}
    elif 750<=f<1000:
        return {7,8} if (f-750)%95<28 else {7}
    return ()


def trace(core,cart,room,jump=753):
    rows=[]
    run(core,cart,FRAMES,False,input_schedule=lambda f:controller(f,room,jump),
        observe_ram=lambda f,ram:rows.append(tuple(ram[i] for i in FIELDS)))
    return rows


def verify(core,source,blueprint):
    compiled=compile_art(source,blueprint)
    results={}
    for name in compiled[1]:
        a=trace(core,make_room(source,blueprint,name,False,compiled),name)
        b=trace(core,make_room(source,blueprint,name,True,compiled),name)
        if len(a)!=FRAMES or len(b)!=FRAMES or b[720][0]!=4:
            raise RuntimeError(f'{name}: incomplete replay')
        if a[700:]!=b[700:]:
            raise RuntimeError(f'{name}: art changed the gameplay trace')
        if name=='S02':
            if not any(row[5]>=190 and row[6]<=208 for row in b[750:910]):
                raise RuntimeError('Correct jump did not cross the roof gap')
            if max(row[6] for row in b[750:910])>=224:
                raise RuntimeError('Correct jump caused a fall')
            early=trace(core,make_room(source,blueprint,name,True,compiled),name,750)
            if not any(row[6]>=224 for row in early[750:910]):
                raise RuntimeError('Early jump did not demonstrate a fall')
            if not any(row[5]==24 and row[6]==208 for row in early[885:950]):
                raise RuntimeError('Early jump did not respawn')
        results[name]={'matched_gameplay_frames':FRAMES-700}
    return {'rooms':results,'art':compiled[2],'gap':'correct jump and early-jump fall/respawn verified'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',required=True,type=Path)
    p.add_argument('--core',required=True,type=Path)
    p.add_argument('--blueprint',type=Path,default=Path(__file__).resolve().parents[1]/'design/blueprints/2-1-rooftops.json')
    a=p.parse_args()
    with redirect_stdout(sys.stderr):
        report=verify(a.core,a.rom.read_bytes(),json.loads(a.blueprint.read_text(encoding='utf-8')))
    print(json.dumps(report,indent=2))
