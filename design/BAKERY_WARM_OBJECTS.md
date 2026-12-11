# Warm Bakery with native objects — two-screen integration pilot

Exact Europe ROM SHA-256 317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da; pinned Nestopia revision 42058b8d0dd3f1cad84dce3ada9cc42724b57e69. Archive SHA256SUMS checked. Tested source blob 90370e9e3570a64c522c363ab8767fd4deab74ee matches repository tools/bakery_warm_objects.py exactly.

The owner's warm palette requirement is applied in a separate S01/S02 pilot. Both native prize subpalettes are unchanged; decorative palettes 2/3 are brown, ochre, cream. New art uses 119 unique 8x8 tiles for both rooms, 45 decorative metatiles plus the three fixed terrain IDs. All 21 stock prize tiles referenced by F0–FF and all prize metatile indices/attributes preserved bit-for-bit. Allocation leaves 86 of the 205 slots above index 31 available. No full-campaign CHR proof: private page 27 borrowed, original ROM left untouched. In particular palette and tile preservation for other original rooms is not claimed.

Original authored S01/S02 terrain unchanged. Actual b markers encode prize type4; e markers encode object39. S01 crate at (5,12), S02 crates (2,12),(8,12),(13,12), enemies (7,9),(5,12). * markers intentionally unbound pending actual collectible semantics. Art uses normal wall art at 93, so pickup's restored cell matches surrounding wall. Each independent room boots normally into gameplay.

Real PAL evidence:
- S01 900-frame run: x24 at frame720, x74 at788 (before pickup), x112 at810 and x150 at829 with held-object diagnostic byte 0347=12; B at830..834; x152 at845, 0347=0. Captured original crate above head and visibly flying right. Controller RIGHT at750..829, B also790..805, B only830..834.
- S02 900-frame run: two native animated enemies and three floor crates visible. Player moves and encounters enemies, HUD hearts decrease. Exact enemy hit/defeat and every individual crate are not separately verified.
- Combined S01/S02 private image builds with four native crate records and two enemy records, but a 1100-frame controller attempt stalls at x126 with camera0 in active gameplay; not claimed as a successful two-screen traversal. The Codex route/scroll integration must be reconciled, rather than replacing it with this standalone test layout.
- This is a new two-room proof of integration, not replacement of all ten v4 room compositions. Remaining art needs more variation and larger thematic features; no background animation or custom mechanism implemented yet.

Reproduce: import build from tools/bakery_warm_objects.py, pass local source bytes and parsed design/blueprints/1-1-bakery.json. Use names=('S01',) or ('S02',) for independent tests, or default pair for scratch combined image. Use only a private core/ROM environment. No ROM, screenshots or extracted graphics committed.
