# Real PAL ROM trace (private, not committed)

Source: `Chip 'n Dale - Rescue Rangers 2 (Europe).nes`, 262160 bytes,
SHA-256 `317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da`.
The cartridge and every derived image stay outside the repository.

## Environment

- pinned libretro Nestopia `42058b8d0dd3f1cad84dce3ada9cc42724b57e69`, built locally;
- region PAL, 50.0069789 fps, 256x240 video, audio active;
- harness `tools/nes_core_smoke.py` with scheduled controller input
  (START pulses every 90 frames from 180, then RIGHT).

## Verified baseline

- The original cartridge reaches gameplay (RAM `$40` = 4) at frame 630 with
  area 0, step 0, camera 0, player (24,192).
- The private expansion cartridge is built by `native_campaign_build.py`
  (393232 bytes); all guarded sites, SHA and the `$FF` padding check pass.
- It boots and the title behaves identically, but it resets before gameplay.
  A bank-write trace (instrumented MMC1 `Poke_8000`, logging the caller)
  shows the divergence immediately after the config load.

## Native reader map (fixed bank 7)

| Address | Code | Role |
| --- | --- | --- |
| `$D9AD` | `lda #2; jsr $C2C5` | select config bank 2 |
| `$D9B2` | `lda ($00),y` | read 25 config bytes |
| `$D9BE` | `lda #3; jsr $C2C5` | **hardcoded** layout/palette bank 3 |
| `$D9C3` | `ldy #$0F ... $05AE,y` | copy 16 layout bytes |
| `$DA0E` | `lda #3; jsr $C2C5` | **hardcoded** block/palette bank 3 |
| `$DA17` | `$DA3F` table, `$B460,x` | palette/attribute copy |
| `$CA3D` | `lda #3; jsr $C2C5` | **hardcoded** stage screen-ID table bank 3 |
| `$CA63` | `lda #0; jsr $C2C5` | screen pointer tables at `$8000/$8100` in bank 0 |
| `$CA77` | bank = high-table >> 6 | screen page bank 0-3 |
| `$CA81` | `lda ($0E),y; tax` | 3-byte tile read site (already hooked) |

The expansion config points into banks 11/14 and the custom screen pages into
banks 8-10; the native code above ignores those pointers and reads bank 3 /
bank 0 instead, so the first screen load reads garbage and resets. The first
divergent writes are `$D9C2` (bank 31), `$D9D1` (1), `$DA12` (23), `$D9D9` (1),
`$C054` (15), then reset.

## Capacity finding

Banks 0-3 (the native screen storage) contain **no** 240-byte `0xFF` run and no
zero/expired entries in the 256-entry screen pointer tables. All 256 screen
slots are in use. The 12-level expansion cannot be stored in the native
screen format without replacing classic content. The bank-8-10 screen pages
and the `$CA81` hook are the right expansion mechanism, but the native
resolution *before* `$CA81` (bank 3 stage table + bank 0 pointer tables) must be
bypassed or hooked too.

## Fixed-bank window

- The only free run of at least 16 bytes is **`$FEDF-$FFDF` (257 bytes)**;
  `$FFE0-$FFF9` is occupied, vectors at `$FFFA-$FFFF`.
- The current fixed stub set is 274 bytes at `$FEC0`; it cannot be installed on
  the real cartridge. A trimmed experimental version reached 248 bytes
  (fits 257) but a synthetic config-flag regression appeared and the change was
  reverted; the installer's `0xFF` guard correctly refuses the current build.

## Next implementation step

1. Add a start hook at `$CA31` (3 bytes) that fully implements the expansion
   screen resolution from `$0A/$0C` and the custom pages, and resumes the
   original path at `$CA35` for `area != 0`; keep `$CA81` for the final read.
2. Hook `$D9BE` (layout bank), `$DA0E` (block/palette bank) and `$CA3D`
   (stage screen-ID table) with one shared dispatcher that returns bank 3 for
   classic areas and the expansion banks for area 0.
3. Fit the fixed code in 257 bytes: move the exit-scene trigger into bank 13
   (already prototyped), merge fixed calls, and keep the `$CA81` read.
4. Re-run the frame-630 baseline, then verify the first expansion screen
   visually and with RAM checks before extending to 12 levels.

