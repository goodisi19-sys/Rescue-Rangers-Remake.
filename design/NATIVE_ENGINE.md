# Native campaign engine (original NES engine)

Status: IMPLEMENTED and synthetically VERIFIED; ROM-level stream wiring is
BLOCKED on the exact PAL cartridge trace.  Branch: `expansion/deepseek-native-engine`.
No commercial ROM, extracted asset or private build is part of the repository.

## Purpose

The expansion campaign is executed by the *original* Chip 'n Dale 2 PAL engine.
There is no replacement platformer, no port and no per-level 6502 code.  The
campaign is compiled into native data (native 25-byte sublevel configs, 8x8
layout rows, 240-byte metatile screens, stage/trigger/screen tables) and a
single table-driven dispatcher decides which config the engine loads next.

## Architecture

```
blueprints (JSON)
   -> compile_campaign + pal_campaign_layout      native rows + edges
   -> engine_pack.build                           linear segment plan, configs,
                                                  layout rows, screen pages,
                                                  stage/trigger/screen tables
   -> build_engine                               6502 engine (bank 13) +
                                                  fixed-bank stubs ($FEF0)
   -> native_campaign_build.install               private expanded cartridge
```

The engine is stateless: it keeps no private RAM.  The campaign cursor is the
native `$73` step variable, advanced by the original completion routine
`$D5D7`.  Everything else (stage, spawn cell, trigger, next segment) is derived
from generated tables, so no unverified RAM claim is introduced.

### Memory contract (verified by earlier PAL probes)

| Address | Meaning | Source |
| --- | --- | --- |
| `$40` | game state, 4 = active gameplay | `pal_route_transition` |
| `$72` | area, 0 = expansion campaign | `trace_pal_dispatch` |
| `$73` | step cursor | `trace_pal_dispatch` |
| `$13` | camera X cell 0..7 | `pal_route_transition` |
| `$C0` | player X in screen pixels | `pal_collision_profile` |
| `$C2` | player foot Y | `pal_collision_profile` |
| `$26` | PRG bank shadow | `probe_runtime_screen` |
| `$27` | mapper lock | `probe_runtime_screen` |
| `$0E/$0F` | screen read address | `probe_runtime_screen` |
| `$C2C5` | MMC1 bank select routine | `probe_prg_banks` |
| `$D17A` | active gameplay tick call (`jsr $B508`) | `pal_route_transition` |

### Bank allocation

| Bank | Contents |
| --- | --- |
| 8, 9, 10 | screen metatile pages, one 256-byte page per unique screen (240 used); capacity 192 screens |
| 11 | native 8x8 layout rows (64-byte layout + 64-byte scroll) |
| 13 | engine code at `$A000`, tables at `$8000-$8AFF` |
| 14, 12 | campaign configs, 32-byte stride, 128 per bank |
| 15 | original fixed bank (duplicated by `expand_prg`) |

### Hook sites (fixed bank, guarded bytes)

| Site | Length | Replacement | Status |
| --- | --- | --- | --- |
| `$D8BD` | 6 | `jsr fx_selector` + 3 NOP | IMPLEMENTED |
| `$D907` | 5 | `jsr fx_config_bank` + 2 NOP | IMPLEMENTED |
| `$D9AD` | 5 | same | IMPLEMENTED |
| `$D9CF` | 5 | same | IMPLEMENTED |
| `$D17A` | 3 | `jsr fx_tick` | IMPLEMENTED, original bytes `20 08 B5` |
| `$CA81` | 3 | `jsr fx_screen` | IMPLEMENTED + synthetic test; opt-in (`--enable-screen-hook`), digest-guarded |

`fx_selector` computes `$A000 + 32*step` for area 0 and falls back to the
original `$DA46/$DA47` table for every other area, so the classic campaign path
is untouched.  `fx_config_bank` selects bank 14 for steps 0..127 and bank 12 for
128..255, otherwise bank 2.  `fx_tick` asks the engine whether the player hit a
trigger and, on a hit, rewinds `$73` to `target-1` and calls the native
completion routine, which increments it and reloads the target config.

