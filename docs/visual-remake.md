# Visual-first remake research

The previous forest scene and procedural character drawings are **not** the artistic basis of the remake. The previous branch remains an input/physics/CI reference only.

## Verified ROM
- User-supplied European iNES file, 262160 bytes.
- MMC1 mapper, PRG 128 KiB, CHR 128 KiB.
- SHA-256: `317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da`.
- A local diagnostic CPU/PPU trace reached the restaurant entry and captured five actual metasprite states for each playable character. The tracer is approximate, not a cycle-accurate emulator. No ROM file is included here.
- The importer reconstructs these ten frames directly from CHR bank 0, with observed OAM composition, flips and palette values. Each generated RGBA frame is compared to the independently captured reference hash.

## Reproduce
```sh
python3 tools/import_original.py "/path/to/your/Rescue Rangers 2.nes"
```
The imported images are source references for new HD artwork, not acceptable final artwork. Local generated resources are excluded from Git.

## First visual milestone
Use the restaurant scene, not a forest. Original entry contains repeating light-green wall motifs, a blue window, red and blue counters, giant white cup, sandwich, salt shaker and crates. Preserve original player silhouettes, hat, expressions, proportions, and readable animation poses. Draw new HD backgrounds, objects and character animation frames rather than using geometric stand-ins or only scaling the NES pixels.

The scene reference is from the first observed screen only. It is not a full level map or proof of original physics. Capturing full scrolling geometry, collision behavior, both character animation sets, enemy and boss state, and audio import remains open.

Do not publish another prototype APK as a visual milestone until original identity is visible, the artwork is integrated, and actual Android tests pass. The original source ROM and personal sound resources stay local. The runtime remains native Godot, not an emulator.

## Visual trial
New vector sprite atlas and restaurant room assets are integrated into restaurant.tscn. These are a first manual redraw, not final production-quality art. The extended shelf and sandwich stepping stone are adaptations for the trial; the enemy is not a verified original enemy. Full map/physics validation and original sound remain open.
