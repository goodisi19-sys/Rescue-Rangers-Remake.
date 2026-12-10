#!/usr/bin/env python3
"""Tests for the deterministic 6502 / MMC1 / NES bus simulator.

Run with::

    cd tools && python3 test_nes_cpu.py

Every test assembles a tiny 6502 program with :mod:`asm6502`, drops it into a
synthetic iNES image (no commercial ROM is used) and observes the machine
through the public API of :mod:`nes_cpu`.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import asm6502  # noqa: E402  (path set up above)
from nes_cpu import OPCODES, Bus, Machine  # noqa: E402

PRG_BANK = 0x4000
HEADER = b"NES\x1a"


def build_rom(segments, *, reset=0x8000, nmi=None, irq=None, prg_banks=2, fill=0xEA):
    """Assemble ``(source, origin)`` segments into a synthetic iNES image.

    The first 16 KiB PRG bank is mapped at ``$8000`` and the last bank at
    ``$C000`` by the MMC1 power-on control value, so ``origin - 0x8000`` is the
    byte offset of every segment inside the PRG image.  Returns
    ``(rom_bytes, symbols)``.
    """
    if isinstance(segments, str):
        segments = [(segments, 0x8000)]
    prg = bytearray([fill]) * (prg_banks * PRG_BANK)
    symbols: dict[str, int] = {}
    for source, origin in segments:
        image = asm6502.assemble(source, origin)
        offset = origin - 0x8000
        if offset < 0 or offset + len(image.data) > len(prg):
            raise AssertionError(f"segment at ${origin:04X} does not fit the image")
        prg[offset:offset + len(image.data)] = image.data
        symbols.update(image.symbols)
    for base, target in ((0xFFFA, nmi), (0xFFFC, reset), (0xFFFE, irq)):
        if target is not None:
            offset = base - 0x8000
            prg[offset] = target & 0xFF
            prg[offset + 1] = (target >> 8) & 0xFF
    header = bytearray(
        HEADER + bytes([prg_banks, 0, 0x10, 0, 0, 0, 0, 0, 0, 0, 0, 0])
    )
    return bytes(header) + bytes(prg), symbols


def machine_from(segments, **kwargs):
    """Convenience wrapper returning ``(Machine, symbols)``."""
    rom, symbols = build_rom(segments, **kwargs)
    return Machine(rom), symbols


def four_bank_prg():
    """Return a 4-bank PRG image whose banks start with marker bytes."""
    markers = (0x10, 0x11, 0x12, 0x13)
    prg = bytearray(b"\xEA" * (4 * PRG_BANK))
    for index, marker in enumerate(markers):
        prg[index * PRG_BANK] = marker
    return prg, markers


class CpuTestCase(unittest.TestCase):
    """Shared assertions and the PASS line printed by every test."""

    def check_flags(self, cpu, **expected):
        for name, value in expected.items():
            self.assertEqual(getattr(cpu, name), value, f"flag {name}")

    def passed(self):
        print(f"PASS: {self._testMethodName}")


class LoadStoreTests(CpuTestCase):
    def test_010_loads_and_stores(self):
        source = """
start:  lda #$42
        sta $10
        lda #$55
        sta $0400
        ldx #$02
        lda #$77
        sta $0302,x
        ldx #$02
        lda $0302,x
        sta $11
        ldy #$00
        lda $0400,y
        sta $12
        lda a:$10
        sta $13
        lda #$01
        ldy #$02
        sta $0400,y
        stx $14
done:   nop
"""
        machine, symbols = machine_from(source)
        executed = machine.run_until(symbols["done"], 200)
        self.assertGreater(executed, 0)
        self.assertEqual(machine.cpu.pc, symbols["done"])
        ram = machine.bus.ram
        self.assertEqual(ram[0x10], 0x42)   # zero page store
        self.assertEqual(ram[0x11], 0x77)   # absolute,X read-back
        self.assertEqual(ram[0x12], 0x55)   # absolute,Y read
        self.assertEqual(ram[0x13], 0x42)   # forced-absolute $0010
        self.assertEqual(ram[0x14], 0x02)   # STX zero page
        self.assertEqual(ram[0x304], 0x77)  # STA $0302,X
        self.assertEqual(ram[0x400], 0x55)
        self.assertEqual(ram[0x402], 0x01)  # STA $0400,Y
        self.passed()

    def test_020_zero_page_wrap_and_indirect(self):
        source = """
