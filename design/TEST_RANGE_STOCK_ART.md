# 5-1 Test range — PAL stock-metatile art diagnostic

Worker: `expansion/nes-art-4-6`. This is a **stage-specific visual recipe**, not a new game engine or release bank binding. `tools/pal_test_range_stock_art.py` creates distinct scenes S01–S09 and B01 from original metatile indices in the **privately owned exact Europe PAL ROM**, using the original 1-1 loader only for isolated per-screen verification. Backgrounds use laboratory grille panels, gantries, copper pipes, warning machinery, large cog silhouettes and a cold blue / alert yellow palette. S08 is the prospective Robo-cat arena; boss logic, animation, vulnerability and encounter completion are **not** included.

## Check

```sh
python tools/verify_pal_test_range_stock_art.py --rom /absolute/private/original-Europe-PAL.nes --core ../core/nestopia_libretro.so
python tools/verify_pal_assembly_line_stock_art.py --rom /absolute/private/original-Europe-PAL.nes --core ../core/nestopia_libretro.so
python tools/verify_pal_scrapyard_stock_art.py --rom /absolute/private/original-Europe-PAL.nes --core ../core/nestopia_libretro.so
```

The 5-1 verifier uses the existing collision-equivalent neutral screen comparator: all `#`, `=` and `~` metatile values—including lower-floor D8—are identical in neutral and decorated pages. For each of ten independent real Nestopia PAL room loads the verifier compares frames 700–999 of native RAM game state under identical controller input and demands different real video checkpoints. This does **not** prove scroll transitions, active electric barriers, Robo-cat battle, stock enemies or ordinary full-stage traversal. No original ROM, graphics, audio, generated cartridge, saved PAL frames, or other proprietary bytes enter GitHub.

## Native integration dependencies

Runtime/coordinator must confirm compatible stage configuration, scene-to-native-screen records, camera boundaries, collision classes and approved CHR provenance. Bosses/mechanisms worker owns the actual electric traps and Robo-cat actor/hit bridge; stock actors worker owns sprite bank-compatible original enemy population. No arbitrary PRG/CHR/WRAM allocation is made by this recipe. The existing 5-1 blueprint's topology and collision-marker rows are preserved.
