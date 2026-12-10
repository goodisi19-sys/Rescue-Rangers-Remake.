# Follow-up review of DeepSeek native engine (PR #15)

Reviewed HEAD 174d337, code ca02c07. CI run 48580862878 passed all four jobs,
including the assembler, 6502/MMC1 tests, full synthetic segment routing,
native-engine checks and guarded installer. This is not a real playthrough.

## Stock-only music integration
The user's final choice is original Rescue Rangers 2 music only. This branch
automatically resolves the approved audio/pal_stock_profile.json with
pal_campaign_data.build_stage_music from the exact PAL ROM in private install.
Every segment inherits its owning stage's verified original music byte.
No numeric override on the private CLI; ROM-free build may use a complete
synthetic numeric table. Missing cue or source area fails closed.
Locally inspected exact Europe ROM SHA-256
317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da:
original areas 1-1..9-1 have music config bytes 03,04,05,0B,07,06,08,09,0C.
No music sequence or ROM uploaded. Host regression covers 46 segment config
bytes, stage table metadata, private installation placement, invalid profiles.
Bonus rooms currently inherit stage music; actual bonus, boss and scene
commands need native event verification. Do not integrate rejected audition
tracks. Actual music playback with the new dispatcher not verified.

## Important native integration gates found on inspection
- Current screen page table is capped at 0x200 bytes (64 segments);
  the installer also rejects config data larger than 0x1000 (128 segments).
  Do not advertise 255 usable segments until all packer, selector and
  installer limits are consistent. Current 46 fit. Screen capacity 192
  unique pages is separate from route capacity.
- Original PAL mapper routine at $C2C5 was inspected locally: its actual
  implementation preserves X/Y and uses five unrolled serial writes, with
  bank shadow and lock. Synthetic bank_select_native clobbers Y. fx_tick
  holds the previous bank in Y, so the synthetic model is not equivalent
  here; current scenario calls it from bank 0, and immediately transitions.
  Add nonzero-bank no-trigger and interrupt-path tests, plus preserve the
  original tick's calling convention before running on the actual cart.
- Final KIND_FINISH is currently unconditional on last segment and restarts
  through reset vector. Replace with explicit authored exit/boss-clear
  trigger and real finale; do not claim finale complete.
- Current packer sets both CHR bank config bytes to zero and uses an empty
  object/prize stream. Preserve actual verified stage graphics/palette and
  connect native readers before claiming usable levels with enemies.
- Area zero is also a native classic route; separate untouched classic
  cartridge remains mandatory. Other-area fallback alone is not proof of
  preserving the classic campaign within the modified cartridge.
- Trace real bank reads on the exact PAL ROM (locally available to ChatGPT);
  validate layout/scroll, object/prize streams and both screen readers.
  Full real controller-driven Bakery-to-Cellar remains first gameplay gate.
  Do not substitute frame matching or simulated trigger coordinates for it.

No change to DeepSeek's branch. This follow-up is stacked on PR #15. Integrate
after review and preserve the more recent stock-only decision from
expansion/original-nes. No main merge.
