# Exact PAL placement correction

Source verified locally: Europe ROM SHA-256 317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da. The stock fixed bank has one contiguous 257-byte FF run at $FEDF-$FFDF inclusive; $FEC0-$FEDE and $FFE0 onward contain original bytes. Previous allocation at $FEC0 was invalid.

The relocated fixed stubs use the exact verified interval (exclusive end $FFE0). Reduced redundant selector arithmetic, bank switches and duplicated screen-hook epilogue. Screen lookup also rejects nonzero native areas. Synthetic route, screen fallback, bank restoration, assembler and installer tests remain mandatory. Real rendering and interrupt behavior still need pinned-core gameplay tests.

The proposed font region in original 8 KiB CHR bank 15 contains graphics (185 zero bytes of the first 640, not a free region). Installer now rejects occupied CHR targets instead of overwriting them; synthetic fixture uses explicitly blank CHR and tests rejection of occupied data. This is a protective gate, not a solution to font allocation. Blank bytes alone do not prove a region is unused. Investigate actual native CHR bank/tile use or a verified expanded mapper arrangement before enabling the font on the real cartridge.

The branch is based on DeepSeek 1d920ce and is isolated from audio PRs #17/#19. Their changes still need review and integration. No ROM, extracted graphics or private APK uploaded. No real campaign playthrough claimed.
