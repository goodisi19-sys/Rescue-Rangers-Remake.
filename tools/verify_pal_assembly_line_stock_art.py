#!/usr/bin/env python3
"""Real PAL/MMC1 stage-1-loader diagnostic for separately authored 4-2 rooms."""
import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys
from pal_assembly_line_stock_art import compile_art, make_room
from verify_pal_scrapyard_stock_art import trace, FRAMES


def verify_stock_rooms(core, rom, blueprint, compile_art, make_room):
    compiled = compile_art(rom, blueprint)
    palette_start = 0xF12E
    if any((left != right) and not (palette_start <= i < palette_start+16)
           for i,(left,right) in enumerate(zip(rom,compiled[0]))):
        raise RuntimeError('Unexpected byte change outside diagnostic palette')
    results = {}
    for screen in blueprint['screens']:
        name = screen['id']
        # Match *all* authored collision cells, including bottom-row D8.
        # Stock Bakery make_room(False) hardcodes D3 for every # and is
        # therefore an invalid neutral comparison on multi-height floors.
        rows = screen['rows']
        page = compiled[1][name]
        neutral_page = bytes(
            page[y*16+x] if ch in '#=~' else 0x93
            for y, row in enumerate(rows) for x, ch in enumerate(row)
        )
        neutral_pages = dict(compiled[1])
        neutral_pages[name] = neutral_page
        neutral, neutral_video = trace(core, make_room(compiled[0], blueprint, name, True,
                                                      (compiled[0], neutral_pages, compiled[2])))
        decorated, decorated_video = trace(core, make_room(rom, blueprint, name, True, compiled))
        if decorated[700:] != neutral[700:]:
            changes=[f for f in range(700,len(decorated)) if decorated[f]!=neutral[f]]
            raise RuntimeError(name + ': modified gameplay RAM: ' + str(changes[:20]))
        changed = sorted(int(f) for f in neutral_video if neutral_video[f] != decorated_video[f])
        if not any(f >= 750 for f in changed):
            raise RuntimeError(name + ': visual change missing in PAL')
        results[name] = {'matched_gameplay_frames': FRAMES-700, 'changed_video_checkpoints':changed}
    return {'rooms':results,'art':compiled[2],
            'scope':'separately loaded real PAL diagnostic rooms; active mechanisms and bosses not tested'}


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',required=True,type=Path)
    p.add_argument('--core',required=True,type=Path)
    p.add_argument('--blueprint',type=Path,
                   default=Path(__file__).resolve().parents[1]/'design/blueprints/4-2-assembly-line.json')
    a=p.parse_args()
    with redirect_stdout(sys.stderr):
        r=verify_stock_rooms(a.core, a.rom.read_bytes(), json.loads(a.blueprint.read_text(encoding='utf-8')), compile_art, make_room)
    print(json.dumps(r,ensure_ascii=False,indent=2))


# Compatibility with the original assembly-line verifier API.
def verify(core, rom, blueprint):
    return verify_stock_rooms(core, rom, blueprint, compile_art, make_room)
