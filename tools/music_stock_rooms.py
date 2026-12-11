#!/usr/bin/env python3
"""Resolve bonus and boss cues from exact PAL stock configurations.

Local diagnostic swaps only the first route pointer, then runs the real
core with normal START input. It enters stock rooms directly, not through
the original route or the expansion dispatcher. Never writes ROM/audio.
"""
import argparse
from contextlib import redirect_stdout
import json
import sys
from pathlib import Path
from inspect_pal_music import CONFIG_SIZE, MUSIC_INDEX, TABLE_ENTRIES
from restaurant_layout import TABLE, word, read_range
from rom_patch import validate_rom
from nes_core_smoke import run

# Stock rooms observed on the pinned PAL core. Names denote their role,
# not the unverified NSF catalogue ordinal.
BONUS_SLOTS=(9,10)
BOSS_SLOTS=(5,14,32,37,42,50)
OBSERVED_BOSS_FIGHT={5:0x1e,14:0x1e,32:0x0e,37:0x0e,42:0x1e,50:0x1f}

def stock_config(source,slot):
    if type(slot) is not int or not 0<=slot<TABLE_ENTRIES:
        raise ValueError("Invalid native route slot")
    pointer=word(source,TABLE+slot*2)
    if not 0x8000<=pointer<=0xc000-CONFIG_SIZE:
        raise ValueError("Route slot is not a native config")
    return read_range(source,pointer+16,CONFIG_SIZE)

def resolve_room_cues(source):
    validate_rom(source)
    bonus={stock_config(source,s)[MUSIC_INDEX] for s in BONUS_SLOTS}
    intro={stock_config(source,s)[MUSIC_INDEX] for s in BOSS_SLOTS}
    if bonus!={0x1c} or intro!={0x0d}:
        raise ValueError("Stock room cue contract changed")
    return {"bonus":next(iter(bonus)),"boss_intro":next(iter(intro))}

def replay_room_cues(core,source):
    cues=resolve_room_cues(source)
    report=[]
    for slot in (*BONUS_SLOTS,*BOSS_SLOTS):
        image=bytearray(source)
        image[TABLE:TABLE+2]=source[TABLE+2*slot:TABLE+2*slot+2]
        changes=[]
        audible=[]
        def observe(frame,ram):
            value=(ram[0x40],ram[0x72],ram[0x73],ram[0xb6])
            if not changes or changes[-1][1:]!=value:
                changes.append((frame,*value))
        run(core,bytes(image),1200,False,
            input_schedule=lambda f:{3} if 120<=f<=640 and f%90<12 else (),
            observe_ram=observe,
            observe_audio=lambda frame,pcm: audible.append(any(pcm)))
        actual=[(f,cue) for f,state,area,step,cue in changes if state==4 and area==0 and step==0]
        expected=cues["bonus"] if slot in BONUS_SLOTS else cues["boss_intro"]
        if not any(cue==expected for f,cue in actual):
            raise RuntimeError(f"Slot {slot}: missing stock entry cue")
        start=next(f for f,cue in actual if cue==expected)
        if len(audible)!=1200 or not any(audible[start+2:start+100]):
            raise RuntimeError(f"Slot {slot}: no audible PCM after room cue")
        if slot in OBSERVED_BOSS_FIGHT:
            fight=next((f for f,cue in actual if f>start and cue==OBSERVED_BOSS_FIGHT[slot]),None)
            if fight is None:
                raise RuntimeError(f"Slot {slot}: missing stock fight cue")
            if not any(audible[fight+2:fight+100]):
                raise RuntimeError(f"Slot {slot}: silent PCM after fight cue")
        report.append({"slot":slot,"active_gameplay_changes":actual,"nonzero_pcm_frames":sum(audible[start:])})
    return {"cues":cues,"rooms":report,"scope":"direct stock-room selection, not normal campaign completion"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("core",type=Path)
    p.add_argument("rom",type=Path)
    a=p.parse_args()
    with redirect_stdout(sys.stderr):
        result = replay_room_cues(a.core, a.rom.read_bytes())
    print(json.dumps(result, indent=2))
