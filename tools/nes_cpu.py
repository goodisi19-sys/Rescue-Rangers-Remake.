#!/usr/bin/env python3
"""Deterministic MOS 6502 + MMC1 + minimal NES bus simulator.

The project injects small 6502 engine routines into synthetic PRG images and
needs to observe their behaviour without a commercial ROM or an external
emulator.  This module is pure standard-library Python:

* :class:`Bus` models the CPU address space: 2 KiB mirrored RAM, an MMC1 PRG /
  CHR mapper, 8 KiB PRG RAM, the PPU register window backed by 2 KiB of VRAM
  plus a 32-byte palette, a write-only APU stub, OAM DMA and the controller
  shift register.
* :class:`CPU` executes every documented NMOS 6502 instruction (undocumented
  opcodes raise :class:`ValueError` instead of silently acting as NOPs).
* :class:`Machine` parses a real iNES image and wires a :class:`Bus` and
  :class:`CPU` together.

Deliberate omissions (kept small and deterministic):

* No APU audio or frame-counter IRQ generation; APU writes are stored only.
* No PPU rendering, sprite evaluation or scanline timing.  The vblank flag is
  driven by the harness through :meth:`Bus.set_vblank`.
* No NES 2.0 extended size bytes: PRG/CHR counts from header bytes 4 and 5 are
  used as-is, which is what the project's synthetic images need.
"""

from __future__ import annotations

import hashlib

__all__ = ["Bus", "CPU", "Machine", "MMC1", "PPU", "OPCODES"]


# ---------------------------------------------------------------------------
# MMC1 (mapper 1)
# ---------------------------------------------------------------------------

class MMC1:
    """Nintendo MMC1 serial mapper (mapper 1).

    The CPU writes five one-bit values to any address in ``$8000-$FFFF``; on
    the fifth write the register is selected by address bits 14-13 (0 control,
    1 CHR bank 0, 2 CHR bank 1, 3 PRG bank).  A write with bit 7 set resets the
    shift register and forces PRG mode 3 via ``control |= 0x0C``, which is the
    MMC1 power-on state.
    """

    PRG_BANK_SIZE = 0x4000
    CHR_BANK_SIZE = 0x1000
    PRG_MODE_32K = (0, 1)
    CONTROL_RESET_BITS = 0x0C

    def __init__(self, prg_banks: int = 2) -> None:
        if prg_banks < 1:
            raise ValueError("MMC1 needs at least one 16 KiB PRG bank")
        self.prg_banks = int(prg_banks)
        self.control = self.CONTROL_RESET_BITS
        self.shift = 0
        self.count = 0
        self.chr0 = 0
        self.chr1 = 1
        self.prg_bank = 0
        self.prg_mode = 3
        self.chr_mode = 0
        self.fixed_bank_selected = self.prg_banks - 1
        self._sync()

    # -- derived state ---------------------------------------------------
    @property
    def last_bank(self) -> int:
        """Number of the last 16 KiB PRG bank in the image."""
        return self.prg_banks - 1

    @property
    def chr_bank(self) -> int:
        """8 KiB CHR bank feeding PPU ``$0000`` (bit 0 of CHR bank 0 ignored)."""
        return (self.chr0 >> 1) & 0x0F

    @chr_bank.setter
    def chr_bank(self, value: int) -> None:
        value = int(value) & 0x0F
        self.chr0 = (value << 1) & 0x1F
        self.chr1 = (self.chr0 | 1) & 0x1F

    def _sync(self) -> None:
        """Recompute mode fields and the bank shown at ``$C000-$FFFF``."""
        self.control &= 0x1F
        self.prg_mode = (self.control >> 2) & 0x03
        self.chr_mode = (self.control >> 4) & 0x01
        self.prg_bank &= 0x0F
        self.chr0 &= 0x1F
        self.chr1 &= 0x1F
        if self.prg_mode in self.PRG_MODE_32K:
            base = (self.prg_bank & 0xFE) % self.prg_banks
            self.fixed_bank_selected = (base + 1) % self.prg_banks
        elif self.prg_mode == 2:
            self.fixed_bank_selected = 0
        else:
            self.fixed_bank_selected = self.last_bank

    # -- register protocol ----------------------------------------------
    def write(self, addr: int, value: int) -> None:
        """Apply one CPU write, advancing the five-write shift register."""
        addr &= 0xFFFF
        value &= 0xFF
        if addr < 0x8000:
            return
        if value & 0x80:
            self.shift = 0
            self.count = 0
            self.control = (self.control | self.CONTROL_RESET_BITS) & 0x1F
            self._sync()
            return
        self.shift = ((self.shift >> 1) | ((value & 0x01) << 4)) & 0x1F
        self.count += 1
        if self.count < 5:
            return
        target = (addr >> 13) & 0x03
        data = self.shift & 0x1F
        self.shift = 0
        self.count = 0
        if target == 0:
            self.control = data
        elif target == 1:
            self.chr0 = data
        elif target == 2:
            self.chr1 = data
        else:
            self.prg_bank = data & 0x0F
        self._sync()

    # -- address translation --------------------------------------------
    def bank_at(self, addr: int) -> int:
        """Return the 16 KiB PRG bank mapped at ``addr`` (``$8000-$FFFF``)."""
        addr &= 0xFFFF
        if self.prg_mode in self.PRG_MODE_32K:
            base = (self.prg_bank & 0xFE) % self.prg_banks
            return (base + 1) % self.prg_banks if addr >= 0xC000 else base
        if self.prg_mode == 2:
            return 0 if addr >= 0xC000 else self.prg_bank % self.prg_banks
        return self.last_bank if addr >= 0xC000 else self.prg_bank % self.prg_banks

    def cpu_read(self, bus: "Bus", addr: int) -> int:
        """Read one byte through the mapper (PRG RAM or banked PRG ROM)."""
        addr &= 0xFFFF
        if 0x6000 <= addr < 0x8000:
            return bus.prg_ram[addr - 0x6000]
        if addr < 0x8000:
            raise ValueError(f"MMC1 cannot map CPU address ${addr:04X}")
        index = self.bank_at(addr) * self.PRG_BANK_SIZE + (addr & 0x3FFF)
        if index >= len(bus.prg):
            return 0
        return bus.prg[index]

    def chr_read(self, bus: "Bus", addr: int) -> int:
        """Read one CHR byte for PPU ``addr`` honouring 8 KiB / 4 KiB modes."""
        addr &= 0x1FFF
        if not bus.chr:
            return 0
        if self.chr_mode:
            bank = self.chr0 if addr < 0x1000 else self.chr1
            index = bank * self.CHR_BANK_SIZE + (addr & 0x0FFF)
        else:
            index = (self.chr0 >> 1) * 0x2000 + addr
        return bus.chr[index % len(bus.chr)]


