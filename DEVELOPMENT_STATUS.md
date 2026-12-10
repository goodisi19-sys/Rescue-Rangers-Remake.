# Active project: Original NES expansion (2026-12-10)

User approved retaining original graphics, music, animation, physics and original campaign, plus a separate new campaign, target 15–20 distinct moderately difficult levels. Android ARM64, offline, embedded licensed NES core, user-provided ROM import, integer-scale pixel graphics, optional CRT, configurable touch/gamepad and saves. No ROM distribution.

Previous HD work preserved on remake/visual-first at ea54dc560caa2ccc14db60cd1b616d35423ee74d; Godot files are historical, not the new game's runtime.

## Mandatory narrative and localization requirements (user approved)
- Limited narrative adjustments are allowed where they improve continuity: brief dialogue, connective scenes, clarification of motives and ordering of expansion events. Preserve the original campaign's key events, character personalities and meaning of the ending; document substantial deviations and their rationale.
- Follow design/CAMPAIGN_AND_RU.md: original ending remains intact; expansion continues the unresolved pursuit of Fat Cat in a coherent 15–20-level campaign. Every level needs a narrative purpose, distinctive gameplay, clue or consequence and logical transition. The proposed 15-level outline is provisional, pending NES feasibility and playability tests.
- Full Russian translation of classic and new campaigns, menus, cutscenes, dialogue, prompts, results, ending and Android interface is required. Russian pixel font and original character names; English optional. Extract and verify script tables, control codes, pointers and font before patching exact Europe ROM; keep ROM/assets local. Do not claim localization implemented until all scenes verified.

## Verified source
Europe ROM SHA256 317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da. NES 2.0, mapper 1 MMC1, 8 x 16 KiB PRG and 16 x 8 KiB CHR; PAL. Padding-like runs in PRG banks 2/3/6/7 are not certified free space.

## Current increment
Added tools/rom_patch.py: exact ROM validation, original-range digest and overlap guards, equal-length IPS construction and self-tests. Bank enlargement not yet supported; no new playable level yet. CadEditor supports all Chip & Dale 2 maps, object editor incomplete: https://github.com/spiiin/CadEditor. Retrieved the actual v4.8 format documentation and cross-checked first stage offsets against the supplied Europe ROM. Config table 0x1DA56 -> 0xB9C5, layout 0xDE7A, scroll 0xE0BA, blocks 0xC010, prizes 0xE75C, objects 0xE401, palette 0xF12E. First stage has 12 three-byte objects and 53 two-byte prize records. Entry row uses screen IDs 5,6,7,5,6,7,5,6. Added tools/restaurant_layout.py to inspect these verified structures and build an experimental IPS changing three layout cells only. Synthetic tests added to CI; the rearrangement is not yet verified playable and is not a new independent level. Source ROM remains untouched. Reference: https://github.com/spiiin/CadEditor/blob/v4.8/CadEditor/settings_chip_and_dale_2/cad2_level_format.txt.

## Screen decoding milestone
- Found row-major 16x15 metatile screens at 0x5D0, 0x6C0, 0x7B0 for IDs 5,6,7. Formula 0x120 + 240*id is restricted to these IDs, not generalized across banks. Block tile planes occupy four 256-byte arrays; palette attributes use two bits per block, low-first. Background CHR bank uses 4 KiB units.
- Independently compared decoded screen 5 to existing diagnostic capture: 98.4847% RGB pixels match; screen 6 compared against first 216 visible pixels of stitched diagnostic background: 95.2739% match. Remaining differences not exhaustively identified. Screen 7 is inferred from contiguous layout, not independently compared. These are diagnostic results, not full emulator validation.
- Added tools/restaurant_screens.py with local PPM preview and guarded IPS cell editing; synthetic tests exercise pixels and byte isolation. Original assets remain local. Editing shared screen IDs can alter multiple occurrences, so this is not yet a standalone expansion level.

## First experimental geometry design
- Added tools/restaurant_experiment.py: moves and raises a chair in screen 6 by one metatile each axis, keeping upper shelf, neighbouring table, code, CHR and original ROM untouched. Validates source and vacant wallpaper destination.
- Local check on exact Europe ROM: 18 altered cells, 116-byte IPS, patched SHA256 66882e2a466ba9025e44fa1a7210d380150c37aca05f79f188cd9407a0e6cb4b. Preview generated locally from original CHR. Shared screen means all its occurrences are modified. Object/prize alignment and physical playability still unverified; this is a prototype screen, not an independent level.
- CI includes synthetic geometry, isolation and occupied-destination guards.
- Candidate core: libretro Nestopia (GPL-2.0-or-later core, LGPL-2.1-or-later nes_ntsc; PAL support documented). Candidate upstream revision 42058b8d0dd3f1cad84dce3ada9cc42724b57e69. Local download blocked by DNS; no actual emulation validation yet. Verify build and meet applicable source/license obligations before distribution. Reference: https://docs.libretro.com/library/nestopia/.

## Real core validation harness (host baseline verified)
- Added tools/nes_core_smoke.py, a minimal ctypes libretro frontend. Its original synthetic MMC1 cartridge reads controller A into CPU RAM. Checks PAL timing, actual video/audio callbacks, controller input, state serialization and restoration. Optional --rom argument runs a local cartridge without uploading it; this does not prove gameplay or completion.
- GitHub Actions now installs Ubuntu 24.04's packaged libretro-nestopia for the host smoke test. This is a separate host baseline, not a pinned upstream Android build. CI run 48544052035 verified the packaged host core: 128 video frames, 122880 audio samples, 50.0 FPS, 13265-byte serialized state, controller and state restoration assertions passed. Android job failed before compilation because sdkmanager was not on PATH. Fixed SDK path and Java 17 setup in eed37b6. Added a separate pinned host build on Ubuntu 22.04 with matching source and hashes in artifact at 8014e80; this is intended for local validation of user-owned ROM without sending it to CI. Both new build results remain pending.  No commercial ROM is used in CI.

## Next tasks
Verify the experimental IPS with a real PAL/MMC1 emulator; decode screen data and determine block collision, stage dispatch and safe bank allocation. Keep the original campaign separately selectable. First acceptance: real new screen or alternate stage playable with original engine, then add a separate campaign route preserving original stages. Select a licensed NES core supporting PAL and MMC1, verify Android NDK build and license. Use actual emulation for correctness, not approximate tracer. Do not claim completion until original and new campaigns, ROM import, patch integrity, Android controls/saves and device performance are tested.

