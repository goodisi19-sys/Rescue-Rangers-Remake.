# CODEX_HANDOFF_PROMPT

Repository: `https://github.com/goodisi19-sys/Rescue-Rangers-Remake.` (the trailing dot is part of the name)
Working branch: `expansion/deepseek-native-engine`
Last code commit at handoff: `65035ca` (this document is committed on top of it; use `git log -1` on the branch for the current head)
Pull request: https://github.com/goodisi19-sys/Rescue-Rangers-Remake./pull/15
Stacked on: PR #14 (`expansion/codex-native-playthrough`), which is stacked on #12/#11/#10. Base of this PR: `expansion/original-nes`.

## Goal

Execute the twelve-stage Golden Passage expansion campaign on the **original
Chip 'n Dale 2 PAL (Europe) engine**. No replacement platformer, no port, no
per-level 6502 code: campaign data is compiled, the existing engine loads it,
and a table-driven dispatcher advances stages, segments, doors, checkpoints,
boss segments and the campaign finish.

## What is already implemented (do not redo)

1. **6502 toolchain** — `tools/asm6502.py`: two-pass assembler with labels,
   local labels, expressions, zero-page shrink, branch-range checks, plus a
   disassembler. `tools/nes_cpu.py`: documented 6502, MMC1 mapper, PPU
   register window, OAM DMA, controller, PRG RAM. 26 tests in
   `tools/test_nes_cpu.py`.
2. **Engine sources** — `engine/campaign.s` (bank 13: `eng_tick` trigger
   router, `eng_screen_page`, `eng_screen_slot`, `eng_stage_of`) and
   `engine/fixed.s` (fixed-bank stubs `fx_selector`, `fx_config_bank`,
   `fx_tick`). Built by `tools/build_engine.py` into bank 13 ($A000+) and
   fixed-bank padding `$FEF0-$FFF9`.
3. **Screen hook** — `fx_screen` in `engine/fixed.s` (with
   `fx_write_bank`) reproduces the verified `$CA81` contract: packed page read
   for engine slots, original read fallback for every other address, A/X=tile
   and Y/bank preserved.  Synthetic test covers both paths.  Installation is
   opt-in (`--enable-screen-hook`) and digest-guarded.
4. **Campaign packer** — `tools/engine_pack.py` linearises the campaign into 46
   segments (22 main-route visits plus 12 bonus rooms and their continuation
   segments), packs 32-byte native configs, native 8x8 layout rows, 240-byte
   screen pages and stage/trigger/screen tables. Pure data; no per-level code.
5. **Synthetic execution** — `tools/sim_engine.py` builds a mapper-1 cartridge
   whose driver reproduces the native `$C2C5` bank routine and `$D5D7`
   completion contract, then walks the entire campaign. Verified: main route
   22 segments / 0 bonus rooms; full route 46 segments / 12 bonus rooms;
   config flags, screen counts and per-segment screen checksums match.
6. **Installer** — `tools/native_campaign_build.py`: ROM-free `build`,
   guarded `install` (exact source SHA via `rom_patch.validate_rom`, exact
   original bytes at `$D8BD`, `$D907`, `$D9AD`, `$D9CF`, `$D17A`, 0xFF padding
   for fixed stubs), private output never committed.
7. **Docs** — `design/NATIVE_ENGINE.md` documents the ABI, bank map, data
   formats, hook sites, verification status and the remaining ROM-level steps.
8. **Authored markers and safe streams** — bonus doors come from `D` markers
   (entry, bonus exit, return spawn), checkpoints from `C` markers, and every
   config points object/prize streams at a single `0xFF` terminator so an
   expansion segment never inherits stage-1 enemies.
9. **Actors and bosses** — `engine/actors.s` and `tools/actor_pack.py` provide
   nine mechanisms, four boss phase machines, player/boss HP and
   invulnerability, AABB collisions, published rects/forces, ammo recovery and
   boss-exit trigger kind 4.  `tools/sim_actors.py` and `tools/test_actors.py`
   verify every mechanism and fight synthetically.  Native sprite/collision
   wiring is the remaining blocker (see `design/ACTORS_AND_BOSSES.md`).
10. **Shared route modules** — `tools/pal_segment_routes.py` and
   `tools/pal_segment_table.py` were cherry-picked from
   `expansion/chatgpt-development` (authorship preserved). A regression test
   checks the packed segments against their encoded edge table (34 edges, 24
   door/return, 12 bonus rooms).

## Files and purpose

