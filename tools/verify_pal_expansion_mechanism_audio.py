#!/usr/bin/env python3
"""Real PAL actor-hook audio tests with one isolated mechanism at a time.

Uses campaign geometry but not the final campaign integration: dialogue and
native prize streams remain disabled, pits are diagnostic. Never writes ROMs,
PCM or original assets. Tests actual stock sound driver output, not merely
synthetic calls or full gameplay correctness.
"""
import argparse
from contextlib import redirect_stdout
import hashlib
import json
from pathlib import Path
import sys
from pal_campaign_geometry_image import _native_sections, _configured_segments
from pal_native_geometry import allocate_geometry
from native_campaign_build import build_campaign, config_template, install
from pal_collision_profile import EMPTY
from nes_core_smoke import run
from engine_pack import ENGINE_BANK
from pal_campaign_entry import _apply_checked

ROOT = Path(__file__).resolve().parents[1]
FRAMES = 1050
CASES = (
    ("steam_valve",[64,24,32],[11,12],0x24),
    ("moving_platform",[0,1,31],[11,12],0x32),
    ("rising_water",[230,1],[11,12],0x24),
    ("conveyor",[0,2],[1,13],0x32),
    ("press",[64,24],[11,12],0x2d),
    ("electric_trap",[64,24],[11,12],0x32),
    ("gear",[1,31],[11,12],0x2d),
    ("magnetic_crane",[1,31],[11,12],0x32),
    ("wind_gust",[64,32,1],[11,12],0x24),
)

def verify(core,source):
    blueprints = [json.loads(p.read_text(encoding="utf-8"))
                  for p in sorted((ROOT/"design/blueprints").glob("*.json"))]
    geometry = allocate_geometry(source,blueprints,hazard_tile=EMPTY)
    pages,sections = _native_sections(source,geometry)
    def replay(actors):
        packed,engine,_ = build_campaign(blueprints,None,geometry.manifest["screen_pages"],
            config_template(source),actors=actors,dialogue=False,source_rom=source,native_pages=pages)
        configs,_ = _configured_segments(packed,geometry)
        image,_ = install(source,{"banks":{ENGINE_BANK:packed["banks"][ENGINE_BANK]},"configs":configs},
                          engine,enable_tick_hook=True)
        image = bytearray(image)
        for offset,data in sections.items():
            _apply_checked(image,offset,source[offset:offset+len(data)],data)
        rows,pcm = [],[]
        run(core,bytes(image),FRAMES,False,
            input_schedule=lambda f:{3} if 120<=f<=640 and f%90<12 else (),
            observe_ram=lambda f,data:rows.append(data),
            observe_audio=lambda f,data:pcm.append((hashlib.sha256(data).hexdigest(),any(data))))
        if len(rows)!=FRAMES or len(pcm)!=FRAMES:
            raise RuntimeError("Incomplete actor audio trace")
        return rows,pcm
    def edges(rows,cue):
        return [i for i in range(690,FRAMES) if rows[i][0xF0]==cue and rows[i-1][0xF0]!=cue]
    control,control_pcm = replay(None)
    results = {}
    for name,params,cell,cue in CASES:
        actors={"schema":1,"stages":{"1-1":[{"type":"mechanism","behavior":name,
                 "row":0,"cell":cell,"params":params}]},"bosses":{}}
        rows,pcm = replay(actors)
        observed = edges(rows,cue)
        if not observed or edges(control,cue):
            raise RuntimeError(f"{name}: expected cue absent or also present in control")
        if any(b-a<12 for a,b in zip(observed,observed[1:])):
            raise RuntimeError(f"{name}: excessive mechanism sound requests")
        if any(row[0x40]!=4 or row[0x72]!=0 or row[0x73]!=0 or row[0xB6]!=3
               for row in rows[700:]):
            raise RuntimeError(f"{name}: gameplay route or music latch changed")
        start=observed[0]
        changed=sum(a[0]!=b[0] for a,b in zip(pcm[start:],control_pcm[start:]))
        if not changed or not any(a[1] for a in pcm[start:]):
            raise RuntimeError(f"{name}: no distinct audible PCM")
        if name=="rising_water":
            damage=edges(rows,0x25)
            if not damage or start>=damage[0]:
                raise RuntimeError("Water warning did not precede damage")
        results[name]={"cue":cue,"events":observed,"different_pcm_frames":changed}
    return {"mechanisms":results,"count":len(results),"music_latch":3,
            "scope":"isolated real PAL actor-hook diagnostics, not full campaign replay"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rom",type=Path,required=True)
    p.add_argument("--core",type=Path,required=True)
    a=p.parse_args()
    with redirect_stdout(sys.stderr):
        result=verify(a.core,a.rom.read_bytes())
    print(json.dumps(result,indent=2))
