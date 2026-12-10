#!/usr/bin/env python3
"""Install compiled campaign banks in a private local PAL cartridge copy."""
import argparse
import json
from pathlib import Path

from campaign_prg import END_BANK, FIRST_BANK, pack_records, verify_layout
from expand_prg import BANK, EXPANDED_SIZE, HEADER, expand
from rom_patch import digest, validate_rom


def load_banks(directory):
    catalog = json.loads((directory / "catalog.json").read_text(encoding="utf-8"))
    if catalog.get("schema") != 1 or not catalog.get("sha256") or not catalog.get("records"):
        raise ValueError("Missing or unsupported campaign catalog")
    hashes = catalog["sha256"]
    if hashes.keys() - {str(bank) for bank in range(FIRST_BANK, END_BANK)}:
        raise ValueError("Catalog references a bank outside the reserved range")
    banks = {}
    for key, expected in hashes.items():
        bank = int(key)
        image = (directory / f"bank-{bank:02d}.bin").read_bytes()
        if len(image) != BANK or digest(image) != expected:
            raise ValueError(f"Bank {bank} has an unexpected length or digest")
        banks[bank] = image
    placements = catalog["records"]
    payloads = {}
    for name, slot in placements.items():
        bank, offset, size = slot["bank"], slot["offset"], slot["size"]
        if any(type(value) is not int for value in (bank, offset, size)):
            raise ValueError(f"{name}: placement fields must be integers")
        if bank not in banks or not 1 <= size <= BANK or not 0 <= offset <= BANK - size:
            raise ValueError(f"{name}: placement outside a compiled bank")
        payloads[name] = banks[bank][offset:offset + size]
    verify_layout(payloads, banks, placements)
    return banks


def install_banks(source, banks):
    """Populate only reserved banks. The caller validates the source revision."""
    expanded = bytearray(expand(source))
    for bank, image in banks.items():
        if type(bank) is not int or not FIRST_BANK <= bank < END_BANK or len(image) != BANK:
            raise ValueError(f"Invalid campaign bank: {bank}")
        start = HEADER + bank * BANK
        expanded[start:start + BANK] = image
    return bytes(expanded)


def self_test():
    from tempfile import TemporaryDirectory
    from expand_prg import FREE_END, FREE_START, SOURCE_CHR

    source = b"NES\x1a\x08\x10\x10\x08" + bytes(8 + 8 * BANK + SOURCE_CHR)
    banks, placements = pack_records({"test/record": b"authoring"})
    with TemporaryDirectory() as temp:
        directory = Path(temp)
        bank = FIRST_BANK
        path = directory / f"bank-{bank:02d}.bin"
        path.write_bytes(banks[bank])
        catalog = {"schema": 1, "sha256": {str(bank): digest(banks[bank])}, "records": placements}
        (directory / "catalog.json").write_text(json.dumps(catalog), encoding="utf-8")
        installed = install_banks(source, load_banks(directory))
        empty = expand(source)
        assert len(installed) == EXPANDED_SIZE
        assert installed[:FREE_START] == empty[:FREE_START]
        assert installed[FREE_END:] == empty[FREE_END:]
        assert installed[FREE_START:FREE_START + BANK] == banks[bank]
        path.write_bytes(bytes(BANK))
        try:
            load_banks(directory)
        except ValueError:
            pass
        else:
            raise AssertionError("Corrupt bank accepted")
    print("PASS: checked bank installation and original bank/CHR isolation")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("self-test")
    install = commands.add_parser("install")
    install.add_argument("rom", type=Path)
    install.add_argument("campaign", type=Path)
    install.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.command == "self-test":
        self_test()
        return
    try:
        if args.output.suffix.lower() != ".nes":
            raise ValueError("Choose a new .nes output file")
        source = args.rom.read_bytes()
        validate_rom(source)
        banks = load_banks(args.campaign)
        output = install_banks(source, banks)
        with args.output.open("xb") as file:
            file.write(output)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(f"Installed {len(banks)} verified PRG banks into a private cartridge copy")
    print("Campaign entry and progression still require a runtime adapter.")


if __name__ == "__main__":
    main()
