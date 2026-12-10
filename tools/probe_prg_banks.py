#!/usr/bin/env python3
"""In-memory diagnostic of the exact Europe game's bank switch routine.
Never saves a diagnostic ROM. Replaces reset only in a temporary test copy;
this is NOT a playable campaign patch and does not establish NMI-safe integration.
"""
import argparse
import json
from pathlib import Path
from expand_prg import expand, BANK, HEADER
from pack_authoring_bank import decode, encode
from rom_patch import validate_rom, digest
from nes_core_smoke import run

def diagnostic(source, authoring_bank=None):
    validate_rom(source)
    rom=bytearray(expand(source))
    fixed=HEADER+15*BANK
    routine=0xC2C5
    offset=fixed+routine-0xC000
    if digest(rom[offset:offset+32])!="69409feda9d0b7edf9f61273d7cef5ffc880ec1e3d4dc83ce4da45ed2566b0f0":
        raise ValueError("Unexpected bank-switch routine")
    payload=bytes((i*37+19)%256 for i in range(240))
    pointer_setup = bytes.fromhex("a9 00 85 00 a9 80 85 01")
    bank_data = payload
    if authoring_bank is not None:
        screens = decode(authoring_bank)["screens"]
        if len(screens) < 2:
            raise ValueError("Authoring probe requires two screens")
        payload = bytes.fromhex(screens[1]["terrain_hex"])
        bank_data = authoring_bank
        # Add the second directory entry's 16-bit offset to the payload base.
        # The CPU reads the directory from the active MMC1 bank.
        payload_base = 0x8000 + 5 + 7 * len(screens)
        pointer_setup = bytes((
            0x18, 0xad, 0x0f, 0x80, 0x69, payload_base & 0xff, 0x85, 0x00,
            0xad, 0x10, 0x80, 0x69, payload_base >> 8, 0x85, 0x01,
        ))
    bank_start = HEADER + 8 * BANK
    rom[bank_start:bank_start+len(bank_data)] = bank_data
    rom[HEADER+14*BANK]=0x9b
    # Original diagnostic 6502 code: interrupts/render disabled, force MMC1
    # fixed-last mode, initialize shadow, call game's routine with A=8,
    # copy one screen (240 bytes), switch 14 -> 0 -> 7; record shadow/lock.
    code=bytearray.fromhex(
        "78 d8 a2 ff 9a a9 00 8d 00 20 8d 01 20 85 27 "
        "a9 80 8d 00 80 a9 ff 85 26 a9 08 20 c5 c2")
    code.extend(pointer_setup)
    code.extend(bytes.fromhex(
        "a0 00 b1 00 99 00 03 c8 c0 f0 d0 f6 "
        "a9 0e 20 c5 c2 ad 00 80 8d f0 03 "
        "a9 00 20 c5 c2 ad 00 80 8d f1 03 "
        "a9 07 20 c5 c2 ad 00 80 8d f2 03 "
        "a5 26 8d f3 03 a5 27 8d f4 03 a9 5a 8d f5 03"))
    address=0xfef0
    code.extend(b"\x4c"+(address+len(code)).to_bytes(2,"little"))
    off=fixed+address-0xc000
    if rom[off:off+len(code)]!=b"\xff"*len(code):
        raise ValueError("Diagnostic padding not as expected")
    rom[off:off+len(code)]=code
    rom[fixed+0x3ffc:fixed+0x3ffe]=address.to_bytes(2,"little")
    expected=payload+bytes([0x9b,source[HEADER],source[HEADER+7*BANK],7,0,0x5a])
    return bytes(rom),(0x300,expected)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("core",type=Path)
    p.add_argument("rom",type=Path)
    p.add_argument("--blueprint",type=Path,help="Probe the second screen of a local authoring blueprint")
    a=p.parse_args()
    bank = encode(json.loads(a.blueprint.read_text(encoding="utf-8"))) if a.blueprint else None
    test,expected=diagnostic(a.rom.read_bytes(), bank)
    run(a.core,test,10,False,expected_ram=expected)
    print("PASS: original bank routine copied 240 bytes from bank 8, read bank 14, returned to 0 and 7; shadow and lock verified")
    if bank is not None:
        print("PASS: 6502 read the second screen offset from the authoring directory")
if __name__=="__main__":
    main()
