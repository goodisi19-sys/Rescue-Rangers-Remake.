# Dialogue runtime integration

Host pipeline verified by CI 48596055443; no NES renderer yet.

Build: `python tools/build_campaign_dialogue.py localization/golden_passage_ru.json localization/font_ru_uppercase_8x8.json build/dialogue --stage-order build/campaign/catalog.json` (use actual compiled catalog path).

CHR: 40 original monochrome tiles, 16 bytes each, plane 0 bitmap and plane 1 zero. First tile must match verified runtime placement. Do not overwrite stock CHR or assume spare tiles. Restore mapper/PPU state on exit.

Scene payload: one byte row count, then repeated one byte row length followed by tile indices. Event table: count byte followed by eight-byte records: stage index (255 intro), offset LE16, length LE16, required flags, set flags, scene index. Offsets are relative to dialogue payload, not CPU addresses. Bank crossing must be handled or forbidden by allocator. Flag mapping is exported in dialogue.json; do not hardcode bit numbers.

Invoke only from verified expansion gameplay events; check stage, required flags and seen bitset. Commit flags and seen state only on successful scene completion. Persist state separately from classic campaign. Boss defeat flags must originate from actual gameplay. Pause/resume and restore input, PPU and mapper state. Keep original soundtrack and effects unchanged.

Acceptance: real PAL emulator replay shows intro, rescue after Mepps, and finale after Fat Cat; negative controls suppress premature/repeated scenes; classic campaign regression unchanged. Host tests do not establish runtime correctness.

## Implemented native runtime (DeepSeek branch)

Status: IMPLEMENTED and synthetically VERIFIED; real PAL CHR/PPU integration is
still required.  Host pipeline unchanged.

### Shared memory map

`tools/campaign_memory.py` is the single allocation table and validator:

| Region | Bank | Range |
| --- | --- | --- |
| stage / triggers / screens / actors / rows / boss | 13 | `$8000-$9C00` |
| engine code | 13 | `$A000-$AFFF` |
| dialogue payload | 13 | `$B000-$B5FF` |
| dialogue events | 13 | `$B600-$B6FF` |
| dialogue story | 13 | `$B700-$B7FF` |
| dialogue boss flags | 13 | `$B800-$B80F` |
| configs (0-127 / 128-255) | 14 / 12 | `$B000-$BFFF` |
| screens | 8-10 | 192 pages |
| layouts | 11 | `$8000-$90FF` |
| font CHR | CHR 15 | tiles 0-39 (640 bytes) |
| actor state | volatile WRAM | `$6000-$603F` |
| dialogue state | volatile WRAM | `$6040-$607F` |

Overlaps, out-of-bank ranges and RAM collisions fail the build.  The dialogue
payload shares bank 13 with the code, so scene reads never switch PRG.

### 6502 handler (`engine/dialogue.s`)

* `dlg_update` is called from `fx_tick` before the actors.  While a scene is
  active it returns carry set and `fx_tick` skips the actors, the trigger check
  and the original tick, so gameplay is paused.  A/X/Y/P and the PRG bank are
  restored on the pause path.
* Dispatch is data-driven: boot scene, stage-entry scene, boss-victory scene.
  Boss victory is the rising edge of the actor exit latch (`S_EXIT`); the story
  flag for that stage is applied before dispatch.  Requirements are the event
  table masks; the seen bitset enforces one-shot scenes.
* Completion commits the `sets` mask and the seen bit, restores the palette,
  the CHR bank and the PPU mask.  Flags are never committed on an interrupted
  scene.
* Rendering: rendering is disabled, the font CHR bank is selected with five
  MMC1 writes, 256 nametable tiles at `$2100` are cleared with tile 0, up to
  four rows are written at `$2000 + (9 + line*2)*32 + 3`, palette entries 0/1
  of all four background palettes are saved/set to `$0F/$30` and restored.
* Input: NES controller read through `$4016`; A or START advances a page,
  release debounce and a 12-20 frame delay prevent repeats.  Scenes longer than
  four rows are paged.
* Zero page: the game's `$0E/$0F` screen pointer is used as the payload cursor
  and restored at the end of every call; no private zero-page bytes.

### Event bindings

`design/dialogue_story.json` maps every authored scene to `boot`, `stage` or
`boss`, with a stage and an optional story flag.  The bundle currently maps:

* `zipper_rescue` to the 3-2 boss victory; it requires `mepps_defeated` and
  sets `zipper_free` on completion.
* `finale` to the 6-2 boss victory; it requires `fatcat_defeated` and
  `zipper_free`.
* `mole_defeated` is bound to 2-2 while the authored catalogue still says 2-1;
  the override is exported in `dialogue.json` as `story.stageOverrides`.

### Verification (synthetic, no ROM)

`tools/sim_dialogue.py` runs the real engine bank on the 6502/MMC1 simulator:

* intro renders the Cyrillic tiles in VRAM and selects CHR bank 15;
* the 1-1 entry scene plays once and never repeats;
* the Mepps victory sets `mepps_defeated`, the rescue scene sets
  `zipper_free`;
* the finale starts only with `fatcat_defeated` and `zipper_free`;
* `fx_tick` pauses gameplay, keeps A/X/Y and the PRG bank and does not run the
  original tick;
* dialogue writes stay inside `$6040-$607F` and never touch actor state.

### Real PAL integration points (not verified)

1. Validate that CHR bank 15 is free or choose another bank through
   `campaign_memory.FONT_CHR_BANK` / `DLG_CHR_WRITE` / `DLG_CHR_RESTORE`.
2. Confirm the current CHR bank shadow so the restore value is correct; the
   runtime writes a build constant.
3. Add vblank synchronization around the VRAM/palette writes and verify the
   PPU mask bits replaced (`dlg_render_page` forces `$18`).
4. Confirm that the game's NMI does not redraw the text rows or scroll while
   paused.
5. Verify palette reads for save/restore on hardware and the font tile indices
   against the real pattern tables.
6. Run the opening intro, the Mepps rescue and the finale on the exact PAL
   cartridge with controller input; negative controls must suppress premature
   or repeated scenes.

## Level-exit scenes and pending transitions

Exit scenes (cellar, sewer, station, scrapyard, assembly, tower, airship) are
bound to trigger kind 3 and play at the transition out of their stage, not at
the stage entry.  `fx_tick` passes the native transition target to
`dlg_before_transition`; if a scene starts, the target is stored as pending and
gameplay pauses.  When the scene completes, `dlg_update` rewinds `$73` and
jumps to the native completion routine, so the next level loads exactly once.
If the scene requirements are not met the transition proceeds unchanged.
Boss scenes (Mole 2-1, Mepps 3-2, Robo-Cat 5-1, Fat Cat 6-2) remain trigger
kind 2 fired by the actor exit latch.
