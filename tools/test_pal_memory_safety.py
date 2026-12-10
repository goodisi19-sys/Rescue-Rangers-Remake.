#!/usr/bin/env python3
"""ROM-free regression for the private memory-safety tool."""
import unittest
from unittest.mock import patch
from expand_prg import BANK, HEADER, expand
from pal_memory_safety import enable_wram, chr_inventory, mapper_regs, chr_pages, MM1_REG

class MemorySafetyTest(unittest.TestCase):
    def setUp(self):
        self.source=b"NES\x1a\x08\x10\x10\x08"+bytes(8)+b"".join(bytes([n])*BANK for n in range(8))+b"".join(bytes([n])*4096 for n in range(32))
    @patch("pal_memory_safety.validate_rom")
    def test_only_header_changes(self, validate):
        old=expand(self.source)
        new=enable_wram(self.source,old)
        self.assertEqual(len(old),len(new))
        self.assertEqual([i for i,(a,b) in enumerate(zip(old,new)) if a!=b],[10])
        self.assertEqual(new[10],7)
        validate.assert_called_once_with(self.source)
    @patch("pal_memory_safety.validate_rom")
    def test_reject_modified_graphics_stock_prg_and_header(self,_):
        old=expand(self.source)
        for offset in (10,HEADER,HEADER+16*BANK):
            bad=bytearray(old);bad[offset]^=1
            with self.assertRaises(ValueError):
                enable_wram(self.source,bad)
    @patch("pal_memory_safety.validate_rom")
    def test_inventory(self,_):
        self.assertEqual(chr_inventory(self.source),{"pages":32,"distinct_pages":32,"blank_pages":1,"font_candidate_nonzero_bytes":640})
    def test_mapper_chunk(self):
        raw=MM1_REG+bytes((0x1e,0x0f,0x00,5,0,0))
        self.assertEqual(chr_pages(mapper_regs(raw)),(15,0))
        self.assertEqual(chr_pages((0x0f,15,0,5)),(14,15))
        for bad in (b"",raw+raw,MM1_REG+bytes((32,0,0,0))):
            with self.assertRaises(ValueError):
                mapper_regs(bad)

if __name__=="__main__":
    unittest.main()
