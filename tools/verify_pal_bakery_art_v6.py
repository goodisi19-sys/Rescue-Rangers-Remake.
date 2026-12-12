#!/usr/bin/env python3
"""Private Europe PAL regression for bakery v6 against approved v5.

A diagnostic uses Nestopia and real controller frames; it is NOT a full
campaign playthrough. No generated ROM or screenshots are written to GitHub.
"""
import argparse
import json
from contextlib import redirect_stdout
from pathlib import Path
import sys

from pal_bakery_art_v5 import compile_art as compile_v5, make_room as room_v5
from pal_bakery_art_v6 import compile_art as compile_v6, make_room as room_v6
from verify_pal_bakery_art_v5 import trace, room_controller, row_controller
from native_repack import pack, page_for
from pal_collision_profile import EMPTY


def row_cart(source, blueprint, compiled):
    """Use precisely the existing eight-screen diagnostic route repacker."""
    neutral, plan = pack(source,blueprint,screens=8,hazard_tile=EMPTY)
    art, pages, _ = compiled
    cart = bytearray(art)
    cart[:16+8*16384] = neutral[:16+8*16384]
    for lo,hi in ((0xC010,0xC450),(0xF12E,0xF13E),(0xB9C5,0xB9C6)):
        cart[lo:hi] = art[lo:hi]
    for name,native_id in plan["screens"].items():
        bank,address=page_for(source,native_id)
        off=16+bank*16384+address-0x8000
        cart[off:off+240]=pages[name]
    return bytes(cart)


def verify(core,source,blueprint):
    previous=compile_v5(source,blueprint)
    updated=compile_v6(source,blueprint)
    if updated[2]["new_chr_tiles_v6"]!=0:
        raise AssertionError('New CHR patterns are not permitted in this pass')
    comparisons={}
    for stage in blueprint["screens"]:
        name=stage["id"]
        a=trace(core,room_v5(source,blueprint,name,True,previous),1000,room_controller)
        b=trace(core,room_v6(source,blueprint,name,True,updated),1000,room_controller)
        if a!=b or b[720][0]!=4:
            diff=next((i for i in range(len(a)) if a[i]!=b[i]),None)
            raise AssertionError(f'{name}: v6 changed native controller result at frame {diff}')
        comparisons[name]={"sampled_native_frames":len(b),"identical_player_state":True,
                           "stock_backdrop_cells":updated[2]["native_backdrop_cells"][name]}
    a=trace(core,row_cart(source,blueprint,previous),1770,row_controller)
    b=trace(core,row_cart(source,blueprint,updated),1770,row_controller)
    if a!=b or max(s[3] for s in b if s[0]==4)!=7:
        diff=next((i for i in range(len(a)) if a[i]!=b[i]),None)
        raise AssertionError(f'Native eight-screen traversal changed at frame {diff}')
    return {"scope":"real PAL local art diagnostics only; no objects, pickups, transitions or full playthrough",
            "art":updated[2],"rooms":comparisons,
            "eight_screen_route":{"sampled_frames":len(b),"camera_max":7,"identical_to_v5":True}}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',required=True,type=Path)
    p.add_argument('--core',required=True,type=Path)
    p.add_argument('--blueprint',default=Path(__file__).resolve().parents[1]/'design/blueprints/1-1-bakery.json',type=Path)
    a=p.parse_args()
    source=a.rom.read_bytes()
    blueprint=json.loads(a.blueprint.read_text(encoding='utf-8'))
    with redirect_stdout(sys.stderr):
        result=verify(a.core,source,blueprint)
    print(json.dumps(result,ensure_ascii=False,indent=2))
