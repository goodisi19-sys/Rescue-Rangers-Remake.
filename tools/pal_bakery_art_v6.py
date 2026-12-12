#!/usr/bin/env python3
"""Bakery v6: architectural depth using *existing* PAL tiles.

This is a stage-local diagnostic adapter around the proven v5 recipe. It does
not patch the original cartridge, change collision or claim PRG/CHR/WRAM banks.
The added backdrop is composed exclusively from 8x8 patterns that v5 already
reserves for stock pickups or its first 32 common patterns. Their original
bytes are NOT stored in this source file: read from the user's PAL ROM.
"""
from hashlib import sha256

from pal_bakery_art_v5 import (
    PAL_SHA, BG_PAGE, PASSABLE, PALETTE, SOLIDS, SCENES,
    compile_art as compile_v5, make_room as _make_room_v5,
)
from pal_bakery_art_v2 import make_room as _make_room

# The four cells of each 16x16 native texture are indexed TL, TR, BL, BR.
# All indices below are already present in the mandatory stock reservations.
# No item metatile ID or item definition is ever used as a background cell.
STOCK_TEXTURES = {
    "oak": ((0x06, 0x07, 0x16, 0x17), 1),
    "trim": ((0xBD, 0xBD, 0xE3, 0xE4), 1),
    "panel": ((0x0E, 0x0F, 0x1E, 0x1F), 1),
    "recess": ((0x15, 0x15, 0x15, 0x15), 2),
}

# Short compositional elements deliberately avoid gameplay-height shelves.
# Coordinates are metatile-aligned; terrain, markers and existing props are
# protected by the placement guard below.
BACKDROP = {
    "S01": (("oak",1,4,1,2),("oak",14,3,1,3),("trim",10,1,5,1)),
    "S02": (("trim",3,2,9,1),("panel",1,5,2,2),("oak",14,4,1,3)),
    "S03": (("oak",9,3,2,4),("trim",8,2,5,1),("panel",14,3,1,3)),
    "S04": (("recess",4,2,1,3),("recess",9,2,1,3),("recess",14,2,1,3),("trim",2,1,12,1)),
    "S05": (("panel",4,2,2,4),("oak",10,2,2,4),("trim",2,1,12,1)),
    "S06": (("trim",5,2,6,1),("panel",9,4,1,3),("oak",14,2,1,5)),
    "S07": (("oak",4,3,1,4),("panel",9,3,1,4),("oak",14,3,1,4),("trim",2,1,12,1)),
    "S08": (("panel",4,2,2,4),("oak",10,2,2,4),("trim",5,1,7,1)),
    "S09": (("oak",4,2,2,5),("panel",10,2,1,4),("trim",4,1,9,1)),
    "B01": (("trim",5,2,7,1),("oak",10,5,2,4),("panel",5,6,2,3)),
}


def compile_art(source, blueprint):
    if sha256(source).hexdigest() != PAL_SHA or blueprint.get("stage") != "1-1":
        raise ValueError("Exact Europe PAL source and bakery blueprint required")
    base, old_pages, base_stats = compile_v5(source, blueprint)
    cart = bytearray(base)
    block = 0xC010
    chr_offset = 16 + 8 * 16384 + BG_PAGE * 4096
    original_chr = 16 + 8 * 16384 + 15 * 4096
    items = tuple(range(0xF0,0x100)) + (0xCF,)
    reserved = set(range(32)) | {
        source[block + 256 * plane + item]
        for item in items for plane in range(4)
    }
    for tiles, _ in STOCK_TEXTURES.values():
        if not set(tiles) <= reserved:
            raise AssertionError("Never overwrite an unreserved original CHR pattern")
    if set(BACKDROP) != set(old_pages) or set(SCENES) != set(old_pages):
        raise ValueError("Every authored room needs an explicit backdrop entry")
    used = {tile for page in old_pages.values() for tile in page}
    spare = iter(i for i in PASSABLE if i not in used and i != 0x93)
    texture_id = {}
    for name, (patterns, palette) in STOCK_TEXTURES.items():
        mid = next(spare, None)
        if mid is None:
            raise ValueError("No free passable metatile ID; cannot add stock backdrop")
        texture_id[name] = mid
        for plane, tile in enumerate(patterns):
            cart[block + 256*plane + mid] = tile
        a = block + 0x400 + mid // 4
        shift = 2 * (mid % 4)
        cart[a] = (cart[a] & ~(3 << shift)) | (palette << shift)
    pages = {}
    counts = {}
    for stage in blueprint["screens"]:
        name, rows = stage["id"], stage["rows"]
        page = bytearray(old_pages[name])
        # Never cover stage-specific authored furniture. Even a background
        # metatile can falsely look like a solid platform if drawn on top.
        occupied = set()
        for motif, _, x, y in SCENES[name][2]:
            from pal_bakery_art_v5 import MOTIFS
            im = MOTIFS[motif]()
            occupied.update((xx, yy)
                for yy in range(y, y + im.height//16)
                for xx in range(x, x + im.width//16))
        inserted = 0
        for texture, x, y, w, h in BACKDROP[name]:
            for yy in range(y, y+h):
                for xx in range(x, x+w):
                    if not (0 <= xx < 16 and 0 <= yy < 15):
                        raise ValueError(f"{name}: invalid backdrop coordinate")
                    idx = yy*16+xx
                    if rows[yy][xx] == '.' and (xx, yy) not in occupied:
                        # Replaces background wall only. A reserved stock item
                        # graphic cannot accidentally be drawn over a marker.
                        if page[idx] in SOLIDS or page[idx] == 0xC0 or page[idx] == 0x93:
                            raise AssertionError(f"{name}: foreground protected")
                        page[idx] = texture_id[texture]
                        inserted += 1
        if inserted < 2:
            raise ValueError(f"{name}: architectural additions entirely occluded")
        for idx, (before, after) in enumerate(zip(old_pages[name], page)):
            ch = rows[idx//16][idx%16]
            if ch != '.' and before != after:
                raise AssertionError(f"{name}: gameplay or marker cell overwritten")
        counts[name] = inserted
        pages[name] = bytes(page)
    # The source of all four new textures must remain byte-identical to PAL.
    for tile in reserved:
        a = chr_offset + 16*tile
        b = original_chr + 16*tile
        assert cart[a:a+16] == source[b:b+16], f"Stock CHR {tile:02x} overwritten"
    for plane in range(4):
        for mid in items:
            assert cart[block + 256*plane + mid] == source[block + 256*plane + mid]
    return bytes(cart), pages, {
        **base_stats,
        "new_chr_tiles_v6": 0,
        "stock_texture_metatiles": texture_id,
        "native_backdrop_cells": counts,
        "note": "Diagnostic background only: no changed terrain, actors or object streams",
    }


def make_room(source, blueprint, name, art=True, compiled=None):
    compiled = compiled or compile_art(source,blueprint)
    out = bytearray(_make_room(source,blueprint,name,art,compiled))
    if name == "B01":
        out[0xB9C5+4:0xB9C5+6] = bytes((9*16+8,208))
    return bytes(out)
