"""Verify game-data isolation and required entries before publishing an APK."""
import argparse
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

PRIVATE_PREFIX = "assets/private-game/"
PRIVATE_FILES = ("original.nes", "expansion.nes", "expansion.sha256")
REQUIRED_FILES = {
    "classes.dex",
    "lib/arm64-v8a/libretro.so",
    "lib/arm64-v8a/libnesbridge.so",
    "assets/licenses/Nestopia-COPYING.txt",
}


def verify_apk(apk, private_assets=None):
    private_entries = {PRIVATE_PREFIX + name for name in PRIVATE_FILES} if private_assets else set()
    with ZipFile(apk) as archive:
        counts = Counter(archive.namelist())
        for name in sorted(REQUIRED_FILES | private_entries):
            if counts[name] != 1:
                raise ValueError(f"Expected one APK entry for {name}, found {counts[name]}")
        for name in counts:
            if name in private_entries or (private_assets and name == PRIVATE_PREFIX):
                continue
            if name.startswith(PRIVATE_PREFIX) or name.lower().endswith((".nes", ".ips")):
                raise ValueError(f"Unexpected game data in APK: {name}")
        if private_assets:
            for filename in PRIVATE_FILES:
                if archive.read(PRIVATE_PREFIX + filename) != (private_assets / filename).read_bytes():
                    raise ValueError(f"Bundled entry differs from its verified input: {filename}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path)
    parser.add_argument("--private-assets", type=Path)
    args = parser.parse_args()
    try:
        verify_apk(args.apk, args.private_assets)
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
