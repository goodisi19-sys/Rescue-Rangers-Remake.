#!/usr/bin/env python3
"""Original rooftop pixel art for eleven isolated PAL rooms. Not a CHR allocator."""
from hashlib import sha256
from PIL import Image, ImageDraw
from pal_bakery_art import BG_PAGE, tile_bytes
from pal_bakery_art_v2 import make_room as room_image
from pal_bakery_art_v5 import PAL_SHA, PASSABLE

PALETTE = bytes((15,1,17,33, 15,0,16,32, 15,0x06,0x07,0x17, 15,7,23,39))


def canvas(w,h,fill=0):
    im=Image.new('L',(16*w,16*h),fill)
    return im,ImageDraw.Draw(im)


def moon():
    im,d=canvas(2,2)
    d.ellipse((4,3,28,27),fill=2)
    d.ellipse((11,0,30,22),fill=0)
    d.point((3,26),fill=1)
    return im


def city():
    im,d=canvas(4,4)
    for x,y,w in ((0,32,16),(16,16,16),(32,40,16),(48,8,16)):
        d.rectangle((x,y,x+w-1,63),fill=1)
        d.line((x,y,x+w-1,y),fill=2)
        for yy in range(y+4,61,8):
            for xx in range(x+3,x+w-2,8):
                d.rectangle((xx,yy,xx+1,yy+3),fill=2)
    d.line((55,8,55,0),fill=1)
    return im