No playable expansion, boss fight or Android build is claimed from this trace.

## Update: fixed-bank fit and the config-format wall

The PR #20 placement optimizations were merged: the fixed stubs now start at
`$FEDF`, fit the 257-byte window (248 bytes with the dialogue pause preserve),
and the synthetic campaign/dialogue/actor suites pass. The private cartridge
installs the stubs in bank 15 and patches `$D8BD/$D907/$D9AD/$D9CF/$D17A`
there.

The first real run still resets at the same place, and the trace explains why:
the native loader at `$D9AD` consumes a **native 25-byte config**.  Our
compiler writes a custom 32-byte config; bytes 7-8 are not a layout pointer, so
`$D9C3` copies 16 garbage bytes, `$D9D4`/`$DA0B` then select bogus banks
(31, 1, 23) and the game resets.  Installing bank dispatchers alone cannot fix
this: the **config record itself must be native**, including:

- bytes 7-8 layout pointer in bank 3, 9-10 scroll pointer, 11-12 block table,
  13-14 prize records, 15-16 object records, 19 music, 22 palette;
- a native 64-byte layout in bank 3, native block/prize/object tables;
- screen IDs resolvable through the native bank-0 tables.

Bank 3 has only 178 free bytes and banks 0-3 have no free 240-byte pages, so
the 12 stages cannot all be stored in native form without replacing classic
content.  The viable architecture is now a **RAM-resident loader/screen
runtime** (page 3 has a 69-byte free run, page 6 a 156-byte run but it overlaps
our actor state) installed at boot, with the fixed bank holding only small
trampolines.  That is the next implementation step; the current cartridge is
not playable.

## Native repack breakthrough (two-image path)

The two-image architecture was accepted.  A native repack experiment replaced
the area-0 layout row and the eight referenced screen pages with authored
1-1 terrain using the verified metatiles (0x93 empty, 0xD3 solid, 0xC0
platform); config spawn/start screen were adjusted.  `tools/native_repack.py`
holds the reproducible packer.

Real PAL run (`bakery_native.nes`, same private base ROM):

- title and menu unchanged; gameplay reached (`$40`=4) at frame 700;
- the player moved 24 -> 126 with RIGHT, jumped (Y 208 -> 188 -> 147),
  landed on the authored floor at Y=208, and the camera scrolled 0 -> 2;
- the original cartridge under the same input stops at X=58 on its own wall,
  confirming the controller replay is valid;
- the authored run then stalls at X=126 even when a single screen is repeated
  eight times, so the blocker is not the next screen page.

The stall is a native scroll/level-width condition, not a crash: `$40` stays 4,
area 0, bank 5.  Candidate bytes to compare against a working restaurant run
are config `$74` flags, `$02FC/$02FD`, the 64-byte scroll table at `$7D`, and
the camera variables `$13/$14`.  This is the next concrete task before area 1
(1-2) can be packed.

## X=126 root-cause trace (continued)

Frame captures were added to the local harness (32-bit XRGB8888).  The original
cartridge renders the restaurant correctly; the repacked bakery renders the
authored terrain with original tiles, crates and enemies, so the native
pipeline is live.

The player's screen X is copied every frame from `$0314` at `$A8DC`
(`lda $0314,x; sta $C0,x`).  The world position is `$0320:$0314`; the scroll
correction at `$EFAC` subtracts the 16-bit delta `$9F/$A0` from it, which is
why `$C0` stays at 126 while the level scrolls.  This is **not** a forced RAM
clamp.  With a flat authored floor the camera still stops at 0/2 and the
player then falls at the 128-pixel boundary (`gs` 7 -> 8), so the native
screen/scroll metadata still disagrees with the authored page layout.

A first hypothesis — a 240-byte page holding two 8x15 halves — was tested and
rejected: it leaves the game in state 2, not gameplay.  The next step is to
instrument the native screen/column readers (`$CA31/$CB91`) and compare the
metatile addresses and camera variables frame by frame against the working
restaurant, then make `native_repack.py` emit exactly that addressing.

## Screen-reader trace at the boundary

