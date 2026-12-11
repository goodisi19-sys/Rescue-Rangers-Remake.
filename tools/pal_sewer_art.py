#!/usr/bin/env python3
"""Original sewer room artwork in a private PAL diagnostic page, not a release allocator."""
from hashlib import sha256
from PIL import Image, ImageDraw
from pal_bakery_art import BG_PAGE, tile_bytes
from pal_bakery_art_v2 import make_room as room_image
from pal_bakery_art_v5 import PAL_SHA, PASSABLE

# Damp masonry, oxidized copper, deep water, pale solid edges.
PALETTE = bytes((15,0x02,0x12,0x22, 15,0x07,0x17,0x27,
                 15,0x01,0x11,0x21, 15,0x00,0x10,0x30))


def canvas(w=1,h=1,fill=1):
    im=Image.new('L',(16*w,16*h),fill)
    return im,ImageDraw.Draw(im)


def stone(worn=False):
    im,d=canvas()
    for y,x in ((0,6),(8,13)):
        d.line((0,y+7,15,y+7),fill=0);d.line((x,y,x,y+7),fill=0)
        d.line((0,y, x-2,y),fill=2)
        for xx,yy in ((2,3),(10,5),(5,11),(14,10)):d.point((xx,yy),fill=0)
    if worn:d.line((8,1,7,3,9,5),fill=0)
    return im


def arch():
    im,d=canvas(4,4,0)
    d.rounded_rectangle((0,0,63,74),radius=27,fill=1,outline=2,width=2)
    d.rounded_rectangle((8,8,55,74),radius=20,fill=0,outline=2,width=2)
    for x,y in ((16,4),(31,0),(47,4),(6,15),(56,15)):
        d.line((x,y,x+(2 if x<32 else -2),y+7),fill=0,width=2)
    for y in (31,43,55):
        d.line((0,y,8,y),fill=0);d.line((55,y,63,y),fill=0)
    d.rectangle((15,34,48,63),fill=1)
    for x in range(18,49,8):d.line((x,34,x,63),fill=0,width=2)
    for y in (35,49):d.line((15,y,48,y),fill=2)
    return im


def pipe(vertical=False):
    im,d=canvas(1,1,0)
    d.rectangle((0,3,15,12),fill=1);d.line((0,4,15,4),fill=2);d.line((0,11,15,11),fill=0)
    for x in (2,13):d.line((x,3,x,12),fill=2)
    return im.transpose(Image.Transpose.ROTATE_90) if vertical else im


def outlet():
    im,d=canvas(4,3,0)
    d.ellipse((2,0,61,46),fill=1,outline=2,width=2)
    d.ellipse((8,5,55,41),fill=0,outline=2,width=2)
    d.arc((10,7,53,39),190,350,fill=1,width=3)
    for x,y in ((10,7),(53,7),(5,23),(58,23),(11,40),(52,40)):d.rectangle((x,y,x+1,y+1),fill=2)
    d.rectangle((19,30,44,35),fill=1);d.line((20,31,43,31),fill=2)
    return im


def sluice():
    im,d=canvas(3,4,0)
    d.rectangle((2,1,45,63),outline=2,width=2)
    for x in range(7,44,8):d.rectangle((x,5,x+2,61),fill=1);d.line((x,5,x,61),fill=2)
    for y in (10,30,50):d.rectangle((3,y,44,y+2),fill=1);d.line((4,y,43,y),fill=2)
    return im


def valve():
    im,d=canvas(2,2,0)
    d.rectangle((13,0,18,31),fill=1);d.ellipse((3,3,28,28),outline=2,width=3)
    for x,y in ((15,4),(4,15),(15,27),(27,15)):d.line((16,16,x,y),fill=2,width=2)
    d.ellipse((12,12,20,20),fill=1,outline=2)
    return im


