#!/usr/bin/env python3
"""Generate and validate six diagnostic PAL stage-art manifests.

No commercial bytes are emitted. Requires the owner's exact private PAL ROM.
This is not a release allocator or a real-playthrough verifier.
"""
import argparse
import importlib
import json
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAL_SHA = "317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da"
STAGES = (
    ("1-1", "1-1-bakery.json", "pal_bakery_art_v6"),
    ("1-2", "1-2-cellar.json", "pal_cellar_art_v2"),
    ("2-1", "2-1-rooftops.json", "pal_rooftop_art_v2"),
    ("2-2", "2-2-sewers.json", "pal_sewer_art_v2"),
    ("3-1", "3-1-metro-station.json", "pal_metro_stock_art"),
    ("3-2", "3-2-underground-express.json", "pal_metro_stock_art"),
)
CONFIG = 0xB9C5
META = 0xC010
PALETTE = 0xF12E
ITEMS = tuple(range(0xF0, 0x100)) + (0xCF,)


def validate_compiled(source, blueprint, cart, pages, *, stage):
    """Reject missing rooms, unexpected geometry, or modified stock prize defs."""
    if len(cart) != len(source):
        raise ValueError(f"{stage}: diagnostic cartridge size changed")
    if set(pages) != {r["id"] for r in blueprint["screens"]}:
        raise ValueError(f"{stage}: compiled room IDs mismatch blueprint")
    for room in blueprint["screens"]:
        rows = room["rows"]
        if len(rows) != 15 or any(len(row) != 16 for row in rows):
            raise ValueError(f"{stage}/{room['id']}: expected 16x15 geometry")
        page = pages[room["id"]]
        if len(page) != 240:
            raise ValueError(f"{stage}/{room['id']}: expected 240 metatiles")
        for idx, (ch, mid) in enumerate(zip("".join(rows), page)):
            if ch == "#" and mid not in range(0xD0, 0xD9):
                raise ValueError(f"{stage}/{room['id']}: solid mismatch at {idx}")
            if ch == "=" and mid != 0xC0:
                raise ValueError(f"{stage}/{room['id']}: one-way mismatch at {idx}")
            if ch == "~" and mid != 0x93:
                raise ValueError(f"{stage}/{room['id']}: diagnostic hazard mismatch at {idx}")
            if ch not in "#=~" and (mid == 0xC0 or 0xD0 <= mid <= 0xD8):
                raise ValueError(f"{stage}/{room['id']}: false collision surface at {idx}")
    for plane in range(4):
        for mid in ITEMS:
            off = META + plane * 256 + mid
            if cart[off] != source[off]:
                raise ValueError(f"{stage}: original item metatile {mid:02X} changed")
    # Existing sprite CHR bytes and original code must not be changed by this
    # diagnostic recipe. Background CHR page is separately stage-local.
    chr_start = 16 + 8 * 16384
    orig_chr_page = chr_start + 15 * 4096
    bg_chr_page = cart[CONFIG]
    changed_chr_pages = []
    for page in range(32):
        a = chr_start + page * 4096
        if cart[a:a + 4096] != source[a:a + 4096]:
            changed_chr_pages.append(page)
    if any(page != bg_chr_page for page in changed_chr_pages):
        raise ValueError(f"{stage}: modified CHR outside selected background page")
    # No unreviewed PRG edits other than the diagnostic config, background
    # metatile tables, palette. All wrappers may change the config's CHR page.
    allowed_prg = [range(CONFIG, CONFIG + 1), range(META, META + 0x500),
                   range(PALETTE, PALETTE + 16)]
    diffs = [i for i in range(chr_start) if cart[i] != source[i]]
    if any(not any(i in area for area in allowed_prg) for i in diffs):
        raise ValueError(f"{stage}: unexpected PRG/header modifications")
    return {"changed_chr_pages": changed_chr_pages,
            "original_item_metatiles_preserved": True,
            "diagnostic_background_page": bg_chr_page}


def manifests(source):
    if sha256(source).hexdigest() != PAL_SHA:
        raise ValueError("Expected exact Europe PAL ROM")
    for stage, filename, module_name in STAGES:
        path = ROOT / "design" / "blueprints" / filename
        blueprint = json.loads(path.read_text(encoding="utf-8"))
        if blueprint["stage"] != stage:
            raise ValueError(f"{filename}: unexpected stage {blueprint['stage']}")
        cart, pages, stats = importlib.import_module(module_name).compile_art(source, blueprint)
        guards = validate_compiled(source, blueprint, cart, pages, stage=stage)
        classes = {}
        for room in blueprint["screens"]:
            page = pages[room["id"]]
            for ch, mid in zip("".join(room["rows"]), page):
                cls = {"#": "solid", "=": "one_way",
                       "~": "diagnostic_hazard"}.get(ch, "other")
                classes.setdefault(cls, set()).add(mid)
        yield {
            "stage": stage, "recipe": module_name, "blueprint": filename,
            "diagnostic_config_offset": CONFIG, "config_hex": cart[CONFIG:CONFIG + 25].hex(),
            "background_chr_page": cart[CONFIG], "metatile_table_offset": META,
            "palette": cart[PALETTE:PALETTE + 16].hex(), "dimensions": [16, 15],
            "classes": {key: sorted(value) for key, value in classes.items()},
            "rooms": list(pages), "stats": stats, "guards": guards,
            "dependencies": ["release allocator", "native actor config",
                             "active hazard proof", "stock bonus integration"],
            "scope": "diagnostic only; not a PAL proof"
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    print(json.dumps(list(manifests(parser.parse_args().rom.read_bytes())),
                     indent=2, ensure_ascii=False))
