#!/usr/bin/env python3
"""Hand-authored original NES bakery art: three-screen private PAL pilot.

Requires Pillow; writes a local diagnostic cartridge only. No stock tile data
is embedded in this source. The original source ROM stays immutable.
"""
import argparse
import json
from hashlib import sha256
from pathlib import Path
from PIL import Image, ImageDraw

PAL_SHA = "317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da"
PALETTES = bytes([0x0f,0x01,0x11,0x21, 0x0f,0x07,0x17,0x27,
                  0x0f,0x06,0x16,0x36, 0x0f,0x00,0x10,0x20])
BG_PAGE = 27


def motif(w,h,bg=1):
    im=Image.new("L",(16*w,16*h),bg)
    return im,ImageDraw.Draw(im)


def wall():
    im,d=motif(1,1)
    d.line((0,7,15,7),fill=0)
    d.line((0,15,15,15),fill=0)
    d.line((3,0,3,6),fill=0)
    d.line((11,8,11,14),fill=0)
    d.line((4,0,14,0),fill=2)
    d.line((0,8,10,8),fill=2)
    return im


def window():
    im,d=motif(4,4,0)
    d.rounded_rectangle((1,1,62,62),radius=9,fill=2,outline=3,width=2)
    d.rounded_rectangle((6,6,57,56),radius=5,fill=1,outline=0,width=2)
    d.ellipse((41,10,52,21),fill=3)
    d.ellipse((45,8,55,18),fill=1)
    for x,y in [(13,17),(25,12),(34,21),(11,34),(49,31),(20,38)]:
        d.point((x,y),fill=3)
    for x,y,w in [(7,37,11),(18,43,9),(27,35,13),(40,43,17)]:
        d.rectangle((x,y,x+w,56),fill=0)
        d.line((x,y,x+w,y),fill=2)
        for xx in range(x+3,x+w,5):
            d.point((xx,y+4),fill=3)
    d.rectangle((30,6,33,56),fill=2)
    d.rectangle((6,29,57,32),fill=2)
    d.line((30,6,30,56),fill=3)
    d.line((6,29,57,29),fill=3)
    d.rectangle((0,58,63,61),fill=3)
    d.rectangle((0,62,63,63),fill=0)
    return im


FONT={
    'B':['11110','10001','10001','11110','10001','10001','11110'],
    'A':['01110','10001','10001','11111','10001','10001','10001'],
    'K':['10001','10010','10100','11000','10100','10010','10001'],
    'E':['11111','10000','10000','11110','10000','10000','11111'],
    'R':['11110','10001','10001','11110','10100','10010','10001'],
    'Y':['10001','10001','01010','00100','00100','00100','00100'],
}


def sign():
    im,d=motif(4,2,1)
    d.rounded_rectangle((2,3,61,28),radius=5,fill=0,outline=3,width=2)
    d.rectangle((7,8,56,23),outline=2)
    for j,c in enumerate('BAKERY'):
        for y,r in enumerate(FONT[c]):
            for x,v in enumerate(r):
                if v=='1':
                    d.point((14+j*6+x,12+y),fill=3)
    for x in (10,53):
        d.line((x,13,x,18),fill=2)
        d.line((x-2,14,x+2,16),fill=2)
    return im


def oven():
    im,d=motif(4,4,1)
    d.rectangle((1,0,62,63),fill=2,outline=0,width=2)
    d.rectangle((4,3,59,61),outline=3,width=1)
    for y in (10,42):
        d.rectangle((7,y,56,y+20),fill=0,outline=3,width=2)
        d.rectangle((12,y+5,51,y+15),fill=1)
        d.line((12,y+16,51,y+16),fill=2)
        for x in (17,29,41):
            d.ellipse((x,y+8,x+9,y+15),fill=2)
            d.line((x+3,y+10,x+6,y+8),fill=3)
        d.rectangle((22,y+21,41,y+23),fill=3)
    d.rectangle((6,33,57,38),fill=0)
    d.rectangle((10,34,13,36),fill=3)
    d.rectangle((16,34,19,36),fill=3)
    d.rectangle((51,34,53,36),fill=2)
    return im


def shelf():
    im,d=motif(4,3,1)
    for y in (0,24):
        d.rectangle((1,y+1,62,y+22),fill=0,outline=2,width=2)
        for x in (8,24,40):
            d.ellipse((x,y+9,x+13,y+18),fill=2,outline=3)
            d.line((x+4,y+11,x+7,y+9),fill=3)
            d.line((x+8,y+13,x+11,y+10),fill=3)
        d.rectangle((0,y+19,63,y+22),fill=2)
        d.line((0,y+19,63,y+19),fill=3)
    return im


def sack():
    im,d=motif(2,2,1)
    d.polygon([(10,3),(22,3),(20,7),(27,13),(29,27),(25,30),
               (6,30),(3,26),(5,13),(12,7)],fill=2,outline=0)
    d.line((10,3,22,3),fill=3)
    d.line((8,13,12,9),fill=3)
    d.rectangle((9,17,23,22),fill=0)
    d.line((12,19,20,19),fill=3)
    return im


def ground(platform=False):
    im,d=motif(1,1,1)
    if platform:
        d.rectangle((0,0,15,3),fill=3)
        d.rectangle((0,4,15,6),fill=2)
        d.rectangle((0,7,15,15),fill=0)
        d.line((2,7,13,7),fill=1)
    else:
        d.rectangle((0,0,15,2),fill=3)
        d.rectangle((0,3,15,5),fill=2)
        d.rectangle((0,6,15,15),fill=1)
        d.line((0,10,15,10),fill=0)
        d.line((4,11,4,15),fill=0)
        d.line((12,6,12,9),fill=0)
        d.line((5,11,14,11),fill=2)
    return im