| File | Purpose |
| --- | --- |
| `engine/campaign.s` | bank-13 engine routines (tick, screen page, slot, stage) |
| `engine/fixed.s` | fixed-bank stubs that survive MMC1 switches |
| `engine/sim_driver.s` | synthetic loader/tick driver used only by tests |
| `tools/asm6502.py` | 6502 assembler/disassembler |
| `tools/nes_cpu.py`, `tools/test_nes_cpu.py` | CPU/MMC1/bus simulator and tests |
| `tools/engine_pack.py` | campaign linearisation and table packing |
| `tools/build_engine.py` | assembles the engine and checks placement |
| `tools/sim_engine.py` | full-campaign synthetic execution |
| `tools/native_campaign_build.py` | ROM-free build + guarded private install |
| `tools/test_native_engine.py` | regression suite (7 tests) |
| `design/NATIVE_ENGINE.md` | architecture and remaining work |
| `.github/workflows/rom-tools.yml` | new CI steps for the toolchain |

## Building and testing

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

Private cartridge (requires the user's exact PAL ROM, local metatile profile
and native screen-id map; all stay outside the repository):

```bash
cd tools
python3 native_campaign_build.py install /path/to/local.nes \
    --bindings /path/to/local-bindings.json \
    --native-ids /path/to/local-native-ids.json \
    --out /path/to/private-expansion.nes
```

The installer refuses to write unless the source SHA-256, every hook's original
bytes and the fixed-bank padding all match.

## Final campaign pass

The twelve levels are audited (`tools/level_audit.py`, 12/12 clean), populated
with fair enemy/box placements, visually themed (`design/visual_themes.json`,
`tools/level_preview.py`), bound to verified stock music bytes
(`tools/stock_music.py`) and covered by the generated readiness matrix
(`design/LEVEL_READINESS.md`).  Exit scenes now play at level transitions.
The remaining work is the real PAL integration, playthroughs and APK; the final
prompt is `design/CODEX_HANDOFF_PROMPT.md`.

## Dialogue integration

Russian dialogue is implemented in `engine/dialogue.s` with payload/events/
story in bank 13, font CHR bank 15, shared memory validation in
`tools/campaign_memory.py` and synthetic verification in `tools/sim_dialogue.py`
and `tools/test_dialogue.py`.  The final PAL integration prompt is
`design/CODEX_HANDOFF_PROMPT.md`; read it before touching the dialogue.

## Known limitations / unfinished

The stock **layout, screen, object and prize readers select their own PRG
banks**; only the config selector and the active-tick call were traced before.
Therefore the packed campaign is present and internally consistent, but the
original engine cannot yet see layout rows in bank 10 or screen pages in banks
8-9. This is the single blocker for a real playthrough. Do not claim a playable
campaign until it is removed.

Actor/boss behaviour exists and is synthetically verified, but the native
sprite, collision and thrown-object hooks are not traced yet, so no real boss
fight is claimed.  Also unfinished: boss activation (stage flags exist, no consumer), the ending
sequence (the finish trigger restarts the console), checkpoints beyond
segment-level native respawn, music per segment (config byte 19 is packed),
Android integration of the dispatcher, and device verification.

## Concrete next actions

1. On the user's exact PAL cartridge, extend `tools/trace_pal_dispatch.py` to
   log every `$C2C5` call with caller PC, bank and the pointer in `$00/$01`
   while a level loads. Identify the sites that select banks for
   `config[7..10]` (layout/scroll), `config[13..16]` (prizes/objects) and the
   screen reads.
2. Add two fixed-bank hooks in the style of `fx_tick` (save bank, switch to
   engine bank, resolve, read, restore) plus banked resolvers for those
   pointers. The screen sites are already known: `$CA81` (3 bytes) and `$CB91`
   (17 bytes), with original-byte digests recorded in
   `tools/probe_runtime_screen.py`. Wire `eng_screen_page`/`eng_screen_slot`.
3. Wire the column reader at `$CB91` (17 bytes, digest in
   `probe_runtime_screen.py`) using the same page resolver.
4. Re-run `tools/pal_route_transition.py` and `tools/pal_authored_transition.py`
   against the private cartridge, then a controller-driven Bakery 1-1 prefix
   and a full segment with a real door.
5. Verify the original campaign on the same cartridge still matches the 17
   reference checkpoints.
6. Only then scale to all 46 segments and publish a real playthrough result.

## Rules

- Never commit the ROM, extracted assets, keys or private builds.
- Do not modify other developers' branches (`expansion/chatgpt-*`,
  `expansion/codex-*`); work in your own branch.
- Preserve original-campaign compatibility: area != 0 must keep using the
  original `$DA46` route table and the untouched tick.
- Do not use `NEXT_TASK` in PR #1; publish a `DEVELOPMENT_UPDATE` comment
  instead.
- Do not repeat the assembler, CPU simulator, packer, dispatcher or installer;
  extend them.