### Campaign linearisation

```
row0 -> [bonus room -> continuation of row0] -> row1 -> ... -> rowN
```

* the right boundary of a row advances to the next row and *skips* its bonus
  room;
* the door cell of a row advances to the bonus segment;
* the bonus room's exit cell advances to the continuation segment (same row,
  spawn at the door cell);
* the last segment of the campaign ends with a finish trigger that restarts the
  console (the ending scene is separate work).

Door cells come from the authored `D` markers: the `D` on a non-bonus screen is
the entry cell, the `D` on the bonus screen is the exit cell (and the return
spawn).  Checkpoint cells use the authored `C` markers; the stage table records
the segment that owns the first `C` marker as its checkpoint.  If a screen has
no marker, the cells fall back to `(13,12)` and the right-boundary threshold
`player X >= 236` in the final camera cell. The native right edge stops at X238 in the observed Bakery replay.  A blueprint
may also declare `"doors": [{"screen": "S03", "cell": [5, 11]}]` to override the
marker.

### Data formats

Screen capacity is 192 unique screens (three 16 KiB banks), which covers the
twelve authored stages (121 screens) and roughly 15–18 further stages at the
current 10–11 screens per stage; the packer fails closed when exceeded.

Config record, 32 bytes: the original 25-byte native config (bytes 2..5 spawn,
7..8 layout pointer, 9..10 scroll pointer, 11..14 blocks/prizes, 15..16 objects,
19 music, 22..23 palette).  Until the native stream readers are wired, both
stream pointers address a single `0xFF` terminator at the end of the layout
bank, so an expansion segment cannot inherit the original stage's enemies followed by engine metadata: `[25]` flags (entry 1,
bonus 2, boss 4, final 8), `[26]` stage index, `[27]` ordinal, `[28]` screen
count, `[29..31]` reserved.

Tables in bank 13:

| Table | Address | Record |
| --- | --- | --- |
| stage | `$8000` | 8 bytes: first, count, checkpoint, boss, flags, music, next, 0 |
| trigger 0 | `$8100` | five 256-byte pages: kind, cellX, cellY, target, camera |
| trigger 1 | `$8600` | same |
| screen pages | `$8B00` | 8 page bytes per step (0..127) |

