# Bakery v6 — stock-PAL architectural accents (diagnostic)

Scope: `expansion/nes-art-1-3`, level 1-1 only. The v5 metatile art, CHR page, music, objects, collisions and authored route remain unchanged. `tools/pal_bakery_art_v6.py` adds **only background metatiles** to the existing v5 page recipe; it does not allocate PRG/CHR/WRAM globally. The diagnostic borrowing of CHR page 27 still needs coordinator/runtime approval for integration.

## What changed

- Four metatile variants built by referencing *unchanged* 8x8 original pattern bytes that the v5 packer already reserves for native objects or its first 32 basic patterns. The original patterns are read only from the user's privately supplied Europe PAL cartridge; no pattern bytes or commercial ROM are included in Git.
- Stock motifs: wood-grain accent, upper trim, inset masonry panel, cross-hatched upper vent/grille. Texture ID assignment is found from unused passable metatiles; current private build chooses `0x84`–`0x87`. These are **local diagnostic IDs**, not globally reserved IDs.
- Ten custom architectural placement maps (S01–S09 and B01). The background texture is permitted only on `.` and never overwrites an existing authored prop, terrain, marker, item, door, or trap. Upper trim is deliberately ceiling-high to avoid suggesting a jump-through support. Kitchen equipment and solid carts remain precisely the v5 originals.
- Inspections of actual Nestopia 256x240 gameplay frames found an original-tile fragment with lettering in the first draft; it was rejected and replaced by a letter-free wood pattern. A falsely walkable broad horizontal trim above ovens was also rejected and moved to the upper background.

## Verify (private)

```
python tools/verify_pal_bakery_art_v6.py \
  --rom /absolute/private/path/to/Europe.nes \
  --core ../core/nestopia_libretro.so
```

This test builds v5 and v6 from the *same* private ROM, compares all ten rooms under exactly the same 1000-frame controller trace, verifies the 1770-frame first-eight-screen native camera traversal, confirms the maximum camera index is seven, and asserts no replacement of stock reserved CHR or stock prize metatiles. It does not claim that scrolling transitions, mechanics, enemy streams, bonuses, or doors are complete. Existing v5 art-vs-unmodified controls retain single-frame post-pit differences on S04/S05/S07.

Frame captures were generated locally from pinned Nestopia with BGRX output at frame 790 for S01, S04, S08 and the unmodified original. **No original frame, screenshot, extracted asset, ROM, or savestate should be added to GitHub.** The screenshot can be supplied privately to the coordinator. Visual approval is still required: v6 improves native texture provenance but the backgrounds remain more repetitive than Capcom's original restaurant level.

## Integration request

Runtime worker must reconcile background nametable metatile IDs and page 27 ownership with the shared bank map. Actor worker supplies native object/CHR compatibility; do not bind actors to these foreground/background IDs. Coordinator must visually inspect private screenshots before marking art approved. The six-level art pass is *not* complete: the other five levels still use their earlier recipes or blueprint-only descriptions.
