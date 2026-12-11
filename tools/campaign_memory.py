#!/usr/bin/env python3
"""Single source of truth for campaign PRG/RAM/CHR placement.

Every subsystem (campaign data, actors, dialogue, font) allocates inside the
same map.  The validator rejects overlapping ranges, ranges outside their bank
and RAM blocks that collide.  Existing tools keep their own constants; this
module *checks* them against the map so a future change cannot silently overlap.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass

PRG_BANK_SIZE = 0x4000
CHR_BANK_SIZE = 0x2000
WRAM_BASE = 0x6000
WRAM_END = 0x8000
ACTOR_STATE = WRAM_BASE
DIALOGUE_STATE = 0x6040
NATIVE_STATE = 0x6070
DIALOGUE_STATE_END = NATIVE_STATE
CAMPAIGN_STATE_END = 0x6080


@dataclass(frozen=True)
class Region:
    name: str
    bank: int
    start: int
    end: int          # exclusive
    kind: str = "prg"  # prg or chr

    def contains(self, other: "Region") -> bool:
        return (self.kind == other.kind and self.bank == other.bank
                and self.start <= other.start and other.end <= self.end)


# Engine bank 13 (switchable window $8000-$BFFF maps to offsets 0..$3FFF).
PRG = {
    "engine.stage": Region("engine.stage", 13, 0x0000, 0x0100),
    "engine.triggers": Region("engine.triggers", 13, 0x0100, 0x0B00),
    "engine.screens": Region("engine.screens", 13, 0x0B00, 0x1300),
    "engine.actors": Region("engine.actors", 13, 0x1300, 0x1A00),
    "engine.rows": Region("engine.rows", 13, 0x1A00, 0x1B00),
    "engine.boss": Region("engine.boss", 13, 0x1B00, 0x2000),
    "engine.code": Region("engine.code", 13, 0x2000, 0x3000),
    "dialogue.payload": Region("dialogue.payload", 13, 0x3000, 0x3600),
    "dialogue.events": Region("dialogue.events", 13, 0x3600, 0x3700),
    "dialogue.story": Region("dialogue.story", 13, 0x3700, 0x3800),
    "dialogue.boss": Region("dialogue.boss", 13, 0x3800, 0x3810),
    "dialogue.spare": Region("dialogue.spare", 13, 0x3900, 0x4000),
    "campaign.configs0": Region("campaign.configs0", 14, 0x2000, 0x3000),
    "campaign.configs1": Region("campaign.configs1", 12, 0x2000, 0x3000),
    "campaign.screens8": Region("campaign.screens8", 8, 0x0000, 0x4000),
    "campaign.screens9": Region("campaign.screens9", 9, 0x0000, 0x4000),
    "campaign.screens10": Region("campaign.screens10", 10, 0x0000, 0x4000),
    "campaign.layouts": Region("campaign.layouts", 11, 0x0000, 0x1100),
    "campaign.dialogue_bank": Region("campaign.dialogue_bank", 11, 0x1100, 0x4000),
}

# Internal RAM scratch belongs to synthetic tests. The campaign uses volatile WRAM.
RAM = {
    "scratch.test": Region("scratch.test", 0, 0x0600, 0x0680, "ram"),
    "actors.state": Region("actors.state", 0, ACTOR_STATE, DIALOGUE_STATE, "wram"),
    "dialogue.state": Region("dialogue.state", 0, DIALOGUE_STATE, DIALOGUE_STATE_END, "wram"),
    "native.state": Region("native.state", 0, NATIVE_STATE, CAMPAIGN_STATE_END, "wram"),
}

# CHR banks 8 KiB each; the dialogue font uses one reserved bank.
CHR = {
    "font": Region("font", 15, 0x0000, 0x0280, "chr"),
}

FONT_CHR_BANK = 15
FONT_FIRST_TILE = 0


class MemoryError(ValueError):
    """Raised when two allocations overlap or exceed their bank."""


def check_regions(regions):
    """Return the regions after checking bank bounds and pairwise overlap."""
    bounds = {
        "prg": (0, PRG_BANK_SIZE),
        "chr": (0, CHR_BANK_SIZE),
        "ram": (0, 0x0800),
        "wram": (WRAM_BASE, WRAM_END),
    }
    for region in regions:
        low, high = bounds[region.kind]
        if not low <= region.start < region.end <= high:
            raise MemoryError(f"{region.name}: outside {region.kind} bounds")
    ordered = sorted(regions, key=lambda item: (item.kind, item.bank, item.start))
    for left, right in zip(ordered, ordered[1:]):
        if left.kind == right.kind and left.bank == right.bank and left.end > right.start:
            raise MemoryError(f"{left.name} overlaps {right.name}")
    return regions


def validate():
    regions = list(PRG.values()) + list(RAM.values()) + list(CHR.values())
    check_regions(regions)
    if FONT_CHR_BANK != CHR["font"].bank:
        raise MemoryError("Font CHR bank differs from the map")
    return regions


def self_test():
    validate()
    # A deliberate overlap must fail.
    bad = [Region("a", 13, 0x1000, 0x1100), Region("b", 13, 0x10F0, 0x1200)]
    try:
        check_regions(bad)
    except MemoryError:
        pass
    else:
        raise AssertionError("overlap was accepted")
    # A range outside the bank must fail.
    for region in (Region("wide", 13, 0x3FFF, 0x4001),
                   Region("chr", 15, 0x1FFF, 0x2001, "chr"),
                   Region("ram", 0, 0x07FF, 0x0801, "ram"),
                   Region("wram", 0, 0x5FFF, WRAM_BASE + 1, "wram"),
                   Region("wram", 0, WRAM_END - 1, WRAM_END + 1, "wram")):
        try:
            check_regions([region])
        except MemoryError:
            pass
        else:
            raise AssertionError(f"invalid range accepted: {region}")
    print("PASS: PRG/RAM/CHR regions, bank bounds and overlap guards")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["self-test", "show"])
    args = parser.parse_args()
    if args.command == "self-test":
        self_test()
    else:
        validate()
        for region in sorted(list(PRG.values()) + list(RAM.values()) + list(CHR.values()),
                             key=lambda item: (item.kind, item.bank, item.start)):
            print(f"{region.kind} bank {region.bank:02d} {region.start:04X}-"
                  f"{region.end:04X} {region.name}")


if __name__ == "__main__":
    main()
