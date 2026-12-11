#!/usr/bin/env python3
"""Private cellar art pass. Native 16x16 collision mask and item tiles retained.

Uses one diagnostic CHR page; not a campaign-wide CHR allocation. No ROM or
stock asset is committed. Motifs are newly drawn NES-indexed pixel art.
"""
from hashlib import sha256
from PIL import Image, ImageDraw
from pal_bakery_art import BG_PAGE, tile_bytes
from pal_bakery_art_v2 import make_room as room_image
from pal_bakery_art_v5 import PAL_SHA, PASSABLE, floor, foundation, platform, wall, cornice, door

# Background stone, oak, wine-red barrels, bright playable edges.
PALETTE = bytes((15,0x07,0x17,0x27, 15,0x06,0x16,0x26,
                 15,0x09,0x19,0x29, 15,0x07,0x27,0x37))


def canvas(w,h,fill=1):
    im=Image.new('L',(16*w,16*h),fill)
    return im,ImageDraw.Draw(im)


def barrel():
    im,d=canvas(2,2,0)
    d.rectangle((0,0,31,31),outline=1)
    d.rounded_rectangle((1,2,30,30),7,fill=2,outline=1,width=2)
    d.ellipse((4,1,27,9),fill=1,outline=3)
    for x in (7,13,19,25):
        d.line((x,10,x-1,24,x+1,28),fill=1)
    for y in (11,23):
        d.rectangle((2,y,29,y+2),fill=0);d.line((3,y,28,y),fill=3)
    d.ellipse((13,16,19,21),fill=1,outline=3)
    return im


def rack():
    im,d=canvas(2,2,0)
    d.rectangle((1,1,30,30),outline=2,width=2)
    for y in (3,17):
        for x in (4,13,22):
            d.rectangle((x+2,y,x+4,y+3),fill=2)
            d.polygon([(x+2,y+3),(x+4,y+3),(x+6,y+5),(x+6,y+11),(x,y+11),(x,y+5)],fill=2,outline=1)
            d.line((x+1,y+7,x+5,y+7),fill=3)
        d.rectangle((2,y+12,29,y+13),fill=1)
    return im


def arch():
    im,d=canvas(3,3,1)
    d.rounded_rectangle((1,1,46,46),12,fill=2,outline=0,width=2)
    d.rounded_rectangle((6,6,41,46),8,fill=0,outline=1,width=2)
    for y in (15,27,39):
        d.line((1,y,5,y),fill=0);d.line((42,y,46,y),fill=0)
    for x in (15,31):d.line((x,2,x,6),fill=0)
    d.rectangle((10,32,37,44),fill=1);d.line((10,32,37,32),fill=2)
    return im


def lamp():
    im,d=canvas(1,2)
    d.line((7,0,7,10),fill=0,width=2)
    d.polygon([(3,10),(12,10),(15,17),(0,17)],fill=2,outline=0)
    d.rectangle((4,17,11,23),fill=3);d.line((4,24,11,24),fill=0)
    return im


def pipes():
    im,d=canvas(2,1)
    d.rectangle((0,5,31,11),fill=2,outline=0)
    d.line((0,6,31,6),fill=3)
    for x in (5,25):d.rectangle((x,3,x+3,13),fill=1,outline=0)
    return im


def niche():
    im,d=canvas(2,2)
    d.rounded_rectangle((1,1,30,31),8,fill=0,outline=2,width=2)
    d.rectangle((5,21,26,26),fill=1)
    d.ellipse((8,13,22,22),fill=2,outline=1)
    d.line((10,15,20,15),fill=3)
    return im