def lamp():
    im,d=canvas(1,2,0)
    d.line((7,0,7,10),fill=1,width=2);d.polygon(((3,10),(12,10),(15,15),(0,15)),fill=2)
    d.rectangle((4,16,11,22),fill=3);d.line((4,23,11,23),fill=1)
    return im


def floor():
    im,d=canvas();d.rectangle((0,0,15,2),fill=3);d.line((0,3,15,3),fill=0)
    d.rectangle((0,4,15,7),fill=2);d.line((7,9,7,15),fill=0)
    for x,y in ((2,10),(4,14),(11,10),(13,14)):d.point((x,y),fill=2)
    return im


def ledge():
    im,d=canvas(fill=0);d.rectangle((0,0,15,2),fill=3);d.rectangle((0,3,15,6),fill=2)
    d.line((2,7,2,10),fill=1);d.line((13,7,13,10),fill=1)
    return im


def water(surface):
    im,d=canvas(fill=1)
    if surface:
        d.line((0,0,15,0),fill=3);d.line((0,2,5,2,8,4,15,4),fill=2)
    for x,y in ((1,9),(8,13),(10,6)):d.line((x,y,x+3,y),fill=2)
    return im


MOTIFS={'arch':arch,'outlet':outlet,'sluice':sluice,'valve':valve,'lamp':lamp,
        'pipe':pipe,'vertical':lambda:pipe(True)}
ROOMS={
'S01':[('arch',0,1,2),('sluice',1,10,3),('lamp',1,7,1),('valve',1,5,6)],
'S02':[('outlet',1,5,3),('arch',0,11,2),('vertical',1,2,5),('lamp',1,1,2)],
'S03':[('arch',0,1,2),('arch',0,7,2),('valve',1,12,6),('lamp',1,5,1)],
'S04':[('outlet',1,1,3),('outlet',1,6,3),('sluice',1,10,6),('lamp',1,14,1)],
'S05':[('sluice',1,1,2),('valve',1,6,4),('arch',0,10,1),('lamp',1,8,1)],
'S06':[('outlet',1,1,4),('outlet',1,10,4),('valve',1,7,3),('lamp',1,6,1)],
'S07':[('arch',0,1,1),('sluice',1,6,1),('arch',0,11,1),('lamp',1,5,2)],
'S08':[('outlet',1,5,2),('sluice',1,12,4),('arch',0,0,3),('valve',1,10,2)],
'S09':[('arch',0,1,3),('valve',1,6,3),('sluice',1,11,6),('lamp',1,10,2)],
'B01':[('arch',0,1,2),('outlet',1,8,3),('sluice',1,2,9),('lamp',1,6,1)],
}


