#!/usr/bin/env python3
"""Private first-eight-room sewer scroll/prize acceptance in real PAL core.

Uses stock loader and a diagnostic CHR page, not the release campaign. No
ROM or original tile data is written. Native enemies and doors are omitted.
"""
import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys
from pal_sewer_art import compile_art, make_room
from pal_campaign_layout import build_horizontal_row
from native_repack import page_for
from restaurant_layout import first_stage
from pal_level_mechanics import install_for_replay
from compile_level_blueprint import compile_blueprint
from native_stage_records import encode_screens
from nes_core_smoke import run
from pal_route_transition import CAMERA_X,CAMERA_Y

FRAMES=2200
FIELDS=(0x40,CAMERA_X,CAMERA_Y,0xc0,0xc2,0xb6,0xf0)


def build(source,blueprint,art,items=False,compiled=None):
    compiled=compiled or compile_art(source,blueprint)
    cart=bytearray(make_room(source,blueprint,'S01',art,compiled))
    ids={f'S{i:02}':i+4 for i in range(1,9)}
    row=build_horizontal_row(list(ids),ids)
    for name,num in ids.items():
        bank,addr=page_for(source,num);off=16+bank*16384+addr-0x8000
        raw=''.join(next(x['rows'] for x in blueprint['screens'] if x['id']==name))
        cart[off:off+240]=compiled[1][name] if art else bytes({'#':0xd3,'=':0xc0}.get(ch,0x93) for ch in raw)
    stage=first_stage(source)
    for name in ('layout','scroll'):
        off=stage['pointers'][name];cart[off:off+64]=getattr(row,name)
    if items:
        bundle=compile_blueprint(blueprint)
        screens=[dict(x,markers=[m for m in x['markers'] if m['kind'] in ('b','*')]) for x in bundle['screens']]
        records=encode_screens({'screens':screens},row.slots,{'b':('prizes',4),'*':('prizes',9)})
        streamcart=install_for_replay(source,records)
        cart[0xff3e:0xfff0]=streamcart[0xff3e:0xfff0]
        off=stage['config'];cart[off+13:off+17]=streamcart[off+13:off+17]
    return bytes(cart)


def controller(f):
    if 120<=f<=640 and f%90<12:return {3}
    if 730<=f<2150:
        return {7,8} if ((f-730)%44<32 if f<1250 else (f-1250)%44<32) else {7}
    return ()


def trace(core,cart):
    rows=[]
    run(core,cart,FRAMES,False,input_schedule=controller,
        observe_ram=lambda f,r:rows.append(tuple(r[i] for i in FIELDS)))
    if len(rows)!=FRAMES or any(r[0]!=4 for r in rows[700:]):
        raise RuntimeError('Incomplete real gameplay')
    if any(r[4]>=224 or r[5]!=3 for r in rows[700:]):
        raise RuntimeError('Unexpected fall or diagnostic music change')
    return rows


def milestones(rows):
    screens=[next(i for i in range(700,FRAMES) if rows[i][:3]==(4,x,2)) for x in range(8)]
    end=next(i for i in range(700,FRAMES) if rows[i][:3]==(4,7,2) and rows[i][3]>=220 and rows[i][4]<=208)
    if screens!=sorted(screens) or end<=screens[-1]:raise RuntimeError('Scroll order changed')
    return {'screen_entry_frames':screens,'terminal_bank_frame':end}


def verify(core,source,blueprint):
    compiled=compile_art(source,blueprint)
    neutral,art,items=(trace(core,build(source,blueprint,a,p,compiled)) for a,p in ((False,False),(True,False),(True,True)))
    if any(a[:6]!=b[:6] for a,b in zip(neutral[700:],art[700:])):
        raise RuntimeError('Art changed scrolling physics')
    def rewards(rows):return [i for i in range(730,FRAMES) if rows[i][6]==0x22 and rows[i-1][6]!=0x22]
    if rewards(neutral) or rewards(art) or rewards(items)!=[1416,1588]:
        raise RuntimeError('Native reward cue differed from empty-stream controls')
    return {'without_items':milestones(art),'with_native_prizes':milestones(items),
            'matched_gameplay_frames':FRAMES-700,'reward_cues':rewards(items),
            'scope':'eight contiguous screens, native crates and collectibles; no enemies, active rising water or row exit'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',required=True,type=Path);p.add_argument('--core',required=True,type=Path)
    p.add_argument('--blueprint',type=Path,default=Path(__file__).resolve().parents[1]/'design/blueprints/2-2-sewers.json')
    a=p.parse_args()
    with redirect_stdout(sys.stderr):
        result=verify(a.core,a.rom.read_bytes(),json.loads(a.blueprint.read_text(encoding='utf-8')))
    print(json.dumps(result,indent=2))
