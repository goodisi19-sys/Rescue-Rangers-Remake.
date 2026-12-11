# Bakery art v2 — ten authored screens

The original PAL art pilot has now been expanded from S01–S03 to all S01–S09 and B01. This is a private visual prototype on Codex's 4681c23 geometry, not yet a campaign release.

## Actual authored graphics

- Explicit per-room compositions; window, sign, bread shelves, oven, cabinet, vents, flour sack and door motifs. Three backdrop styles and connected ceiling trim, pipes, supporting legs and wainscoting. Pits rendered black on the verified empty ID.
- 61 unique 16x16 metatiles (including three fixed collision IDs), 166 unique 8x8 tiles. Art uses the existing 4 KiB experimental private CHR page 27. All original sprites remain unchanged.
- All ten maps maintain the exact # and = masks; ~ uses diagnostic empty pits; motifs are rejected if they intersect terrain. No ROM or extracted graphics committed.
- The local implementation's git blob SHA is 99f037f1aa4333beb40f13bb6e21b336c9383f81, matching the committed source exactly.

## Real PAL validation

Pinned Nestopia archive checksums verified. Exact Europe ROM SHA checked. Independent local runs of 1000 frames per room (neutral control and art, same controller) reached active gameplay at frame 720 in all ten. Eight rooms have identical samples of ten RAM fields from frame 700 onward. S04 first differs at 900; S05 first differs at 884, after a pit fall/restart. These differences are unresolved and not treated as passing collision regressions.

A continuous 1770-frame controller replay over S01–S08, with the same gap jumps as Codex, matched all ten observed RAM fields across all frames with and without the art, reaching camera cell 7. First 630 video-frame hashes also match. No new claim about complete Bakery gameplay or full campaign. The native object/prize streams are empty; S09 and B01 were independently booted, not reached via their actual exit/door. Steam, bonus routing, enemies, items and checkpoint logic remain for gameplay integration.

## Reproduction

```sh
python tools/verify_pal_bakery_art.py "$PAL_ROM" design/blueprints/1-1-bakery.json --core "$NESTOPIA_CORE"
python tools/verify_pal_bakery_art.py "$PAL_ROM" design/blueprints/1-1-bakery.json --room S04 --out /private/bakery-s04.nes
```

The real local run used an equivalent libretro harness. Independent execution of the committed shared-harness wrapper remains pending. Pillow is required. The contact sheet is local only.

## Open integration gates

Protect original cartridge and other campaign-stage graphics: CHR page 27 is occupied in the original ROM, not globally free. Allocate stage-specific pages and table/palette slots without collisions before integrating. Fix isolated pit restart differences, improve visual detail and replace prototype artwork with a final approved style. Do not copy entire stock rooms, enable unsafe CHR writes or merge into the mechanics branch blindly.
