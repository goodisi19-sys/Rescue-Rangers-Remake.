# Bakery route v2 — distinct platform artwork

Separate optional pass on the redesigned ten-room blueprint. No new terrain, prize positions or enemy placements. Use tools/bakery_platform_art.py decorate() on the route-v2 variant. Original game untouched; this is a private diagnostic image, not a global CHR allocator.

Real tests: exact Europe SHA 317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da, pinned Nestopia revision 42058b8d0dd3f1cad84dce3ada9cc42724b57e69, archive checksums OK.

- Substituted each C1–C7 for all C0 cells on the populated eight-screen row, one independent 1850-frame run per ID, with identical sampled state/camera/position/held-object fields to C0.
- Dedicated isolated jump fixture: floor Y208, shelf at Y176, normal RIGHT frames750–764, RIGHT+A 765–791, then release. C0 reached minimum foot Y141 and landed X108/Y176. All seven C1–C7 variants matched all 950 sampled state/position frames exactly. This proves the sampled jump-through and landing behavior, not exhaustive collision equivalence.
- New artwork: shelf left/right caps and brackets, thicker worktop, metallic tray caps and central riveted tray. Replaces 94 platform cells in first eight screens. Allocates 18 additional unique CHR tiles, reuses active art tile bytes, protects all referenced existing tiles and F0–FF item metatile entries/attributes. Allocation derives from the private row only; other campaign stages not safe by implication.
- Final combined art runs, each 1850 frames, with/without real crates and enemies: sampled state/camera/position/held-object traces match prior warm route exactly. Camera7, X238 at end. All ten independent rooms reach gameplay at frame720 and render actual core captures.
- Visual QA: shelves/trays more differentiated, but walls and repeated small decor are still too monotonous. Need larger themed compositions, separate wall textures, animations and actual collectible/secret/exit tests. No new boss or custom mechanism integration. Do not claim whole level completion.

Local exact platform artwork compiled and tested using standalone ctypes harness. Repository shared-harness landing wrapper has not been independently executed. Reproduce in private environment:
`python tools/verify_bakery_platform_landing.py "$PAL_ROM" "$NESTOPIA_CORE" design/variants/bakery-route-v2.json`

Do not publish ROM or extracted assets. Preserve existing route and prior art for comparison; integrate through PR #22 only after verification.