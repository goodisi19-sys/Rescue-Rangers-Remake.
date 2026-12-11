#!/usr/bin/env python3
"""Real PAL bonus and menu confirmation sound probes, using ordinary input.

The cartridge is read locally; edits and audio hashes stay in memory.
Only diagnostic event counts and command identifiers are reported.
"""
import argparse
from contextlib import redirect_stdout
import hashlib
import json
from pathlib import Path
import sys
from nes_core_smoke import run
from verify_pal_native_prizes import make_probe, CELL
from native_stage_records import encode_screens
from rom_patch import validate_rom

def trace(core, image, frames, schedule):
    rows, pcm = [], []
    run(core, image, frames, False, input_schedule=schedule,
        observe_ram=lambda f,data: rows.append(data),
        observe_audio=lambda f,data: pcm.append((hashlib.sha256(data).hexdigest(),any(data))))
    if len(rows) != frames or len(pcm) != frames:
        raise RuntimeError("Incomplete audio capture")
    return rows, pcm

def queue_edges(rows, cue, start, end):
    return [i for i in range(start,end) if rows[i][0xF0] == cue and rows[i-1][0xF0] != cue]

def title(frame):
    return {3} if 120 <= frame <= 640 and frame % 90 < 12 else ()

def walk(frame):
    return {7} if 750 <= frame < 850 else title(frame)

def verify(core, source):
    validate_rom(source)
    bundle = {"screens": [{"id":"probe","markers":[{"kind":"*","x":4,"y":12}]}]}
    records = encode_screens(bundle, {"probe":(0,2,0)}, {"*":("prizes",9)})["prizes"]
    if records != [(4,0x9C)]:
        raise RuntimeError("Collectible marker encoding changed")
    bonus, pcm = trace(core, make_probe(source,records), 880, walk)
    idle, _ = trace(core, make_probe(source,records), 880, title)
    crate, crate_pcm = trace(core, make_probe(source,[(4,0x4C)]), 880, walk)
    if queue_edges(bonus,0x22,740,870) != [768] or queue_edges(idle,0x22,740,870) or queue_edges(crate,0x22,740,870):
        raise RuntimeError("Bonus sound not distinguished from controls")
    if bonus[767][CELL] != 0xF9 or bonus[768][CELL] != 0x93 or idle[869][CELL] != 0xF9:
        raise RuntimeError("Bonus was not collected by normal input")
    if any(row[0xB6] != 3 for row in bonus[740:870]):
        raise RuntimeError("Bonus changed music")
    changed_bonus = sum(a[0]!=b[0] for a,b in zip(pcm[768:790],crate_pcm[768:790]))
    if not changed_bonus or not any(a[1] for a in pcm[768:790]):
        raise RuntimeError("Bonus audio not distinguished")
    def confirm(frame):
        return {3} if frame in (240,360) else ()
    def no_confirm(frame):
        return {3} if frame==240 else ()
    menu, sound = trace(core,source,430,confirm)
    quiet, control = trace(core,source,430,no_confirm)
    if queue_edges(menu,0x32,355,410) != [360] or queue_edges(quiet,0x32,355,410):
        raise RuntimeError("Menu confirmation not distinguished")
    if any(row[0xB6]!=1 for row in menu[355:390]):
        raise RuntimeError("Confirmation changed music")
    changed_menu = sum(a[0]!=b[0] for a,b in zip(sound[360:390],control[360:390]))
    if not changed_menu or not any(a[1] for a in sound[360:390]):
        raise RuntimeError("Confirmation audio not distinguished")
    return {"bonus":{"cue":0x22,"frame":768,"pcm_difference_frames":changed_bonus},
            "confirmation":{"cue":0x32,"frame":360,"pcm_difference_frames":changed_menu},
            "scope":"original PAL collectible and menu, not expansion acceptance"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rom",type=Path,required=True)
    p.add_argument("--core",type=Path,required=True)
    a=p.parse_args()
    with redirect_stdout(sys.stderr):
        result=verify(a.core,a.rom.read_bytes())
    print(json.dumps(result,indent=2))