start:  lda #$42
        ldx #$01
        sta z:$FF,x        ; zero-page,X wrap: $FF + 1 -> $00
        lda #$02
        sta $01
        lda #$77
        sta $0242
        lda ($FF,x)        ; pointer fetched from wrapped $00/$01
        sta $10
        lda #$66
        sta $0302
        lda #$00
        sta z:$FF
        lda #$03
        sta z:$00
        ldy #$02
        lda ($FF),y        ; pointer high byte wraps to $00
        sta $11
done:   nop
"""
        machine, symbols = machine_from(source)
        machine.run_until(symbols["done"], 200)
        ram = machine.bus.ram
        self.assertEqual(ram[0x00], 0x03)
        self.assertEqual(ram[0xFF], 0x00)
        self.assertEqual(ram[0x10], 0x77)  # (zp,X) wrapped pointer -> $0242
        self.assertEqual(ram[0x11], 0x66)  # (zp),Y wrapped pointer -> $0302
        self.assertEqual(ram[0x242], 0x77)
        self.assertEqual(ram[0x302], 0x66)
        self.passed()

    def test_030_inc_dec(self):
        source = """
start:  lda #$FF
        sta $20
        inc $20
mid1:   lda #$00
        sta $21
        dec $21
mid2:   ldx #$00
        dex
mid3:   ldy #$FF
        iny
mid4:   lda #$7F
        sta $22
        inc $22
done:   nop
"""
        machine, symbols = machine_from(source)
        cpu, ram = machine.cpu, machine.bus.ram
        machine.run_until(symbols["mid1"], 100)
        self.assertEqual(ram[0x20], 0x00)
        self.assertTrue(cpu.z)
        machine.run_until(symbols["mid2"], 100)
        self.assertEqual(ram[0x21], 0xFF)
        self.assertTrue(cpu.n)
        machine.run_until(symbols["mid3"], 100)
        self.assertEqual(cpu.x, 0xFF)
        machine.run_until(symbols["mid4"], 100)
        self.assertEqual(cpu.y, 0x00)
        self.assertTrue(cpu.z)
        machine.run_until(symbols["done"], 100)
        self.assertEqual(ram[0x22], 0x80)
        self.assertTrue(cpu.n)
        self.passed()


class ArithmeticTests(CpuTestCase):
    def test_100_adc_carry_and_overflow(self):
        source = """
start:  clc
        lda #$50
        adc #$50
mid1:   sta $10
        clc
        lda #$F0
        adc #$20
mid2:   sta $11
        sec
        lda #$00
        adc #$00
mid3:   sta $12
        clc
        lda #$7F
        adc #$00
done:   nop
"""
        machine, symbols = machine_from(source)
        cpu = machine.cpu
        machine.run_until(symbols["mid1"], 100)
        self.assertEqual(cpu.a, 0xA0)
        self.check_flags(cpu, c=False, v=True, n=True, z=False)
        machine.run_until(symbols["mid2"], 100)
        self.assertEqual(cpu.a, 0x10)
        self.check_flags(cpu, c=True, v=False, n=False, z=False)
        machine.run_until(symbols["mid3"], 100)
        self.assertEqual(cpu.a, 0x01)
        self.check_flags(cpu, c=False, v=False, z=False)
        machine.run_until(symbols["done"], 100)
        self.assertEqual(cpu.a, 0x7F)
        self.check_flags(cpu, v=False, n=False)
        self.passed()

    def test_110_sbc_borrow(self):
        source = """
start:  sec
        lda #$50
        sbc #$30
mid1:   sta $10
        clc
        lda #$50
        sbc #$30
mid2:   sta $11
        sec
        lda #$00
        sbc #$01
