#!/usr/bin/env python3
"""Fail closed unless every packaged ARM64 ELF LOAD segment supports 16 KiB."""
import struct
import sys
import zipfile

PAGE = 16384

def check(name, data):
    if data[:6] != b"\x7fELF\x02\x01":
        raise ValueError(f"{name}: not little-endian ELF64")
    machine = struct.unpack_from("<H", data, 18)[0]
    if machine != 183:
        raise ValueError(f"{name}: unexpected machine {machine}")
    phoff = struct.unpack_from("<Q", data, 32)[0]
    entsize, count = struct.unpack_from("<HH", data, 54)
    if entsize < 56 or not count or phoff + entsize * count > len(data):
        raise ValueError(f"{name}: invalid program headers")
    loads = []
    for i in range(count):
        kind, flags, offset, addr, physical, filesz, memsz, align = struct.unpack_from("<IIQQQQQQ", data, phoff+i*entsize)
        if kind != 1:
            continue
        if align < PAGE or align & (align-1) or (addr-offset) % PAGE:
            raise ValueError(f"{name}: PT_LOAD align={align:#x}, offset={offset:#x}, vaddr={addr:#x}")
        loads.append(align)
    if not loads:
        raise ValueError(f"{name}: no load segments")
    print(f"PASS {name}: {len(loads)} load segments, minimum alignment {min(loads):#x}")

def main(path):
    with zipfile.ZipFile(path) as apk:
        libraries = [n for n in apk.namelist() if n.startswith("lib/") and n.endswith(".so")]
        if not libraries or any(not n.startswith("lib/arm64-v8a/") for n in libraries):
            raise ValueError("Expected ARM64-only native libraries")
        required = {"libgodot_android.so", "libretro.so", "libnesbridge.so"}
        if not required.issubset({n.rsplit("/", 1)[-1] for n in libraries}):
            raise ValueError("Unified APK missing engine or classic libraries")
        for n in libraries:
            check(n, apk.read(n))
    print("ALL NATIVE LIBRARIES SUPPORT 16 KIB")

if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except (ValueError, IndexError, struct.error, zipfile.BadZipFile) as exc:
        sys.exit(str(exc))
