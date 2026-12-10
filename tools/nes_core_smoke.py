#!/usr/bin/env python3
"""Headless libretro frontend for PAL/MMC1 smoke tests; no proprietary ROM in CI."""
import argparse
import ctypes as C
import hashlib
import json
from pathlib import Path
import tempfile

ENV=C.CFUNCTYPE(C.c_bool,C.c_uint,C.c_void_p)
VIDEO=C.CFUNCTYPE(None,C.c_void_p,C.c_uint,C.c_uint,C.c_size_t)
AUDIO=C.CFUNCTYPE(None,C.c_int16,C.c_int16)
BATCH=C.CFUNCTYPE(C.c_size_t,C.POINTER(C.c_int16),C.c_size_t)
POLL=C.CFUNCTYPE(None)
INPUT=C.CFUNCTYPE(C.c_int16,C.c_uint,C.c_uint,C.c_uint,C.c_uint)
class Variable(C.Structure):
    _fields_=[("key",C.c_char_p),("value",C.c_char_p)]
class Game(C.Structure):
    _fields_=[("path",C.c_char_p),("data",C.c_void_p),("size",C.c_size_t),("meta",C.c_char_p)]
class Geometry(C.Structure):
    _fields_=[("base_width",C.c_uint),("base_height",C.c_uint),("max_width",C.c_uint),("max_height",C.c_uint),("aspect_ratio",C.c_float)]
class Timing(C.Structure):
    _fields_=[("fps",C.c_double),("sample_rate",C.c_double)]
class AV(C.Structure):
    _fields_=[("geometry",Geometry),("timing",Timing)]

def fixture():
    # Entirely original test cartridge: poll controller A into internal RAM $00.
    # No commercial game assets. Mapper 1, 32 KiB PRG, 8 KiB CHR, PAL.
    header=b"NES\x1a"+bytes([2,1,0x10,0,0,1,0,0,0,0,0,0])
    prg=bytearray([0xea])*32768
    code=bytes.fromhex("78 d8 a2 ff 9a a9 00 8d 00 20 8d 01 20 a9 01 8d 16 40 a9 00 8d 16 40 ad 16 40 29 01 85 00 4c 0d c0")
    prg[16384:16384+len(code)]=code
    prg[-6:]=bytes.fromhex("00 c0 00 c0 00 c0")
    return header+prg+bytes(8192)