def chimney():
    im,d=canvas(2,4)
    d.rectangle((6,12,25,63),fill=1,outline=2)
    d.rectangle((3,8,28,14),fill=1,outline=2)
    for y in range(19,63,8):
        d.line((7,y,24,y),fill=0);x=12+(y//8%2)*7;d.line((x,y,x,y+7),fill=0)
    return im


def dormer():
    im,d=canvas(4,3)
    d.polygon([(0,23),(31,1),(63,23),(57,26),(31,8),(6,26)],fill=2,outline=1)
    d.rectangle((9,25,54,47),fill=1)
    d.rectangle((23,18,40,44),fill=0,outline=2,width=2)
    d.line((31,20,31,43),fill=2);d.line((25,31,38,31),fill=2)
    d.rectangle((26,22,29,29),fill=3)
    return im


def antenna():
    im,d=canvas(2,3)
    d.line((16,3,16,47),fill=2,width=2)
    for y,w in ((7,26),(14,20),(21,14)):
        d.line((16-w//2,y,16+w//2,y),fill=2)
        d.point((16-w//2,y-2),fill=2);d.point((16+w//2,y+2),fill=2)
    d.line((4,47,16,32,28,47),fill=1)
    return im


def vent():
    im,d=canvas(3,3)
    d.polygon([(5,13),(16,5),(44,5),(44,35),(5,35)],fill=1,outline=2)
    d.rectangle((10,15,37,29),fill=0,outline=2)
    for y in range(18,28,4):d.line((12,y,35,y),fill=2)
    d.polygon([(37,35),(44,30),(44,44),(15,44),(5,35)],fill=1,outline=2)
    return im


def tank():
    im,d=canvas(4,4)
    d.ellipse((5,3,58,18),fill=2,outline=1)
    d.rectangle((5,11,58,38),fill=1,outline=2)
    for x in range(11,58,8):d.line((x,13,x,37),fill=0)
    d.ellipse((5,31,58,44),fill=1,outline=2)
    for x in (11,49):d.rectangle((x,43,x+3,63),fill=1)
    d.line((12,46,51,61),fill=1);d.line((51,46,12,61),fill=1)
    return im


def drain():
    im,d=canvas(2,3)
    d.line((6,0,6,31,23,31,23,47),fill=2,width=6)
    d.line((4,0,4,29,21,29,21,47),fill=1,width=2)
    for y in (10,22):d.rectangle((2,y,10,y+2),fill=1)
    return im


def hatch():
    im,d=canvas(2,2)
    d.rectangle((2,6,29,29),fill=1,outline=2,width=2)
    d.rectangle((6,10,25,25),fill=0,outline=1)
    for x in range(9,24,4):d.line((x,11,x,24),fill=2)
    return im


def roof():
    im,d=canvas(1,1,1)
    d.rectangle((0,0,15,2),fill=3);d.rectangle((0,3,15,7),fill=2)
    d.line((0,8,15,8),fill=0);d.line((7,9,7,15),fill=0)
    return im


def brick():
    im,d=canvas(1,1,1)
    d.line((0,7,15,7),fill=0);d.line((0,15,15,15),fill=0)
    d.line((5,0,5,6),fill=0);d.line((12,8,12,14),fill=0)
    d.line((6,0,15,0),fill=2)
    return im


def ledge():
    im,d=canvas(1,1)
    d.rectangle((0,0,15,2),fill=3);d.rectangle((0,3,15,5),fill=2)
    d.line((1,6,14,6),fill=1);d.line((2,7,2,10),fill=1)
    return im


MOTIFS={f.__name__:f for f in (moon,city,chimney,dormer,antenna,vent,tank,drain,hatch)}
ROOMS={
'S01':[('moon',0,1,1),('city',0,0,7),('city',0,4,7),('dormer',2,9,5),('antenna',1,13,1)],
'S02':[('city',0,0,6),('city',0,6,7),('city',0,12,5),('chimney',2,2,4),('antenna',1,12,1)],
'S03':[('city',0,0,7),('dormer',2,6,4),('drain',1,10,6),('chimney',2,13,2)],
'S04':[('moon',0,12,1),('city',0,0,6),('chimney',2,4,3),('tank',1,9,3)],
'S05':[('city',0,0,7),('dormer',2,5,5),('dormer',2,10,3),('antenna',1,2,2)],
'S06':[('moon',0,1,1),('city',0,0,6),('city',0,12,6),('chimney',2,5,2),('vent',1,10,4)],
'S07':[('city',0,0,7),('vent',1,4,4),('vent',1,8,2),('chimney',2,13,1)],
'S08':[('city',0,0,7),('tank',1,2,3),('dormer',2,9,4),('antenna',1,13,1)],
'S09':[('moon',0,12,1),('city',0,0,5),('city',0,4,6),('city',0,8,5),('city',0,12,7),('vent',1,1,7)],
'S10':[('city',0,0,7),('chimney',2,5,2),('drain',1,8,5),('hatch',1,13,10)],
'B01':[('moon',0,1,1),('city',0,0,6),('city',0,8,5),('dormer',2,3,3),('antenna',1,12,2)],
}


def compile_art(source,blueprint):
    if sha256(source).hexdigest()!=PAL_SHA or blueprint['stage']!='2-1':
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
    register(roof(),3,0xd3);register(brick(),2,0xd8);register(ledge(),1,0xc0)
    register(Image.new('L',(16,16),0),0,0x93)
    stars=[]
    for x,y in ((3,5),(12,3),(8,12)):
        im,d=canvas(1,1);d.point((x,y),fill=1);stars.append(register(im,0))
    # Deep background wall: deliberately lower contrast than solid roof lips.
    im,d=canvas(1,1,1);d.line((0,15,15,15),fill=0);d.line((15,0,15,15),fill=0)
    near=register(im,2)
    pages={};counts={}
    for si,screen in enumerate(blueprint['screens']):
        name=screen['id'];rows=screen['rows'];raw=''.join(rows)
        if len(rows)!=15 or any(len(row)!=16 for row in rows):raise ValueError('Bad geometry')
        grid=[stars[(k+si)%3] if k//16<8 and (k*11+si*13)%31==0 else 0x93 for k in range(240)]
        used=set()
        # Continuous distant silhouette, rooted at the bottom of the viewport.
        # Far buildings repeat inexpensive 8px-aligned windows; individual
        # authored large motifs break the outline in each room.
        for x in range(0,16,4):
            y=6+(si+x//4*3)%3
            im=city()
            for gy in range(y,13):
                for dx in range(4):
                    gx=x+dx
                    if rows[gy][gx]!='.':continue
                    dy=min(gy-y,3)
                    grid[gy*16+gx]=register(im.crop((16*dx,16*dy,16*(dx+1),16*(dy+1))),0)
                    used.add(gy*16+gx)
        # Foreground fixtures are drawn into coherent recessed building faces,
        # rather than disconnected silhouettes floating in the night sky.
        for motif,pal,x,y in ROOMS[name]:
            if motif in ('city','moon'):continue
            im=MOTIFS[motif]();w,h=im.width//16,im.height//16
            for gy in range(y+h,13):
                for gx in range(x,min(x+w,16)):
                    if rows[gy][gx]=='.':grid[gy*16+gx]=near;used.add(gy*16+gx)
        for motif,pal,x,y in ROOMS[name]:
            if motif=='city':continue
            if motif not in ('moon','dormer','chimney'):pal=2
            im=MOTIFS[motif]();w,h=im.width//16,im.height//16
            for dy in range(h):
                for dx in range(w):
                    gx,gy=x+dx,y+dy
                    if not(0<=gx<16 and 0<=gy<15) or rows[gy][gx]!='.':continue
                    k=16*gy+gx
                    grid[k]=register(im.crop((16*dx,16*dy,16*(dx+1),16*(dy+1))),pal);used.add(k)
        for k,ch in enumerate(raw):
            if ch=='#':grid[k]=0xd8 if k//16==14 or rows[k//16-1][k%16]=='#' else 0xd3
            elif ch=='=':grid[k]=0xc0
            elif ch=='~' or (k//16>=13 and ch=='.'):grid[k]=0x93
        for k,(v,ch) in enumerate(zip(grid,raw)):
            if (v in (0xd3,0xd8))!=(ch=='#') or (v==0xc0)!=(ch=='='):
                raise ValueError(f'{name}: altered collision mask at {k}')
        pages[name]=bytes(grid);counts[name]=len(used)
    if set(pages)!=set(ROOMS):raise ValueError('Missing authored rooms')
    assert all(out[block+256*p+i]==source[block+256*p+i] for p in range(4) for i in item_meta)
    assert all(out[off+16*i:off+16*i+16]==source[start+15*4096+16*i:start+15*4096+16*i+16] for i in reserved)
    return bytes(out),pages,{'metatiles':len(allocated),'tiles':len(tiles),'reserved_tiles':len(reserved),'decor_cells':counts}


def make_room(source,blueprint,name,art=True,compiled=None):
    return room_image(source,blueprint,name,art,compiled or compile_art(source,blueprint))