mid3:   sta $12
done:   nop
"""
        machine, symbols = machine_from(source)
        cpu = machine.cpu
        machine.run_until(symbols["mid1"], 100)
        self.assertEqual(cpu.a, 0x20)
        self.check_flags(cpu, c=True, v=False, n=False, z=False)
        machine.run_until(symbols["mid2"], 100)
        self.assertEqual(cpu.a, 0x1F)
        # 0x50 - 0x30 - borrow = 0x1F without borrowing: C stays set.
        self.check_flags(cpu, c=True, n=False)
        machine.run_until(symbols["mid3"], 100)
        self.assertEqual(cpu.a, 0xFF)
        self.check_flags(cpu, c=False, n=True, v=False)
        self.passed()

    def test_120_decimal_mode(self):
        source = """
start:  sed
        clc
        lda #$19
        adc #$01
mid1:   sta $10
        sec
        lda #$19
        adc #$01
mid2:   sta $11
        sec
        lda #$20
        sbc #$01
mid3:   sta $12
        clc
        lda #$99
        adc #$01
mid4:   sta $13
        cld
done:   nop
"""
        machine, symbols = machine_from(source)
        cpu = machine.cpu
        machine.run_until(symbols["mid1"], 100)
        self.assertEqual(cpu.a, 0x20)  # $19 + $01 in BCD
        self.check_flags(cpu, c=False, v=False, n=False, z=False)
        self.assertTrue(cpu.d)
        machine.run_until(symbols["mid2"], 100)
        self.assertEqual(cpu.a, 0x21)  # with carry in
        machine.run_until(symbols["mid3"], 100)
        self.assertEqual(cpu.a, 0x19)  # $20 - $01 in BCD
        self.check_flags(cpu, c=True, n=False, z=False)
        machine.run_until(symbols["mid4"], 100)
        self.assertEqual(cpu.a, 0x00)  # $99 + $01 -> $00 carry out
        self.check_flags(cpu, c=True, n=True, z=False)
        machine.run_until(symbols["done"], 100)
        self.assertFalse(cpu.d)
        self.passed()

    def test_130_compare(self):
        source = """
start:  lda #$30
        cmp #$30
mid1:   lda #$20
        cmp #$30
mid2:   lda #$40
        cmp #$30
mid3:   ldx #$10
        cpx #$10
mid4:   ldy #$05
        cpy #$06
done:   nop
"""
        machine, symbols = machine_from(source)
        cpu = machine.cpu
        machine.run_until(symbols["mid1"], 100)
        self.check_flags(cpu, c=True, z=True, n=False)
        machine.run_until(symbols["mid2"], 100)
        self.check_flags(cpu, c=False, z=False, n=True)
        machine.run_until(symbols["mid3"], 100)
        self.check_flags(cpu, c=True, z=False, n=False)
        machine.run_until(symbols["mid4"], 100)
        self.check_flags(cpu, c=True, z=True)
        machine.run_until(symbols["done"], 100)
        self.check_flags(cpu, c=False, z=False, n=True)
        self.passed()


class ControlFlowTests(CpuTestCase):
    def test_200_branches_taken_and_not_taken(self):
        source = """
start:  lda #$01
        cmp #$01
        beq taken
        lda #$00
        sta $10
taken:  lda #$02
        cmp #$03
        bne notequal
        lda #$00
        sta $11
notequal:
        lda #$05
        sta $12
        ldx #$00
loop:   inx
        cpx #$04
        bne loop
done:   nop
"""
        machine, symbols = machine_from(source)
        machine.run_until(symbols["done"], 200)
        ram = machine.bus.ram
        self.assertEqual(ram[0x10], 0x00)  # skipped by taken BEQ
        self.assertEqual(ram[0x11], 0x00)  # skipped by taken BNE
        self.assertEqual(ram[0x12], 0x05)
        self.assertEqual(machine.cpu.x, 0x04)  # backward BNE loop
        self.passed()

    def test_210_jsr_rts(self):
        source = """
start:  jsr sub
back:   lda #$99
        sta $20
done:   nop
sub:    lda #$11
        sta $10
        rts
