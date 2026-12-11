# Bakery v4 — brighter environmental storytelling

All ten Bakery rooms compiled and rendered independently using the exact PAL ROM and pinned Nestopia (archive SHA checks passed). Source blob ec3999d72adb6da89b9939a09ae5cad2df0d6a96 matches the tested local source.

- 89 metatiles, 222 authored 8x8 tiles; richer palette, staggered masonry and ceiling trim, ducts, utensils, flour niches, tied solid flour bags, three-shelf bakery racks, plates. Solid carts and doors retained. Geometry and authored markers unchanged. Larger environmental compositions and foreground silhouette variety remain open.
- Added passable ID candidates 40–5F: all 32 independently matched the neutral 1050-frame three-screen controller trace. Sampled movement only, not universal collision proof.
- All ten rooms reached gameplay at frame 720. Seven matched the neutral trace after frame 700. S04 and S07 diverge at frame 900; S05 at 884 after falling. Full first-eight-screen controller trace 1770/1770 matches (camera 7), intro image hashes 630/630 match. No full playthrough or all-respawn proof.
- Background page 27 is borrowed for this diagnostic. Art consumes indices 32–253: 222/224 possible in that allocation, exceeding the earlier conservative 192-tile budget. No globally safe CHR allocation or proof of preservation of native item graphics. Preserve original cartridge and reserve stock item graphics before integration.
- Native prize format discovery: existing native_stage_records.py emits (x, y<<4 | type), but PAL tests with scratch bank-3 prize streams at file 0xFF3F showed low nibble selects vertical position, high nibble selects graphic/type. For a fixed X and high nibble 9, varying low nibble 2/3/4/8/9/10/11 changes Y. Holding low nibble at 9 and varying high nibble produces different stock metatiles (4/5 wooden boxes, 9 marked boxes). Candidate corrected encoding (x, type<<4 | y) needs dedicated tests and stock record classification. When applied to v4, prize graphics were corrupted because art overwrites shared background tiles/metatiles; do not enable these streams yet. No collectible pickup has been verified. This is a separate native gameplay issue, not permission to fake pickups.
- Independent room screenshots are actual core output; object/prize streams empty in displayed v4 contact sheet. No ROM, private screenshots, extracted assets or keys committed.

Reproduce with Pillow, private ROM and pinned core:
`python tools/verify_pal_bakery_art_v4.py "$PAL_ROM" design/blueprints/1-1-bakery.json --core "$NESTOPIA_CORE"`
Exact local compiler was tested; repository shared-harness wrapper not independently run. Maintain separate PR #22 until collision, graphics allocation, collectibles, and route integration are proven.
