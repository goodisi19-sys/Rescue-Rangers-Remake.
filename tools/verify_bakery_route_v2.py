#!/usr/bin/env python3
"""Verify redesigned geometry using read-only RAM and normal controller input."""
import argparse
import json
from pathlib import Path
from compile_level_blueprint import compile_blueprint, verify_roundtrip

ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT/"design/blueprints/1-1-bakery.json"
NEW=ROOT/"design/variants/bakery-route-v2.json"
NAMES=tuple(f"S{i:02}" for i in range(1,9))

def validate_variant(old,new):
    verify_roundtrip(new,compile_blueprint(new))
    assert old["links"]==new["links"] and old["exitTo"]==new["exitTo"]
    assert [(s["id"],s["role"]) for s in old["screens"]]==[(s["id"],s["role"]) for s in new["screens"]]
    def upper(b):
        return sum(c in "#=" for s in b["screens"] for row in s["rows"][:9] for c in row)
    def count(b,ch):
        return sum(row.count(ch) for s in b["screens"] for row in s["rows"])
    assert (upper(old),upper(new))==(10,70)
    for ch in "bePXD!C":
        assert count(old,ch)==count(new,ch),ch
    assert (count(old,"*"),count(new,"*"))==(8,14)
    for s in new["screens"]:
        rows=s["rows"]
        assert rows[13][0]==rows[13][-1]=="#"
        for y,row in enumerate(rows):
            for x,ch in enumerate(row):
                if ch in "be*PXD!C":
                    assert y<14 and rows[y+1][x] in "#=",(s["id"],x,y)
        assert all((rows[13][x]=="~")== (rows[14][x]=="~") for x in range(16))
    print("PASS: redesigned route structure, supported markers, open pits, unchanged stage links")

def route_controller(blueprint, history, *, objects):
    grid = [screen["rows"] for screen in blueprint["screens"][:8]]
    last_jump=-100
    prev=None
    stuck=0
    def tile(x,y):
        if not (0<=x<2048 and 0<=y<15):return "."
        return grid[x//256][y][(x%256)//16]
    def controller(f):
        nonlocal last_jump,prev,stuck
        if 120<=f<=640 and f%90<12:return {3}
        if f<750 or not history or history[-1][0x40]!=4:return ()
        r=history[-1]
        wx=r[0x13]*256+r[0x10]+r[0xc0]
        y=r[0xc2]
        keys={7}
        if objects and (f-750)%37<14:keys.add(0)
        stuck=stuck+1 if prev==wx else 0
        prev=wx
        row=(y+1)//16
        supported=0<=row<15 and abs(y-row*16)<=2 and any(tile(wx+dx,row) in "#=" for dx in (-5,0,5))
        ahead=any(tile(wx+dx,row) not in "#=" or tile(wx+dx,row-1)=="#" for dx in (12,34))
        if f-last_jump>31 and supported and (ahead or stuck>5 or (f-750)%89<4):last_jump=f
        if f-last_jump<28:keys.add(8)
        return keys
    return controller

def verify(core,source,new):
    from bakery_route_art import build
    from nes_core_smoke import run
    result={}
    for objects in (False,True):
        image,stats=build(source,new,NAMES,objects=objects)
        history=[]
        controller = route_controller(new, history, objects=objects)
        run(core,image,1850,False,input_schedule=controller,observe_ram=lambda f,r:history.append(r))
        reached={}
        for f,r in enumerate(history):
            if f<686 or r[0x40]!=4:continue
            reached.setdefault(r[0x13],f)
            if r[0xc2]>224:raise RuntimeError("Fall during route")
        if list(reached)!=list(range(8)) or history[-1][0x13]!=7 or history[-1][0xc0]<220:
            raise RuntimeError("Did not reach the right end of the populated first row")
        result[str(objects)]={"first_camera_frames":reached,"last_x":history[-1][0xc0],"art_tiles":stats["art_tiles"]}
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rom",type=Path)
    p.add_argument("--core",type=Path)
    a=p.parse_args()
    old=json.loads(OLD.read_text(encoding="utf-8"));new=json.loads(NEW.read_text(encoding="utf-8"))
    validate_variant(old,new)
    if a.rom or a.core:
        if not (a.rom and a.core):p.error("Provide both private ROM and core")
        verify(a.core,a.rom.read_bytes(),new)
