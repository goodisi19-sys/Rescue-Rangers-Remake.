#!/usr/bin/env python3
"""Read verified PAL stage-1-1 metadata and create a local layout experiment.
Format reference: CadEditor v4.8, CadEditor/settings_chip_and_dale_2/cad2_level_format.txt.
Original ROM remains untouched; only an IPS file is emitted. Experimental arrangement,
not a new campaign or a certified playable stage.
"""
import argparse
import json
from pathlib import Path
from rom_patch import validate_rom, digest, build_ips, apply_ips

TABLE = 0x1DA56
FIRST_CONFIG = 0xB9C5
BANK_BIAS = 0x4010

def read_range(data, offset, size):
    if offset < 16 or size < 0 or offset + size > len(data):
        raise ValueError("Invalid ROM range")
    return data[offset:offset+size]

def word(data, offset):
    return int.from_bytes(read_range(data, offset, 2), "little")

def records(data, offset, stride, limit=256):
    result = []
    for i in range(limit):
        address = offset + i*stride
        if read_range(data, address, 1)[0] == 255:
            return result
        result.append(tuple(read_range(data, address, stride)))
    raise ValueError("Unterminated record list")

def first_stage(data):
    config = word(data, TABLE) + 0x10
    if config != FIRST_CONFIG:
        raise ValueError("Unverified first config address")
    c = read_range(data, config, 25)
    pointers = {name: word(data, config+i)+BANK_BIAS for name,i in
                (("layout",7),("scroll",9),("blocks",11),("prizes",13),("objects",15),("palette",22))}
    layout = read_range(data, pointers["layout"], 64)
    scroll = read_range(data, pointers["scroll"], 64)
    read_range(data, pointers["blocks"], 0x440)
    read_range(data, pointers["palette"], 16)
    if c[2]>=8 or c[3]>=8:
        raise ValueError("Invalid starting screen")
    return {"config":config, "background_bank":c[0], "sprite_bank":c[1],
            "start_screen":[c[2],c[3]], "spawn":[c[4],c[5]], "music":c[19],
            "pointers":pointers, "layout":[list(layout[i:i+8]) for i in range(0,64,8)],
            "scroll":[list(scroll[i:i+8]) for i in range(0,64,8)],
            "objects":len(records(data,pointers["objects"],3)),
            "prizes":len(records(data,pointers["prizes"],2))}

def experiment(data):
    stage = first_stage(data)
    row = stage["layout"][2]
    if row != [5,6,7,5,6,7,5,6]:
        raise ValueError("Unexpected restaurant row")
    # Keep entry, exit, flags, objects, code, graphics and audio unchanged.
    # A local proof of data editing, NOT proof of safe collision or progression.
    offset = stage["pointers"]["layout"]+2*8+3
    replacement = bytes([7,5,6])
    manifest = {"source_sha256":digest(data),"edits":[
        {"offset":offset,"before_sha256":digest(data[offset:offset+3]),"data_hex":replacement.hex()}]}
    patch = build_ips(data, manifest)
    out = apply_ips(data,patch)
    if out[:offset]!=data[:offset] or out[offset+3:]!=data[offset+3:]:
        raise AssertionError("Unexpected edit outside layout")
    if first_stage(out)["layout"][2]!=[5,6,7,7,5,6,5,6]:
        raise AssertionError("Layout round trip failed")
    return patch

def self_test():
    data = bytearray(0x20010)
    data[TABLE:TABLE+2]=(FIRST_CONFIG-0x10).to_bytes(2,"little")
    c=bytearray(25)
    c[0]=15
    c[3]=2
    for i,p in [(7,0xde7a),(9,0xe0ba),(11,0xc010),(13,0xe75c),(15,0xe401),(22,0xf12e)]:
        c[i:i+2]=(p-BANK_BIAS).to_bytes(2,"little")
    data[FIRST_CONFIG:FIRST_CONFIG+25]=c
    data[0xde8a:0xde92]=bytes([5,6,7,5,6,7,5,6])
    data[0xe401:0xe405]=bytes([1,2,3,255])
    data[0xe75c:0xe75f]=bytes([1,2,255])
    src=bytes(data)
    assert first_stage(src)["objects"]==1
    assert first_stage(src)["prizes"]==1
    assert first_stage(apply_ips(src,experiment(src)))["layout"][2]==[5,6,7,7,5,6,5,6]
    for broken in (src[:100], bytes(len(src))):
        try: first_stage(broken)
        except ValueError: pass
        else: raise AssertionError("Accepted invalid structure")
    print("PASS: stage pointers, layout, object/prize records, experimental IPS isolation, malformed data")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    sub.add_parser("self-test")
    sub.add_parser("inspect").add_argument("rom",type=Path)
    p=sub.add_parser("experiment")
    p.add_argument("rom",type=Path)
    p.add_argument("output",type=Path)
    args=parser.parse_args()
    if args.command=="self-test":
        self_test()
        return
    data=args.rom.read_bytes()
    validate_rom(data)
    if args.command=="inspect":
        print(json.dumps(first_stage(data),indent=2))
    else:
        if args.output.suffix.lower()!=".ips" or args.output.resolve()==args.rom.resolve():
            raise ValueError("Use a separate IPS output")
        patch=experiment(data)
        args.output.write_bytes(patch)
        print("Experimental IPS bytes:",len(patch),"patched sha256:",digest(apply_ips(data,patch)))

if __name__=="__main__":
    main()
