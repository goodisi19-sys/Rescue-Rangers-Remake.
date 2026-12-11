#!/usr/bin/env python3
"""Private PAL sewer art and water crossing regression, isolated rooms only."""
import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys
from pal_sewer_art import compile_art, make_room
from nes_core_smoke import run

FIELDS=(0x40,0x72,0x73,0x13,0x14,0xc0,0xc2,0x314,0x320,0xb6)
FRAMES=1000
WET={'S02':48,'S03':48,'S04':48,'S06':56,'S08':48}


def trace(core,cart,name,negative=False):
    rows=[]
    def controller(f):
        if 120<=f<=640 and f%90<12:return {3}
        if 750<=f<(970 if name in WET and not negative else 1000):
            stride=95 if negative else WET.get(name,95)
            duration=32 if name in WET and not negative else 28
            return {7,8} if (f-750)%stride<duration else {7}
        return ()
    run(core,cart,FRAMES,False,input_schedule=controller,
        observe_ram=lambda f,ram:rows.append(tuple(ram[i] for i in FIELDS)))
    if len(rows)!=FRAMES or rows[720][0]!=4:raise RuntimeError('Incomplete native room replay')
    return rows


def verify(core,source,blueprint):
    compiled=compile_art(source,blueprint);report={}
    for name in compiled[1]:
        a=trace(core,make_room(source,blueprint,name,False,compiled),name)
        b=trace(core,make_room(source,blueprint,name,True,compiled),name)
        if a[700:]!=b[700:]:raise RuntimeError(f'{name}: artwork changed successful gameplay trace')
        result={'matched_gameplay_frames':FRAMES-700}
        if name in WET:
            end=next((f for f in range(750,970) if b[f][5]>=220 and b[f][6]<=208),None)
            if end is None or any(row[6]>=224 for row in b[750:970]):
                raise RuntimeError(f'{name}: dry-bank crossing failed')
            result['crossed_water_frame']=end
        report[name]=result
    # A deliberately poor jump sequence must fall and recover in both versions.
    # The render path can shift the respawn by one frame, never the landing or route.
    falls=[];respawns=[]
    for art in (False,True):
        rows=trace(core,make_room(source,blueprint,'S02',art,compiled),'S02',True)
        fall=next(f for f in range(750,970) if rows[f][6]>=224)
        respawn=next(f for f in range(fall+1,970) if rows[f][5:7]==(24,208))
        falls.append(fall);respawns.append(respawn)
    if falls[0]!=falls[1] or abs(respawns[0]-respawns[1])>1:
        raise RuntimeError('Water fall/respawn changed unexpectedly')
    return {'rooms':report,'art':compiled[2],'negative_control':{'fall':falls,'respawn':respawns},
            'scope':'isolated real PAL room traversal; static water gaps, not live rising-water campaign integration'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',required=True,type=Path);p.add_argument('--core',required=True,type=Path)
    p.add_argument('--blueprint',type=Path,default=Path(__file__).resolve().parents[1]/'design/blueprints/2-2-sewers.json')
    a=p.parse_args()
    with redirect_stdout(sys.stderr):
        report=verify(a.core,a.rom.read_bytes(),json.loads(a.blueprint.read_text(encoding='utf-8')))
    print(json.dumps(report,indent=2))
