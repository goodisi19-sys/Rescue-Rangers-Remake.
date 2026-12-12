#!/usr/bin/env python3
"""Private Nestopia captures. Output MUST remain outside Git; isolated room boots
are diagnostics, never controller campaign completion. No RAM writes are used.
Usage: python qa/capture_frames.py ROM CORE PRIVATE_DIR [--stage 1-1]
"""
import argparse
import hashlib
import importlib
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from PIL import Image, ImageDraw
from nes_core_smoke import run
from rom_patch import validate_rom

MODULES = {'1-1':'pal_bakery_art_v6','1-2':'pal_cellar_art_v2',
 '2-1':'pal_rooftop_art_v2','2-2':'pal_sewer_art_v2',
 '3-1':'pal_metro_stock_art','3-2':'pal_metro_stock_art',
 '4-1':'pal_scrapyard_stock_art','4-2':'pal_assembly_line_stock_art',
 '5-1':'pal_test_range_stock_art','5-2':'pal_clock_tower_stock_art',
 '6-1':'pal_airship_stock_art','6-2':'pal_airship_stock_art'}

def writer(folder, prefix, selected, records):
    seen=set()
    def capture(frame, pixels, width, height, pitch, fmt):
        if frame not in selected or frame in seen:return
        seen.add(frame)
        # libretro.h: 0=0RGB1555, 1=XRGB8888, 2=RGB565.
        raw = {0:'BGR;15',1:'BGRX',2:'BGR;16'}[fmt]
        im=Image.frombytes('RGB',(width,height),pixels,'raw',raw,pitch,1)
        name=f'{prefix}-{frame:04d}.png'
        im.save(folder/name)
        records.append(dict(file=name,frame=frame,width=width,height=height,
                            pitch=pitch,pixel_format=fmt,raw_sha256=hashlib.sha256(pixels).hexdigest()))
    return capture

def start(frame):
    return {3} if 120<=frame<=640 and frame%90<12 else ()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('rom',type=Path);p.add_argument('core',type=Path)
    p.add_argument('out',type=Path);p.add_argument('--stage',choices=list(MODULES)+['original'])
    a=p.parse_args();root=Path(__file__).resolve().parents[1]
    if a.out.resolve().is_relative_to(root):p.error('Keep private frames outside repository')
    a.out.mkdir(parents=True,exist_ok=True)
    source=a.rom.read_bytes();validate_rom(source);records=[]
    stage=a.stage or 'original'
    if stage=='original':
        def controller(f):
            if f<730:return start(f)
            return {7,8} if (f-730)%55<27 else {7}
        run(a.core,source,1250,False,input_schedule=controller,
            observe_video=writer(a.out,'original',{700,800,900,1000,1100,1200},records))
    else:
        bp=json.loads(next((root/'design/blueprints').glob(stage+'-*.json')).read_text())
        m=importlib.import_module(MODULES[stage]);compiled=m.compile_art(source,bp)
        for room in bp['screens']:
            cart=m.make_room(source,bp,room['id'],True,compiled)
            run(a.core,cart,721,False,input_schedule=start,
                observe_video=writer(a.out,stage+'-'+room['id'],{720},records))
    (a.out/(stage+'-manifest.json')).write_text(json.dumps(dict(stage=stage,
        scope='original controller run' if stage=='original' else 'isolated art rooms; empty streams and diagnostic hazards',
        source_sha256=hashlib.sha256(source).hexdigest(),frames=records),indent=2))
    print(json.dumps(dict(stage=stage,count=len(records))))

if __name__=='__main__':main()