"""
        machine, symbols = machine_from(source)
        cpu, bus = machine.cpu, machine.bus
        machine.run_until(symbols["sub"], 100)
        self.assertEqual(cpu.sp, 0xFB)
        pushed = bus.ram[0x1FC] | (bus.ram[0x1FD] << 8)
        self.assertEqual(pushed, (symbols["back"] - 1) & 0xFFFF)
        machine.run_until(symbols["done"], 100)
        self.assertEqual(bus.ram[0x10], 0x11)
        self.assertEqual(bus.ram[0x20], 0x99)
        self.assertEqual(cpu.sp, 0xFD)
        self.assertEqual(cpu.pc, symbols["done"])
        self.passed()

    def test_220_stack_pull_push(self):
        source = """
start:  lda #$5A
        pha
        lda #$00
        pla
        sta $10
        sec
        php
        clc
        plp
after_plp:
        ldx #$01
        txs
        lda #$7E
        pha
        lda #$00
        pla
        sta $11
done:   nop
"""
        machine, symbols = machine_from(source)
        cpu, bus = machine.cpu, machine.bus
        machine.run_until(symbols["after_plp"], 100)
        self.assertEqual(bus.ram[0x10], 0x5A)
        self.assertEqual(cpu.sp, 0xFD)
        self.assertTrue(cpu.c)  # SEC -> PHP -> CLC -> PLP restores carry
        machine.run_until(symbols["done"], 100)
        self.assertEqual(cpu.sp, 0x01)
        self.assertEqual(bus.ram[0x101], 0x7E)  # stack stays inside page 1
        self.assertEqual(bus.ram[0x11], 0x7E)
        self.passed()

    def test_230_shifts_and_rotates(self):
        source = """
start:  lda #$81
        asl a
mid1:   sta $10
        lda #$80
        clc
        rol a
mid2:   sta $11
        lda #$01
        lsr a
mid3:   sta $12
        lda #$01
        sec
        ror a
mid4:   sta $13
        lda #$81
        sta $14
        asl $14
mid5:   lda #$80
        sta $15
        clc
        rol $15
mid6:   lda #$01
        sta $16
        lsr $16
mid7:   lda #$01
        sta $17
        sec
        ror $17
done:   nop
"""
        machine, symbols = machine_from(source)
        cpu, ram = machine.cpu, machine.bus.ram
        machine.run_until(symbols["mid1"], 100)
        self.assertEqual(cpu.a, 0x02)
        self.check_flags(cpu, c=True, z=False, n=False)
        machine.run_until(symbols["mid2"], 100)
        self.assertEqual(cpu.a, 0x00)
        self.assertTrue(cpu.c)  # ROL carried the old bit 7 out
        self.assertTrue(cpu.z)
        machine.run_until(symbols["mid3"], 100)
        self.assertEqual(cpu.a, 0x00)
        self.assertTrue(cpu.c)
        machine.run_until(symbols["mid4"], 100)
        self.assertEqual(cpu.a, 0x80)
        self.assertTrue(cpu.c)
        self.assertTrue(cpu.n)
        machine.run_until(symbols["mid5"], 100)
        self.assertEqual(ram[0x14], 0x02)
        self.assertTrue(cpu.c)
        machine.run_until(symbols["mid6"], 100)
        self.assertEqual(ram[0x15], 0x00)
        self.assertTrue(cpu.c)
        machine.run_until(symbols["mid7"], 100)
        self.assertEqual(ram[0x16], 0x00)
        self.assertTrue(cpu.c)
        machine.run_until(symbols["done"], 100)
        self.assertEqual(ram[0x17], 0x80)
        self.assertTrue(cpu.c)
        self.passed()

    def test_240_bit(self):
        source = """
start:  lda #$FF
        sta $22
        lda #$0F
        bit $22
mid1:   lda #$00
        bit $22
mid2:   lda #$10
        bit $22
mid3:   lda #$00
        sta $23
        bit $23