Instrumented `$CA31/$CA3D/$CA81/$CA84/$CB91` for the original and the repacked
bakery at the same player position (`$C0=0x7E`, `$314=0x80`, layout `$9E6A`,
page `$86B0`).  Both resolve the same screen/page; the bakery page returns
`0x93` (empty) for the rendered cells, while the original returns `0x2B/0x27`
(solid).  The camera only nudges to 1-2 pixels and then stops.

Conclusion: the player is at the **right boundary of a native room**.  In this
engine the first area is a room-sized screen; walking right ends at the wall.
Progression is through native doors/exits/vertical routes, not by continuous
right-scrolling.  The packer therefore has to emit the native **door/exit
records** (and room links) from the authored `D`/`C` markers; screen pages and
layout alone are not enough.  This also explains why the earlier "X=126 clamp"
looked like a scroll bug: it is the room edge.

Next: find the native door/exit check (the cell-trigger code that reads the
metatile at the player's feet), trace it on the restaurant, and encode the
authored door cells into the native object/event stream.  Only then can 1-1
progress to 1-2.

Additional experiments at the boundary: pressing B (box pickup/throw), A
(jump), and rewriting the 64-byte `$7D` scroll table to `0x80` all leave the
camera at 2 px and the player at the room edge.  The config/layout are not the
limiter; the native level needs its **room transition records**.  The packer
currently reuses the restaurant object/prize streams (config bytes 13-16), so
the original door/exit sits at a restaurant coordinate, not at the authored
exit.  Encoding native object streams (including the door) from the authored
markers is the next concrete task.

## External knowledge (CadEditor / TAS)

CadEditor's `Settings_ChipAndDale2-All.cs` gives the native records that were
being rediscovered:

- screens: `0x210 + id*240`, linear 16x15 (256 slots);
- blocks: `0xC010`, 0x440 per set;
- level 1-1: objects at `0xE401`, count 12 (3-byte records); 1-2 at `0xE426`,
  count 15; 1-3 at `0xE454`, count 8; 1-boss at `0xE471`, count 1;
- stars/prizes: 1-1 at `0xE75C`, count 53 (2-byte records);
- object ID 33 is the last object of 1-1, 1-2 and 1-3 at the last layout cell:
  a strong candidate for the native exit/door; 1-boss ends with ID 63;
- layout 1-1 at `0xDE7A` (8x8), scroll array at layout+538.

The object format is the one implemented by `tools/native_stage_records.py`.
The 1-player TAS by Tegron & feos (TASVideos #6418, BizHawk 2.10, USA ROM)
is downloaded locally as a route reference; it is NTSC, so it cannot be
replayed frame-for-frame on PAL, but its room route and object usage are
readable.

Immediate next step: generate the 1-1 object stream with ID 33 at the final
cell instead of inheriting the restaurant stream, and derive the layout cell
width from the object coordinates (the 126/128 boundary is a cell edge).

## Controller replay of the authored horizontal prefix

The pinned PAL core reached Bakery S02 at frame 908 and S03 at frame 1084
using RIGHT and two A presses. The temporary S03 exit reached the native stage
completion routine at frame 1132, and the Cellar S01 spawn appeared at frame
1161. Disabling the exit, holding RIGHT without jumping, and leaving movement
idle each kept the route on step 0. Removing the second screen's above-floor
obstacles let the walking-only camera advance from column 35 to 43. Removing
the third screen's corresponding obstacles moved its camera entry to frame
1036.

The verified lookup treats zero as a blank cell. For nonzero IDs, `$CA5B`
and `$CA5C` load X and decrement it before indexing the bank-0 pointer
tables. IDs 5 through 8 resolve to bank-0 addresses `$85C0`, `$86B0`,
`$87A0` and `$8890`. These agree with the first four pages used by the
private repack.

In the repacker at `7e9d170`, the raw blueprint provides `rows`. The
compiled bundle derives its `markers` from those rows. The raw marker
lookup raised `StopIteration` on the checked-in Bakery. Supplying the
derived marker in a scratch caller exposed a hard-coded initial foot Y of
240. Reading the marker's row gives the verified initial foot Y of 208.
The same repack scrolled through S03 with the short jump replay. The camera
kept moving to column 54 while the player remained near screen X=126.
Using a three-cell scroll table stopped the camera at column 48 and let the
player reach X=214 by frame 1160. The earlier conclusion that a door is
necessary to cross this horizontal area is superseded by this replay.

```bash
python tools/pal_authored_transition.py "$PAL_ROM" "$NESTOPIA_CORE" \
  design/blueprints/1-1-bakery.json design/blueprints/1-2-cellar.json \
  --bakery-prefix
```

The replay uses empty object and prize streams, a temporary X-coordinate
exit, and only the four authored screens covered above. Its second Bakery
screen uses the banked tile reader. Other screens use a direct private
overlay. Hazard, door, checkpoint, and full-level progression tests remain
open.

## Two-segment Bakery geometry into Cellar S01

`pal_bakery_segments.py` opens the nine authored Bakery main screens on the
pinned PAL core. It installs the eight-screen horizontal row, a separate
native row for S09 and a separate row for Cellar S01. The first boundary has
a temporary guarded coordinate hook. The last Bakery screen uses the native
object with decimal ID 33 (`$21`), encoded from the authored X marker. Both
Bakery rows and the Cellar entry resolve their original music cues from the
local cartridge using the checked-in stock profile.

```bash
python tools/pal_bakery_segments.py "$PAL_ROM" "$NESTOPIA_CORE" \
  design/blueprints/1-1-bakery.json design/blueprints/1-2-cellar.json
```

In the default replay the hazard cells are empty pits. The controller jumps
the authored gaps and reaches S08 at frame 1717. The temporary boundary
advances the native step at frame 1765, S09 spawns at 1794, and the native
exit advances the step at 1927. The Cellar S01 spawn appears at 1956. The
route stays on the first row without the boundary hook and stays on S09
with an empty object stream or with object `$33`. Suppressing the gap jumps
causes a fall at frame 1169 followed by a camera reset, with the route still
on its first step.

`--diagnostic-hazard-tile 0xa7` uses neutral supporting ground for the same
geometry and exit checks. Steam behavior, bonus rooms, checkpoints, and
other Bakery object and prize records remain outside these replays.

## All authored geometry in native pages

`pal_native_geometry.py` allocates the 121 authored screens from all 12
blueprints to native IDs 14–134 in banks 0–1. It keeps IDs 1–13 available
to the original intro and uses 34 of the 72 row slots found in nine disjoint
layout and scroll table pairs in bank 3. It reads every written page and row
back. The original source ROM stays immutable.

```bash
python tools/pal_native_geometry.py "$PAL_ROM" design/blueprints/*.json \
  --diagnostic-pits --core "$NESTOPIA_CORE"
```

Independent runs on the pinned PAL Nestopia core reach the expected start
cell and spawn position for all 34 rows at frame 691 or 692. Six title and
story frame hashes agree with the original. Blanking one allocated entry
page per geometry bank changes its rendering at frames 700 and 719 in
Bakery row 0 and Express row 1.

The probe selects one row at a time through the guarded PAL config selector.
These 34 geometry rows are separate from the inherited campaign dispatcher's
46 segments. The probe uses one verified tileset, empty object and prize
streams, and empty pits as the explicit diagnostic replacement for hazard cells.
Continuous routing, gameplay hazards and actors require separate runtime tests.

## Authored geometry with all 46 campaign configs installed

The private integration links the inherited campaign segment order to the 34
installed native layout rows. Each config contains its original-format
layout and scroll pointers, authored or diagnostic spawn, and verified stock
music command. The stock PAL reader uses the pages in banks 0–1. The installer
uses the native active tick and leaves the custom screen hook, actor tables,
dialogue and font disabled. Object and prize streams are empty.

```bash
python tools/pal_campaign_geometry_image.py "$PAL_ROM" design/blueprints/*.json \
  --diagnostic-pits --core "$NESTOPIA_CORE" --probe-slots $(seq 0 45)
```

The replay boots slot 0 normally. For other probes it uses an in-memory copy
of the same installed image and temporarily selects the corresponding slot
through the production selector arithmetic. All 46 slots reached their
expected camera position and spawn at frame 692 with the expected layout
pointer, scroll pointer and stock music command. The six intro checkpoints
matched the stock cartridge. These direct starts exercise the installed
config table. They leave continuous progression and conditional gameplay
triggers unverified. An optional `--out` writes only the private base image
before the probe substitutions.
