#!/usr/bin/env python3
"""Private PAL memory diagnostics. No ROM, tiles or save-state bytes exported."""
import argparse
from contextlib import redirect_stdout
import hashlib
import json
import sys
from pathlib import Path

from expand_prg import BANK, HEADER, EXPANDED_SIZE, expand
from rom_patch import validate_rom
from restaurant_layout import TABLE, word

SLOTS = (0, 6, 13, 19, 20, 31, 33, 38, 43, 9, 10, 5, 14, 32, 37, 42, 50)
MM1_REG = b"MM1\0\x0e\0\0\0REG\0\x06\0\0\0"
FIXED_START = 0xFEDF
MAPPER = 0xC2C5
MAPPER_DIGEST = "69409feda9d0b7edf9f61273d7cef5ffc880ec1e3d4dc83ce4da45ed2566b0f0"
MARKER = bytes.fromhex("39a75c") * 4

def chr_inventory(source):
    validate_rom(source)
    raw = source[HEADER + 8 * BANK:]
    pages = [raw[i:i+4096] for i in range(0,len(raw),4096)]
    if len(pages) != 32 or any(len(p) != 4096 for p in pages):
        raise ValueError("Unexpected original CHR geometry")
    return {"pages": len(pages), "distinct_pages": len(set(pages)),
            "blank_pages": sum(p == bytes(4096) for p in pages),
            "font_candidate_nonzero_bytes": sum(bool(v) for v in pages[30][:640])}

def enable_wram(source, cartridge=None):
    """Add 8 KiB volatile NES2 PRG RAM, retaining all original PRG/CHR.

    Optional cartridge is an already-expanded private image. This helper
    deliberately rejects modified stock banks and any CHR substitution.
    It does not relocate actors/dialogue or prove their full integration.
    """
    validate_rom(source)
    image = expand(source) if cartridge is None else bytes(cartridge)
    expected = bytearray(source[:HEADER])
    expected[4] = 16
    if len(image) != EXPANDED_SIZE or image[:HEADER] != expected or expected[10] != 0:
        raise ValueError("Expected expanded NES2 image without declared PRG RAM")
    if image[HEADER:HEADER+8*BANK] != source[HEADER:HEADER+8*BANK]:
        raise ValueError("Original PRG banks changed")
    if image[HEADER+16*BANK:] != source[HEADER+8*BANK:]:
        raise ValueError("Original CHR changed")
    expected[10] = 7  # volatile size = 64 << 7; no battery or NVRAM
    return bytes(expected) + image[HEADER:]

def mapper_regs(state):
    if state.count(MM1_REG) != 1:
        raise ValueError("Expected one pinned Nestopia MMC1 state chunk")
    i = state.index(MM1_REG) + len(MM1_REG)
    raw = state[i:i+4]
    if len(raw) != 4 or any(v > 31 for v in raw):
        raise ValueError("Invalid MMC1 register state")
    return tuple(raw)

def chr_pages(regs):
    ctrl, a, b, _ = regs
    mode = (ctrl >> 4) & 1
    return a & (0x1e | mode), ((b if mode else a) & 31) | (mode ^ 1)

def diagnostic(image):
    """Scratch reset-only probe; no playable cartridge is produced."""
    if len(image) != EXPANDED_SIZE or image[10] not in (0,7):
        raise ValueError("Unexpected diagnostic geometry")
    fixed = HEADER + 15 * BANK
    off = fixed + MAPPER - 0xc000
    if hashlib.sha256(image[off:off+32]).hexdigest() != MAPPER_DIGEST:
        raise ValueError("Unexpected native mapper routine")
    code = bytearray.fromhex("78 d8 a2 ff 9a a9 00 8d 00 20 8d 01 20 a9 00 20 c5 c2")
    addresses = (0x6000,0x60ff,0x7fff)
    for address,value in zip(addresses,MARKER[:3]):
        code.extend((0xa9,value,0x8d,address&255,address>>8))
    for i,bank in enumerate((0,8,14,2)):
        code.extend((0xa9,bank,0x20,0xc5,0xc2))
        for j,address in enumerate(addresses):
            code.extend((0xad,address&255,address>>8,0x8d,i*3+j,3))
    loop = FIXED_START + len(code)
    code.extend((0x4c,loop&255,loop>>8))
    offset = fixed + FIXED_START - 0xc000
    if image[offset:offset+len(code)] != b"\xff"*len(code):
        raise ValueError("Diagnostic padding occupied")
    out = bytearray(image)
    out[offset:offset+len(code)] = code
    out[fixed+0x3ffc:fixed+0x3ffe] = FIXED_START.to_bytes(2,"little")
    return bytes(out)