done:   nop
"""
        machine, symbols = machine_from(source)
        cpu = machine.cpu
        machine.run_until(symbols["mid1"], 100)
        self.check_flags(cpu, n=True, v=True, z=False)
        machine.run_until(symbols["mid2"], 100)
        self.check_flags(cpu, n=True, v=True, z=True)
        machine.run_until(symbols["mid3"], 100)
        self.check_flags(cpu, z=False, n=True, v=True)
        machine.run_until(symbols["done"], 100)
        self.check_flags(cpu, n=False, v=False, z=True)
        self.passed()

    def test_250_jmp_indirect_page_boundary(self):
        # $80FF is the last byte of the page: the NMOS 6502 takes the low byte
        # from $80FF and the high byte from $8000 (not $8100).  $8000 holds the
        # JMP opcode ($6C), so the resulting PC is $6C34; reading $8100 would
        # produce $EA34 from the fill byte.
        source = """
start:  jmp ($80FF)
        .org $80FF
        .byte $34
"""
        machine, symbols = machine_from(source, reset=0x8000)
        machine.cpu.step()
        self.assertEqual(machine.cpu.pc, 0x6C34)
        # The same wrap in RAM: pointer $02FF, high byte from $0200.
        ram_source = """
start:  lda #$34
        sta $02FF
        lda #$12
        sta $0200
        jmp ($02FF)
done:   nop
"""
        ram_machine, _ = machine_from(ram_source, reset=0x8000)
        for _ in range(5):
            ram_machine.cpu.step()
        self.assertEqual(ram_machine.cpu.pc, 0x1234)
        self.passed()

    def test_260_page_crossing_reads(self):
        source = """
start:  lda #$91
        sta $0300
        lda #$FF
        sta $10
        lda #$02
        sta $11
        ldx #$01
mark:   lda $02FF,x
        sta $12
        ldy #$01
mark2:  lda ($10),y
        sta $13
done:   nop
"""
        machine, symbols = machine_from(source)
        cpu, bus = machine.cpu, machine.bus
        machine.run_until(symbols["mark"], 100)
        before = bus.cycles
        cycles = cpu.step()
        self.assertEqual(cpu.a, 0x91)
        self.assertEqual(cycles, 5)          # 4 + 1 page-crossing penalty
        self.assertEqual(bus.cycles, before + 5)
        machine.run_until(symbols["mark2"], 100)
        before = bus.cycles
        cycles = cpu.step()
        self.assertEqual(cpu.a, 0x91)
        self.assertEqual(cycles, 6)          # 5 + 1 page-crossing penalty
        self.assertEqual(bus.cycles, before + 6)
        machine.run_until(symbols["done"], 100)
        self.assertEqual(bus.ram[0x12], 0x91)
        self.assertEqual(bus.ram[0x13], 0x91)
        self.passed()

    def test_270_undocumented_opcode_raises(self):
        source = """
