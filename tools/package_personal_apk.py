#!/usr/bin/env python3
"""Create a locally signed, self-contained personal APK from the ROM-free CI APK.
Never commit the input cartridge, private signing key, or resulting private APK.
"""
import argparse
import hashlib
import pathlib
import re
import subprocess
import tempfile
import zipfile

from verify_apk_alignment import main as verify_elf

EXPECTED = "317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da"
ASSET = "assets/original-europe.nes"

def run(*args):
    subprocess.run([str(x) for x in args], check=True)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--apk", type=pathlib.Path, required=True)
    p.add_argument("--rom", type=pathlib.Path, required=True)
    p.add_argument("--output", type=pathlib.Path, required=True)
    p.add_argument("--zipalign", type=pathlib.Path, required=True)
    p.add_argument("--apksigner", type=pathlib.Path, required=True)
    p.add_argument("--keystore", type=pathlib.Path, required=True)
    p.add_argument("--alias", required=True)
    args = p.parse_args()
    rom = args.rom.read_bytes()
    if hashlib.sha256(rom).hexdigest() != EXPECTED:
        raise SystemExit("Incorrect PAL cartridge SHA256")
    if args.apk.resolve() == args.output.resolve():
        raise SystemExit("Input and output APK must be different files")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        unsigned = pathlib.Path(work) / "unsigned.apk"
        aligned = pathlib.Path(work) / "aligned.apk"
        with zipfile.ZipFile(args.apk) as source, zipfile.ZipFile(unsigned, "w") as dest:
            if ASSET in source.namelist():
                raise SystemExit("Expected ROM-free input APK")
            for item in source.infolist():
                if re.fullmatch(r"META-INF/(?:MANIFEST\.MF|[^/]+\.(?:SF|RSA|DSA|EC))", item.filename, re.I):
                    continue
                dest.writestr(item, source.read(item.filename))
            dest.writestr(ASSET, rom, compress_type=zipfile.ZIP_DEFLATED)
        run(args.zipalign, "-P", "16", "-f", "4", unsigned, aligned)
        # Passwords are read from the caller's environment; never put them in
        # source code, arguments, or build logs.
        run("java", "-jar", args.apksigner, "sign",
            "--ks", args.keystore, "--ks-key-alias", args.alias,
            "--ks-pass", "env:RR_KEYSTORE_PASSWORD",
            "--key-pass", "env:RR_KEY_PASSWORD", "--out", args.output, aligned)
    run("java", "-jar", args.apksigner, "verify", "--verbose", args.output)
    run(args.zipalign, "-c", "-P", "16", "4", args.output)
    verify_elf(args.output)
    with zipfile.ZipFile(args.output) as apk:
        if hashlib.sha256(apk.read(ASSET)).hexdigest() != EXPECTED:
            raise SystemExit("Embedded ROM hash mismatch")
    print("PERSONAL APK VERIFIED", hashlib.sha256(args.output.read_bytes()).hexdigest())

if __name__ == "__main__":
    main()