def probe_wram(core,source):
    from nes_core_smoke import run
    baseline = expand(source)
    candidate = enable_wram(source,baseline)
    traces, video = [], []
    for image in (source,baseline,candidate):
        ram=[]
        result=run(core,image,1250,False,True,observe_ram=lambda f,r:ram.append(r))
        traces.append(ram)
        video.append(result["frames"])
    if traces[0] != traces[1] or traces[1] != traces[2] or video[0] != video[1] or video[1] != video[2]:
        raise RuntimeError("PRG RAM declaration changed baseline gameplay")
    observed=[]
    for image in (baseline,candidate):
        ram=[]
        run(core,diagnostic(image),12,False,observe_ram=lambda f,r:ram.append(r[0x300:0x30c]))
        observed.append(ram[-1])
    if observed[0] == MARKER or observed[1] != MARKER:
        raise RuntimeError("Extra PRG RAM did not pass independent banked readback")
    return {"video_checkpoints":len(video[0]),"internal_ram_frames":len(traces[0]),
            "banks":[0,8,14,2],"control":observed[0].hex(),"wram":observed[1].hex(),
            "scope":"volatile WRAM read/write; no actor or dialogue relocation"}

def probe_rooms(core,source):
    from nes_core_smoke import run
    validate_rom(source)
    report=[]
    for slot in SLOTS:
        pointer=word(source,TABLE+2*slot)
        if not 0x8000<=pointer<=0xc000-25:
            raise ValueError("Invalid stock route config")
        image=bytearray(source)
        image[TABLE:TABLE+2]=source[TABLE+2*slot:TABLE+2*slot+2]
        baseline=None
        changed=set()
        pages=set()
        state=None
        active=0
        def observe_ram(frame,ram):
            nonlocal state,baseline,active
            state=(frame,ram[0x40],ram[0x72])
            if state[1:] != (4,0):
                return
            active+=1
            region=ram[0x680:0x700]
            if baseline is None:
                baseline=region
            changed.update(0x680+i for i,v in enumerate(region) if v!=baseline[i])
        def observe_state(frame,saved):
            if state == (frame,4,0):
                pages.update(chr_pages(mapper_regs(saved)))
        run(core,bytes(image),1250,False,True,observe_ram=observe_ram,observe_state=observe_state)
        if not active:
            raise RuntimeError(f"Room {slot} never reached active gameplay")
        report.append({"slot":slot,"active_frames":active,"chr_pages_sampled":sorted(pages),
                       "actor_varying":sum(a<0x6c0 for a in changed),
                       "dialogue_varying":sum(a>=0x6c0 for a in changed),
                       "varying_addresses":[hex(a) for a in sorted(changed)]})
    return {"chr_inventory":chr_inventory(source),"rooms":report,
            "varying_ram_union":len({a for room in report for a in room["varying_addresses"]}),
            "scope":"direct stock-room selection, frame-end observation; no proof of unused RAM elsewhere"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("core",type=Path)
    p.add_argument("rom",type=Path)
    p.add_argument("--rooms",action="store_true")
    args=p.parse_args()
    source=args.rom.read_bytes()
    probe = probe_rooms if args.rooms else probe_wram
    with redirect_stdout(sys.stderr):
        result = probe(args.core, source)
    print(json.dumps(result, indent=2))