start:  .byte $02
"""
        machine, _ = machine_from(source)
        with self.assertRaises(ValueError) as caught:
            machine.cpu.step()
        message = str(caught.exception)
        self.assertIn("02", message)
        self.assertIn("8000", message)
        self.passed()

    def test_280_documented_opcode_table(self):
        self.assertEqual(len(OPCODES), 151)
        for undocumented in (0x02, 0x12, 0x22, 0x32, 0x92, 0xB2, 0xD2, 0xF2):
            self.assertNotIn(undocumented, OPCODES)
        for opcode, (mnemonic, mode, cycles) in OPCODES.items():
            self.assertIsInstance(opcode, int)
            self.assertGreaterEqual(cycles, 2)
            self.assertTrue(mnemonic.islower())
            self.assertTrue(mode.islower())
        self.passed()


class MapperTests(CpuTestCase):
    def test_300_prg_bank_select_bank_two(self):
        prg, markers = four_bank_prg()
        bus = Bus(bytes(prg))
        self.assertEqual(bus.read(0x8000), markers[0])
        self.assertEqual(bus.read(0xC000), markers[3])  # PRG mode 3: last bank
        for bit in (0, 1, 0, 0, 0):                     # bank 2, LSB first
            bus.mapper.write(0xE000, bit)
        self.assertEqual(bus.mapper.prg_bank, 2)
        self.assertEqual(bus.read(0x8000), markers[2])
        self.assertEqual(bus.read(0xC000), markers[3])
        self.assertEqual(bus.mapper.fixed_bank_selected, 3)
        for bit in (1, 0, 0, 0, 0):                     # back to bank 1
            bus.mapper.write(0xE000, bit)
        self.assertEqual(bus.read(0x8000), markers[1])
        self.assertEqual(bus.read(0xC000), markers[3])
        self.passed()

    def test_310_control_write_bit7_resets_shift(self):
        prg, markers = four_bank_prg()
        bus = Bus(bytes(prg))
        mapper = bus.mapper
        for _ in range(3):
            mapper.write(0xE000, 1)
        self.assertEqual(mapper.count, 3)
        self.assertNotEqual(mapper.prg_bank, 2)
        mapper.write(0x8000, 0x80)  # reset bit
        self.assertEqual(mapper.count, 0)
        self.assertEqual(mapper.shift, 0)
        self.assertEqual(mapper.control & 0x0C, 0x0C)
        self.assertEqual(mapper.prg_mode, 3)
        for bit in (0, 1, 0, 0, 0):
            mapper.write(0xE000, bit)
        self.assertEqual(bus.read(0x8000), markers[2])
        self.passed()

    def test_320_32k_mode_maps_even_bank(self):
        prg, markers = four_bank_prg()
        bus = Bus(bytes(prg))
        mapper = bus.mapper
        for bit in (0, 0, 0, 0, 0):     # control = 0 -> PRG mode 0, CHR 8 KiB
            mapper.write(0x8000, bit)
        self.assertEqual(mapper.prg_mode, 0)
        self.assertEqual(mapper.chr_mode, 0)
        for bit in (1, 1, 0, 0, 0):     # PRG bank 3 -> 32 KiB window 2/3
            mapper.write(0xE000, bit)
        self.assertEqual(mapper.prg_bank, 3)
        self.assertEqual(bus.read(0x8000), markers[2])
        self.assertEqual(bus.read(0xC000), markers[3])
        self.assertEqual(mapper.fixed_bank_selected, 3)
        self.assertEqual(bus.read(0xFFFF), 0xEA)  # rest of bank 3
        self.passed()

    def test_330_chr_banking_modes(self):
        prg = bytearray(b"\xEA" * (2 * PRG_BANK))
        chr_data = bytearray(0x2000)
        chr_data[0x0000] = 0xAB
        chr_data[0x1000] = 0xCD
        bus = Bus(bytes(prg), bytes(chr_data))
        # Power-on: 8 KiB CHR mode, bank 0 covers the whole 8 KiB.
        self.assertEqual(bus.mapper.chr_mode, 0)
        self.assertEqual(bus.mapper.chr_read(bus, 0x0000), 0xAB)
        self.assertEqual(bus.mapper.chr_read(bus, 0x1000), 0xCD)
        for bit in (0, 0, 1, 1, 1):     # control $1C: PRG mode 3, CHR 4 KiB
            bus.mapper.write(0x8000, bit)
        self.assertEqual(bus.mapper.chr_mode, 1)
        for bit in (1, 0, 0, 0, 0):     # CHR bank 0 -> 4 KiB bank 1
            bus.mapper.write(0xA000, bit)
        for bit in (1, 0, 0, 0, 0):     # CHR bank 1 -> 4 KiB bank 1
            bus.mapper.write(0xC000, bit)
        self.assertEqual(bus.mapper.chr_read(bus, 0x0000), 0xCD)
        self.assertEqual(bus.mapper.chr_read(bus, 0x1000), 0xCD)
        self.passed()


class InterruptTests(CpuTestCase):
    def test_400_nmi_enters_vector_and_returns(self):
        main = """
start:  nop
        jmp start
"""
        handler = """
handler: inc $10
         rti
