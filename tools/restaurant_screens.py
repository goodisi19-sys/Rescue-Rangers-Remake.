#!/usr/bin/env python3
"""Offline restaurant screen decoder. Only screen IDs 5,6,7 are supported.
Preview emits local PPM images from the user's ROM. Do not commit extracted assets.
The ROM layout is inferred and checked against independent diagnostic captures.
"""
import argparse
from pathlib import Path
from rom_patch import validate_rom, digest, build_ips, apply_ips
from restaurant_layout import first_stage, read_range

WIDTH, HEIGHT = 16, 15
BASE, STRIDE = 0x120, 240
CHR_BASE = 0x20010
# Approximate RGB rendering palette, not a claim of analog NES color accuracy.
RGB = bytes.fromhex("666666 002A88 1412A7 3B00A4 5C007E 6E0040 6C0600 561D00 333500 0B4800 005200 004F08 00404D 000000 000000 000000 ADADAD 155FD9 4240FF 7527FE A01ACC B71E7B B53120 994E00 6B6D00 388700 0C9300 008F32 007C8D 000000 000000 000000 FFFFFF 64B0FF 9290FF C676FF F36AFF FE6ECC FE8170 EA9E22 BCBE00 88D800 5CE430 45E082 48CDDE 4F4F4F 000000 000000 FFFFFF C0DFFF D3D2FF E8C8FF FBC2FF FFC4EA FFC9C7 FFD5A0 ECE891 D5F491 C4F7AB BDF4CC BDEFF2 B8B8B8 000000 000000")

def screen_offset(screen):
    if type(screen) is not int or screen not in (5,6,7):
        raise ValueError("Only restaurant screen IDs 5–7 are supported")
    return BASE+screen*STRIDE

def screen(data, screen_id):
    return read_range(data,screen_offset(screen_id),STRIDE)

def pixel_indices(data, screen_id):
    stage=first_stage(data)
    blocks=read_range(data,stage["pointers"]["blocks"],0x440)
    palette=read_range(data,stage["pointers"]["palette"],16)
    chr_data=read_range(data,CHR_BASE+stage["background_bank"]*4096,4096)
    out=bytearray(256*240)
    for i,block in enumerate(screen(data,screen_id)):
        bx,by=i%WIDTH*16,i//WIDTH*16
        attr=(blocks[0x400+block//4]>>((block%4)*2))&3
        for q in range(4):
            t=blocks[q*256+block]*16
            tx,ty=(q%2)*8,(q//2)*8
            for y in range(8):
                lo,hi=chr_data[t+y],chr_data[t+y+8]
                for x in range(8):
                    c=((lo>>(7-x))&1)|(((hi>>(7-x))&1)<<1)
                    out[(by+ty+y)*256+bx+tx+x]=palette[attr*4+c]&63
    return bytes(out)

def ppm(data, screen_id):
    return b"P6\n256 240\n255\n"+b"".join(RGB[i*3:i*3+3] for i in pixel_indices(data,screen_id))

def build_screen_patch(data, screen_id, edits):
    """Cell edits [x,y,old,new]. Expected original block required for every edit.
    Shared screen IDs may affect multiple occurrences; no claim of safe collision.
    """
    base=screen_offset(screen_id)
    manifest={"source_sha256":digest(data),"edits":[]}
    for x,y,old,new in edits:
        if any(type(n) is not int for n in (x,y,old,new)) or not(0<=x<WIDTH and 0<=y<HEIGHT and 0<=old<=255 and 0<=new<=255):
            raise ValueError("Invalid cell")
        off=base+y*WIDTH+x
        if data[off]!=old:
            raise ValueError("Original block mismatch")
        manifest["edits"].append({"offset":off,"before_sha256":digest(bytes([old])),"data_hex":bytes([new]).hex()})
    return build_ips(data,manifest)

def self_test():
    assert screen_offset(5)==0x5D0 and screen_offset(6)==0x6C0 and screen_offset(7)==0x7B0
    data=bytearray(0x40010)
    data[0x1DA56:0x1DA58]=(0xB9B5).to_bytes(2,"little")
    c=bytearray(25)
    c[0]=15
    c[3]=2
    for i,p in [(7,0xde7a),(9,0xe0ba),(11,0xc010),(13,0xe75c),(15,0xe401),(22,0xf12e)]:
        c[i:i+2]=(p-0x4010).to_bytes(2,"little")
    data[0xb9c5:0xb9c5+25]=c
    data[0xe401]=data[0xe75c]=255
    data[0xf12e:0xf13e]=bytes(range(16))
    data[0x20010+15*4096]=128
    data[0xc010+0x400]=2
    src=bytes(data)
    rendered=pixel_indices(src,5)
    assert len(rendered)==256*240 and rendered[0]==9 and rendered[1]==8
    assert ppm(src,5).startswith(b"P6\n256 240\n255\n")
    patched=apply_ips(src,build_screen_patch(src,5,[(15,14,0,9)]))
    assert patched[0x5d0+239]==9 and sum(a!=b for a,b in zip(src,patched))==1
    for bad in ([(16,0,0,1)],[(0,0,9,1)],[(0,0,0,1),(0,0,0,2)]):
        try: build_screen_patch(src,5,bad)
        except ValueError: pass
        else: raise AssertionError("Unsafe edit accepted")
    print("PASS: screen offsets, planar metatiles, palette, CHR pixels, local preview, isolated edits and guards")

def main():
    import json
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    sub.add_parser("self-test")
    for mode in ("preview","patch"):
        p=sub.add_parser(mode)
        p.add_argument("rom",type=Path)
        p.add_argument("screen",type=int)
        p.add_argument("output",type=Path)
        if mode=="patch": p.add_argument("edits",type=Path)
    args=parser.parse_args()
    if args.command=="self-test":
        self_test()
        return
    data=args.rom.read_bytes()
    validate_rom(data)
    if args.output.resolve()==args.rom.resolve(): raise ValueError("Cannot overwrite ROM")
    if args.command=="preview":
        if args.output.suffix.lower()!=".ppm": raise ValueError("Use PPM output")
        args.output.write_bytes(ppm(data,args.screen))
    else:
        if args.output.suffix.lower()!=".ips": raise ValueError("Use IPS output")
        args.output.write_bytes(build_screen_patch(data,args.screen,json.loads(args.edits.read_text())))

if __name__=="__main__":
    main()
