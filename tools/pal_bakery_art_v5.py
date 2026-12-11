"""Bakery visual pass v5. Private PAL probe, not a release allocator.

Only actual # cells receive solid art, = cells receive one-way art. Empty
background motifs cannot acquire a solid ID. The classic ROM is immutable.
"""
from hashlib import sha256
from PIL import Image, ImageDraw
from pal_bakery_art import BG_PAGE, tile_bytes, FONT
from pal_bakery_art_v2 import make_room as _room

PAL_SHA = "317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da"
# Distinct warm/cool wall palettes, warm oven accents, bright collision surfaces.
PALETTE = bytes([15,1,17,33, 15,23,39,55, 15,6,22,54, 15,7,39,55])
PASSABLE = tuple(i for i in range(0x40,0xa0) if i!=0x93)
SOLIDS = (0xd0,0xd1,0xd2,0xd3,0xd4,0xd5,0xd6,0xd7,0xd8)

def canvas(w,h,fill=1):
    im=Image.new('L',(16*w,16*h),fill)
    return im,ImageDraw.Draw(im)

def wall(style,variant=0):
    im,d=canvas(1,1)
    if style=='tile':
        d.line((15,0,15,15),fill=0);d.line((0,15,15,15),fill=0)
        d.line((1,1,13,1),fill=2);d.line((1,2,1,5),fill=2)
    elif style=='brick':
        d.line((0,7,15,7),fill=0);d.line((0,15,15,15),fill=0)
        d.line((4,0,4,6),fill=0);d.line((12,8,12,14),fill=0)
        d.line((6,0,13,0),fill=2);d.line((1,8,8,8),fill=2)
    else:
        d.line((15,0,15,15),fill=0);d.line((1,1,1,14),fill=1)
        d.line((2,14,13,14),fill=0)
    if variant:
        d.line((4,4,7,5,7,8,10,9),fill=0)
    return im

def window():
    im,d=canvas(3,3)
    d.rectangle((0,0,47,47),fill=0,outline=2,width=2)
    d.ellipse((30,7,39,16),fill=3);d.ellipse((34,5,42,13),fill=0)
    for x,y in ((11,9),(20,13),(10,22),(35,25)):d.point((x,y),fill=3)
    for x in (4,12,28,36):
        d.rectangle((x,33,x+7,42),fill=1);d.point((x+3,36),fill=2)
    d.rectangle((22,5,24,42),fill=2);d.rectangle((5,22,42,24),fill=2)
    return im

def sign():
    im,d=canvas(4,1)
    d.rectangle((0,0,63,15),outline=2)
    for j,c in enumerate('BAKERY'):
        for y,r in enumerate(FONT[c]):
            for x,v in enumerate(r):
                if v=='1':d.point((14+j*6+x,4+y),fill=3)
    return im

def bread():
    im,d=canvas(3,2)
    for y in (0,16):
        d.rectangle((1,y+1,46,y+14),fill=2,outline=1)
        for x in (4,20,36):
            d.ellipse((x,y+3,x+8,y+10),fill=3)
            d.line((x+2,y+5,x+5,y+4),fill=1)
    return im

def oven():
    im,d=canvas(3,3)
    d.rectangle((2,2,45,45),fill=2,outline=1,width=2)
    d.rectangle((6,7,41,26),fill=1,outline=3)
    for x in (9,19,29):d.ellipse((x,15,x+7,22),fill=3)
    d.rectangle((18,28,29,30),fill=1)
    d.rectangle((8,36,39,39),fill=1)
    return im

def trays():
    im,d=canvas(3,3)
    # Recessed warm bakery cabinet. Broad metal pans with golden buns.
    d.rectangle((1,1,46,46),fill=0,outline=2,width=2)
    for y in (3,19,35):
        for x in (4,20,36):
            d.ellipse((x,y+3,x+8,y+10),fill=3)
            d.line((x+2,y+5,x+5,y+5),fill=2)
        d.rectangle((2,y+11,45,y+13),fill=2)
        d.line((2,y+13,45,y+13),fill=1)
    d.line((1,2,1,45),fill=2);d.line((46,2,46,45),fill=2)
    return im