"""
        rom, symbols = build_rom(
            [(main, 0x8000), (handler, 0xC000)], reset=0x8000, nmi=0xC000
        )
        machine = Machine(rom)
        cpu, bus = machine.cpu, machine.bus
        self.assertEqual(cpu.pc, 0x8000)
        self.assertEqual(cpu.sp, 0xFD)
        bus.set_vblank(True)
        bus.nmi_pending = True
        cycles = cpu.step()
        self.assertEqual(cycles, 7)
        self.assertEqual(cpu.pc, symbols["handler"])
        self.assertFalse(bus.nmi_pending)
        self.assertEqual(cpu.sp, 0xFA)
        self.assertEqual(bus.ram[0x1FD], 0x80)  # pushed PC high
        self.assertEqual(bus.ram[0x1FC], 0x00)  # pushed PC low
        pushed_status = bus.ram[0x1FB]
        self.assertEqual(pushed_status & 0x10, 0)   # B clear for NMI
        self.assertEqual(pushed_status & 0x20, 0x20)
        self.assertEqual(pushed_status & 0x04, 0x04)  # I flag as it was
        self.assertTrue(cpu.i)
        self.assertEqual(bus.ram[0x10], 0)
        cpu.step()  # INC $10 in the handler
        self.assertEqual(bus.ram[0x10], 1)
        cpu.step()  # RTI
        self.assertEqual(cpu.pc, 0x8000)
        self.assertEqual(cpu.sp, 0xFD)
        self.passed()

    def test_410_irq_is_masked_by_i(self):
        main = """
start:  cli
loop:   nop
        jmp loop
"""
        handler = """
handler: inc $11
         rti
"""
        rom, symbols = build_rom(
            [(main, 0x8000), (handler, 0xC000)], reset=0x8000, irq=0xC000
        )
        machine = Machine(rom)
        cpu, bus = machine.cpu, machine.bus
        bus.irq_pending = True
        cpu.step()  # I is still set: CLI runs instead of the IRQ
        self.assertEqual(cpu.pc, 0x8001)
        self.assertFalse(cpu.i)
        cpu.step()  # now the IRQ is acknowledged
        self.assertEqual(cpu.pc, symbols["handler"])
        self.assertFalse(bus.irq_pending)
        cpu.step()  # INC $11
        self.assertEqual(bus.ram[0x11], 1)
        cpu.step()  # RTI
        self.assertEqual(cpu.pc, 0x8001)
        self.assertFalse(cpu.i)
        self.passed()

    def test_420_brk_pushes_pc_plus_two(self):
        main = """
start:  brk
        .byte $EA      ; BRK's implicit signature byte
back:   nop
"""
        handler = """
