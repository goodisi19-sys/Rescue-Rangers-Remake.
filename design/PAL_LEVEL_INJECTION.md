# Native PAL level injection: 12 authored levels without rewriting mechanics

Branch: `research/native-capcom-engine`.  Tools: `tools/pal_campaign.py`,
`tools/pal_engine.py`, `tools/verify_pal_experimental_level.py`.

## Result in one paragraph

The 12 authored blueprints compile into **34 native rows / 121 native screens**
and are installed into the *stock* cartridge data areas.  The stock state
machine, loader, screen reader, collision routines and completion routine run
unchanged: the build changes **0 executable bytes** and only the stage table,
25-byte configs, layout/scroll rows and screen pages.  The exact Europe PAL
image boots the campaign, reaches active gameplay at frame 650, spawns the
authored entry cell, walks, jumps and scrolls through the authored screens;
title/story frames remain identical to the classic cartridge.  The classic
cartridge itself is never modified: the expansion is a separate personal
cartridge built locally from the user's ROM and is never committed.

## Why no new engine is needed

The original stage table has 51 slots and the campaign needs 34.  The stock
dispatcher already advances `$73` one slot at a time and reloads the next
25-byte config, so the 34 rows are simply written into slots 0-33 in route
order.  Slots 34-50 point at the last config so that no stock data can be
loaded accidentally.  The last row carries the stock final flags `$E5`.

Only four stock data areas are touched:

| Area | Size | Contents |
| --- | --- | --- |
| stage table, `$DA46` | 102 bytes | 51 config pointers |
| config bank 2, `$B9B5` | 34 x 25 bytes | native configs |
| bank 3 layout rows | 34 x 16 bytes | one 8-byte layout row + one 8-byte scroll row per segment |
| stock screen pages | 121 x 240 bytes | IDs 14-134 in banks 0-1 |
| shared `$FF` byte | 1 byte | empty object and prize streams (`$BF2E`) |

The installer records every changed file span and verifies that no changed byte
lies outside those spans (`_check_spans_are_data`), so a code-byte change is a
hard build error.  Screen IDs 1-13 stay reserved for the intro; the 121
authored pages replace stock *level* pages that the campaign no longer uses.

## Capacity arithmetic

* 12 blueprints -> 121 screens -> IDs 14..134, exactly the safe stock pages in
  banks 0-1 (checked by `_assign_screen_ids`; a 122nd screen fails closed).
* 34 rows fit in 72 available native layout rows
  (9 disjoint 64-byte layout/scroll pairs x 8 rows).
* 34 configs x 25 bytes fit in the stock config window `$B9B5-$BEB0`.
* Object/prize streams are empty for the first increment; the readers and
  record format are exposed by `pal_engine.py` and the shared `$BF2E`
  terminator means an empty stream costs one byte.

## Commands

```bash
# inspect / extract / lossless repack (private ROM, private output)
python3 tools/pal_engine.py inspect /private/game.nes
python3 tools/pal_engine.py extract /private/game.nes /private/levels.json
python3 tools/pal_engine.py roundtrip /private/game.nes

# one authored row into the stock 1-1 slot (experimental)
python3 tools/pal_campaign.py experiment /private/game.nes \
    design/experimental/x1-flat.json --screens 8 \
    --out /private/flat.nes

# the 12-level campaign into the stock cartridge data
python3 tools/pal_campaign.py campaign /private/game.nes \
    design/blueprints/*.json --out /private/campaign.nes

# real PAL acceptance (controller only, no RAM writes)
python3 tools/verify_pal_experimental_level.py \
    --rom /private/game.nes --image /private/campaign.nes \
    --manifest /private/campaign.json \
    --core /private/nestopia_libretro.so --frames 1800

# ROM-free regression
PYTHONPATH=tools python3 -m unittest tools.test_pal_engine tools.test_pal_campaign
```

`pal_campaign.py` writes a `.json` manifest next to the image with segments,
screen IDs, changed spans and hashes.  The verifier refuses an image whose
SHA-256 does not match the manifest.

## Verified real-PAL evidence

Exact Europe PAL, pinned Nestopia, 50.00698 fps, controller only:

| Build | Output SHA-256 (private) | Result |
| --- | --- | --- |
| 3-screen 1-1 experiment | `b034317234c5a7bdb7ad0c45171e6d867765c2d8d7c3539811a78f697f209859` | gameplay at 650, camera up to 6, jump observed, **native step transition to 1**, title unchanged |
| 12-level campaign | `39d1d63267904da70fece072da05b09ed62ef762eb1e27b407bbd31ccd0f7757` | 34 segments / 121 screens, gameplay at 650, authored row walked to camera 7, **step 0 -> 1 at frame 1782**, second config spawn at 1811 |

The campaign build reports `code_bytes_changed: 0`.  Frames are kept privately;
only hashes and RAM/controller observations are reported.  This is not a full
12-level playthrough: the first native transition is verified; the remaining
levels need authored object/prize placement, reachable alcove design and
boss/ending work.

## Segment chaining

The stock completion routine `$D5D7` advances `$73` when the terminal actor is
used.  The stock 1-1 terminal record is `(126, 42, 33)` and the stock terminal
screen carries the door metatiles `$D6-$D8`.  Real-PAL experiments isolated the
requirement:

* the type-33 record alone on flat authored geometry does **not** advance;
* a floor-level door stamp at rows 11-12 does **not** advance;
* a reachable door alcove (door row 10, solid support rows 11-12 at the right
  edge) plus the type-33 record **does** advance the step.

`install_campaign` stamps that alcove on the terminal screen of every segment
and writes a per-segment type-33 record to the unused stock stream area
(`$A3F1`).  Two independent real-PAL proofs:

* the 3-screen experimental row advances `$73` to 1 (camera up to 6, jump
  observed, title unchanged);
* the full campaign walks the authored 1-1 row from camera 0 to 7, advances
  `$73` to 1 at frame 1782 and loads the second authored config (stage 1-1 row
  1, spawn 24,208) at frame 1811.  `tools/verify_pal_campaign_route.py` is the
  reproducible acceptance.

The remaining work is content, not engine: authored object/prize placement,
per-theme block sets/palettes, boss/ending flag semantics and a full
12-level playthrough.

## Constraints kept

* no ROM, CHR, extracted tiles, screenshots or private builds in the
  repository or CI;
* classic cartridge untouched; expansion is a separate local cartridge;
* no alternative engine, no per-level 6502, no Android work, no art pass;
* all new tests are synthetic and ROM-free.
