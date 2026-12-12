# 4-2 Assembly line — original PAL metatile art pilot

Ownership: `expansion/nes-art-4-6`, candidate recipes only; **not** release-ready native campaign data. All graphic patterns are *indices* into the unmodified user-owned original Europe PAL ROM's stock stage-1 CHR and metatile table. No original tile bytes, extracted graphics, music, ROM, screenshot, savestate, or patch file are in this repository. No new PRG/CHR/WRAM reservations.

## New artwork

`tools/pal_assembly_line_stock_art.py` composes 10 stage-local layouts (S01–S09, B01) from the authored original 4-2 blueprint. Each has a separate composition of original industrial gantries, columns, grilles, couplings, control housings, pipe runs and drums. It introduces a steel/amber palette in **private diagnostic ROM memory only**. Existing solid `#`, floor, one-way `=`, hazards, entry/exit, and game objects retain source blueprint positions. Conveyor belts, presses and moving platforms are intentionally **static visuals** here: behavior remains the owners' mechanism adapter and runtime integration work.

`compile_stock_stage` in `pal_scrapyard_stock_art.py` shares stage-local metatile composing code between 4-1 and 4-2. This does **not** implement a new engine, bank allocator or stage dispatcher. All metatile IDs are subject to validation under the *release stage's* actual CHR and collision configuration.

## Reproduction (private source only)

```sh
python tools/verify_pal_assembly_line_stock_art.py --rom /absolute/private/original-Europe-PAL.nes --core ../core/nestopia_libretro.so
python tools/verify_pal_scrapyard_stock_art.py --rom /absolute/private/original-Europe-PAL.nes --core ../core/nestopia_libretro.so
```

The 4-2 verifier loads all ten rooms **separately** in the pinned real PAL Nestopia core, applies identical normal START/RIGHT/A control schedules, and requires identical gameplay RAM tuples for 300 sampled frames from frame 700 in each decorated versus neutral room. Importantly, the neutral comparison preserves *exact* collision codes from the composed page, including bottom-row `0xD8`, rather than the older all-`0xD3` test baseline. It also checks for distinct rendered video checkpoints, and guards against cartridge mutation except the 16-byte diagnostic palette slot. It does **not** establish continuous navigation, actual moving mechanisms, native pickups, enemies or an end-to-end boss run.

## Integration needs

Coordinator/runtime: approve 4-2 stage configuration, source CHR bank and metatile collision table; expose native row/screen slot mapping and camera boundaries. Bosses/mechanisms: connect native presses/conveyor speed/direction after choosing compatible geometry; stock actors: select objects and sprite bank under verified native CHR compatibility. No global memory allocation is proposed by this art source.
