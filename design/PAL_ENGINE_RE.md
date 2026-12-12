# Original PAL engine reverse engineering

Branch: `research/native-capcom-engine`.  Tooling: `tools/pal_engine.py`,
`tools/pal_campaign.py`, `tools/verify_pal_experimental_level.py`.

This document records the original Capcom engine as it executes on the exact
Europe PAL cartridge (SHA-256
`317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da`).  It is
derived from the fixed-bank disassembly and from controller-only runs on the
pinned Nestopia core; it does not contain cartridge bytes or extracted art.

## Cartridge and banks

| Item | Value |
| --- | --- |
| iNES | mapper 1 (MMC1), 8 x 16 KiB PRG, 16 x 8 KiB CHR, no PRG RAM |
| CPU windows | `$8000-$BFFF` switchable PRG bank, `$C000-$FFFF` fixed bank 7 |
| Bank select | `$C2C5`; writes five bits to `$E000-$FFFF`, shadows `$26`, lock `$27` |

Bank roles used by the level engine:

| Bank | Contents |
| --- | --- |
| 0 | screen pointer tables `$8000` (low), `$8100` (high); first screen page at `$8200` |
| 1-3 | remaining 240-byte screen pages; banks 2-3 also hold level tables |
| 2 | 25-byte stage configs `$B9B5-$BD17`; block sets `$8000-$8440`; object/prize streams `$A3F1-$B080` |
| 3 | layout/scroll tables `$9E6A-$A2AA`; block sets; palette records `$B11E-$B37F`; bank-3 code (`$A2EA`, `$B508`, ...) |
| 4-6 | CHR data/other game modes |
| 7 | fixed bank: state handlers, loader, screen resolver, collision, bank select |

## Boot and level flow

* `$40` is the game state; 4 is active gameplay.
* `$72` is the area selector, `$73` the step cursor.
* Gameplay state 4 enters the handler at `$D8B4`:
  `LDX $72; LDA $73; ASL A; ADC $DAAC,X; TAX;
   LDA $DA46,X; LDY $DA47,X; BMI load_config`.
  So the table index is `2*step + $DAAC[area]`.
* The `$DAAC` bytes are the per-area base offsets
  `00 0C 1A 24 28 ...`: area 0 starts at slot 0, area 1 at slot 12, etc.
* If the high byte of the table word has bit 7 set, it is a config pointer in
  bank 2 and `$D903` loads it.  Otherwise the low byte is a command that
  selects one of the bonus configs from the `$DAC7` table.
* `$D5D7` is the completion routine: it increments `$73`; when the config
  flags (`$74`) contain `$90` it resets `$73` and increments `$72`.
* `$DA46` holds 51 words: 48 stock config pointers and the commands
  `$0002`, `$0008`, `$000E` at slots 4, 18 and 49.

## 25-byte config record (`$D903`)

| Byte | Meaning | Destination |
| --- | --- | --- |
| 0 | background CHR bank | PPU |
| 1 | sprite CHR bank | PPU |
| 2-3 | start screen cell (x, y) | camera |
| 4-5 | spawn pixel (x, y) | player |
| 6 | flags | `$74` |
| 7-8 | layout pointer (bank 3) | `$7B/$7C` |
| 9-10 | scroll pointer (bank 3) | `$7D/$7E` |
| 11-12 | block table pointer | `$80/$81` |
| 13-14 | prize stream pointer | `$77/$78` |
| 15-16 | object stream pointer | `$79/$7A` |
| 17 | scroll profile | `$C27C` |
| 18 | `$2C` value | |
| 19 | music command | `$CE20` |
| 20-21 | `$7F`, `$98` | |
| 22-23 | palette pointer (bank 3) | 16 bytes to `$05AE` |
| 24 | index into `$B460` | seven attribute bytes via `$DA0E` |

The config is read from **bank 2**; layout, scroll, blocks, palette, objects
and prizes are read from **bank 3**.  These bank numbers are immediate bytes at
`$D907`, `$D9AD`, `$D9CF` (config), `$D9BE`, `$DA0E`, `$CA3D`, `$CAF1`,
`$C8BF`, `$CBA2`, `$CBD0`, `$CBFC`, `$CCAE`, `$CCEA`, `$CD20`, `$CD64`
(level data/streams).

## Layout, rooms and screens

`$CA31` resolves the metatile at a world cell:

1. reject cell X/Y >= 128 (`X=$D0`, carry set);
2. select bank 3 and read the 64-byte layout at `($7B)`:
   index = `(cellX >> 4) & 7 | ((cellY >> 1) & $38)`;
3. layout byte 0 means solid; otherwise screen ID = byte - 1;
4. select bank 0, read `$8000,X` (page low) and `$8100,X` (page high);
5. page bank = bits 5-6 of the high byte (base added at `$CA75`), page address
   = `$8000 | (high & $3F) << 8 | low`;
6. read the tile from `($0E),Y` (`$CA81`) and decode its collision quadrant
   through the block table (`$CA86`).

A layout row is one 8-byte line of the 64-byte table and holds up to eight
screen IDs.  The scroll table has the same 8x8 shape; `$80` marks a column
that may scroll right, `0` terminates the row.  The camera follows the player
in 256-pixel screen columns; `$C0` is the player's screen X, `$13/$19` the
camera cell.  Holding RIGHT alone walks slowly and stops at the screen edge;
holding B (run) advances the camera.  The X=126 clamp is the normal camera
edge, not a collision bug.

## Object and prize streams

* objects: 3-byte records `(cellX, cellY, type)`, `$FF` terminator, read at
  `$CBD0`; type 33 (decimal) is the native terminal exit actor;
* prizes: 2-byte records `(address, type<<4|cellY)`, `$FF` terminator, read at
  `$CBA2`.

Both readers select bank 3.  Type 33 is dispatched through the bank-3 table at
`$A363`; the stock 1-1 terminal record is `(126, 42, 33)` on the second layout
row.  The door graphic in the stock terminal screen is metatile `$D6-$D8`.

## Verified capacities (exact PAL image)

| Resource | Capacity | Tool check |
| --- | --- | --- |
| stage-table slots | 51 | `PalRom.slots()` |
| unique stock configs | 37 (48 slots) | `PalRom.slots()` |
| sequential configs at `$B9B5` | 51 x 25 = 1275 bytes, ends `$BEB0` | `install_campaign` |
| layout rows (9 disjoint pairs) | 72 | `PalRom.row_slots()` |
| screen IDs safe to overwrite | 14-134 (121 pages, banks 0-1) | `_assign_screen_ids` |
| shared empty stream | `$BF2E` (`$FF` padding) | `EMPTY_STREAM` |

## Known open items

* The terminal exit needs both the type-33 object **and** a reachable door
  alcove.  Real-PAL diagnostics: flat authored geometry with object
  `(126, 42, 33)` did not advance `$73`; a floor-level door stamp at rows
  11-12 did not either; a door row 10 with solid supports at rows 11-12 and
  the actor on the top step advanced the step (first at frame 757) and loaded
  the successor config.  The type-33 handler table is `$A363`, the spawner is
  `$F010`.  `install_campaign` now stamps this alcove and the actor stream for
  every segment; the 3-screen authored row is verified end to end, while the
  8-screen campaign row still needs a full controller traversal.
* Object and prize placement in authored rows is empty in the campaign build;
  the stream readers are known and their records are exposed by `pal_engine.py`.
* All authored levels currently reuse the stock 1-1 tileset (CHR banks 15/0,
  block set `$8000`); per-theme block sets and palettes are data slots, not
  code work.
* Boss/ending semantics of flags `$80/$90` are only partly traced.