def compile_art(source,blueprint):
    if sha256(source).hexdigest()!=PAL_SHA or blueprint['stage']!='2-2':raise ValueError('Wrong PAL source or stage')
    out=bytearray(source);start=16+8*16384;off=start+BG_PAGE*4096;block=0xc010
    out[off:off+4096]=source[start+15*4096:start+16*4096]
    out[0xb9c5]=BG_PAGE;out[0xf12e:0xf13e]=PALETTE
    item_meta=tuple(range(0xf0,0x100))+(0xcf,)
    reserved=set(range(32))|{source[block+256*p+i] for i in item_meta for p in range(4)}
    free_tiles=iter(i for i in range(256) if i not in reserved)
    free_meta=iter(PASSABLE);tiles={};metas={};allocated={}
    existing={source[start+15*4096+16*i:start+15*4096+16*i+16]:i for i in sorted(reserved)}
    def register(im,pal,mid=None):
        key=(pal,im.tobytes())
        if mid is None:
            if key in metas:return metas[key]
            mid=next(free_meta);metas[key]=mid
        if mid in allocated:raise ValueError('Repeated metatile')
        allocated[mid]=key
        for p,(x,y) in enumerate(((0,0),(8,0),(0,8),(8,8))):
            tile=tile_bytes(im.crop((x,y,x+8,y+8)))
            if tile not in tiles:
                tid=existing.get(tile)
                if tid is None:
                    tid=next(free_tiles);out[off+16*tid:off+16*tid+16]=tile
                tiles[tile]=tid
            out[block+256*p+mid]=tiles[tile]
        a=block+0x400+mid//4;shift=2*(mid%4)
        out[a]=(out[a]&~(3<<shift))|(pal<<shift)
        return mid
    register(floor(),3,0xd3);register(stone(),3,0xd8);register(ledge(),3,0xc0)
    # Water art stays the native empty collision class; falling is not swimming.
    water_top=register(water(False),2,0x93);water_deep=water_top
    brick=register(stone(),0);worn=register(stone(True),0);dark=register(stone(True).point([0,0,1]+[0]*253),0)
    horizontal=register(pipe(),1);vertical=register(pipe(True),1)
    pages={};counts={}
    for si,screen in enumerate(blueprint['screens']):
        name=screen['id'];rows=screen['rows'];raw=''.join(rows)
        if len(rows)!=15 or any(len(row)!=16 for row in rows):raise ValueError('Bad geometry')
        grid=[worn if (k*13+si*7)%23==0 else brick for k in range(240)]
        grid[:16]=[horizontal]*16;used=set()
        for x in (0,15):
            for y in range(1,13):
                if rows[y][x]=='.':grid[y*16+x]=vertical
        # Broad recessed alcoves: dark behind the machinery, wall pillars at the edges.
        for y in range(2,9):
            for x in range(1,15):
                if (x+si)%7!=0 and rows[y][x]=='.':grid[y*16+x]=dark
        # Continuous pipe runs attached to the ceiling and vertical risers.
        for x in range(1,15):
            y=1 if si%3!=1 else 2
            if rows[y][x]=='.':grid[y*16+x]=horizontal;used.add(y*16+x)
        for x in (4+si%3,12-si%3):
            for y in range(2,10):
                if rows[y][x]=='.':grid[y*16+x]=vertical;used.add(y*16+x)
        for motif,pal,x,y in ROOMS[name]:
            im=MOTIFS[motif]();w,h=im.width//16,im.height//16
            for dy in range(h):
                for dx in range(w):
                    gx,gy=x+dx,y+dy
                    if not(0<=gx<16 and 0<=gy<15) or rows[gy][gx]!='.':continue
                    k=16*gy+gx;grid[k]=register(im.crop((16*dx,16*dy,16*(dx+1),16*(dy+1))),pal);used.add(k)
        for k,ch in enumerate(raw):
            y,x=divmod(k,16)
            if ch=='#':grid[k]=0xd8 if y and rows[y-1][x]=='#' else 0xd3
            elif ch=='=':grid[k]=0xc0
            elif ch=='~':grid[k]=water_deep if y and rows[y-1][x]=='~' else water_top
        for k,(v,ch) in enumerate(zip(grid,raw)):
            if (v in (0xd3,0xd8))!=(ch=='#') or (v==0xc0)!=(ch=='=') or (v in (water_top,water_deep))!=(ch=='~'):
                raise ValueError(f'{name}: altered collision mask at {k}')
        pages[name]=bytes(grid);counts[name]=len(used)
    if set(pages)!=set(ROOMS):raise ValueError('Missing authored rooms')
    assert all(out[block+256*p+i]==source[block+256*p+i] for p in range(4) for i in item_meta)
    assert all(out[off+16*i:off+16*i+16]==source[start+15*4096+16*i:start+15*4096+16*i+16] for i in reserved)
    return bytes(out),pages,{'metatiles':len(allocated),'tiles':len(tiles),'reserved_tiles':len(reserved),'decor_cells':counts}


def make_room(source,blueprint,name,art=True,compiled=None):
    return room_image(source,blueprint,name,art,compiled or compile_art(source,blueprint))
