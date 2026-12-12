# CHR budget and integration gate

The original PAL cartridge has 32 non-blank 4 KiB CHR pages; the measured
inventory in `design/PAL_MEMORY_SAFETY.md` says none is free. Page 27 is a
diagnostic donor only and must not be treated as a release allocation.

The handcrafted Bakery pack currently authors 25 distinct 8x8 patterns and 11
named 2x2 metatiles. This is an authoring result, not a claim that 26 tiles are
safe to install. A coordinator-approved campaign bank/CHR allocator must
reserve stock sprite, prize and font data before ROM integration. The pack
therefore records provenance and an explicit `unverified_global_allocation`
status instead of silently overwriting a native page.