def mixer():
    im,d=canvas(2,2)
    d.rectangle((4,4,27,11),fill=3);d.rectangle((23,10,27,26),fill=2)
    d.line((13,11,13,19),fill=2);d.arc((10,15,16,21),0,180,fill=2)
    d.polygon([(3,20),(22,20),(19,28),(6,28)],fill=2,outline=3)
    return im

def vent():
    im,d=canvas(3,2)
    d.rectangle((2,2,45,29),outline=2,width=2)
    for y in range(7,25,4):d.rectangle((7,y,40,y+1),fill=2)
    return im

def door():
    im,d=canvas(2,3)
    d.rectangle((0,0,31,47),fill=2,outline=3,width=2)
    d.rectangle((5,6,26,47),fill=0)
    d.rectangle((20,29,22,32),fill=3)
    # No extra ledge: real supporting platform is drawn separately.
    return im

def utensils():
    im,d=canvas(1,2)
    for x in (4,11):
        d.line((x,4,x,17),fill=2,width=2);d.ellipse((x-2,17,x+2,24),outline=3)
    return im

def flour_label():
    im,d=canvas(1,1)
    d.rectangle((1,1,14,14),outline=2)
    d.line((8,3,8,12),fill=3)
    for y in (4,7,10):d.line((4,y,8,y+2,12,y),fill=3)
    return im

def floor():
    im,d=canvas(1,1)
    d.rectangle((0,0,15,2),fill=3);d.rectangle((0,3,15,5),fill=2)
    d.rectangle((0,6,15,15),fill=1);d.line((7,8,7,15),fill=0)
    return im

def foundation():
    im,d=canvas(1,1)
    d.rectangle((0,0,15,15),fill=1);d.line((0,15,15,15),fill=0);d.line((11,0,11,15),fill=0)
    return im

def platform():
    im,d=canvas(1,1,0)
    d.rectangle((0,0,15,2),fill=3);d.rectangle((0,3,15,6),fill=2);d.line((0,7,15,7),fill=1)
    return im

def sack():
    im,d=canvas(1,1,1)
    # A full one-metatile collision step, tied flour sack rather than box.
    d.polygon([(5,0),(10,0),(9,3),(13,5),(15,12),(12,15),(3,15),(0,12),(2,5),(6,3)],fill=3,outline=0)
    d.line((4,3,11,3),fill=2);d.line((3,6,2,10),fill=2)
    d.line((7,6,7,12),fill=1);d.line((5,7,7,9,10,7),fill=1)
    return im

def cart():
    im,d=canvas(3,2,1)
    d.rectangle((0,0,47,3),fill=3);d.rectangle((0,4,47,7),fill=2)
    d.rectangle((0,8,47,31),fill=1);d.rectangle((2,9,45,18),outline=2)
    d.line((0,20,47,20),fill=2)
    for x in (3,35):
        d.ellipse((x,22,x+9,31),fill=0,outline=2);d.point((x+4,26),fill=3)
    return im

def cornice():
    im,d=canvas(1,1)
    d.rectangle((0,0,15,4),fill=0);d.line((0,5,15,5),fill=2)
    d.line((0,7,15,7),fill=0);d.rectangle((5,1,10,3),fill=1)
    return im

def duct():
    im,d=canvas(1,1)
    d.rectangle((3,0,12,15),fill=2,outline=0)
    d.line((5,1,5,14),fill=3);d.line((10,1,10,14),fill=1)
    return im

def utensil_rail():
    im,d=canvas(2,2)
    d.rectangle((1,3,30,5),fill=2)
    for x in (5,15,25):
        d.line((x,6,x,18),fill=2);d.ellipse((x-2,18,x+2,24),outline=3)
    return im

def flour_niche():
    im,d=canvas(2,2)
    d.rectangle((1,1,30,30),fill=0,outline=2)
    for x in (2,17):
        d.polygon([(x+5,4),(x+9,4),(x+8,8),(x+13,14),(x+14,25),(x+11,28),(x+2,28),(x,24),(x+1,15),(x+6,8)],fill=3,outline=1)
        d.line((x+4,8,x+10,8),fill=2);d.line((x+6,16,x+6,22),fill=1)
    return im

