# Native PAL stock actors: handoff to the NES runtime coordinator

**Scope:** data sidecar + record compiler + ROM validation + isolated real-PAL
rendering probes. No changes to engine/fixed.s, engine/campaign.s, blueprints,
bosses, shared PRG/CHR/WRAM allocator, or original proprietary assets.

The source is the privately held Europe PAL ROM with SHA256
`317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da`.
`pal_stage_bindings.json` maps all 12 new stages to **original** PAL
area configs and their native object IDs. An ID is accepted only when the exact
source area's native object stream contains it. Sprite-bank metadata comes from
byte 1 of the original 25-byte area config, palette pointer from bytes 22–23.
This does not reconstruct individual metasprite or AI tables; original routines
are reused as-is once the runtime owner loads the compatible banks.

| New stages | Stock source area | Original sprite-bank config byte | Tested stock native IDs |
| --- | --- | ---: | --- |
| 1-1, 1-2 | 1-1 | 0 | 25,27 |
| 2-1 | 2-1 | 2 | 2A,28,29 |
| 2-2, 6-1 | 6-1 | 6 | 33,38 |
| 3-1, 3-2 | 3-1 | 3 | 2C,39,3C |
| 4-1, 4-2 | 4-1 | 4 | 30,31 |
| 5-1 | 5-1 | 5 | 2D,2E,2F |
| 5-2, 6-2 | 9-1 | 8 | 37,16 |

IDs in this table are **hexadecimal**. The actor at decimal 37 (=0x25) is
the original fork-wielding enemy, NOT a crate; decimal 33 (=0x21) is a native
exit, excluded from every enemy pool. IDs 0x32 and 0x3A were removed: isolated
PAL frames did not distinguish those spawns from no-object controls.
These are not assertions about their original gameplay roles.

## Reproducible checks

Set PAL_ROM to the private cartridge path; never commit or upload the ROM.

    PAL_ROM=/private/Europe.nes python -m unittest discover -s tools -p test_stock_actor_bindings.py -v
    python tools/verify_pal_stock_actors.py /private/Europe.nes ../core/nestopia_libretro.so
    python tools/verify_pal_stock_banks.py /private/Europe.nes ../core/nestopia_libretro.so
    python tools/verify_pal_native_prizes.py /private/Europe.nes ../core/nestopia_libretro.so
    python tools/verify_pal_stock_prize_interactions.py /private/Europe.nes ../core/nestopia_libretro.so

Measured from the pinned real PAL core on the private cartridge:
- 17 distinct selected native IDs, seven source areas / sprite-bank configs,
  each renders a nonempty differential from a no-object control during state 4
  (no full animation/hit/kill proof).
- Real input on the stock restaurant proves original 0x25/0x27 visual differences.
- Native prize types **4 and 5 both use the genuine stock lift/carry/throw**
  path in independent controlled PAL replays. Native type 6 and 7 blocks
  disappear after B interaction but do not enter the sampled carry state.
  Native type 9 is pass-through (cell cleared without B); exact award type
  remains unknown. See tools/verify_pal_stock_prize_interactions.py (15 boots).
- Stock prize type 9 is present in source streams. The existing eight-screen
  sewer diagnostic gets native collection cue 0x22 with authored crate/type-9
  records, but **the exact collectible category is NOT established**.
- R/R, nuts, extra lives, bolts, tennis balls, powered throws, and box
  protection retain their stock-engine implementations. Their *type bindings*
  and all item interactions on authored screens still need distinct tests.

## Contract for runtime and art

Runtime owner provides a slot map: screen name to
`(layout_x, layout_y, scroll_ordinal)`. The sidecar assigns an original
actor ID to each e-marker, two type-4 crates then one type-5 crate in
blueprint order at b-markers, and **opt-in** candidate type 9 at *-markers,
using the existing native stream encoder:

    from stock_actor_bindings import PROFILE, blueprint_for_stage, bind_stage
    import json
    bindings = json.loads(PROFILE.read_text(encoding="utf-8"))
    rows = bind_stage("1-1", blueprint_for_stage("1-1"), slots, bindings,
                      private_original_rom, allow_candidate_bonus=True)
    # rows["objects"], rows["prizes"] are records; no addresses allocated.
    # rows["required_sprite_bank"], ["required_palette_offset"] are hints.

The caller must validate/render the matched original sprite bank and palette
as part of the actual stage config. Never retain the bakery sprite bank when
using actors from a different bank. Multiple enemy kinds per screen share one
verified source bank; this avoids speculative CHR mixing. Maintain the native
metatile F0–FF definitions and 21 required prize CHR tile IDs before placing
crates; preserve stock cleared-cell collision behavior. Current 12-stage
record compilation yields 103 original enemy positions, 84 type-4 crates,
35 type-5 crates, and 93 **candidate** type-9 placements (opt-in only).
Those counts are *not* an approved playable density or proof of awards.

**Outstanding:** exact enemy AI/speed/attacks and combat; real authored
12-stage spawn/scroll/CHR integration; item-category discovery (R/R, nuts,
lives, bolts/tennis balls) and prize pickup proof; changing stock config sprite
bank without affecting art/hero; stage exit/boss events remain the other
branches' responsibility. A frame hash difference in a diagnostic is not an
ordinary full game playthrough. No proprietary resources or screenshots are
stored in Git.
