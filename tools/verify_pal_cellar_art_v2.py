#!/usr/bin/env python3
"""Check isolated cellar v2 art on the real PAL core, not a full playthrough."""
import argparse
import json
from contextlib import redirect_stdout
from pathlib import Path
import sys

from pal_cellar_art import compile_art as oldart, make_room as oldroom
from pal_cellar_art_v2 import compile_art as newart, make_room as newroom
from verify_pal_cellar_art import trace


def verify(core,source,blueprint):
    previous=oldart(source,blueprint)
    updated=newart(source,blueprint)
    room_traces={}
    for name in previous[1]:
        a=trace(core,oldroom(source,blueprint,name,True,previous))
        b=trace(core,newroom(source,blueprint,name,True,updated))
        if a!=b or b[720][0]!=4:
            diff=next((i for i in range(len(a)) if a[i]!=b[i]),None)
            raise AssertionError(f'{name}: altered original controller/physics at {diff}')
        room_traces[name]=len(b)
    return {'art':updated[2], 'native_controller_samples':room_traces,
            'scope':'real Nestopia PAL isolated room diagnostics, not scrolling campaign playthrough'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',required=True,type=Path)
    p.add_argument('--core',required=True,type=Path)
    p.add_argument('--blueprint',default=Path(__file__).resolve().parents[1]/'design/blueprints/1-2-cellar.json',type=Path)
    args=p.parse_args()
    source=args.rom.read_bytes()
    blueprint=json.loads(args.blueprint.read_text(encoding='utf-8'))
    with redirect_stdout(sys.stderr):
        result=verify(args.core,source,blueprint)
    print(json.dumps(result,ensure_ascii=False,indent=2))
