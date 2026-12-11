#!/usr/bin/env python3
"""Real PAL audio-only intro/dialogue replay. No font or ROM is exported.

The guarded diagnostic enables the actual tick hook and dialogue PRG data,
but deliberately omits the CHR font overlay because its final allocation has
not been accepted. This proves native audio events, not dialogue graphics.
"""
import argparse
from contextlib import redirect_stdout
import hashlib
import json
from pathlib import Path
import sys
from pal_campaign_geometry_image import _native_sections,_configured_segments
from pal_native_geometry import allocate_geometry
from native_campaign_build import build_campaign,config_template,install
from pal_collision_profile import EMPTY
from nes_core_smoke import run
from engine_pack import ENGINE_BANK
from pal_campaign_entry import _apply_checked

ROOT = Path(__file__).resolve().parents[1]
FRAMES = 1350

def verify(core,source):
    blueprints = [json.loads(p.read_text(encoding="utf-8"))
                  for p in sorted((ROOT/"design/blueprints").glob("*.json"))]
    geometry = allocate_geometry(source,blueprints,hazard_tile=EMPTY)
    pages,sections = _native_sections(source,geometry)
    def replay(dialogue,confirm):
        packed,engine,_=build_campaign(blueprints,None,geometry.manifest["screen_pages"],
            config_template(source),dialogue=dialogue,source_rom=source,native_pages=pages)
        configs,_=_configured_segments(packed,geometry)
        image,_=install(source,{"banks":{ENGINE_BANK:packed["banks"][ENGINE_BANK]},"configs":configs},
                        engine,enable_tick_hook=True)
        image=bytearray(image)
        for offset,data in sections.items():
            _apply_checked(image,offset,source[offset:offset+len(data)],data)
        rows,pcm=[],[]
        def controller(f):
            if 120<=f<=640 and f%90<12:
                return {3}
            return {8} if confirm and f>=740 and (f-740)%50<3 else ()
        run(core,bytes(image),FRAMES,False,input_schedule=controller,
            observe_ram=lambda f,data:rows.append(data),
            observe_audio=lambda f,data:pcm.append((hashlib.sha256(data).hexdigest(),any(data))))
        if len(rows)!=FRAMES or len(pcm)!=FRAMES:
            raise RuntimeError("Incomplete dialogue audio capture")
        return rows,pcm
    active,pcm=replay(True,True)
    held,held_pcm=replay(True,False)
    control,control_pcm=replay(False,False)
    def edges(rows,addr,cue):
        return [i for i in range(650,FRAMES) if rows[i][addr]==cue and rows[i-1][addr]!=cue]
    if edges(active,0xB6,0x0F)!=[711] or edges(held,0xB6,0x0F)!=[711] or edges(control,0xB6,0x0F):
        raise RuntimeError("Expansion intro cue not distinguished")
    if edges(active,0xB6,3)!=[686,840] or edges(held,0xB6,3)!=[686]:
        raise RuntimeError("Stage theme not restored at intro completion")
    confirms=edges(active,0xF0,0x32)
    if confirms!=[740,790,890,940] or edges(held,0xF0,0x32) or edges(control,0xF0,0x32):
        raise RuntimeError("Dialogue confirmation absent or repeated")
    if any(row[0x40]!=4 or row[0x72]!=0 or row[0x73]!=0 for row in active[700:]):
        raise RuntimeError("Dialogue changed campaign route")
    changed_intro=sum(a[0]!=b[0] for a,b in zip(pcm[711:740],control_pcm[711:740]))
    changed_confirm=sum(a[0]!=b[0] for a,b in zip(pcm[740:790],held_pcm[740:790]))
    if not changed_intro or not changed_confirm or not any(a[1] for a in pcm[711:940]):
        raise RuntimeError("Dialogue cues did not produce distinct PCM")
    return {"opening_frame":711,"confirm_frames":confirms,"stage_music_restored":840,
            "intro_pcm_difference_frames":changed_intro,"confirmation_pcm_difference_frames":changed_confirm,
            "scope":"real PAL dialogue audio-only hook diagnostic; font and finale not accepted"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rom",type=Path,required=True)
    p.add_argument("--core",type=Path,required=True)
    a=p.parse_args()
    with redirect_stdout(sys.stderr):
        result=verify(a.core,a.rom.read_bytes())
    print(json.dumps(result,indent=2))
