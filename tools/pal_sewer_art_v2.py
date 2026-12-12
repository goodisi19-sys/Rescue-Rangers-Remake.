"""Private sewer recipe: replace repetitive wall masonry with stock patterns."""
from pal_sewer_art import compile_art as baseline, BG_PAGE, PASSABLE, PALETTE
from pal_bakery_art_v2 import make_room as room_image
from hashlib import sha256

PATTERNS=((6,7,22,23),(14,15,30,31))

def compile_art(source, blueprint):
    art,pages,stats=baseline(source,blueprint)
    cart=bytearray(art); block=0xc010
    used=set().union(*(set(p) for p in pages.values()))
    spare=iter(m for m in PASSABLE if m not in used and m!=0x93)
    ids=[next(spare) for _ in PATTERNS]
    off=16+8*16384+BG_PAGE*4096; stock=16+8*16384+15*4096
    for mid,patterns in zip(ids,PATTERNS):
        for plane,tile in enumerate(patterns):
            assert cart[off+16*tile:off+16*tile+16]==source[stock+16*tile:stock+16*tile+16]
            cart[block+256*plane+mid]=tile
        a=block+0x400+mid//4; shift=2*(mid%4)
        cart[a]&=~(3<<shift)
    result={}; counts={}
    for i,room in enumerate(blueprint['screens']):
        name=room['id']; old=pages[name]; page=bytearray(old)
        # Only the baseline's first three masonry variants, never props.
        for y in range(3,10):
            for x in (3+i%3, 10+i%3):
                k=y*16+x
                if room['rows'][y][x]=='.' and old[k] in PASSABLE[:3]:
                    page[k]=ids[(x+i)%2]
        counts[name]=sum(a!=b for a,b in zip(old,page))
        result[name]=bytes(page)
    return bytes(cart),result,{**stats,'stock_accents':counts,'new_chr_tiles':0,'stock_ids':ids}

def make_room(source,blueprint,name,art=True,compiled=None):
    return room_image(source,blueprint,name,art,compiled or compile_art(source,blueprint))
