#!/usr/bin/env python3
"""Place campaign records in the reserved, switchable MMC1 PRG banks.

The output is a set of bank images and a verified placement map. No ROM is
read or written. An engine loader must select the recorded bank before using
an address in the switchable CPU window.
"""
import argparse
from collections.abc import Mapping

from expand_prg import BANK, FREE_END, FREE_START, HEADER

FIRST_BANK = (FREE_START - HEADER) // BANK
END_BANK = (FREE_END - HEADER) // BANK
CPU_BASE = 0x8000
FILL = b"\xff"


def _validate_records(records):
    for record_id, data in records.items():
        if not isinstance(record_id, str) or not record_id:
            raise ValueError("Record IDs must be nonempty strings")
        if not isinstance(data, bytes) or not 1 <= len(data) <= BANK:
            raise ValueError(f"{record_id}: expected 1–{BANK} record bytes")
    capacity = (END_BANK - FIRST_BANK) * BANK
    used = sum(map(len, records.values()))
    if used > capacity:
        raise ValueError(f"PRG capacity exceeded: {used} bytes for {capacity} available")


def pack_records(records):
    """Return occupied, 16 KiB padded bank images and a manifest by record ID."""
    _validate_records(records)
    buffers = {bank: bytearray() for bank in range(FIRST_BANK, END_BANK)}
    placements = {}
    for record_id in sorted(records, key=lambda key: (-len(records[key]), key)):
        data = records[record_id]
        for bank, buffer in buffers.items():
            offset = len(buffer)
            if offset + len(data) <= BANK:
                placements[record_id] = {
                    "bank": bank,
                    "offset": offset,
                    "cpu_address": CPU_BASE + offset,
                    "size": len(data),
                }
                buffer.extend(data)
                break
        else:
            largest_tail = max(BANK - len(buffer) for buffer in buffers.values())
            raise ValueError(
                f"{record_id}: could not pack an intact {len(data)}-byte record "
                f"into the remaining bank space (largest tail {largest_tail} bytes)"
            )
    banks = {bank: bytes(buffer).ljust(BANK, FILL) for bank, buffer in buffers.items() if buffer}
    verify_layout(records, banks, placements)
    return banks, placements


def verify_layout(records, banks, placements):
    """Reject invalid addresses or spans, overlaps, and corrupted bank bytes."""
    _validate_records(records)
    if records.keys() != placements.keys():
        raise ValueError("Placement IDs differ from input records")
    by_bank = {}
    for bank, image in banks.items():
        if type(bank) is not int or not FIRST_BANK <= bank < END_BANK:
            raise ValueError(f"Bank {bank!r} is outside the reserved campaign range")
        if not isinstance(image, bytes) or len(image) != BANK:
            raise ValueError(f"Bank {bank} must contain exactly {BANK} bytes")
        by_bank[bank] = []
    for record_id, slot in placements.items():
        if not isinstance(slot, Mapping):
            raise ValueError(f"{record_id}: invalid placement")
        bank, offset, cpu_address, size = (
            slot.get(field) for field in ("bank", "offset", "cpu_address", "size")
        )
        if any(type(value) is not int for value in (bank, offset, cpu_address, size)):
            raise ValueError(f"{record_id}: invalid placement fields")
        if bank not in banks or size != len(records[record_id]) or not 0 <= offset <= BANK - size:
            raise ValueError(f"{record_id}: invalid bank or span")
        if cpu_address != CPU_BASE + offset:
            raise ValueError(f"{record_id}: invalid CPU address for bank offset")
        by_bank[bank].append((offset, record_id, size))
    for bank, slots in by_bank.items():
        if not slots:
            raise ValueError(f"Unexpected empty bank image: {bank}")
        cursor = 0
        image = banks[bank]
        for offset, record_id, size in sorted(slots):
            if offset != cursor:
                raise ValueError(f"{record_id}: overlap or gap in bank {bank}")
            cursor += size
            if image[offset:cursor] != records[record_id]:
                raise ValueError(f"{record_id}: bank readback mismatch")
        if image[cursor:] != FILL * (BANK - cursor):
            raise ValueError(f"Bank {bank}: invalid tail padding")


def self_test():
    records = {"small": b"S", "full": b"F" * BANK, "nearly_full": b"N" * (BANK - 1)}
    banks, layout = pack_records(records)
    assert pack_records(dict(reversed(list(records.items())))) == (banks, layout)
    assert layout["full"]["bank"] == FIRST_BANK
    assert layout["small"] == {
        "bank": FIRST_BANK + 1,
        "offset": BANK - 1,
        "cpu_address": 0xBFFF,
        "size": 1,
    }
    assert pack_records({}) == ({}, {})
    for bad in (
        {"empty": b""},
        {"oversized": bytes(BANK + 1)},
        {str(bank): bytes(BANK) for bank in range(END_BANK - FIRST_BANK + 1)},
        {str(bank): bytes(BANK // 2 + 1) for bank in range(END_BANK - FIRST_BANK + 1)},
    ):
        try:
            pack_records(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid allocation accepted")
    overlap = dict(layout, small={**layout["small"], "offset": 0, "cpu_address": CPU_BASE})
    bad_pointer = dict(layout, small={**layout["small"], "cpu_address": 0xC000})
    damaged = dict(banks)
    damaged[FIRST_BANK] = b"X" + banks[FIRST_BANK][1:]
    for images, placements in (
        (banks, overlap),
        (banks, bad_pointer),
        (damaged, layout),
        ({**banks, END_BANK: FILL * BANK}, layout),
    ):
        try:
            verify_layout(records, images, placements)
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid layout accepted")
    padded_records = {"small": b"S"}
    padded_banks, padded_layout = pack_records(padded_records)
    padded_banks[FIRST_BANK] = padded_banks[FIRST_BANK][:-1] + b"\0"
    try:
        verify_layout(padded_records, padded_banks, padded_layout)
    except ValueError:
        pass
    else:
        raise AssertionError("Corrupt padding accepted")
    print("PASS: deterministic MMC1 layout, bank boundary, capacity and readback guards")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["self-test"])
    parser.parse_args()
    self_test()
