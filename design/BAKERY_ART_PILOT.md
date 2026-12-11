# Hand-authored Bakery visual pilot

Based on Codex integration 4681c23, independent of the DeepSeek donor-background branch. This is a private three-screen experiment, not a finished level or campaign build.

- Original 8-bit background motifs: night window, sign, bread display, oven, flour sack, brickwork and foreground surfaces. Pixel indices are authored in Python and compiled into real NES 2bpp tiles, with 4-color metatile attributes. 55 metatiles / 140 unique 8x8 tiles.
- Original PAL source is SHA-guarded and remains immutable. Background art uses a copied stock background page 15 as the starting point in page 27 of the PRIVATE probe, while retaining the original sprite bank. Page 27 is occupied in the original game and is NOT a free resource for the full campaign. A global allocation and stage-by-stage CHR verification are mandatory before integration.
- The three authored maps (1-1/S01–S03) keep their original terrain masks. No changes to native game code; the stage uses stock music 03. Objects and prizes intentionally empty. Steam, doors, checkpoints, all other screens, and actual full-route gameplay are out of scope.
- Local tests on the exact Europe ROM, pinned Nestopia revision 42058b8d0dd3f1cad84dce3ada9cc42724b57e69, archive checksums OK: each candidate ID 60–9F separately substituted for empty terrain in all three screens, 1050-frame controller trace identical to reference for all 64 IDs. IDs A0–BF did NOT pass and are not used. These are sampled movement equivalence tests, not exhaustive collision-class proofs.
- Combined art vs neutral geometry: all 1450 samples of ten RAM fields (game state, area, step, camera X/Y, player X/foot Y, player position low/high, music latch) match; controller scrolls across the three pages and jumps. The first 630 video frames match byte-for-byte. Captures at 720/900/930/1110 are actual PAL emulator output. No full audio-frame comparison or end-to-end stage test is claimed.
- The equivalent standalone local builder produced byte-identical diagnostic ROM SHA256 a78afa56f1412cdac256adf3feaaf46ebe687e09c0619a575045b6594753f6f3. The repository implementation is an equivalent transcription; independent repository execution still pending.

Reproduce with Pillow installed:
```sh
python tools/pal_bakery_art.py "$PAL_ROM" design/blueprints/1-1-bakery.json --out /private/bakery-art-preview.nes
```

Visual work remaining: richer set dressing, larger recognizable composition, less repetitive wall, distinct platform silhouettes, all remaining authored screens, actual native object placements and a CHR allocator that preserves all other expansion-stage resources. Do not copy entire stock rooms, use arbitrary stock block IDs as passable background, or conflate a rendered preview with a playable release. Do not commit the ROM, extracted original art, generated cartridge or private signing material.