`fx_screen` preserves the original site contract (`LDA ($0E),Y ; TAX`: returns
A=tile, X=tile, keeps Y and the caller's PRG bank) and reads the packed page
from banks 8-10 for the eight engine slot addresses; every other address falls
through to the original read.  `fx_write_bank` performs the five MMC1 writes
without clobbering X/Y.  The column reader at `$CB91` is not wired yet.

Layout rows address engine screen slots `33..40` (virtual addresses
`$A010 + 240*slot`); the engine maps a slot to a physical page.  The native
screen reader still computes its own address, so the screen-read hook is not
installed yet.

## Actors, bosses and mechanisms

The actor runtime (`engine/actors.s`, `tools/actor_pack.py`) extends the engine
with nine mechanisms and four boss fights.  It is table-driven, bound to native
rows, keeps a guarded state block at `$6000-$603F`, publishes collision rects
and forces for the native adapter and opens boss exits through trigger kind 4.
See `design/ACTORS_AND_BOSSES.md` for the data format, behaviours and the
adapter contract.

## Review fixes (PR #17)

* route capacity is one coherent 255-step limit (eight-page screen table,
  config split at 128 records per bank, installer split);
* the last segment keeps its authored boundary exit and targets the `$FF`
  finish sentinel instead of finishing on entry;
* `fx_tick` preserves A/X/Y/P and the PRG bank across the actor and trigger
  calls; a synthetic bank-2 probe asserts it;
* configs keep the verified template CHR banks instead of zeroing them.

## Dialogue integration

`engine/dialogue.s` runs from `fx_tick` before the actors and pauses gameplay
while a Russian scene is displayed.  Dialogue payload, event/story tables and
boss flags live in bank 13 (`$B000-$B80F`), the font in CHR bank 15, state in
`$6040-$607F`.  `tools/campaign_memory.py` is the shared allocator that rejects
overlaps.  See `design/DIALOGUE_RUNTIME.md` and `design/CODEX_HANDOFF_PROMPT.md`.

The fixed-bank stubs now start at `$FEC0` (the installer verifies every byte is
`0xFF` before writing); `$FEF0-$FFF9` was the previously proven window.

## Toolchain

| Tool | Purpose |
| --- | --- |
| `tools/asm6502.py` | deterministic two-pass 6502 assembler + disassembler |
| `tools/nes_cpu.py` | 6502 CPU, MMC1 mapper and minimal NES bus simulator |
| `tools/engine_pack.py` | campaign linearisation and table packing |
| `tools/build_engine.py` | assembles `engine/campaign.s` and `engine/fixed.s` |
| `tools/sim_engine.py` | synthetic mapper-1 cartridge running the campaign |
| `tools/native_campaign_build.py` | ROM-free build and guarded private install |

Commands:

```bash
cd tools
python3 asm6502.py
python3 engine_pack.py self-test
python3 build_engine.py --self-test
python3 test_nes_cpu.py
python3 sim_engine.py
python3 test_native_engine.py
python3 native_campaign_build.py self-test
```

Private build (requires the user's exact Europe PAL cartridge and a local
metatile binding profile, both outside the repository):

```bash
cd tools
python3 native_campaign_build.py install /path/to/local.nes \
    --bindings /path/to/local-bindings.json \
    --native-ids /path/to/local-native-ids.json \
    --out /path/to/private-expansion.nes
```

## Verification

VERIFIED locally without a ROM:

* 26 CPU/MMC1 unit tests, including decimal arithmetic, interrupts, MMC1 modes,
  PPU register window and OAM DMA;
* assembler round-trip and zero-page shrink;
* campaign linearisation: 46 segments, 12 stages, 12 bonus rooms;
* synthetic end-to-end execution of the whole campaign: main route (22
  segments, 0 bonus rooms) and full route (46 segments, 12 bonus rooms), with
  config flags, screen counts and screen-data checksums compared at every
  segment;
* guarded installer on a synthetic 128 KiB image: expansion, bank placement,
  hook replacement, rejection of a modified hook site and fail-closed screen
  hook without the verified digest;
* screen hook: packed page read for slot 3/cell 5, original-bank fallback at
  `$9000` and Y preservation, asserted in both campaign scenarios.

NOT VERIFIED (needs the exact PAL ROM and pinned Nestopia):

* original-game execution of the expansion configs: the native layout, screen,
  object and prize readers select banks with logic that has not been traced
  yet.  Until those readers are hooked, the packed data is present and
  internally consistent but the stock engine cannot see it;
* controller-driven traversal of a real expansion segment, collisions,
  checkpoints under real death, boss events and level completion;
* PAL frame timing and the Android frontend.

## Remaining ROM-level work (blocked without the cartridge)

1. Trace the layout/scroll reader: find the call site that consumes
   `config[7..10]` and the bank it selects.  Extend `tools/trace_pal_dispatch.py`
   to log `$C2C5` callers while a level loads.
2. Trace the object/prize stream readers (`config[13..16]`) the same way.
3. Add two hooks in the same style as `fx_screen` (fixed stub + banked
   resolver) so those pointers can address banks 8-14.
4. Wire `eng_screen_page`/`eng_screen_slot` into the verified screen-read sites
   `$CA81` (3 bytes) and `$CB91` (17 bytes), whose digests are already recorded
   in `tools/probe_runtime_screen.py`.
5. Re-run `tools/pal_route_transition.py`, `tools/pal_authored_transition.py`
   and a full controller-driven level replay against the private cartridge.

Only after those steps can the project claim a playable expansion campaign.
