# CODEX_HANDOFF_PROMPT — finish the Russian dialogue integration on the PAL engine

Repository: `https://github.com/goodisi19-sys/Rescue-Rangers-Remake.` (the trailing dot is part of the name)
Branch: `expansion/deepseek-native-engine`
Last code commit: `661e1d9` (this document is committed on top; use `git log -1`)
Pull request: https://github.com/goodisi19-sys/Rescue-Rangers-Remake./pull/15
Integration target: `expansion/original-nes` (stacked on PR #14). Do not merge other branches or rewrite history.

## Current state

The branch already contains a working native engine and a Russian dialogue
runtime; both are synthetically verified on the local 6502/MMC1 simulator.
**No real PAL playthrough and no real dialogue display is claimed.** The exact
Europe PAL cartridge is not available in this workspace. Your job is to finish
the real-hardware integration without redoing the existing work.

Implemented and tested (do not rewrite):

1. **Engine** — `engine/campaign.s`, `engine/actors.s`, `engine/fixed.s`,
   `engine/dialogue.s`; build with `tools/build_engine.py` (bank 13 code +
   fixed stubs at `$FEC0`).
2. **Campaign** — `tools/engine_pack.py` (46 segments, configs banks 14/12,
   screens 8-10, layouts bank 11, actors, dialogue at `$B000-$B80F`).
3. **Actors/bosses** — `tools/actor_pack.py`, `design/actors/campaign_actors.json`,
   9 mechanisms, 4 bosses, boss exit trigger kind 4.
4. **Dialogue** — host compiler from PR #18 (unchanged):
   `tools/compile_dialogue_font.py`, `tools/encode_campaign_dialogue.py`,
   `tools/pack_dialogue_events.py`, `tools/build_campaign_dialogue.py`,
   `localization/*.json`; new glue: `tools/dialogue_assets.py`,
   `tools/dialogue_story.py`, `design/dialogue_story.json`,
   `tools/campaign_memory.py`.
5. **Runtime dialogue** — `engine/dialogue.s`: dispatch boot/stage/boss,
   one-shot seen bits, story flags, paged Cyrillic rendering, controller
   A/START with debounce, pause via `fx_tick`, palette/CHR/PPU restore.
6. **Installer** — `tools/native_campaign_build.py`: exact ROM SHA validation,
   guarded hook bytes, config split, font into CHR bank 15.
7. **Tests** — `tools/test_native_engine.py`, `test_actors.py`,
   `test_dialogue.py`, `sim_engine.py`, `sim_actors.py`, `sim_dialogue.py`,
   `test_nes_cpu.py`, dialogue host tests. CI `rom-tools.yml`.

## Memory map (authoritative)

See `tools/campaign_memory.py`. Bank 13: tables `$8000-$9C00`, code
`$A000-$AFFF`, dialogue payload `$B000-$B5FF`, events `$B600-$B6FF`, story
`$B700-$B7FF`, boss flags `$B800-$B80F`. Configs bank 14/12 `$B000-$BFFF`.
Screens banks 8-10. Layouts bank 11. Font CHR bank 15, tiles 0-39. Actor RAM
`$0680-$06BF`; dialogue RAM `$06C0-$06FF`.

## Integration steps that remain (in order)

1. **Verify the fixed-stub window.** The stubs now start at `$FEC0` (previously
   proven `$FEF0`). Check the exact cartridge has `$FF` from `$FEC0` to
   `$FFF9`; if not, move `FIXED_BASE` and re-verify all hooks.
2. **Trace the native readers.** Use `tools/trace_pal_dispatch.py` on the exact
   cartridge to find the PRG-bank selection for `config[7..10]` (layout/scroll),
   `config[13..16]` (prizes/objects) and the screen reads. Add two hooks in the
   `fx_tick` style and wire `eng_screen_page`/`eng_screen_slot`; the known
   screen sites are `$CA81` (3 bytes) and `$CB91` (17 bytes), digests in
   `tools/probe_runtime_screen.py`.
3. **Dialogue CHR.** Confirm CHR bank 15 is free for the font or choose another
   bank (`campaign_memory.FONT_CHR_BANK`, `DLG_CHR_WRITE`, `DLG_CHR_RESTORE`).
   The runtime writes the restore value as a build constant; the real game's
   CHR shadow must be determined. Keep the font in one 8 KiB CHR bank; do not
   overwrite stock tiles.
4. **PPU timing.** Wrap the VRAM/palette writes in vblank (or force rendering
   off) on real hardware; verify palette read/save, PPU mask restore and that
   NMI/scroll do not redraw the text rows or scroll the screen while paused.
   `dlg_render_page` currently writes with rendering disabled and restores
   `$2001` to `$18`.
5. **Event sources.** Stage entry uses `$73`/stage table; boss victory uses the
   actor exit latch `$0680+13`. Confirm both are driven by real gameplay, not
   test RAM writes. Check `zipper_rescue` after Mepps and `finale` after Fat Cat
   with the authored flags (`mepps_defeated`, `zipper_free`, `fatcat_defeated`).
6. **Saves.** Seen bits and story flags are session state. Add them to the
   user's save namespace (separate from the classic campaign) and reload them
   before the first dialogue dispatch. Never commit save data.
7. **Android/adapter.** The dialogue adapter contract is: apply `S_RECTS`,
   `S_FORCE_X/Y`, forward native object hits via `S_INPUT_HIT`, expose
   `S_HIT`/`S_EXIT`/`S_BOSS_*` and pause gameplay while `dlg_update` returns
   carry set. Keep stock graphics, physics, music and effects; no new
   compositions and no sound-driver changes.
8. **Real verification.** On the pinned PAL Nestopia build and the exact
   cartridge: intro, bakery/cellar entries, Mepps rescue (Zipper freed), Fat
   Cat defeat, finale; negative controls (premature finale, repeated scene) must
   suppress; classic campaign regression must remain unchanged.

## Build and test

```bash
cd tools
python3 campaign_memory.py self-test
python3 dialogue_story.py self-test
python3 dialogue_assets.py self-test
python3 sim_dialogue.py
python3 test_dialogue.py
python3 sim_engine.py
python3 sim_actors.py
python3 test_native_engine.py
python3 test_actors.py
python3 test_nes_cpu.py
python3 native_campaign_build.py self-test
```

Private install (local ROM and profiles stay outside the repository):

```bash
python3 native_campaign_build.py install /path/to/local.nes \
  --bindings /path/to/local-bindings.json \
  --native-ids /path/to/local-native-ids.json \
  --out /path/to/private-expansion.nes
```

## Known limitations

- No real PAL execution of the dialogue (CHR placement, vblank, palette, NMI).
- No traced native layout/screen/object readers yet; see
  `design/NATIVE_ENGINE.md` and `design/ACTORS_AND_BOSSES.md`.
- Dialogue state/RAM `$06C0-$06FF` is guarded by a magic word but not proven
  free on the exact ROM; verify and relocate through `campaign_memory.py` if
  necessary.
- `mole_defeated` is bound to 2-2 while the authored catalogue says 2-1; the
  override is exported as `story.stageOverrides`.
- The finale requires `fatcat_defeated` and `zipper_free`; it is suppressed
  otherwise, by design.

## Rules

- Never commit the ROM, extracted assets, keys or private builds.
- Do not modify other developers' branches; do not merge PRs yourself.
- Preserve the original campaign: area != 0 keeps `$DA46` and the untouched
  tick; keep stock music/effects.
- Do not repeat the assembler, CPU simulator, packer, actor runtime, dialogue
  dispatcher/renderer or installer; extend them.
- Update `design/DEEPSEEK_HANDOFF.md` and post a `DEVELOPMENT_UPDATE` in PR #1
  when you finish a step.