def plates():
    im,d=canvas(1,1)
    for y in (4,7,10):
        d.ellipse((2,y,13,y+4),fill=2,outline=1);d.line((4,y,11,y),fill=3)
    return im

MOTIFS={f.__name__:f for f in (window,sign,bread,oven,trays,mixer,vent,door,utensils,flour_label,cornice,duct,utensil_rail,flour_niche,plates)}
# Placement uses the actual authored D/X marker coordinate (bottom-left).
SCENES={
'S01':('panel',1,[('window',0,1,2),('sign',1,6,1),('bread',1,6,3),('bread',1,11,3),('utensil_rail',1,2,7),('flour_label',1,9,9)]),
'S02':('panel',1,[('utensil_rail',1,1,2),('oven',2,5,3),('trays',1,11,3),('plates',1,4,8),('plates',1,8,8)]),
'S03':('brick',1,[('flour_niche',1,1,3),('flour_niche',1,4,3),('door',3,12,5),('utensil_rail',1,8,2)]),
'S04':('brick',2,[('oven',2,1,4),('oven',2,6,4),('oven',2,11,4),('vent',1,6,1)]),
'S05':('panel',1,[('trays',1,1,3),('trays',1,6,2),('trays',1,12,3),('plates',1,3,9),('plates',1,8,8),('plates',1,12,9)]),
'S06':('panel',1,[('window',0,1,2),('mixer',1,6,4),('utensil_rail',1,11,2),('flour_niche',1,11,6),('plates',1,7,8)]),
'S07':('panel',1,[('vent',1,1,2),('vent',1,6,2),('vent',1,11,2),('utensil_rail',1,5,6)]),
'S08':('brick',1,[('trays',1,1,2),('utensil_rail',1,6,2),('trays',1,12,2),('flour_niche',1,1,6),('plates',1,8,8)]),
'S09':('brick',1,[('vent',1,1,2),('flour_niche',1,6,3),('bread',1,11,2),('door',3,12,10)]),
'B01':('panel',1,[('bread',1,1,1),('bread',1,6,1),('bread',1,11,1),('trays',1,1,4),('flour_niche',1,13,8),('door',3,1,10)])}

