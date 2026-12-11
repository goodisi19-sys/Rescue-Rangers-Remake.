# Native visual themes for the twelve stages

The native geometry pipeline now themes each stage with original PAL graphics
instead of the restaurant set.

## Method

- `design/native_visual_themes.json` maps every stage to a stock PAL area.
  The area supplies the background/sprite CHR banks, block table and palette.
- The engine collision IDs stay `0x93` (empty), `0xD3` (solid), `0xC0`
  (platform). For each block table, the four tile planes and palette bits of
  chosen stock blocks (`solid`, `platform`) are copied onto those IDs. This was
  verified on the exact PAL ROM: a themed 1-1 still stands, jumps and scrolls
  with the retargeted table because collision belongs to the engine block IDs.
- Empty authored cells use the stock theme's start screen as a **donor**:
  the most common top-row block becomes the sky/base, and sparse cells reuse
  the donor block at the same position. The result preserves original
  compositions (restaurant wall, kitchen, night city, pipes, tower panels)
  without a second background layer.
- Stock object/prize streams of the chosen area are kept, so the rooms show
  thematic enemies and crates. Music comes from the campaign's stock cue map.

## Stage mapping

| Stage | Stock area | Look |
| --- | --- | --- |
| 1-1 | 0 | green restaurant wall |
| 1-2 | 1 | blue kitchen tiles/plates |
| 2-1 | 3 | night city sky |
| 2-2 | 5 | green/blue pipes |
| 3-1 | 6 | dark blue/gold panels |
| 3-2 | 6 | dark blue/gold panels |
| 4-1 | 5 | pipes and machinery |
| 4-2 | 8 | dark tower panels |
| 5-1 | 8 | dark tower panels |
| 5-2 | 7 | blue/gold tower |
| 6-1 | 3 | night sky |
| 6-2 | 6 | dark reactor panels |

## Verification

Private one-level cartridges were built from the themed geometry and run in the
pinned PAL Nestopia. Screenshots were captured at frame 850 for all twelve
stages; contact sheet and PNGs are local (not committed) under
`/sdcard/Download/DSH-Go/rr2-visual/`. Gameplay state 4, movement, jump and
camera scroll were observed on 1-1 and 2-1.

## Remaining visual work

- Several zones still read as sparse textures (3-1/3-2/5-1/6-2); they need
  more composed decoration, not just donor sampling.
- Object streams are stock placements; authored marker placement and boss
  arenas need their own object/prize maps.
- Hazard cells are pits until a stock hazard block with verified damage is
  bound.
