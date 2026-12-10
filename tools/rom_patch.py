#!/usr/bin/env python3
"""Offline, guarded equal-length ROM edits; output IPS, never upload source ROM.
Usage: python tools/rom_patch.py inspect original.nes
       python tools/rom_patch.py build original.nes edits.json expansion.ips
Manifest: {"source_sha256":"...", "edits":[{"offset":123,"before_sha256":"...","data_hex":"..."}]}
Offsets are absolute file offsets. Bank expansion is deliberately unsupported here.
"""
import argparse
import hashlib
import json
from pathlib import Path
import zlib

SOURCE = "317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da"
def digest(data):
    return hashlib.sha256(data).hexdigest()

def validate_rom(data):
    if digest(data) != SOURCE:
        raise ValueError("Wrong ROM revision; require exact supplied Europe ROM")
    if len(data) != 262160 or data[:4] != b"NES\x1a" or data[4:8] != bytes([8,16,16,8]):
        raise ValueError("Unexpected cartridge layout")

def build_ips(source, manifest):
    if digest(source) != manifest["source_sha256"]:
        raise ValueError("Manifest source SHA256 mismatch")
    edits = []
    end = 16
    for edit in sorted(manifest["edits"], key=lambda e: e["offset"]):
        start = edit["offset"]
        data = bytes.fromhex(edit["data_hex"])
        if type(start) is not int or not data or len(data)>65535 or start < end or start+len(data)>len(source):
            raise ValueError("Invalid/overlapping edit or forbidden header modification")
        if digest(source[start:start+len(data)]) != edit["before_sha256"]:
            raise ValueError("Original bytes do not match at %s" % hex(start))
        if start == 0x454f46:
            raise ValueError("Reserved IPS offset")
        if data != source[start:start+len(data)]:
            edits.append(start.to_bytes(3,"big")+len(data).to_bytes(2,"big")+data)
        end = start+len(data)
    return b"PATCH"+b"".join(edits)+b"EOF"

def apply_ips(source, patch):
    """Apply sorted, non-overlapping literal records outside the NES header."""
    if not patch.startswith(b"PATCH"):
        raise ValueError("Invalid IPS signature")
    out = bytearray(source)
    i = 5
    end = 16
    while patch[i:i+3] != b"EOF":
        if i+5>len(patch):
            raise ValueError("Truncated IPS")
        off = int.from_bytes(patch[i:i+3],"big")
        n = int.from_bytes(patch[i+3:i+5],"big")
        i += 5
        if not n or off < end or i+n>len(patch) or off+n>len(out):
            raise ValueError("Unsupported IPS record")
        out[off:off+n] = patch[i:i+n]
        end = off+n
        i += n
    if i+3 != len(patch):
        raise ValueError("Trailing IPS data")
    return bytes(out)

def self_test():
    src = bytes(range(64))
    manifest = {"source_sha256":digest(src),"edits":[{"offset":20,"before_sha256":digest(src[20:23]),"data_hex":"abcdef"}]}
    patch = build_ips(src, manifest)
    assert apply_ips(src,patch) == src[:20]+b"\xab\xcd\xef"+src[23:]
    assert apply_ips(src,build_ips(src,{"source_sha256":digest(src),"edits":[]})) == src
    record = bytes.fromhex("0000140002 aabb")
    adjacent = bytes.fromhex("0000160001 cc")
    assert apply_ips(src, b"PATCH"+record+adjacent+b"EOF") == src[:20]+b"\xaa\xbb\xcc"+src[23:]
    for bad in (
        record+record+b"EOF",
        record+bytes.fromhex("0000150001 cc")+b"EOF",
        adjacent+record+b"EOF",
        record[:-1],
        record+b"EOF\x00",
        bytes.fromhex("00000f0001 ff")+b"EOF",
        bytes.fromhex("00003f0002 aabb")+b"EOF",
        bytes.fromhex("0000140000 0001 aa")+b"EOF",
    ):
        try:
            apply_ips(src, b"PATCH"+bad)
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid IPS accepted")
    for bad in [dict(manifest,source_sha256="wrong"),dict(manifest,edits=manifest["edits"]*2),dict(manifest,edits=[dict(manifest["edits"][0],before_sha256="wrong")]),dict(manifest,edits=[dict(manifest["edits"][0],offset=0)])]:
        try:
            build_ips(src,bad)
        except ValueError:
            pass
        else:
            raise AssertionError("Unsafe edit accepted")
    print("PASS: guarded IPS builder and strict literal record parsing")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command",required=True)
    sub.add_parser("self-test")
    sub.add_parser("inspect").add_argument("rom",type=Path)
    p = sub.add_parser("build")
    p.add_argument("rom",type=Path)
    p.add_argument("manifest",type=Path)
    p.add_argument("output",type=Path)
    args = parser.parse_args()
    if args.command=="self-test":
        self_test()
        return
    source = args.rom.read_bytes()
    validate_rom(source)
    if args.command=="inspect":
        print(json.dumps({"sha256":digest(source),"crc32":f"{zlib.crc32(source):08x}","format":"NES 2.0","mapper":1,"prg_banks_16KiB":8,"chr_banks_8KiB":16,"timing":"PAL","size":len(source)},indent=2))
    else:
        patch = build_ips(source,json.loads(args.manifest.read_text()))
        if args.output.suffix.lower()!=".ips":
            raise ValueError("Output must be an IPS patch")
        if args.output.resolve()==args.rom.resolve():
            raise ValueError("Cannot overwrite original ROM")
        args.output.write_bytes(patch)
        print("IPS bytes:",len(patch),"patched SHA256:",digest(apply_ips(source,patch)))

if __name__=="__main__":
    main()
