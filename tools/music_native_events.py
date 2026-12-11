#!/usr/bin/env python3
"""Read-only PAL music-event trace plus private diagnostic of the stock dispatcher.

Exact local Europe ROM only. Diagnostic reset is used in memory, never
installed into the playable cartridge. No ROM, audio, or graphics are written.
"""
import argparse
from contextlib import redirect_stdout
import hashlib
import json
import sys
from pathlib import Path
from inspect_pal_music import inspect_music, MUSIC_INDEX
from nes_core_smoke import run
from rom_patch import validate_rom
from expand_prg import HEADER, BANK

COMMAND=0xCE20
COMMAND_SHA256="cde77aad76009ab8ccffff1207b89a716cddcce966c4a872e17b645d706616ea"
SFX_COMMAND=0xCE31
SFX_SHA256="055f400f2b804a9cfe964c75a17fc5a208df10537857aba336c55c09764d532b"
SFX_CASES=((3,0x83,0x25),(3,3,0x25),(3,0x24,0x25),(3,0x83,0x52),(3,0x83,0x24))
SFX_EXPECTED=bytes((3,0x25,3,3,3,0x25,3,0x52,3,0x24))
LATCH=0xB6
QUEUE=0xF0
CASES=((3,0x44,3),(3,0x44,7),(0x0F,0x44,0x0F),(3,0x44,0x79),(3,0x44,0x7F))
EXPECTED=bytes((3,0x44,7,7,0x0F,0x0F,3,0x79,3,0x7F))

def verify_dispatcher(source):
    """Check the stock sound routine used by native actor transitions."""
    offset = HEADER + 7 * BANK + COMMAND - 0xC000
    if hashlib.sha256(source[offset:offset + 17]).hexdigest() != COMMAND_SHA256:
        raise ValueError("Unexpected stock sound-command routine")
    offset = HEADER + 7 * BANK + SFX_COMMAND - 0xC000
    if hashlib.sha256(source[offset:offset + 34]).hexdigest() != SFX_SHA256:
        raise ValueError("Unexpected stock SFX-command routine")


def diagnostic(source, *, sfx=False):
    validate_rom(source)
    verify_dispatcher(source)
    fixed=HEADER+7*BANK
    image=bytearray(source)
    code=bytearray.fromhex("78 d8 a2 ff 9a a9 00 8d 00 20 8d 01 20")
    entry, cases = (SFX_COMMAND, SFX_CASES) if sfx else (COMMAND, CASES)
    for i,(latch,queue,command) in enumerate(cases):
        code.extend((0xA9,latch,0x85,LATCH,0xA9,queue,0x85,QUEUE,
                     0xA9,command,0x20,entry&255,entry>>8,
                     0xA5,LATCH,0x8D,i*2,3,0xA5,QUEUE,0x8D,i*2+1,3))
    addr=0xFEF0
    loop=addr+len(code)
    code.extend((0x4C,loop&255,loop>>8))
    off=fixed+addr-0xC000
    if image[off:off+len(code)]!=b"\xff"*len(code):
        raise ValueError("Diagnostic padding not available")
    image[off:off+len(code)]=code
    image[fixed+0x3FFC:fixed+0x3FFE]=addr.to_bytes(2,"little")
    return bytes(image)

