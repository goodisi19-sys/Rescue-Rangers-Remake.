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
    return measure_image(core,bytes(modified),cue)

def measure_image(core, image, cue, *, transition=False):
    """Measure an already-built private cart; optional native two-slot trace."""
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
    pcm_frames={}
    states=[]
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
            if transition:
                pcm_frames.setdefault(frame,hashlib.sha256()).update(raw)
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
            return int(port==0 and device==1 and index==0 and (
                (button==3 and 120<=frame<=640 and frame%90<12) or
                (transition and button==7 and 730<=frame<752)))
        for name,callback,typ in (("environment",env,ENV),("video_refresh",on_video,VIDEO),
            ("audio_sample",on_sample,AUDIO),("audio_sample_batch",on_batch,BATCH),
            ("input_poll",poll,POLL),("input_state",inp,INPUT)):
            bind("retro_set_"+name,None,typ)(callback)
        bind("retro_init",None)()
        buf=C.create_string_buffer(image)
        game=Game(b"local.nes",C.cast(buf,C.c_void_p),len(image),None)
        loaded=False
        try:
            loaded=bind("retro_load_game",C.c_bool,C.POINTER(Game))(C.byref(game))
            assert loaded,"Core rejected ROM"
            bind("retro_set_controller_port_device",None,C.c_uint,C.c_uint)(0,1)
            av=AV()
            bind("retro_get_system_av_info",None,C.POINTER(AV))(C.byref(av))
            assert bind("retro_get_region",C.c_uint)()==1 and 49<av.timing.fps<51
            step=bind("retro_run",None)
            if transition:
                ptr=bind("retro_get_memory_data",C.c_void_p,C.c_uint)(2)
                size=bind("retro_get_memory_size",C.c_size_t,C.c_uint)(2)
                assert ptr and size>=2048
            for frame in range(1250):
                step()
                if transition:
                    ram=C.string_at(ptr,2048)
                    states.append(tuple(ram[i] for i in (0x40,0x72,0x73,0x13,0x19)))
            assert samples[1]>0 and peak[1]>0 and nonzero[1]>0
            result={"cue":cue,"fps":av.timing.fps,"rate":av.timing.sample_rate,
                    "counts":samples,"peak":peak,"nonzero":nonzero,
                    "audio":[x.hexdigest() for x in audio],
                    "video":[x.hexdigest() for x in video]}
            if transition:
                result["states"]=states
                result["pcm_frames"]={i:h.hexdigest() for i,h in pcm_frames.items()}
            return result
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

def verify_transition(core,source):
    from pal_campaign_entry import build_entry
    from pal_route_transition import install_exit
    from restaurant_layout import TABLE,word
    from pal_campaign_data import set_config_music
    from inspect_pal_music import CONFIG_SIZE
    validate_rom(source)
    areas=inspect_music(source)
    cue_a=areas["1-1"]["music_byte"]
    cue_b=areas["5-1"]["music_byte"]
    assert cue_a!=cue_b
    first,second=(word(source,TABLE+i)+16 for i in (0,2))
    first=source[first:first+CONFIG_SIZE]
    second=source[second:second+CONFIG_SIZE]
    def cart(cue):
        route=[set_config_music(first,cue_a),set_config_music(second,cue)]
        image=build_entry(source,route)
        return install_exit(source,image,screen_x=first[2],screen_y=first[3],exit_x=54)
    a,b=cart(cue_a),cart(cue_b)
    assert sum(x!=y for x,y in zip(a,b))==1,"Route variants differ outside music"
    x=measure_image(core,a,cue_a,transition=True)
    y=measure_image(core,b,cue_b,transition=True)
    assert x["states"]==y["states"] and x["video"]==y["video"]
    assert x["counts"]==y["counts"]
    first_state=(4,0,0,first[2],first[3])
    second_state=(4,0,1,second[2],second[3])
    first_frame=x["states"].index(first_state)
    step_frame=next(i for i,s in enumerate(x["states"]) if s[2]==1)
    second_frame=x["states"].index(second_state)
    assert first_frame<step_frame<=second_frame
    assert x["pcm_frames"].keys()==y["pcm_frames"].keys()
    different=[i for i in x["pcm_frames"] if x["pcm_frames"][i]!=y["pcm_frames"][i]]
    assert different and min(different)>=step_frame
    assert x["audio"][1]!=y["audio"][1]
    return {"first_room":first_frame,"step_advanced":step_frame,
            "second_room":second_frame,"first_pcm_difference":min(different),
            "different_pcm_frames":len(different),"video_and_state_trace_equal":True,
            "scope":"two stock geometry rooms, not full authored stage transition"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("core",type=Path)
    p.add_argument("rom",type=Path)
    p.add_argument("--transition",action="store_true",help="Verify two native slots switch music after completion")
    a=p.parse_args()
    fn=verify_transition if a.transition else verify
    print(json.dumps(fn(a.core,a.rom.read_bytes()),indent=2))
