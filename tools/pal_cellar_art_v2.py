#!/usr/bin/env python3
"""Cellar v2: original-PAL wall patterns as non-solid architectural details.

Wraps the approved cellar recipe. No new CHR patterns, changed collision,
fixed global bank assignments or redistributed stock objects.
"""
from hashlib import sha256

from pal_cellar_art import compile_art as compile_cellar, make_room as _room, ROOMS, MOTIFS
from pal_bakery_art_v5 import PAL_SHA, BG_PAGE, PASSABLE
from pal_bakery_art_v6 import STOCK_TEXTURES
from pal_bakery_art_v2 import make_room as room_image

# Small backdrop features on upper walls only; gameplay rows stay unchanged.
CELLAR_TRIMS = {
    'S01': (('oak',4,2,1,4),('panel',14,2,1,4),('trim',1,1,5,1),('trim',10,1,5,1)),
    'S02': (('oak',7,3,1,4),('panel',10,3,1,4),('trim',1,1,5,1),('trim',10,1,5,1)),
    'S03': (('recess',8,2,1,5),('oak',10,2,1,5),('trim',1,1,5,1),('trim',10,1,5,1)),
    'S04': (('oak',5,3,1,4),('panel',9,3,1,4),('trim',1,1,5,1),('trim',10,1,5,1)),
    'S05': (('panel',4,2,2,4),('oak',11,2,2,4),('trim',1,1,5,1),('trim',10,1,5,1)),
    'S06': (('oak',8,3,1,4),('panel',14,3,1,4),('trim',1,1,5,1),('trim',10,1,5,1)),
    'S07': (('recess',10,2,2,4),('oak',14,2,1,5),('trim',1,1,5,1),('trim',10,1,5,1)),
    'S08': (('recess',4,2,2,4),('oak',12,2,1,4),('trim',1,1,5,1),('trim',10,1,5,1)),
    'B01': (('panel',11,2,2,4),('oak',13,5,1,3),('trim',1,1,5,1),('trim',10,1,5,1)),
}


def compile_art(source, blueprint):
    if sha256(source).hexdigest() != PAL_SHA or blueprint.get('stage') != '1-2':
        raise ValueError('Incorrect private PAL source or cellar blueprint')
    art, old_pages, counts = compile_cellar(source,blueprint)
    cart = bytearray(art)
    if set(CELLAR_TRIMS) != set(old_pages):
        raise ValueError('Incomplete architectural backdrop')
    item_meta=tuple(range(0xf0,0x100))+(0xcf,)
    block=0xc010
    reserved=set(range(32))|{source[block+256*p+i] for i in item_meta for p in range(4)}
    for pat,_ in STOCK_TEXTURES.values():
        if not set(pat)<=reserved:
            raise AssertionError('Stock texture CHR not reserved')
    used={m for page in old_pages.values() for m in page}
    spare=iter(m for m in PASSABLE if m not in used and m != 0x93)
    ids={}
    for name,(pattern,palette) in STOCK_TEXTURES.items():
        mid=next(spare,None)
        if mid is None:raise ValueError('Out of diagnostic background metatiles')
        ids[name]=mid
        for i,tile in enumerate(pattern):cart[block+256*i+mid]=tile
        off=block+0x400+mid//4;sh=2*(mid%4)
        cart[off]=(cart[off]&~(3<<sh))|(palette<<sh)
    out={};added={}
    for room in blueprint['screens']:
        name,rows=room['id'],room['rows'];page=bytearray(old_pages[name]);occupied=set()
        for motif,_,x,y in ROOMS[name]:
            im=MOTIFS[motif]();occupied.update((xx,yy) for yy in range(y,y+im.height//16)
                 for xx in range(x,x+im.width//16))
        n=0
        for style,x,y,w,h in CELLAR_TRIMS[name]:
            for yy in range(y,y+h):
                for xx in range(x,x+w):
                    if not(0<=xx<16 and 0<=yy<15):raise ValueError('Backdrop bounds')
                    k=yy*16+xx
                    if rows[yy][xx] == '.' and (xx,yy) not in occupied:
                        if page[k] in (0xc0,0xd3,0xd8,0x93):raise AssertionError('Unsafe insert')
                        page[k]=ids[style];n+=1
        if n<2:raise ValueError(f'{name}: all accents hidden')
        if any(page[i]!=old_pages[name][i] and rows[i//16][i%16]!='.' for i in range(240)):
            raise AssertionError(f'{name}: gameplay cell overwritten')
        out[name]=bytes(page);added[name]=n
    off=16+8*16384+BG_PAGE*4096;stock=16+8*16384+15*4096
    for tile in reserved:
        if cart[off+tile*16:off+tile*16+16]!=source[stock+tile*16:stock+tile*16+16]:
            raise AssertionError(f'Native CHR modified: {tile:02x}')
    for p in range(4):
        for meta in item_meta:
            if cart[block+256*p+meta]!=source[block+256*p+meta]:raise AssertionError('Prize meta changed')
    return bytes(cart),out,{**counts,'new_chr_tiles_v2':0,'stock_metatiles':ids,'added_native_background':added}


def make_room(source,blueprint,name,art=True,compiled=None):
    compiled=compiled or compile_art(source,blueprint)
    return room_image(source,blueprint,name,art,compiled)
