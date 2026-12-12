"""Stage-local rooftop accents using unchanged stock CHR patterns."""
from pal_rooftop_art import compile_art as baseline, BG_PAGE, PASSABLE
from pal_bakery_art_v2 import make_room as room_image

# Dark masonry detail, restricted to existing recessed building faces.
# Pattern indices refer to the private original page, not copied bytes.
PATTERNS = ((0x06,0x07,0x16,0x17),(0x0e,0x0f,0x1e,0x1f))

def compile_art(source, blueprint):
    art, pages, stats = baseline(source, blueprint)
    cart = bytearray(art)
    block = 0xc010
    used = set().union(*(set(p) for p in pages.values()))
    spare = iter(m for m in PASSABLE if m not in used)
    ids = [next(spare) for _ in PATTERNS]
    off = 16+8*16384+BG_PAGE*4096
    original = 16+8*16384+15*4096
    for mid, patterns in zip(ids, PATTERNS):
        for plane, tile in enumerate(patterns):
            assert cart[off+16*tile:off+16*tile+16] == source[original+16*tile:original+16*tile+16]
            cart[block+256*plane+mid] = tile
        a = block+0x400+mid//4
        shift = 2*(mid%4)
        cart[a] = (cart[a]&~(3<<shift)) | (0<<shift)
    result = {}; counts = {}
    for i, room in enumerate(blueprint['screens']):
        name = room['id']; old = pages[name]; page = bytearray(old)
        # Only existing dark distant-city cells: palette zero, nonempty.
        for y in range(8,12):
            for x in range(16):
                k = y*16+x; m = old[k]
                palette = (art[block+0x400+m//4]>>(2*(m%4)))&3
                if room['rows'][y][x]=='.' and m in PASSABLE and palette==0 and (x+2*i)%7==0:
                    page[k] = ids[(x+i)%2]
        counts[name] = sum(a!=b for a,b in zip(old,page))
        result[name] = bytes(page)
    return bytes(cart),result,{**stats,'stock_accents':counts,'new_chr_tiles':0}

def make_room(source,blueprint,name,art=True,compiled=None):
    return room_image(source,blueprint,name,art,compiled or compile_art(source,blueprint))
