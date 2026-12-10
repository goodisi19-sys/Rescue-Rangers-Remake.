#!/usr/bin/env python3
"""Verify stock PAL stage music commands by real PCM and video comparison.

Exact local Europe ROM only. Patches byte 19 of the first-stage config in
memory, starts original Restaurant with identical input, and observes
1250 PAL frames. No ROM, audio or graphics output. Not a complete level,
boss, loop-boundary, SFX-priority or new music-driver test.
"""
import argparse
import ctypes as C
import hashlib
import json
import struct
import tempfile
from pathlib import Path
from nes_core_smoke import ENV, VIDEO, AUDIO, BATCH, POLL, INPUT, Variable, Game, AV
from inspect_pal_music import inspect_music, MUSIC_INDEX
from rom_patch import validate_rom

def measure(core, source, offset, cue):
    modified = bytearray(source)
    modified[offset] = cue
    assert sum(a != b for a,b in zip(source,modified)) == int(cue != source[offset])
    lib = C.CDLL(str(core.resolve()))
    def bind(name, result, *args):
        f=getattr(lib,name)
        f.restype=result
        f.argtypes=list(args)
        return f
    frame=0
    audio=[hashlib.sha256(),hashlib.sha256()]
    video=[hashlib.sha256(),hashlib.sha256()]
    samples=[0,0]
    nonzero=[0,0]
    peak=[0,0]
    with tempfile.TemporaryDirectory() as td:
        folder=td.encode()
        @ENV
        def env(cmd,p):
            if cmd in (9,31):
                C.cast(p,C.POINTER(C.c_char_p))[0]=folder
                return True
            if cmd==10:
                return C.cast(p,C.POINTER(C.c_int))[0] in (0,1,2)
            if cmd==15:
                var=C.cast(p,C.POINTER(Variable)).contents
                if var.key==b"nestopia_favored_system":
                    var.value=b"pal"
                    return True
                return False
            if cmd==17:
                C.cast(p,C.POINTER(C.c_bool))[0]=False
                return True
            return cmd in (8,11,16,18,35,36,37)
        @VIDEO
        def on_video(p,w,h,pitch):
            if p and w and h:
                video[int(frame>=720)].update(C.string_at(p,pitch*h))
        def pcm(raw):
            k=int(frame>=720)
            audio[k].update(raw)
            samples[k]+=len(raw)//4
            vals=memoryview(raw).cast("h")
            peak[k]=max(peak[k],max(map(abs,vals),default=0))
            nonzero[k]+=sum(vals[i]!=0 or vals[i+1]!=0 for i in range(0,len(vals),2))
        @AUDIO
        def on_sample(l,r):
            pcm(struct.pack("<hh",l,r))
        @BATCH
        def on_batch(p,n):
            pcm(C.string_at(p,n*4))
            return n
        @POLL
        def poll():
            pass
        @INPUT
        def inp(port,device,index,button):
            return int(port==0 and device==1 and index==0 and button==3
                       and 120<=frame<=640 and frame%90<12)
        for name,callback,typ in (("environment",env,ENV),("video_refresh",on_video,VIDEO),
            ("audio_sample",on_sample,AUDIO),("audio_sample_batch",on_batch,BATCH),
            ("input_poll",poll,POLL),("input_state",inp,INPUT)):
            bind("retro_set_"+name,None,typ)(callback)
        bind("retro_init",None)()
        buf=C.create_string_buffer(bytes(modified))
        game=Game(b"local.nes",C.cast(buf,C.c_void_p),len(modified),None)
        loaded=False
        try:
            loaded=bind("retro_load_game",C.c_bool,C.POINTER(Game))(C.byref(game))
            assert loaded,"Core rejected ROM"
            bind("retro_set_controller_port_device",None,C.c_uint,C.c_uint)(0,1)
            av=AV()
            bind("retro_get_system_av_info",None,C.POINTER(AV))(C.byref(av))
            assert bind("retro_get_region",C.c_uint)()==1 and 49<av.timing.fps<51
            step=bind("retro_run",None)
            for frame in range(1250):
                step()
            assert samples[1]>0 and peak[1]>0 and nonzero[1]>0
            return {"cue":cue,"fps":av.timing.fps,"rate":av.timing.sample_rate,
                    "counts":samples,"peak":peak,"nonzero":nonzero,
                    "audio":[x.hexdigest() for x in audio],
                    "video":[x.hexdigest() for x in video]}
        finally:
            if loaded:
                bind("retro_unload_game",None)()
            bind("retro_deinit",None)()

def verify(core,source):
    validate_rom(source)
    areas=inspect_music(source)
    offset=int(areas["1-1"]["config_offset"],16)+MUSIC_INDEX
    base=source[offset]
    cues=sorted({a["music_byte"] for a in areas.values()})
    results=[measure(core,source,offset,cue) for cue in [base]+[x for x in cues if x!=base]+[base]]
    assert results[0]==results[-1],"Original baseline is not deterministic"
    assert len({x["audio"][1] for x in results[:-1]})==len(cues),"Music commands are not distinguishable"
    assert len({x["video"][1] for x in results})==1,"Unexpected post-entry visual change"
    assert len({tuple(x["counts"]) for x in results})==1,"Unexpected audio sample count change"
    return results

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("core",type=Path)
    p.add_argument("rom",type=Path)
    a=p.parse_args()
    print(json.dumps(verify(a.core,a.rom.read_bytes()),indent=2))