handler: rti
"""
        rom, symbols = build_rom(
            [(main, 0x8000), (handler, 0xD000)], reset=0x8000, irq=0xD000
        )
        machine = Machine(rom)
        cpu, bus = machine.cpu, machine.bus
        cpu.step()
        self.assertEqual(cpu.pc, symbols["handler"])
        pushed = bus.ram[0x1FC] | (bus.ram[0x1FD] << 8)
        self.assertEqual(pushed, symbols["start"] + 2)
        self.assertEqual(bus.ram[0x1FB] & 0x10, 0x10)  # B set by BRK
        cpu.step()  # RTI
        self.assertEqual(cpu.pc, symbols["back"])
        self.passed()


class PpuAndBusTests(CpuTestCase):
    def test_500_ppu_registers_and_vram(self):
        bus = Bus(b"\xEA" * (2 * PRG_BANK))
        self.assertIsInstance(bus.vram, bytearray)
        self.assertEqual(len(bus.vram), 2048)
        self.assertEqual(len(bus.palette), 32)
        bus.write(0x2000, 0x80)  # NMI enable
        self.assertEqual(bus.ppu_ctrl & 0x80, 0x80)
        bus.write(0x2000, 0x00)  # increment 1 for the first store
        bus.write(0x2006, 0x20)
        bus.write(0x2006, 0x00)
        self.assertEqual(bus.ppu.addr, 0x2000)
        bus.write(0x2007, 0xAB)
        self.assertEqual(bus.vram[0], 0xAB)
        self.assertEqual(bus.ppu.addr, 0x2001)
        bus.write(0x2000, 0x04)  # increment 32
        bus.write(0x2006, 0x20)
        bus.write(0x2006, 0x05)
        bus.write(0x2007, 0xCD)
        self.assertEqual(bus.vram[5], 0xCD)
        self.assertEqual(bus.ppu.addr, 0x2025)  # +32 for the 8x8 tile column
        bus.write(0x2006, 0x23)                 # attribute table
        bus.write(0x2006, 0xC0)
        bus.write(0x2007, 0x3C)
        self.assertEqual(bus.vram[0x3C0], 0x3C)
        bus.write(0x2006, 0x3F)                 # palette
        bus.write(0x2006, 0x00)
        bus.write(0x2007, 0x0F)
        self.assertEqual(bus.palette[0], 0x0F)
        bus.write(0x2006, 0x3F)                 # $3F10 mirrors $3F00
        bus.write(0x2006, 0x10)
        bus.write(0x2007, 0x30)
        self.assertEqual(bus.palette[0], 0x30)
        bus.set_vblank(True)
        status = bus.read(0x2002)
        self.assertEqual(status & 0x80, 0x80)
        self.assertFalse(bus.vblank)            # reading $2002 clears vblank
        self.assertEqual(bus.read(0x2002) & 0x80, 0)
        self.passed()

    def test_510_ram_prg_ram_controller_and_dma(self):
        bus = Bus(b"\xEA" * (2 * PRG_BANK))
        bus.write(0x0002, 0x5A)
        self.assertEqual(bus.read(0x0802), 0x5A)   # 2 KiB RAM mirroring
        bus.write(0x6123, 0x77)
        self.assertEqual(bus.read(0x6123), 0x77)   # 8 KiB PRG RAM
        bus.controller = 0x81                      # A and Right pressed
        bus.write(0x4016, 1)
        bus.write(0x4016, 0)
        bits = [bus.read(0x4016) for _ in range(8)]
        self.assertEqual(bits, [1, 0, 0, 0, 0, 0, 0, 1])
        self.assertEqual(bus.read(0x4016), 0)
        bus.write(0x4000, 0x55)                    # APU stub stores writes
        self.assertEqual(bus.apu[0], 0x55)
        self.assertEqual(bus.read(0x4000), 0)
        for index in range(256):
            bus.ram[0x0200 + index] = (index * 7) & 0xFF
        before = bus.cycles
        bus.write(0x4014, 0x02)                    # OAM DMA from page $02
        self.assertEqual(bus.cycles, before + 513)
        self.assertEqual(bytes(bus.oam), bytes(bus.ram[0x200:0x300]))
        self.passed()


class MachineTests(CpuTestCase):
    def test_600_run_helpers_and_snapshot(self):
        source = """
start:  jmp start
"""
        machine, symbols = machine_from(source, reset=0x8000)
        self.assertEqual(machine.cpu.pc, symbols["start"])
        self.assertEqual(machine.run_until(symbols["start"], 1), 0)
        self.assertEqual(machine.run_instructions(0), 0)
        self.assertEqual(machine.run_instructions(5), 5)
        self.assertEqual(machine.bus.cycles, 15)  # five 3-cycle JMPs
        with self.assertRaises(RuntimeError):
            machine.run_until(0x1234, 10)
        before = machine.bus.cycles
        executed = machine.run_for_cycles(100)
        self.assertGreater(executed, 0)
        self.assertGreaterEqual(machine.bus.cycles, before + 100)
        self.assertEqual(machine.cpu.pc, 0x8000)
        snapshot = machine.snapshot()
        self.assertEqual(snapshot["pc"], 0x8000)
        self.assertEqual(snapshot["cycles"], machine.bus.cycles)
        self.assertEqual(snapshot["status"], machine.cpu.status)
        self.assertEqual(len(snapshot["ram_sha256"]), 64)
        self.assertEqual(len(snapshot["vram_sha256"]), 64)
        machine.reset()
        self.assertEqual(machine.cpu.sp, 0xFD)
        self.assertEqual(machine.cpu.pc, 0x8000)
        self.passed()


if __name__ == "__main__":
    unittest.main(verbosity=2)
