#!/usr/bin/env python3
"""Experimental raised chair layout on restaurant screen 6.
Uses the original block vocabulary, changes a separate IPS only.
The shared screen may appear repeatedly; this is not a standalone campaign.
"""
import argparse
from pathlib import Path
from rom_patch import validate_rom, digest, apply_ips
from restaurant_screens import screen, build_screen_patch, ppm

SCREEN=6
WALL=(0x93,0x94)

def wallpaper(x,y):
    # Screen 6 checkerboard is 0x94 at (0,7) and 0x93 at (0,8).
    return WALL[(x+y)%2]

def design(src):
    old=screen(src,SCREEN)
    new=bytearray(old)
    # Copy the second chair's 5x5 rectangle one block right and one block up.
    # Preserve the upper shelf and neighbouring table and extend its central leg.
    x0,y0,w,h=6,10,5,5
    def cell(x,y): return y*16+x
    if old[cell(6,10)]!=0xa2 or old[cell(6,12)]!=0xdc or old[cell(10,12)]!=0xd5:
        raise ValueError("Unexpected second chair structure")
    for y in range(y0-1,y0+h-1):
        for x in range(x0+1,x0+w+1):
            if not (x0<=x<x0+w and y0<=y<y0+h) and old[cell(x,y)]!=wallpaper(x,y):
                raise ValueError("Destination is not original empty wallpaper")
    for y in range(y0,y0+h):
        for x in range(x0,x0+w):
            new[cell(x,y)]=wallpaper(x,y)
    for y in range(y0,y0+h):
        for x in range(x0,x0+w):
            v=old[cell(x,y)]
            if v not in WALL:
                new[cell(x+1,y-1)]=v
    new[cell(9,14)]=old[cell(8,14)]
    edits=[[i%16,i//16,a,b] for i,(a,b) in enumerate(zip(old,new)) if a!=b]
    if any(y<9 or not 6<=x<=11 for x,y,_,_ in edits):
        raise AssertionError("Edit escaped the lower chair region")
    return edits

def make_patch(src):
    return build_screen_patch(src,SCREEN,design(src))

def self_test():
    from restaurant_screens import screen_offset
    original=bytearray(0x40010)
    base=screen_offset(SCREEN)
    a=bytearray(wallpaper(x,y) for y in range(15) for x in range(16))
    for x,y,v in [(6,10,0xa2),(6,11,3),(6,12,0xdc),(7,12,0xd1),(8,12,0xd3),(9,12,0xd4),(10,12,0xd5),(8,13,0x10),(8,14,0x11)]:
        a[y*16+x]=v
    original[base:base+240]=a
    src=bytes(original)
    out=apply_ips(src,make_patch(src))
    b=screen(out,SCREEN)
    assert b[9*16+7]==0xa2 and b[11*16+7]==0xdc and b[11*16+11]==0xd5
    assert b[14*16+9]==0x11 and b[:9*16]==a[:9*16]
    assert out[:base]==src[:base] and out[base+240:]==src[base+240:]
    blocked=bytearray(src)
    blocked[base+9*16+7]=0xff
    try: make_patch(bytes(blocked))
    except ValueError: pass
    else: raise AssertionError("Accepted occupied destination")
    print("PASS: raised chair geometry, protected regions, isolated IPS and occupied destination guard")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test",action="store_true")
    parser.add_argument("rom",nargs="?",type=Path)
    parser.add_argument("output",nargs="?",type=Path)
    parser.add_argument("--preview",type=Path)
    args=parser.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.rom or not args.output or args.output.suffix.lower()!=".ips":
        parser.error("Provide original ROM and separate .ips output")
    if args.output.resolve()==args.rom.resolve(): raise ValueError("Cannot overwrite ROM")
    src=args.rom.read_bytes()
    validate_rom(src)
    patch=make_patch(src)
    patched=apply_ips(src,patch)
    if args.preview:
        if args.preview.suffix.lower()!=".ppm" or args.preview.resolve() in (args.output.resolve(),args.rom.resolve()):
            raise ValueError("Preview must be separate PPM file")
        args.preview.write_bytes(ppm(patched,SCREEN))
    args.output.write_bytes(patch)
    print("Changed cells:",len(design(src)),"IPS bytes:",len(patch),"patched sha256:",digest(patched))

if __name__=="__main__":
    main()
