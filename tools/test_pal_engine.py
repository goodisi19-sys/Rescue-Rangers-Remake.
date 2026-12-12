#!/usr/bin/env python3
"""ROM-free tests for the native PAL data model (no cartridge data)."""
import unittest

from pal_engine import (
    CONFIG_BANK, CONFIG_CPU_BASE, CONFIG_SIZE, HEADER, LEVEL_BANK, PAL_SHA256,
    PRG_BANKS, STAGE_TABLE_CPU, EngineError, PalRom, cpu_to_offset,
    decode_config, encode_config, fixed_offset,
)


def synthetic():
    """A minimal MMC1 image with one config, one row pair, one screen."""
    image = bytearray(HEADER + PRG_BANKS * 0x4000 + 16 * 0x2000)
    image[:16] = b"NES\x1a" + bytes([8, 16, 0x10, 0x08, 0, 0, 0, 0, 1, 0, 0, 0])
    table = fixed_offset(STAGE_TABLE_CPU)
    image[table:table + 2] = CONFIG_CPU_BASE.to_bytes(2, "little")
    image[table + 2:table + 4] = (2).to_bytes(2, "little")
    config = bytearray(CONFIG_SIZE)
    config[0:7] = bytes((15, 0, 0, 2, 24, 208, 0))
    config[7:11] = (0x9E6A).to_bytes(2, "little") + (0xA0AA).to_bytes(2, "little")
    config[11:17] = ((0x8000).to_bytes(2, "little") + (0xA74C).to_bytes(2, "little")
                     + (0xA3F1).to_bytes(2, "little"))
    config[19] = 3
    config[22:24] = (0xB11E).to_bytes(2, "little")
    offset = cpu_to_offset(CONFIG_BANK, CONFIG_CPU_BASE)
    image[offset:offset + CONFIG_SIZE] = config
    for pointer, payload in ((0x9E6A, bytes([1]) + bytes(63)),
                             (0xA0AA, bytes(64)),
                             (0xB11E, bytes(16))):
        target = cpu_to_offset(LEVEL_BANK, pointer)
        image[target:target + len(payload)] = payload
    for pointer in (0xA74C, 0xA3F1):
        image[cpu_to_offset(LEVEL_BANK, pointer)] = 0xFF
    image[HEADER] = 0x00
    image[HEADER + 0x100] = 0x02          # screen 1 -> bank 0, $8200
    page = cpu_to_offset(0, 0x8200)
    image[page:page + 240] = bytes([0x93]) * 240
    return bytes(image)


class EngineTest(unittest.TestCase):
    def test_config_roundtrip(self):
        raw = bytes(range(CONFIG_SIZE))
        decoded = decode_config(raw)
        rebuilt = encode_config(decoded)
        self.assertEqual(rebuilt, raw)
        self.assertEqual(decoded["layout"], 0x0807)
        self.assertEqual(decoded["start_screen"], [2, 3])

    def test_inventory_roundtrip(self):
        image = synthetic()
        rom = PalRom.synthetic(image)
        inventory = rom.inventory()
        self.assertEqual(len(inventory["slots"]), 51)
        self.assertIn("47541", inventory["configs"])
        self.assertEqual(rom.repack(inventory), image)

    def test_edit_changes_only_config_byte(self):
        image = synthetic()
        rom = PalRom.synthetic(image)
        inventory = rom.inventory()
        config = inventory["configs"]["47541"]
        self.assertEqual(config["fields"]["music"], 3)
        config["fields"]["music"] = 9
        patched = rom.repack(inventory)
        differences = [i for i, (a, b) in enumerate(zip(image, patched)) if a != b]
        offset = cpu_to_offset(CONFIG_BANK, CONFIG_CPU_BASE) + 19
        self.assertEqual(differences, [offset])

    def test_screen_page(self):
        rom = PalRom.synthetic(synthetic())
        self.assertEqual(rom.screen_page(1), (0, 0x8200))
        self.assertEqual(rom.screen(1), bytes([0x93]) * 240)

    def test_layout_rows(self):
        rom = PalRom.synthetic(synthetic())
        pairs = rom.layout_pairs()
        self.assertEqual(pairs, [(0x9E6A, 0xA0AA)])
        self.assertEqual(len(rom.row_slots()), 8)

    def test_rejects_wrong_header(self):
        image = bytearray(synthetic())
        image[4] = 4
        with self.assertRaises(EngineError):
            PalRom.synthetic(bytes(image))

    def test_rejects_wrong_revision_without_override(self):
        with self.assertRaises(EngineError):
            PalRom(synthetic())

    def test_missing_config_bytes_rejected(self):
        with self.assertRaises(EngineError):
            decode_config(b"\x00" * 24)

    def test_inventory_of_other_cartridge_rejected(self):
        rom = PalRom.synthetic(synthetic())
        inventory = rom.inventory()
        inventory["source_sha256"] = PAL_SHA256
        with self.assertRaises(EngineError):
            rom.repack(inventory)


if __name__ == "__main__":
    unittest.main()