def tile_bytes(im):
    v=list(im.getdata())
    return bytes(sum(((v[y*8+x]>>plane)&1)<<(7-x) for x in range(8))
                 for plane in range(2) for y in range(8))


def build_art(source, base, maps, ids):
    if sha256(source).hexdigest()!=PAL_SHA:
        raise ValueError('Wrong PAL source')
    cart=bytearray(base)
    chrbase=16+8*16384
    off=chrbase+BG_PAGE*4096
    stock=source[chrbase+15*4096:chrbase+16*4096]
    cart[off:off+4096]=stock
    cart[0xb9c5]=BG_PAGE
    cart[0xf12e:0xf13e]=PALETTES
    # Page 27 is borrowed in this pilot only; it is NOT globally free.
    tilemap={}
    free=iter(range(32,224))
    metas={}
    deco=iter(ids)
    block=0xc010

    def register(im,pal,forced=None):
        key=(pal,im.tobytes())
        if forced is None and key in metas:
            return metas[key]
        mid=next(deco) if forced is None else forced
        for plane,(x,y) in enumerate([(0,0),(8,0),(0,8),(8,8)]):
            payload=tile_bytes(im.crop((x,y,x+8,y+8)))
            if payload not in tilemap:
                tid=next(free)
                tilemap[payload]=tid
                cart[off+16*tid:off+16*tid+16]=payload
            cart[block+256*plane+mid]=tilemap[payload]
        a=block+0x400+mid//4
        s=2*(mid%4)
        cart[a]=(cart[a]&~(3<<s))|(pal<<s)
        if forced is None:
            metas[key]=mid
        return mid

    wall_id=register(wall(),1,0x93)
    register(ground(),1,0xd3)
    register(ground(True),1,0xc0)
    scenes=[
        [(window(),0,1,2),(sign(),1,6,2),(shelf(),1,10,6)],
        [(oven(),2,1,3),(shelf(),1,7,3),(sack(),3,13,8)],
        [(window(),0,1,2),(shelf(),1,7,4),(sack(),3,12,8)],
    ]
    for i,raw in enumerate(maps):
        rows=raw.split('/')
        rows=['.'*16]*(15-len(rows))+rows
        grid=[wall_id]*240
        for im,pal,x,y in scenes[i]:
            for dy in range(im.height//16):
                for dx in range(im.width//16):
                    gx,gy=x+dx,y+dy
                    if gx>=16 or gy>=15:
                        continue
                    if rows[gy][gx]=='.':
                        grid[gy*16+gx]=register(
                            im.crop((16*dx,16*dy,16*(dx+1),16*(dy+1))),pal)
        for k,ch in enumerate(''.join(rows)):
            if ch=='#':
                grid[k]=0xd3
            elif ch=='=':
                grid[k]=0xc0
        n=5+i
        lo=source[16+n-1]
        hi=source[272+n-1]
        p=16+(hi>>6)*0x4000+((hi&63)<<8)+lo
        cart[p:p+240]=bytes(grid)
    print('metatiles',len(metas)+3,'8x8 tiles',len(tilemap))
    return bytes(cart)


def make_probe(source, blueprint):
    """Standalone three-screen preview; deliberately not a campaign installer."""
    if sha256(source).hexdigest()!=PAL_SHA:
        raise ValueError('Wrong PAL source')
    if blueprint.get('stage')!='1-1':
        raise ValueError('This pilot is only for the Bakery')
    screens={screen['id']:screen['rows'] for screen in blueprint['screens']}
    maps=[screens[name] for name in ('S01','S02','S03')]
    if any(len(rows)!=15 or any(len(row)!=16 for row in rows) for rows in maps):
        raise ValueError('Invalid blueprint geometry')
    base=bytearray(source)
    layout=bytearray(64)
    scroll=bytearray(64)
    spawn=None
    for i,rows in enumerate(maps):
        for y,row in enumerate(rows):
            if 'P' in row:
                spawn=(row.index('P')*16+8,(y+1)*16)
        n=5+i
        lo=source[16+n-1]
        hi=source[272+n-1]
        p=16+(hi>>6)*0x4000+((hi&63)<<8)+lo
        base[p:p+240]=bytes({'#':0xd3,'=':0xc0}.get(ch,0x93)
                            for row in rows for ch in row)
        layout[16+i]=n
        scroll[16+i]=0x80 if i<2 else 0
    if spawn is None or any('~' in row for rows in maps for row in rows):
        raise ValueError('Unexpected pilot spawn or hazard')
    base[0xde7a:0xde7a+64]=layout
    base[0xe0ba:0xe0ba+64]=scroll
    if source[0xff3e:0xff40]!=b'\xff\xff':
        raise ValueError('Occupied stream space')
    c=0xb9c5
    base[c+15:c+17]=(0xff3e-0x4010).to_bytes(2,'little')
    base[c+13:c+15]=(0xff3f-0x4010).to_bytes(2,'little')
    base[c+2:c+6]=bytes((0,2,*spawn))
    base[c+19]=3
    return build_art(source,bytes(base),['/'.join(rows) for rows in maps],
                     [i for i in range(0x60,0xa0) if i!=0x93])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom',type=Path)
    parser.add_argument('blueprint',type=Path)
    parser.add_argument('--out',required=True,type=Path)
    args=parser.parse_args()
    if args.out.suffix.lower()!='.nes' or args.out.resolve()==args.rom.resolve():
        parser.error('Choose a new private .nes output')
    cart=make_probe(args.rom.read_bytes(),
                    json.loads(args.blueprint.read_text(encoding='utf-8')))
    with args.out.open('xb') as f:
        f.write(cart)
    print('Private pilot SHA256:',sha256(cart).hexdigest())