def run(core, rom, frames, synthetic, restaurant_probe=False, expected_ram=None):
    lib=C.CDLL(str(core.resolve()))
    def bind(name,restype,*args):
        f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f
    state={"video":0,"audio":0,"last":None,"pressed":False,"format":0,"keys":set()}
    checkpoints={}
    samples={100,200,300,400,500,600,700,719,750,800,850,900,950,1000,1100,1200,1249}
    with tempfile.TemporaryDirectory() as tmp:
        folder=tmp.encode()
        @ENV
        def env(cmd,p):
            if cmd in (9,31):
                C.cast(p,C.POINTER(C.c_char_p))[0]=folder
                return True
            if cmd==10:
                state["format"]=C.cast(p,C.POINTER(C.c_int))[0]
                return state["format"] in (0,1,2)
            if cmd==15:
                var=C.cast(p,C.POINTER(Variable)).contents
                if var.key==b"nestopia_favored_system":
                    var.value=b"pal"
                    return True
                return False
            if cmd==17:
                if p: C.cast(p,C.POINTER(C.c_bool))[0]=False
                return True
            return cmd in (8,11,16,18,35,36,37)
        @VIDEO
        def video(p,w,h,pitch):
            if p and w and h:
                state["video"]+=1
                state["last"]=(w,h,pitch,hashlib.sha256(C.string_at(p,pitch*h)).hexdigest())
        @AUDIO
        def audio(l,r): state["audio"]+=1
        @BATCH
        def batch(p,n):
            state["audio"]+=n
            return n
        @POLL
        def poll(): pass
        @INPUT
        def inp(port,device,index,button):
            return int(port==0 and device==1 and index==0 and (button in state["keys"] or (button==8 and state["pressed"])))
        for name,callback,typ in (("environment",env,ENV),("video_refresh",video,VIDEO),("audio_sample",audio,AUDIO),("audio_sample_batch",batch,BATCH),("input_poll",poll,POLL),("input_state",inp,INPUT)):
            bind("retro_set_"+name,None,typ)(callback)
        assert bind("retro_api_version",C.c_uint)()==1
        bind("retro_init",None)()
        loaded=False
        buf=C.create_string_buffer(rom)
        game=Game(b"local.nes",C.cast(buf,C.c_void_p),len(rom),None)
        try:
            loaded=bind("retro_load_game",C.c_bool,C.POINTER(Game))(C.byref(game))
            if not loaded: raise RuntimeError("Core rejected ROM")
            bind("retro_set_controller_port_device",None,C.c_uint,C.c_uint)(0,1)
            av=AV()
            bind("retro_get_system_av_info",None,C.POINTER(AV))(C.byref(av))
            region=bind("retro_get_region",C.c_uint)()
            assert region==1 and 49<av.timing.fps<51, (region,av.timing.fps)
            step=bind("retro_run",None)
            for i in range(frames):
                if restaurant_probe:
                    state["keys"]={3} if 120<=i<=640 and i%90<12 else ({7,8} if (i-730)%55<27 else {7}) if i>=730 else set()
                step()
                if restaurant_probe and i in samples:
                    checkpoints[str(i)]=state["last"]
            state["keys"].clear()
            assert state["video"]>0 and state["audio"]>0 and state["last"], state
            if expected_ram is not None:
                address, expected=expected_ram
                ptr=bind("retro_get_memory_data",C.c_void_p,C.c_uint)(2)
                size=bind("retro_get_memory_size",C.c_size_t,C.c_uint)(2)
                assert ptr and 0<=address<=size and len(expected)<=size-address
                assert C.string_at(ptr+address,len(expected))==expected,"Diagnostic RAM mismatch"
            if synthetic:
                ptr=bind("retro_get_memory_data",C.c_void_p,C.c_uint)(2)
                size=bind("retro_get_memory_size",C.c_size_t,C.c_uint)(2)
                assert ptr and size>=2048
                assert C.string_at(ptr,1)==b"\x00"
                state["pressed"]=True
                for _ in range(4): step()
                assert C.string_at(ptr,1)==b"\x01","controller input not visible to NES CPU"
            n=bind("retro_serialize_size",C.c_size_t)()
            assert n>0
            saved=C.create_string_buffer(n)
            assert bind("retro_serialize",C.c_bool,C.c_void_p,C.c_size_t)(saved,n)
            state["pressed"]=False
            for _ in range(4): step()
            assert bind("retro_unserialize",C.c_bool,C.c_void_p,C.c_size_t)(saved,n)
            if synthetic: assert C.string_at(ptr,1)==b"\x01","save state did not restore CPU RAM"
            print("PASS: real PAL/MMC1 core, video",state["video"],"audio samples",state["audio"],"fps",av.timing.fps,"state bytes",n,"last frame",state["last"])
            if restaurant_probe:
                return {"fps":av.timing.fps,"rom_sha256":hashlib.sha256(rom).hexdigest(),"frames":checkpoints}
        finally:
            if loaded: bind("retro_unload_game",None)()
            bind("retro_deinit",None)()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("core",type=Path)
    p.add_argument("--rom",type=Path,help="Optional local user ROM; never upload")
    p.add_argument("--frames",type=int,default=120)
    p.add_argument("--restaurant-probe",action="store_true",help="Local deterministic title-to-restaurant input replay, 1250 frames")
    p.add_argument("--patch",type=Path,help="Local IPS to compare against the original ROM")
    a=p.parse_args()
    if not 1<=a.frames<=100000: p.error("Invalid frame count")
    if a.restaurant_probe:
        from rom_patch import validate_rom, apply_ips
        if not a.rom or not a.patch: p.error("Probe needs exact local original --rom and --patch")
        src=a.rom.read_bytes()
        validate_rom(src)
        changed=apply_ips(src,a.patch.read_bytes())
        original=run(a.core,src,1250,False,True)
        patched=run(a.core,changed,1250,False,True)
        before=[str(i) for i in (100,200,300,400,500,600,700,719,750,800)]
        assert all(original["frames"][i]==patched["frames"][i] for i in before),"Unexpected early visual change"
        later=[i for i in ("850","900","950","1200") if original["frames"][i]!=patched["frames"][i]]
        assert later,"No visual evidence of modified restaurant screen"
        print(json.dumps({"original":original,"patched":patched,"changed_later_frames":later,"scope":"boot and partial traversal only"},indent=2))
    else:
        if a.patch: p.error("--patch requires --restaurant-probe")
        run(a.core,a.rom.read_bytes() if a.rom else fixture(),a.frames,a.rom is None)
