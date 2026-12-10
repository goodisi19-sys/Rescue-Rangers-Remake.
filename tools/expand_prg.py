#!/usr/bin/env python3
"""Local MMC1 PRG expansion experiment; no game ROM is distributed.
Preserve banks 0..7, add empty banks 8..14, duplicate original fixed bank
7 as bank 15 and relocate CHR intact. No new bank is reachable by new game
code yet. Existing code selecting fixed bank 7 by number remains intact.
"""
import argparse
from pathlib import Path
from rom_patch import validate_rom, digest

BANK=0x4000
HEADER=16
SOURCE_PRG=8*BANK
SOURCE_CHR=16*0x2000
EXPANDED_SIZE=HEADER+16*BANK+SOURCE_CHR
FREE_START=HEADER+8*BANK
FREE_END=HEADER+15*BANK

def expand(source):
    if len(source)!=HEADER+SOURCE_PRG+SOURCE_CHR or source[:8]!=b"NES\x1a\x08\x10\x10\x08":
        raise ValueError("Unexpected original MMC1 geometry")
    header=bytearray(source[:HEADER])
    header[4]=16
    prg=source[HEADER:HEADER+SOURCE_PRG]
    chr_data=source[HEADER+SOURCE_PRG:]
    out=bytes(header)+prg+b"\xff"*(7*BANK)+prg[-BANK:]+chr_data
    verify(source,out)
    return out

def verify(source,out):
    expected=bytearray(source[:HEADER]);expected[4]=16
    if len(out)!=EXPANDED_SIZE or out[:HEADER]!=expected:
        raise ValueError("Invalid expanded ROM header or size")
    if out[HEADER:FREE_START]!=source[HEADER:HEADER+SOURCE_PRG]:
        raise ValueError("Original PRG banks modified")
    if out[FREE_START:FREE_END]!=b"\xff"*(7*BANK):
        raise ValueError("New authoring banks are not empty")
    if out[FREE_END:HEADER+16*BANK]!=source[HEADER+7*BANK:HEADER+8*BANK]:
        raise ValueError("Fixed bank not duplicated")
    if out[HEADER+16*BANK:]!=source[HEADER+SOURCE_PRG:]:
        raise ValueError("CHR changed")

def self_test():
    header=b"NES\x1a\x08\x10\x10\x08"+bytes(8)
    source=header+b"".join(bytes([n])*BANK for n in range(8))+bytes([0xa5])*SOURCE_CHR
    out=expand(source)
    assert len(out)==393232
    assert out[FREE_START:FREE_END]==b"\xff"*114688
    assert source[4]==8 and out[4]==16
    for pos in (4,HEADER,FREE_START,FREE_END,HEADER+16*BANK):
        broken=bytearray(out);broken[pos]^=1
        try: verify(source,broken)
        except ValueError: pass
        else: raise AssertionError("Corruption accepted")
    print("PASS: expanded PRG layout, 112 KiB new banks, fixed bank and CHR preserved, corruption guards")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    sub.add_parser("self-test")
    p=sub.add_parser("expand")
    p.add_argument("rom",type=Path)
    p.add_argument("output",type=Path)
    args=parser.parse_args()
    if args.command=="self-test":
        self_test()
        return
    if args.output.suffix.lower()!=".nes" or args.rom.resolve()==args.output.resolve() or args.output.exists():
        raise ValueError("Require a new separate .nes output; never overwrite source")
    source=args.rom.read_bytes()
    validate_rom(source)
    out=expand(source)
    with args.output.open("xb") as f: f.write(out)
    print("Experimental ROM:",len(out),"bytes; SHA256",digest(out))
    print("New empty PRG banks 8..14: 114688 bytes; bank routing NOT implemented")
if __name__=="__main__":
    main()
