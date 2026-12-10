# Active project: Original NES expansion (2026-12-10)

User approved retaining original graphics, music, animation, physics and original campaign, plus a separate new campaign, target 15–20 distinct moderately difficult levels. Android ARM64, offline, embedded licensed NES core, user-provided ROM import, integer-scale pixel graphics, optional CRT, configurable touch/gamepad and saves. No ROM distribution.

Previous HD work preserved on remake/visual-first at ea54dc560caa2ccc14db60cd1b616d35423ee74d; Godot files are historical, not the new game's runtime.

## Verified source
Europe ROM SHA256 317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da. NES 2.0, mapper 1 MMC1, 8 x 16 KiB PRG and 16 x 8 KiB CHR; PAL. Padding-like runs in PRG banks 2/3/6/7 are not certified free space.

## Current increment
Added tools/rom_patch.py: exact ROM validation, original-range digest and overlap guards, equal-length IPS construction and self-tests. Bank enlargement not yet supported; no new playable level yet. CadEditor supports all Chip & Dale 2 maps, object editor incomplete: https://github.com/spiiin/CadEditor. Detailed configs unavailable in this session; no assumptions about Europe ROM offsets verified.

## Next tasks
Verify level format via CadEditor configuration or local debugger/trace; identify map data, objects, stage dispatch and safe bank allocation. First acceptance: real new screen or alternate stage playable with original engine, then add a separate campaign route preserving original stages. Select a licensed NES core supporting PAL and MMC1, verify Android NDK build and license. Use actual emulation for correctness, not approximate tracer. Do not claim completion until original and new campaigns, ROM import, patch integrity, Android controls/saves and device performance are tested.