def verify(core,source):
    validate_rom(source)
    observed=[]
    run(core,diagnostic(source),5,False,observe_ram=lambda _,ram: observed.append(ram[0x300:0x30A]))
    if observed[-1]!=EXPECTED:
        raise RuntimeError("Stock dispatcher contract failed")
    observed.clear()
    run(core,diagnostic(source,sfx=True),5,False,observe_ram=lambda _,ram: observed.append(ram[0x300:0x30A]))
    if observed[-1]!=SFX_EXPECTED:
        raise RuntimeError("Stock SFX dispatcher priority/latch contract failed")
    areas=inspect_music(source)
    start=int(areas["1-1"]["config_offset"],16)+MUSIC_INDEX
    base=areas["1-1"]["music_byte"]
    alternate=areas["5-1"]["music_byte"]
    if base==alternate:
        raise ValueError("Expected distinct music commands")
    modified=bytearray(source)
    modified[start]=alternate
    traces=[]
    checkpoints=[]
    pcm_traces=[]
    for image in (source,bytes(modified)):
        trace=[]
        pcm=[]
        result=run(core,image,1250,False,True,
            observe_ram=lambda frame,ram: trace.append((frame,ram[0x40],ram[0x72],ram[0x73],ram[LATCH],ram[QUEUE])),
            observe_audio=lambda frame,data: pcm.append((len(data), hashlib.sha256(data).hexdigest(), any(data))))
        pcm_traces.append(pcm)
        traces.append(trace)
        checkpoints.append(result["frames"])
    if checkpoints[0]!=checkpoints[1]:
        raise RuntimeError("Music byte changed gameplay video checkpoints")
    changes=[]
    for trace,command in zip(traces,(base,alternate)):
        stage=next(i for i,row in enumerate(trace) if row[1]==4 and row[4]==command)
        if any(row[4]!=command for row in trace[stage:]):
            raise RuntimeError("Music latch not preserved through observed gameplay")
        if len(set(row[5] for row in trace[730:]))<2:
            raise RuntimeError("No sound queue activity during controller movement")
        changes.append({"stage_entry_frame":stage,"music_latch":command})
    if changes[0]["stage_entry_frame"]!=changes[1]["stage_entry_frame"]:
        raise RuntimeError("Cue assignment changed stage timing")
    if [r[:4] for r in traces[0]]!=[r[:4] for r in traces[1]]:
        raise RuntimeError("Cue assignment changed observed game state")
    # Queue changes alone cannot prove audible output. Compare the actual PCM.
    if any(len(pcm)!=1250 for pcm in pcm_traces):
        raise RuntimeError("Incomplete audio capture")
    start=max(changes[0]["stage_entry_frame"], changes[1]["stage_entry_frame"])+2
    for pcm in pcm_traces:
        if not any(row[2] for row in pcm[start:]):
            raise RuntimeError("Stage playback is silent")
    changed_pcm=[i for i in range(start,1250) if pcm_traces[0][i][1]!=pcm_traces[1][i][1]]
    if not changed_pcm:
        raise RuntimeError("Distinct native music commands produced identical PCM")
    # APU timing can shift a single stereo sample across a PAL frame boundary.
    # Reject malformed samples, large boundary differences and cumulative drift.
    drift=0
    for a,b in zip(*pcm_traces):
        if a[0]<=0 or b[0]<=0 or a[0]%4 or b[0]%4:
            raise RuntimeError("Invalid PCM sample alignment")
        delta=a[0]-b[0]
        drift+=delta
        if abs(delta)>4 or abs(drift)>4:
            raise RuntimeError("Music assignment changed audio sample pacing")
    opening=[]
    opening_pcm=[]
    def slow(frame):
        return {3} if 120<=frame<=550 and frame%90<12 else ()
    def observe(frame,ram):
        event=(ram[0x40],ram[LATCH])
        if not opening or opening[-1][1:]!=event:
            opening.append((frame,*event))
    run(core,source,1800,False,input_schedule=slow,observe_ram=observe,
        observe_audio=lambda frame,data: opening_pcm.append(any(data)))
    if not all(any(row[1:]==event for row in opening) for event in ((2,1),(3,15),(3,2))):
        raise RuntimeError("Expected native menu/opening transitions missing")
    for state,cue in ((2,1),(3,15),(3,2)):
        frame=next(row[0] for row in opening if row[1:]==(state,cue))
        if not any(opening_pcm[frame+2:frame+100]):
            raise RuntimeError(f"Native scene {state}/{cue:02x} remained silent")
    return {"dispatcher_contract":"verified","sfx_dispatcher_contract":"verified","stage_commands":changes,"opening":opening,
            "changed_pcm_frames":len(changed_pcm),"first_changed_pcm_frame":changed_pcm[0],
            "matching_video_checkpoints":len(checkpoints[0]),
            "scope":"original menu/opening and short original gameplay; not isolated SFX or expansion scenes"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("core",type=Path)
    p.add_argument("rom",type=Path)
    a=p.parse_args()
    with redirect_stdout(sys.stderr):
        result = verify(a.core, a.rom.read_bytes())
    print(json.dumps(result, indent=2))
