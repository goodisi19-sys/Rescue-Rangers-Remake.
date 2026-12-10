# Dialogue runtime integration

Host pipeline verified by CI 48596055443; no NES renderer yet.

Build: `python tools/build_campaign_dialogue.py localization/golden_passage_ru.json localization/font_ru_uppercase_8x8.json build/dialogue --stage-order build/campaign/catalog.json` (use actual compiled catalog path).

CHR: 40 original monochrome tiles, 16 bytes each, plane 0 bitmap and plane 1 zero. First tile must match verified runtime placement. Do not overwrite stock CHR or assume spare tiles. Restore mapper/PPU state on exit.

Scene payload: one byte row count, then repeated one byte row length followed by tile indices. Event table: count byte followed by eight-byte records: stage index (255 intro), offset LE16, length LE16, required flags, set flags, scene index. Offsets are relative to dialogue payload, not CPU addresses. Bank crossing must be handled or forbidden by allocator. Flag mapping is exported in dialogue.json; do not hardcode bit numbers.

Invoke only from verified expansion gameplay events; check stage, required flags and seen bitset. Commit flags and seen state only on successful scene completion. Persist state separately from classic campaign. Boss defeat flags must originate from actual gameplay. Pause/resume and restore input, PPU and mapper state. Keep original soundtrack and effects unchanged.

Acceptance: real PAL emulator replay shows intro, rescue after Mepps, and finale after Fat Cat; negative controls suppress premature/repeated scenes; classic campaign regression unchanged. Host tests do not establish runtime correctness.
