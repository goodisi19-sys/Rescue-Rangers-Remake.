# Native actor visual probe — Bakery S02

Read DeepSeek 1e6a4e7 (design/ENEMIES_AND_ANIMATION_PLAN.md, native_object_bindings.json). Its native object IDs are candidates, not verified semantics. In particular b=37 is incorrect.

Local real PAL test on exact SHA-256 317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da, pinned Nestopia revision 42058b8d0dd3f1cad84dce3ada9cc42724b57e69. Tested the same authored S02 in neutral and v4 art, independent boots; six runs of 900 frames. Use existing make_room from pal_bakery_art_v4.py. Empty prize stream stays at file FF3F. Scratch object stream FF40..FF43 is verified all FF before writing [07,2C,ID,FF]; config+15 points to FF40-4010. No other changes. START pulses 120..640, normal RIGHT/jump input from frame 750. Capture frames 720,760,820.

- Empty-stream controls show no enemy sprite.
- Decimal ID 37 ($25) visibly spawns a moving, animated fork-wielding enemy (different positions/poses across frames), NOT a throwable box. Do not bind b to 37.
- Decimal ID 39 ($27) visibly spawns a different moving enemy, sprite visible on both stock and v4 backgrounds. Damage, attacks and defeat still need tests.
- All six runs enter gameplay at frame 720 and remain gameplay at frame 899. This test does not prove a successful hit, pickup, or every authored spawn.
- The V4 art retains the original sprite bank so these two native actors display correctly, unlike the unresolved native prize/metatile conflicts. No new sprite animation engine needed for stock enemies.
- DSH's nine custom mechanisms compute state/rectangles/forces in synthetic tests, but the latest Codex geometry image deliberately has the custom actor tick off; see design/ACTORS_AND_BOSSES.md. Need native adapter and explicit screen/world coordinates (not just row-local x/y) before real mechanisms can be enabled. DSH's oven glow, blinking windows, water, gears etc. are a proposal, not completed animated PPU output.
- Prize format in DSH plan repeats the prior suspect nibble order (y<<4|type); see BAKERY_ART_V4.md. Do not use blanket prize type 1 or object 37 for boxes. Verify stock pickup/throwable IDs and reserve stock CHR/block art.
- Next: classify original object IDs and prize types on S02, prove pickups/hits, then integrate actual authored enemies and real boxes; separately test a small oven glow or steam animation with native NMI-safe rendering. No extracted assets, ROM or screenshots committed.

This is a private six-run local probe, not a fully playable room or finished level.