# ---------------------------------------------------------------------------
# PPU
# ---------------------------------------------------------------------------

class PPU:
    """Minimal PPU register and memory model.

    Nametables occupy 2 KiB of ``vram`` (all four nametables mirror onto it),
    attributes live inside that region and the palette is a separate 32-byte
    array.  ``$2006``/``$2007`` access works with the address increment from
    ``$2000`` bit 2.  Rendering is not simulated.
    """

    def __init__(self, bus: "Bus") -> None:
        self.bus = bus
        self.ctrl = 0
        self.mask = 0
        self.status = 0
        self.vblank = False
        self.oam = bytearray(256)
        self.oam_addr = 0
        self.addr = 0
        self.latch = 0
        self.scroll_x = 0
        self.scroll_y = 0
        self.vram = bytearray(0x0800)
        self.palette = bytearray(0x20)

    @property
    def increment(self) -> int:
        """VRAM address increment selected by ``$2000`` bit 2."""
        return 32 if self.ctrl & 0x04 else 1

    # PPU address space: CHR / nametables / palette ----------------------
    def read_memory(self, addr: int) -> int:
        addr &= 0x3FFF
        if addr < 0x2000:
            return self.bus.mapper.chr_read(self.bus, addr)
        if addr < 0x3F00:
            return self.vram[(addr - 0x2000) & 0x07FF]
        index = (addr - 0x3F00) & 0x1F
        if index in (0x10, 0x14, 0x18, 0x1C):
            index -= 0x10
        return self.palette[index]

    def write_memory(self, addr: int, value: int) -> None:
        addr &= 0x3FFF
        value &= 0xFF
        if addr < 0x2000:
            # CHR is ROM in this project's images; writes are ignored.
            return
        if addr < 0x3F00:
            self.vram[(addr - 0x2000) & 0x07FF] = value
            return
        index = (addr - 0x3F00) & 0x1F
        if index in (0x10, 0x14, 0x18, 0x1C):
            index -= 0x10
        self.palette[index] = value

    # CPU-visible registers ---------------------------------------------
    def read_register(self, reg: int) -> int:
        """Read PPU register ``reg`` (``$2000-$2007``)."""
        reg &= 0x07
        if reg == 0x02:
            value = (self.status & 0x7F) | (0x80 if self.vblank else 0)
            self.vblank = False
            self.status &= 0x7F
            self.latch = 0
            return value
        if reg == 0x04:
            return self.oam[self.oam_addr]
        if reg == 0x07:
            value = self.read_memory(self.addr)
            self.addr = (self.addr + self.increment) & 0x3FFF
            return value
        return 0

    def write_register(self, reg: int, value: int) -> None:
        """Write PPU register ``reg`` (``$2000-$2007``)."""
        reg &= 0x07
        value &= 0xFF
        if reg == 0x00:
            self.ctrl = value
        elif reg == 0x01:
            self.mask = value
        elif reg == 0x03:
            self.oam_addr = value
        elif reg == 0x04:
            self.oam[self.oam_addr] = value
        elif reg == 0x05:
            if self.latch == 0:
                self.scroll_x = value
                self.latch = 1
            else:
                self.scroll_y = value
                self.latch = 0
        elif reg == 0x06:
            if self.latch == 0:
                self.addr = ((value & 0x3F) << 8) | (self.addr & 0x00FF)
                self.latch = 1
            else:
                self.addr = (self.addr & 0x3F00) | value
                self.latch = 0
        elif reg == 0x07:
            self.write_memory(self.addr, value)
            self.addr = (self.addr + self.increment) & 0x3FFF