# Room-specific foreground layout remains authored in the blueprint. Props
# are deliberately placed in the background, away from actual support cells.
MOTIFS={f.__name__:f for f in (barrel,rack,arch,lamp,pipes,niche,door)}
ROOMS={
'S01': [('arch',0,1,2),('lamp',1,5,1),('rack',2,7,3),('rack',2,11,3),('pipes',0,8,7)],
'S02': [('barrel',1,1,3),('barrel',1,4,3),('lamp',1,8,1),('barrel',1,11,3),('niche',0,7,5)],
'S03': [('rack',2,1,2),('rack',2,4,2),('rack',2,1,5),('rack',2,4,5),('lamp',1,8,1),('door',3,11,3)],
'S04': [('barrel',1,1,3),('barrel',1,3,3),('arch',0,6,2),('barrel',1,10,3),('barrel',1,12,3),('lamp',1,7,1)],
'S05': [('arch',0,1,2),('niche',0,6,2),('niche',0,9,2),('lamp',1,13,2)],
'S06': [('barrel',1,1,4),('barrel',1,3,4),('barrel',1,5,4),('rack',2,10,2),('lamp',1,8,1)],
'S07': [('rack',2,1,2),('rack',2,4,2),('rack',2,7,2),('rack',2,11,2),('pipes',0,1,5)],
'S08': [('arch',0,1,2),('pipes',0,5,2),('pipes',0,7,2),('lamp',1,9,2),('door',3,13,6)],
'B01': [('rack',2,1,1),('rack',2,4,1),('rack',2,7,1),('barrel',1,1,5),('barrel',1,3,5),('door',3,1,10)],
}


def compile_art(source,blueprint):
    if sha256(source).hexdigest()!=PAL_SHA or blueprint['stage']!='1-2':
        raise ValueError('Wrong PAL source or stage')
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
    register(floor(),3,0xd3);register(foundation(),3,0xd8);register(platform(),3,0xc0)
    register(Image.new('L',(16,16),0),0,0x93)
    stone=register(wall('brick'),0);worn=register(wall('brick',1),0);top=register(cornice(),0)
    panel=register(wall('panel'),0)
    dark=register(Image.new('L',(16,16),0),0)
    pages={};decor_counts={}
    for screen in blueprint['screens']:
        name=screen['id'];rows=screen['rows'];raw=''.join(rows)
        if len(rows)!=15 or any(len(row)!=16 for row in rows):raise ValueError('Bad geometry')
        grid=[worn if (k%16*7+k//16*11)%23==0 else stone for k in range(240)]
        grid[:16]=[top]*16;used=set()
        # Distinct large inset wall bays make props part of a room, not stickers.
        if name in ('S02','S04','S06','B01'):
            for yy in range(2,8):
                for xx in range(1,15):
                    if rows[yy][xx]=='.':grid[yy*16+xx]=dark if 2<yy<7 and xx not in (1,14) else panel
        elif name in ('S03','S07'):
            for yy in range(1,7):
                for xx in range(1,10 if name=='S03' else 15):
                    if rows[yy][xx]=='.':grid[yy*16+xx]=panel
        for motif,pal,x,y in ROOMS[name]:
            im=MOTIFS[motif]();w,h=im.width//16,im.height//16
            for dy in range(h):
                for dx in range(w):
                    gx,gy=x+dx,y+dy
                    if not(0<=gx<16 and 0<=gy<15):continue
                    if rows[gy][gx] in '#=~':continue
                    # Never draw an item silhouette onto a marker, except door art.
                    if rows[gy][gx]!='.' and motif!='door':continue
                    k=16*gy+gx
                    grid[k]=register(im.crop((16*dx,16*dy,16*(dx+1),16*(dy+1))),pal);used.add(k)
        for k,ch in enumerate(raw):
            if ch=='#':grid[k]=0xd8 if k//16==14 else 0xd3
            elif ch=='=':grid[k]=0xc0
            elif ch=='~':grid[k]=0x93
        for k,(v,ch) in enumerate(zip(grid,raw)):
            if (v in (0xd3,0xd8))!=(ch=='#') or (v==0xc0)!=(ch=='=') or (ch=='~' and v!=0x93):
                raise ValueError(f'{name}: altered collision mask at {k}')
        pages[name]=bytes(grid);decor_counts[name]=len(used)
    if set(pages)!=set(ROOMS):raise ValueError('Missing authored rooms')
    assert all(out[block+256*p+i]==source[block+256*p+i] for p in range(4) for i in item_meta)
    assert all(out[off+16*i:off+16*i+16]==source[start+15*4096+16*i:start+15*4096+16*i+16] for i in reserved)
    return bytes(out),pages,{'metatiles':len(allocated),'tiles':len(tiles),'reserved_tiles':len(reserved),'decor_cells':decor_counts}


def make_room(source,blueprint,name,art=True,compiled=None):
    return room_image(source,blueprint,name,art,compiled or compile_art(source,blueprint))
