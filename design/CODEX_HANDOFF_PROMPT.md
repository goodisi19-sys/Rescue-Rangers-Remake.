# CODEX HANDOFF — native two-image campaign

Repository: https://github.com/goodisi19-sys/Rescue-Rangers-Remake
Branch: `expansion/deepseek-native-engine`, HEAD `d98026e`, PR #15.
Exact PAL ROM (private, never commit): `Chip 'n Dale - Rescue Rangers 2
(Europe).nes`, 262160 bytes, SHA-256 `317343b3…`.
Pinned core: libretro Nestopia `42058b8d0dd3f1cad84dce3ada9cc42724b57e69`.

## Accepted architecture

Two images in the Android APK:

1. the original cartridge, byte-identical;
2. a private "Golden Passage" cartridge whose native level data (banks 0-3)
   is rebuilt for the 12 authored levels.

Classic saves and the expansion saves are separate. No ROM, extracted art or
signing key is committed.

## Real test result

`tools/native_repack.py` replaces area 0's layout row and eight screen pages
with authored 1-1 terrain (metatiles 0x93 empty, 0xD3 solid, 0xC0 platform) and
adjusts the native config spawn/start screen. On the exact PAL ROM the result
(`bakery_native.nes`) boots, the title is unchanged and gameplay starts at
frame 700. The player moves 24 -> 126 with RIGHT, jumps (Y 208 -> 188 -> 147),
lands on the authored floor and the camera scrolls 0 -> 2. The original
cartridge under the same input stops at X=58 on its own wall, so the replay is
valid.

Remaining blocker at this point: the authored run stalls at **X=126** even when
one screen is repeated eight times.  New trace: `$A8DC` copies `$0314` to the
player's screen X every frame; the world position is `$0320:$0314`, and
`$EFAC` subtracts the scroll delta `$9F/$A0`, so X=126 is a screen position,
not a RAM clamp.  The camera still stops at 0/2 and the player falls at the
128-pixel boundary, so the native screen/scroll metadata disagrees with the
authored page.  A 240-byte page as two 8x15 halves was tested and rejected
(game stays in state 2).  Next: instrument `$CA31/$CB91` and compare metatile
addresses/camera against the restaurant, then emit exactly that addressing.

## What is already implemented

- engine, actors (9 mechanisms, 4 bosses), dialogue, fixed stubs at
  `$FEDF-$FFDF` (248/257 bytes), synthetic suites green;
- 12 authored levels, audit, visual themes, stock music mapping;
- dialogue runtime and story flags;
- installer and private cartridge builder;
- `tools/native_repack.py` — first native data packer (area 0 only).

## Remaining tasks, in order

1. Fix the X=126 scroll/level-width stall; verify walking through all eight
   authored screens and the native transition to area 1.
2. Extend `native_repack.py` to area 1 (wine cellar) and verify the 1-1 -> 1-2
   transition with controller input.
3. Generalise the packer to all native areas and authored levels. Space:
   banks 0-3 have no free 240-byte pages, so the packer must overwrite the
   original level data; measure the budget (121 authored screens need 29 KiB).
   If needed, relocate confirmed tables to expanded banks only where the
   native reader can be redirected without new code.
4. Wire objects/prizes/boss records in the native format (the existing actor
   tables are a design source, not native records).
5. Wire the 14 dialogue scenes into the native flow without touching the
   original CHR/graphics; the dialogue runtime already exists in the custom
   engine and must be adapted to the two-image build.
6. Use stock music bytes only (already mapped by `tools/stock_music.py`).
7. Full controller playthrough of all 12 levels on the exact PAL ROM.
8. Android APK with both images, separate saves, touch and gamepad.

## Commands

```bash
cd tools
python3 native_repack.py /path/game.nes ../design/blueprints/1-1-bakery.json --out /path/bakery_native.nes
python3 nes_core_smoke.py /path/nestopia_libretro.so --rom /path/bakery_native.nes --frames 900
python3 test_native_engine.py
```

Private local paths from the last run: ROM `/root/private-rr2/game.nes`, core
`/root/private-rr2/nestopia-src/libretro/nestopia_libretro.so`.

## Rules

- Never commit the ROM, extracted assets, keys or private images.
- Do not modify other branches or merge PRs.
- Preserve the classic cartridge and stock graphics/physics/music/effects.
- No new levels or compositions beyond the existing 12 and stock cues.
- Update `DEVELOPMENT_STATUS.md`, `design/REAL_ROM_TRACE.md`, this file and
  post `DEVELOPMENT_UPDATE` in PR #1.