def compile_art(source,blueprint):
    if sha256(source).hexdigest()!=PAL_SHA or blueprint['stage']!='1-1':raise ValueError('Wrong PAL source or stage')
    base=bytearray(source);start=16+8*16384;off=start+BG_PAGE*4096;block=0xc010
    base[off:off+4096]=source[start+15*4096:start+16*4096]
    base[0xb9c5]=BG_PAGE;base[0xf12e:0xf13e]=PALETTE
    # Preserve all stock item metatiles F0-FF and CF and their referenced tiles.
    # These are a conservative reservation, not yet a complete pickup-state audit.
    item_meta=tuple(range(0xf0,0x100))+(0xcf,)
    stock_tiles={source[block+256*p+i] for i in item_meta for p in range(4)}
    reserved=set(range(32)) | stock_tiles
    tile_ids=iter(i for i in range(256) if i not in reserved)
    tiles={};metas={};allocated={};free=iter(PASSABLE)
    existing={source[start+15*4096+16*i:start+15*4096+16*i+16]:i for i in sorted(reserved)}
    new_count=0
    def register(im,pal,mid=None):
        nonlocal new_count
        key=(pal,im.tobytes())
        if mid is None and key in metas:return metas[key]
        if mid is None:
            mid=next(free);metas[key]=mid
        if mid in allocated:raise ValueError('Repeated metatile ID')
        allocated[mid]=key
        for plane,(x,y) in enumerate(((0,0),(8,0),(0,8),(8,8))):
            payload=tile_bytes(im.crop((x,y,x+8,y+8)))
            if payload not in tiles:
                tid=existing.get(payload)
                if tid is None:
                    tid=next(tile_ids,None)
                    if tid is None:raise ValueError(f'Art tile budget exceeded: {len(tiles)} tiles, {len(reserved)} reserved')
                    new_count+=1
                    base[off+16*tid:off+16*tid+16]=payload
                tiles[payload]=tid
            base[block+256*plane+mid]=tiles[payload]
        a=block+0x400+mid//4;s=2*(mid%4)
        base[a]=(base[a]&~(3<<s))|(pal<<s)
        return mid
    register(floor(),3,0xd3);register(foundation(),3,0xd8)
    register(platform(),3,0xc0);register(sack(),3,0xd0)
    register(Image.new('L',(16,16),0),0,0x93)
    cart_art=cart()
    # Six fully solid cart cells. Distinct art, no false passage below wheels.
    cart_ids=(0xd1,0xd2,0xd4,0xd5,0xd6,0xd7)
    for j,mid in enumerate(cart_ids):
        x,y=j%3*16,j//3*16;register(cart_art.crop((x,y,x+16,y+16)),3,mid)
    pages={}
    for screen in blueprint['screens']:
        name=screen['id'];rows=screen['rows'];raw=''.join(rows)
        if len(rows)!=15 or any(len(row)!=16 for row in rows):raise ValueError('Bad geometry')
        style,pal,props=SCENES[name]
        plain=register(wall(style),pal);worn=register(wall(style,1),pal) if style=='brick' else plain
        grid=[worn if (k%16*7+k//16*11)%23==0 else plain for k in range(240)]
        grid[:16]=[register(cornice(),pal)]*16
        # Vent/oven connections lead upward, never to the walkable floor.
        if name in ('S04','S07'):
            for col in ((2,7,12) if name=='S04' else (2,7,12)):
                for yy in range(1,4 if name=='S04' else 2):
                    grid[yy*16+col]=register(duct(),1)
        for motif,mp,x,y in props:
            im=MOTIFS[motif]();w,h=im.width//16,im.height//16
            if x+w>16 or y+h>15 or any(rows[gy][gx] in '#=~' for gy in range(y,y+h) for gx in range(x,x+w)):raise ValueError(f'{name}: motif {motif} intersects terrain')
            if motif=='door':
                marker=rows[y+h-1][x]
                support=rows[y+h]
                if marker not in 'DX' or not any(all(c in '#=' for c in support[a:a+4]) and a<=x and x+w<=a+4 for a in range(13)):raise ValueError(f'{name}: unsupported door')
            for dy in range(h):
                for dx in range(w):
                    grid[(y+dy)*16+x+dx]=register(im.crop((16*dx,16*dy,16*(dx+1),16*(dy+1))),mp)
        for k,ch in enumerate(raw):
            x,y=k%16,k//16
            if ch=='#':
                if name=='S08' and y in (11,12) and (3<=x<=5 or 12<=x<=14):grid[k]=cart_ids[(y-11)*3+(x-3 if x<=5 else x-12)]
                elif name=='S03' and y==12 and 3<=x<=5:grid[k]=0xd0
                else:grid[k]=0xd8 if y==14 else 0xd3
            elif ch=='=':grid[k]=0xc0
            elif ch=='~':grid[k]=0x93
        for k,(v,ch) in enumerate(zip(grid,raw)):
            if (v in SOLIDS)!=(ch=='#') or (v==0xc0)!=(ch=='=') or (ch=='~' and v!=0x93):raise ValueError(f'{name}: collision mask changed at {k}')
        pages[name]=bytes(grid)
    if set(pages)!=set(SCENES):raise ValueError('Missing authored rooms')
    return bytes(base),pages,{'metatiles':len(allocated),'tiles':len(tiles),'new_tiles':new_count,'reserved_tiles':len(reserved),'item_metatiles':len(item_meta)}

def make_room(source,blueprint,name,art=True,compiled=None):
    compiled=compiled or compile_art(source,blueprint)
    out=bytearray(_room(source,blueprint,name,art,compiled))
    if name=='B01':
        # Diagnostic-only spawn on clear floor, away from return door at x=1.
        out[0xb9c5+4:0xb9c5+6]=bytes((9*16+8,208))
    return bytes(out)