# ---------------------------------------------------------------------------
# Bus
# ---------------------------------------------------------------------------

class Bus:
    """NES CPU bus with 2 KiB RAM, MMC1 mapping, PPU registers and OAM DMA."""

    RAM_SIZE = 0x0800
    PRG_RAM_SIZE = 0x2000

    def __init__(self, prg: bytes, chr: bytes = b"", prg_banks: int | None = None) -> None:
        prg = bytes(prg)
        chr = bytes(chr)
        if prg_banks is None:
            if len(prg) % MMC1.PRG_BANK_SIZE:
                raise ValueError(
                    f"PRG image length {len(prg)} is not a multiple of 16384 bytes"
                )
            prg_banks = max(1, len(prg) // MMC1.PRG_BANK_SIZE)
        prg_banks = int(prg_banks)
        if prg_banks < 1:
            raise ValueError("Bus needs at least one PRG bank")
        if len(prg) < prg_banks * MMC1.PRG_BANK_SIZE:
            raise ValueError(
                f"PRG image is {len(prg)} bytes but {prg_banks} banks need "
                f"{prg_banks * MMC1.PRG_BANK_SIZE}"
            )
        self.prg = prg
        self.chr = chr
        self.mapper = MMC1(prg_banks)
        self.ram = bytearray(self.RAM_SIZE)
        self.prg_ram = bytearray(self.PRG_RAM_SIZE)
        self.ppu = PPU(self)
        self.oam = self.ppu.oam
        self.apu = bytearray(0x18)
        self.controller = 0
        self.controller_strobe = False
        self._pad_shift = 0
        self._pad_bits = 8
        self.cycles = 0
        self.nmi_pending = False
        self.irq_pending = False

    # -- convenience aliases --------------------------------------------
    @property
    def vram(self) -> bytearray:
        return self.ppu.vram

    @property
    def palette(self) -> bytearray:
        return self.ppu.palette

    @property
    def vblank(self) -> bool:
        return self.ppu.vblank

    @vblank.setter
    def vblank(self, flag: bool) -> None:
        self.ppu.vblank = bool(flag)

    @property
    def ppu_ctrl(self) -> int:
        return self.ppu.ctrl

    @property
    def ppu_mask(self) -> int:
        return self.ppu.mask

    def set_vblank(self, flag: bool) -> None:
        """Set or clear the PPU vblank flag (test-harness hook).

        Raising an NMI is left to the caller through :attr:`nmi_pending` so a
        test can distinguish "vblank happened" from "NMI enabled".
        """
        self.ppu.vblank = bool(flag)

    def raise_nmi(self) -> None:
        """Mark an NMI as pending at the next instruction boundary."""
        self.nmi_pending = True

    def raise_irq(self) -> None:
        """Mark a maskable IRQ as pending at the next instruction boundary."""
        self.irq_pending = True

    # -- controller ------------------------------------------------------
    def _write_controller(self, value: int) -> None:
        self.controller_strobe = bool(value & 0x01)
        if self.controller_strobe:
            self._pad_shift = self.controller & 0xFF
            self._pad_bits = 0

    def _read_controller(self) -> int:
        if self.controller_strobe:
            return self.controller & 0x01
        if self._pad_bits >= 8:
            return 0
        bit = (self._pad_shift >> self._pad_bits) & 0x01
        self._pad_bits += 1
        return bit

    # -- OAM DMA ---------------------------------------------------------
    def _oam_dma(self, page: int) -> None:
        base = (page & 0xFF) << 8
        for offset in range(256):
            self.oam[offset] = self.read(base + offset)
        self.cycles += 513

    # -- CPU bus ---------------------------------------------------------
    def read(self, addr: int) -> int:
        """Read one byte from the CPU address space."""
        addr &= 0xFFFF
        if addr < 0x2000:
            return self.ram[addr & 0x07FF]
        if addr < 0x4000:
            return self.ppu.read_register(addr & 0x0007)
        if addr == 0x4014:
            return 0
        if addr == 0x4016:
            return self._read_controller()
        if addr < 0x6000:
            return 0
        if addr < 0x8000:
            return self.prg_ram[addr - 0x6000]
        return self.mapper.cpu_read(self, addr)

    def write(self, addr: int, value: int) -> None:
        """Write one byte, dispatching to RAM, PPU, DMA, APU or the MMC1."""
        addr &= 0xFFFF
        value &= 0xFF
        if addr < 0x2000:
            self.ram[addr & 0x07FF] = value
            return
        if addr < 0x4000:
            self.ppu.write_register(addr & 0x0007, value)
            return
        if addr == 0x4014:
            self._oam_dma(value)
            return
        if addr == 0x4016:
            self._write_controller(value)
            return
        if addr <= 0x4017:
            self.apu[addr - 0x4000] = value
            return
        if addr < 0x6000:
            return
        if addr < 0x8000:
            self.prg_ram[addr - 0x6000] = value
            return
        self.mapper.write(addr, value)


# ---------------------------------------------------------------------------
# CPU
# ---------------------------------------------------------------------------

# mnemonic -> mode -> (opcode, base cycles); "absx"/"absy"/"indy" reads add one
# cycle on a page crossing, taken branches add one (plus one more on crossing).
_OPERATIONS: dict[str, dict[str, tuple[int, int]]] = {
    "lda": {
        "imm": (0xA9, 2), "zp": (0xA5, 3), "zpx": (0xB5, 4), "abs": (0xAD, 4),
        "absx": (0xBD, 4), "absy": (0xB9, 4), "indx": (0xA1, 6), "indy": (0xB1, 5),
    },
    "ldx": {
        "imm": (0xA2, 2), "zp": (0xA6, 3), "zpy": (0xB6, 4), "abs": (0xAE, 4),
        "absy": (0xBE, 4),
    },
    "ldy": {
        "imm": (0xA0, 2), "zp": (0xA4, 3), "zpx": (0xB4, 4), "abs": (0xAC, 4),
        "absx": (0xBC, 4),
    },
    "sta": {
        "zp": (0x85, 3), "zpx": (0x95, 4), "abs": (0x8D, 4), "absx": (0x9D, 5),
        "absy": (0x99, 5), "indx": (0x81, 6), "indy": (0x91, 6),
    },
    "stx": {"zp": (0x86, 3), "zpy": (0x96, 4), "abs": (0x8E, 4)},
    "sty": {"zp": (0x84, 3), "zpx": (0x94, 4), "abs": (0x8C, 4)},
    "adc": {
        "imm": (0x69, 2), "zp": (0x65, 3), "zpx": (0x75, 4), "abs": (0x6D, 4),
        "absx": (0x7D, 4), "absy": (0x79, 4), "indx": (0x61, 6), "indy": (0x71, 5),
    },
    "sbc": {
        "imm": (0xE9, 2), "zp": (0xE5, 3), "zpx": (0xF5, 4), "abs": (0xED, 4),
        "absx": (0xFD, 4), "absy": (0xF9, 4), "indx": (0xE1, 6), "indy": (0xF1, 5),
    },
    "and": {
        "imm": (0x29, 2), "zp": (0x25, 3), "zpx": (0x35, 4), "abs": (0x2D, 4),
        "absx": (0x3D, 4), "absy": (0x39, 4), "indx": (0x21, 6), "indy": (0x31, 5),
    },
    "ora": {
        "imm": (0x09, 2), "zp": (0x05, 3), "zpx": (0x15, 4), "abs": (0x0D, 4),
        "absx": (0x1D, 4), "absy": (0x19, 4), "indx": (0x01, 6), "indy": (0x11, 5),
    },
    "eor": {
        "imm": (0x49, 2), "zp": (0x45, 3), "zpx": (0x55, 4), "abs": (0x4D, 4),
        "absx": (0x5D, 4), "absy": (0x59, 4), "indx": (0x41, 6), "indy": (0x51, 5),
    },
    "cmp": {
        "imm": (0xC9, 2), "zp": (0xC5, 3), "zpx": (0xD5, 4), "abs": (0xCD, 4),
        "absx": (0xDD, 4), "absy": (0xD9, 4), "indx": (0xC1, 6), "indy": (0xD1, 5),
    },
    "cpx": {"imm": (0xE0, 2), "zp": (0xE4, 3), "abs": (0xEC, 4)},
    "cpy": {"imm": (0xC0, 2), "zp": (0xC4, 3), "abs": (0xCC, 4)},
    "bit": {"zp": (0x24, 3), "abs": (0x2C, 4)},
    "asl": {
        "acc": (0x0A, 2), "zp": (0x06, 5), "zpx": (0x16, 6), "abs": (0x0E, 6),
        "absx": (0x1E, 7),
    },
    "lsr": {
        "acc": (0x4A, 2), "zp": (0x46, 5), "zpx": (0x56, 6), "abs": (0x4E, 6),
        "absx": (0x5E, 7),
    },
    "rol": {
        "acc": (0x2A, 2), "zp": (0x26, 5), "zpx": (0x36, 6), "abs": (0x2E, 6),
        "absx": (0x3E, 7),
    },
    "ror": {
        "acc": (0x6A, 2), "zp": (0x66, 5), "zpx": (0x76, 6), "abs": (0x6E, 6),
        "absx": (0x7E, 7),
    },
    "inc": {"zp": (0xE6, 5), "zpx": (0xF6, 6), "abs": (0xEE, 6), "absx": (0xFE, 7)},
    "dec": {"zp": (0xC6, 5), "zpx": (0xD6, 6), "abs": (0xCE, 6), "absx": (0xDE, 7)},
    "jmp": {"abs": (0x4C, 3), "ind": (0x6C, 5)},
    "jsr": {"abs": (0x20, 6)},
    "rts": {"imp": (0x60, 6)},
    "rti": {"imp": (0x40, 6)},
    "brk": {"imp": (0x00, 7)},
    "php": {"imp": (0x08, 3)},
    "plp": {"imp": (0x28, 4)},
    "pha": {"imp": (0x48, 3)},
    "pla": {"imp": (0x68, 4)},
    "bpl": {"rel": (0x10, 2)},
    "bmi": {"rel": (0x30, 2)},
    "bvc": {"rel": (0x50, 2)},
    "bvs": {"rel": (0x70, 2)},
    "bcc": {"rel": (0x90, 2)},
    "bcs": {"rel": (0xB0, 2)},
    "bne": {"rel": (0xD0, 2)},
    "beq": {"rel": (0xF0, 2)},
    "clc": {"imp": (0x18, 2)},
    "sec": {"imp": (0x38, 2)},
    "cli": {"imp": (0x58, 2)},
    "sei": {"imp": (0x78, 2)},
    "clv": {"imp": (0xB8, 2)},
    "cld": {"imp": (0xD8, 2)},
    "sed": {"imp": (0xF8, 2)},
    "tax": {"imp": (0xAA, 2)},
    "tay": {"imp": (0xA8, 2)},
    "tsx": {"imp": (0xBA, 2)},
    "txa": {"imp": (0x8A, 2)},
    "txs": {"imp": (0x9A, 2)},
    "tya": {"imp": (0x98, 2)},
    "inx": {"imp": (0xE8, 2)},
    "iny": {"imp": (0xC8, 2)},
    "dex": {"imp": (0xCA, 2)},
    "dey": {"imp": (0x88, 2)},
    "nop": {"imp": (0xEA, 2)},
}

OPCODES: dict[int, tuple[str, str, int]] = {}
for _mnemonic, _modes in _OPERATIONS.items():
    for _mode, (_opcode, _cycles) in _modes.items():
        if _opcode in OPCODES:
            raise AssertionError(f"duplicate opcode ${_opcode:02X}")
        OPCODES[_opcode] = (_mnemonic, _mode, _cycles)
del _mnemonic, _modes, _mode, _opcode, _cycles

_READ_OPERATIONS = frozenset(
    {"lda", "ldx", "ldy", "adc", "sbc", "and", "ora", "eor", "cmp", "cpx", "cpy"}
)
_STORE_REGISTERS = {"sta": "a", "stx": "x", "sty": "y"}
_RMW_OPERATIONS = frozenset({"asl", "lsr", "rol", "ror", "inc", "dec"})
_FLAG_OPERATIONS = {
    "clc": ("c", False), "sec": ("c", True),
    "cli": ("i", False), "sei": ("i", True),
    "clv": ("v", False),
    "cld": ("d", False), "sed": ("d", True),
}
_BRANCH_TESTS = {
    "bpl": lambda cpu: not cpu.n,
    "bmi": lambda cpu: cpu.n,
    "bvc": lambda cpu: not cpu.v,
    "bvs": lambda cpu: cpu.v,
    "bcc": lambda cpu: not cpu.c,
    "bcs": lambda cpu: cpu.c,
    "bne": lambda cpu: not cpu.z,
    "beq": lambda cpu: cpu.z,
}
_PAGE_PENALTY = frozenset({"lda", "ldx", "ldy", "adc", "sbc", "and", "ora", "eor", "cmp"})


class CPU:
    """MOS 6502 CPU core attached to a :class:`Bus`."""

    def __init__(self, bus: Bus) -> None:
        self.bus = bus
        self.a = 0
        self.x = 0
        self.y = 0
        self.sp = 0xFD
        self.pc = 0
        self.n = False
        self.v = False
        self.d = False
        self.i = True
        self.z = False
        self.c = False

    # -- status register -------------------------------------------------
    @property
    def status(self) -> int:
        """Packed status register (bit 5 always reads as one)."""
        return (
            0x20
            | (0x80 if self.n else 0)
            | (0x40 if self.v else 0)
            | (0x08 if self.d else 0)
            | (0x04 if self.i else 0)
            | (0x02 if self.z else 0)
            | (0x01 if self.c else 0)
        )

    @status.setter
    def status(self, value: int) -> None:
        value &= 0xFF
        self.n = bool(value & 0x80)
        self.v = bool(value & 0x40)
        self.d = bool(value & 0x08)
        self.i = bool(value & 0x04)
        self.z = bool(value & 0x02)
        self.c = bool(value & 0x01)

    def reset(self) -> None:
        """Power-on reset: clear registers, set SP=$FD and I, load $FFFC."""
        self.a = 0
        self.x = 0
        self.y = 0
        self.sp = 0xFD
        self.n = False
        self.v = False
        self.d = False
        self.i = True
        self.z = False
        self.c = False
        self.pc = self._read_word(0xFFFC)

    # -- stepping --------------------------------------------------------
    def step(self) -> int:
        """Execute one instruction (or service one interrupt) and return cycles."""
        if self.bus.nmi_pending:
            self.bus.nmi_pending = False
            self._enter_interrupt(0xFFFA)
            return self._tick(7)
        if self.bus.irq_pending and not self.i:
            self.bus.irq_pending = False
            self._enter_interrupt(0xFFFE)
            return self._tick(7)
        opcode_address = self.pc
        opcode = self._fetch()
        entry = OPCODES.get(opcode)
        if entry is None:
            raise ValueError(
                f"Undocumented opcode ${opcode:02X} at ${opcode_address:04X}"
            )
        mnemonic, mode, cycles = entry
        cycles = self._execute(mnemonic, mode, cycles)
        return self._tick(cycles)

    # -- bus helpers -----------------------------------------------------
    def _tick(self, cycles: int) -> int:
        self.bus.cycles += cycles
        return cycles

    def _fetch(self) -> int:
        value = self.bus.read(self.pc)
        self.pc = (self.pc + 1) & 0xFFFF
        return value

    def _fetch_word(self) -> int:
        low = self._fetch()
        high = self._fetch()
        return low | (high << 8)

    def _read_word(self, addr: int) -> int:
        low = self.bus.read(addr & 0xFFFF)
        high = self.bus.read((addr + 1) & 0xFFFF)
        return low | (high << 8)

    def _push(self, value: int) -> None:
        self.bus.write(0x0100 | self.sp, value & 0xFF)
        self.sp = (self.sp - 1) & 0xFF

    def _pull(self) -> int:
        self.sp = (self.sp + 1) & 0xFF
        return self.bus.read(0x0100 | self.sp)

    def _push_word(self, value: int) -> None:
        self._push((value >> 8) & 0xFF)
        self._push(value & 0xFF)

    def _pull_word(self) -> int:
        low = self._pull()
        high = self._pull()
        return low | (high << 8)

    def _enter_interrupt(self, vector: int) -> None:
        self._push_word(self.pc)
        self._push(self.status & 0xEF)  # B clear for hardware interrupts
        self.i = True
        self.pc = self._read_word(vector)

    # -- addressing ------------------------------------------------------
    def _effective_address(self, mode: str) -> tuple[int, bool]:
        """Resolve a memory operand; returns ``(address, page_crossed)``."""
        if mode == "zp":
            return self._fetch(), False
        if mode == "zpx":
            return (self._fetch() + self.x) & 0xFF, False
        if mode == "zpy":
            return (self._fetch() + self.y) & 0xFF, False
        if mode == "abs":
            return self._fetch_word(), False
        if mode == "absx":
            base = self._fetch_word()
            address = (base + self.x) & 0xFFFF
            return address, (base & 0xFF00) != (address & 0xFF00)
        if mode == "absy":
            base = self._fetch_word()
            address = (base + self.y) & 0xFFFF
            return address, (base & 0xFF00) != (address & 0xFF00)
        if mode == "indx":
            pointer = (self._fetch() + self.x) & 0xFF
            low = self.bus.read(pointer)
            high = self.bus.read((pointer + 1) & 0xFF)
            return low | (high << 8), False
        if mode == "indy":
            pointer = self._fetch()
            low = self.bus.read(pointer)
            high = self.bus.read((pointer + 1) & 0xFF)
            base = low | (high << 8)
            address = (base + self.y) & 0xFFFF
            return address, (base & 0xFF00) != (address & 0xFF00)
        raise ValueError(f"Unsupported addressing mode {mode!r}")

    def _read_operand(self, mode: str) -> tuple[int, bool]:
        if mode == "imm":
            return self._fetch(), False
        address, crossed = self._effective_address(mode)
        return self.bus.read(address), crossed

    # -- flags -----------------------------------------------------------
    def _set_nz(self, value: int) -> None:
        value &= 0xFF
        self.n = bool(value & 0x80)
        self.z = value == 0

    def _compare(self, register: int, value: int) -> None:
        self.c = register >= value
        self.z = register == value
        self.n = bool((register - value) & 0x80)

    # -- arithmetic ------------------------------------------------------
    def _adc(self, value: int) -> None:
        if self.d:
            self._adc_decimal(value)
            return
        carry = 1 if self.c else 0
        total = self.a + value + carry
        result = total & 0xFF
        self.v = bool(~(self.a ^ value) & (self.a ^ result) & 0x80)
        self.c = total > 0xFF
        self.a = result
        self._set_nz(result)

    def _adc_decimal(self, value: int) -> None:
        """NMOS decimal ADC: N/V from the intermediate value, Z from binary."""
        carry = 1 if self.c else 0
        low = (self.a & 0x0F) + (value & 0x0F) + carry
        if low > 9:
            low += 6
        high = (self.a >> 4) + (value >> 4) + (1 if low > 0x0F else 0)
        intermediate = ((high & 0x0F) << 4) | (low & 0x0F)
        self.v = bool((self.a ^ intermediate) & (value ^ intermediate) & 0x80)
        self.n = bool(intermediate & 0x80)
        self.z = ((self.a + value + carry) & 0xFF) == 0
        if high > 9:
            high += 6
        self.c = high > 0x0F
        self.a = ((high << 4) | (low & 0x0F)) & 0xFF

    def _sbc(self, value: int) -> None:
        borrow = 0 if self.c else 1
        binary = self.a - value - borrow
        result = binary & 0xFF
        self.v = bool((self.a ^ value) & (self.a ^ result) & 0x80)
        self.c = binary >= 0
        if self.d:
            low = (self.a & 0x0F) - (value & 0x0F) - borrow
            high = (self.a >> 4) - (value >> 4)
            if low < 0:
                low -= 6
                high -= 1
            if high < 0:
                high -= 6
            result = ((high << 4) | (low & 0x0F)) & 0xFF
        self.a = result
        self._set_nz(binary & 0xFF)

    def _shift(self, mnemonic: str, value: int) -> int:
        value &= 0xFF
        if mnemonic == "asl":
            self.c = bool(value & 0x80)
            result = (value << 1) & 0xFF
        elif mnemonic == "lsr":
            self.c = bool(value & 0x01)
            result = value >> 1
        elif mnemonic == "rol":
            carry = 1 if self.c else 0
            self.c = bool(value & 0x80)
            result = ((value << 1) | carry) & 0xFF
        elif mnemonic == "ror":
            carry = 0x80 if self.c else 0
            self.c = bool(value & 0x01)
            result = (value >> 1) | carry
        elif mnemonic == "inc":
            result = (value + 1) & 0xFF
        elif mnemonic == "dec":
            result = (value - 1) & 0xFF
        else:
            raise ValueError(f"Not a read-modify-write operation: {mnemonic}")
        self._set_nz(result)
        return result

    # -- execution -------------------------------------------------------
    def _execute(self, mnemonic: str, mode: str, cycles: int) -> int:
        if mnemonic in _READ_OPERATIONS:
            value, crossed = self._read_operand(mode)
            if mnemonic == "lda":
                self.a = value
                self._set_nz(value)
            elif mnemonic == "ldx":
                self.x = value
                self._set_nz(value)
            elif mnemonic == "ldy":
                self.y = value
                self._set_nz(value)
            elif mnemonic == "adc":
                self._adc(value)
            elif mnemonic == "sbc":
                self._sbc(value)
            elif mnemonic == "and":
                self.a &= value
                self._set_nz(self.a)
            elif mnemonic == "ora":
                self.a |= value
                self._set_nz(self.a)
            elif mnemonic == "eor":
                self.a ^= value
                self._set_nz(self.a)
            elif mnemonic == "cmp":
                self._compare(self.a, value)
            elif mnemonic == "cpx":
                self._compare(self.x, value)
            elif mnemonic == "cpy":
                self._compare(self.y, value)
            if crossed and mnemonic in _PAGE_PENALTY:
                cycles += 1
            return cycles

        if mnemonic in _STORE_REGISTERS:
            address, _ = self._effective_address(mode)
            self.bus.write(address, getattr(self, _STORE_REGISTERS[mnemonic]))
            return cycles

        if mnemonic in _RMW_OPERATIONS:
            if mode == "acc":
                self.a = self._shift(mnemonic, self.a)
            else:
                address, _ = self._effective_address(mode)
                self.bus.write(address, self._shift(mnemonic, self.bus.read(address)))
            return cycles

        if mnemonic == "bit":
            address, _ = self._effective_address(mode)
            value = self.bus.read(address)
            self.z = (self.a & value) == 0
            self.n = bool(value & 0x80)
            self.v = bool(value & 0x40)
            return cycles

        if mnemonic == "jmp":
            if mode == "ind":
                pointer = self._fetch_word()
                low = self.bus.read(pointer)
                # The NMOS 6502 wraps the high byte inside the pointer's page.
                high = self.bus.read((pointer & 0xFF00) | ((pointer + 1) & 0x00FF))
                self.pc = low | (high << 8)
            else:
                self.pc = self._fetch_word()
            return cycles

        if mnemonic == "jsr":
            target = self._fetch_word()
            self._push_word((self.pc - 1) & 0xFFFF)
            self.pc = target
            return cycles

        if mnemonic == "rts":
            self.pc = (self._pull_word() + 1) & 0xFFFF
            return cycles

        if mnemonic == "rti":
            self.status = self._pull()
            self.pc = self._pull_word()
            return cycles

        if mnemonic == "brk":
            self._push_word((self.pc + 1) & 0xFFFF)
            self._push(self.status | 0x10)
            self.i = True
            self.pc = self._read_word(0xFFFE)
            return cycles

        if mnemonic == "pha":
            self._push(self.a)
            return cycles
        if mnemonic == "php":
            self._push(self.status | 0x10)
            return cycles
        if mnemonic == "pla":
            self.a = self._pull()
            self._set_nz(self.a)
            return cycles
        if mnemonic == "plp":
            self.status = self._pull()
            return cycles

        if mnemonic in _BRANCH_TESTS:
            offset = self._fetch()
            if offset >= 0x80:
                offset -= 0x100
            if _BRANCH_TESTS[mnemonic](self):
                target = (self.pc + offset) & 0xFFFF
                cycles += 1
                if (target & 0xFF00) != (self.pc & 0xFF00):
                    cycles += 1
                self.pc = target
            return cycles

        if mnemonic in _FLAG_OPERATIONS:
            flag, value = _FLAG_OPERATIONS[mnemonic]
            setattr(self, flag, value)
            return cycles

        if mnemonic == "tax":
            self.x = self.a
            self._set_nz(self.x)
        elif mnemonic == "tay":
            self.y = self.a
            self._set_nz(self.y)
        elif mnemonic == "txa":
            self.a = self.x
            self._set_nz(self.a)
        elif mnemonic == "tya":
            self.a = self.y
            self._set_nz(self.a)
        elif mnemonic == "tsx":
            self.x = self.sp
            self._set_nz(self.x)
        elif mnemonic == "txs":
            self.sp = self.x
        elif mnemonic == "inx":
            self.x = (self.x + 1) & 0xFF
            self._set_nz(self.x)
        elif mnemonic == "iny":
            self.y = (self.y + 1) & 0xFF
            self._set_nz(self.y)
        elif mnemonic == "dex":
            self.x = (self.x - 1) & 0xFF
            self._set_nz(self.x)
        elif mnemonic == "dey":
            self.y = (self.y - 1) & 0xFF
            self._set_nz(self.y)
        elif mnemonic == "nop":
            pass
        else:
            raise RuntimeError(f"Unhandled documented mnemonic {mnemonic!r}")
        return cycles


# ---------------------------------------------------------------------------
# Machine
# ---------------------------------------------------------------------------

class Machine:
    """An iNES image wired to a :class:`Bus` and a :class:`CPU`."""

    HEADER_SIZE = 16

    def __init__(self, rom: bytes) -> None:
        rom = bytes(rom)
        if len(rom) < self.HEADER_SIZE or rom[:4] != b"NES\x1a":
            raise ValueError("Not an iNES image: missing NES\\x1a magic")
        prg_units = rom[4]
        chr_units = rom[5]
        if prg_units == 0:
            raise ValueError("iNES header declares zero 16 KiB PRG banks")
        prg_size = prg_units * MMC1.PRG_BANK_SIZE
        chr_size = chr_units * 0x2000
        expected = self.HEADER_SIZE + prg_size + chr_size
        if len(rom) < expected:
            raise ValueError(
                f"Truncated iNES image: header needs {expected} bytes, got {len(rom)}"
            )
        self.rom = rom
        self.header = rom[:self.HEADER_SIZE]
        self.prg_units = prg_units
        self.chr_units = chr_units
        # Classic and NES 2.0 headers are accepted identically (as requested by
        # the project); the mapper number is kept for diagnostics only and is
        # read with the classic iNES formula.
        self.mapper_number = (rom[6] >> 4) | (rom[7] & 0xF0)
        self.prg = rom[self.HEADER_SIZE:self.HEADER_SIZE + prg_size]
        self.chr = rom[self.HEADER_SIZE + prg_size:expected]
        self.bus = Bus(self.prg, self.chr)
        self.cpu = CPU(self.bus)
        self.reset()

    def reset(self) -> "Machine":
        """Reset the CPU (the MMC1 keeps its banks, like real hardware)."""
        self.cpu.reset()
        return self

    def step(self) -> int:
        """Execute one CPU instruction and return its cycle count."""
        return self.cpu.step()

    def run_instructions(self, limit: int) -> int:
        """Execute up to ``limit`` instructions; returns how many ran."""
        limit = int(limit)
        if limit < 0:
            raise ValueError("limit must not be negative")
        executed = 0
        while executed < limit:
            self.cpu.step()
            executed += 1
        return executed

    def run_until(self, pc: int, limit: int) -> int:
        """Run until ``pc`` is the next instruction address.

        Raises :class:`RuntimeError` when ``limit`` instructions have run and
        the requested address was still not reached.
        """
        pc &= 0xFFFF
        limit = int(limit)
        if limit < 0:
            raise ValueError("limit must not be negative")
        executed = 0
        while True:
            if self.cpu.pc == pc:
                return executed
            if executed >= limit:
                raise RuntimeError(
                    f"run_until(${pc:04X}) exceeded {limit} instructions "
                    f"(pc=${self.cpu.pc:04X})"
                )
            self.cpu.step()
            executed += 1

    def run_for_cycles(self, cycles: int) -> int:
        """Execute instructions until at least ``cycles`` bus cycles elapsed."""
        target = self.bus.cycles + max(0, int(cycles))
        executed = 0
        while self.bus.cycles < target:
            self.cpu.step()
            executed += 1
        return executed

    def snapshot(self) -> dict:
        """Return a JSON-friendly digest of registers, flags and memory."""
        cpu = self.cpu
        return {
            "a": cpu.a,
            "x": cpu.x,
            "y": cpu.y,
            "sp": cpu.sp,
            "pc": cpu.pc,
            "status": cpu.status,
            "flags": {
                "n": cpu.n,
                "v": cpu.v,
                "d": cpu.d,
                "i": cpu.i,
                "z": cpu.z,
                "c": cpu.c,
            },
            "cycles": self.bus.cycles,
            "prg_bank": self.bus.mapper.prg_bank,
            "chr_bank": self.bus.mapper.chr_bank,
            "ram_sha256": hashlib.sha256(self.bus.ram).hexdigest(),
            "vram_sha256": hashlib.sha256(self.bus.vram).hexdigest(),
        }
