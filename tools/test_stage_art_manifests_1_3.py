"""ROM-free contract tests for the existing six-stage art manifest generator."""
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage_art_manifests_1_3 as m


class TestArtManifestContract(unittest.TestCase):
    def test_explicit_stage_mapping(self):
        self.assertEqual([x[0] for x in m.STAGES],
                         ["1-1", "1-2", "2-1", "2-2", "3-1", "3-2"])
        self.assertEqual(len({x[1] for x in m.STAGES}), 6)

    def test_rejects_wrong_private_rom(self):
        with self.assertRaisesRegex(ValueError, "exact Europe PAL"):
            list(m.manifests(b"not a ROM"))

    def test_rejects_terrain_mutation(self):
        source = bytes(16 + 8*16384 + 32*4096)
        cart = bytearray(source)
        bp = {"screens": [{"id": "S01", "rows": ["#" + "."*15] + ["."*16]*14}]}
        pages = {"S01": bytes([0x93]*240)}
        with self.assertRaisesRegex(ValueError, "solid mismatch"):
            m.validate_compiled(source, bp, cart, pages, stage="3-1")

    def test_rejects_false_solid_background(self):
        source = bytes(16 + 8*16384 + 32*4096)
        bp = {"screens": [{"id": "S01", "rows": ["."*16]*15}]}
        pages = {"S01": bytes([0xD3] + [0x93]*239)}
        with self.assertRaisesRegex(ValueError, "false collision surface"):
            m.validate_compiled(source, bp, source, pages, stage="3-1")

    def test_rejects_item_definition_mutation(self):
        source = bytes(16 + 8*16384 + 32*4096)
        cart = bytearray(source)
        cart[m.META + 0xF0] = 2
        bp = {"screens": [{"id": "S01", "rows": ["."*16]*15}]}
        pages = {"S01": bytes([0x93]*240)}
        with self.assertRaisesRegex(ValueError, "item metatile"):
            m.validate_compiled(source, bp, cart, pages, stage="3-2")

    def test_rejects_unexpected_chr_page_mutation(self):
        source = bytes(16 + 8*16384 + 32*4096)
        cart = bytearray(source)
        cart[m.CONFIG] = 27  # The diagnostic background is page 27, not page zero.
        cart[16 + 8*16384 + 16] = 3  # Unrelated stock/sprite page zero.
        bp = {"screens": [{"id": "S01", "rows": ["."*16]*15}]}
        pages = {"S01": bytes([0x93]*240)}
        with self.assertRaisesRegex(ValueError, "CHR outside"):
            m.validate_compiled(source, bp, cart, pages, stage="3-2")


if __name__ == "__main__":
    unittest.main()
