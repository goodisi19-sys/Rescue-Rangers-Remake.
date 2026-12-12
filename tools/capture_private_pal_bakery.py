#!/usr/bin/env python3
"""Capture private real-PAL Bakery v6 comparison frames.

This utility writes only to a caller-supplied private directory. It never
stores a ROM or extracted stock data in the repository.
"""
import argparse, json
from pathlib import Path
from PIL import Image
from nes_core_smoke import run
from pal_bakery_art_v6 import compile_art
from verify_pal_bakery_art_v6 import row_cart, row_controller

def writer(folder, wanted, prefix):
    folder.mkdir(parents=True,exist_ok=True); seen=set(); paths=[]
    def capture(frame,pixels,width,height,pitch,fmt):
        if frame not in wanted or frame in seen: return
        if fmt==1: image=Image.frombytes('RGB',(width,height),pixels,'raw','BGRX',pitch,1)
        elif fmt==2: image=Image.frombytes('RGB',(width,height),pixels,'raw','BGR;16',pitch,1)
        else: image=Image.frombytes('RGB',(width,height),pixels,'raw','BGR;15',pitch,1)
        path=folder/f'{prefix}_{frame:04d}.png'; image.save(path); seen.add(frame); paths.append(str(path))
    return capture,paths

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--rom',type=Path,required=True); ap.add_argument('--core',type=Path,required=True); ap.add_argument('--out',type=Path,required=True); a=ap.parse_args()
    source=a.rom.read_bytes(); blueprint=json.loads(Path('design/blueprints/1-1-bakery.json').read_text())
    base=compile_art(source,blueprint); art=row_cart(source,blueprint,base)
    wanted={700,900,1110,1400,1765}; original_capture,original_paths=writer(a.out/'original',wanted,'original'); art_capture,art_paths=writer(a.out/'bakery-v6',wanted,'bakery-v6')
    run(a.core,source,1770,False,input_schedule=row_controller,observe_video=original_capture)
    run(a.core,art,1770,False,input_schedule=row_controller,observe_video=art_capture)
    (a.out/'manifest.json').write_text(json.dumps({'source_rom':'private','source_sha256':'317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da','core_revision':'42058b8d0dd3f1cad84dce3ada9cc42724b57e69','frames':sorted(wanted),'original':original_paths,'bakery_v6':art_paths,'scope':'real PAL Nestopia; local-only comparison; diagnostic art/no gameplay changes'},indent=2)+'\n')
    print(json.dumps({'original':original_paths,'bakery_v6':art_paths},indent=2))
if __name__=='__main__': main()
