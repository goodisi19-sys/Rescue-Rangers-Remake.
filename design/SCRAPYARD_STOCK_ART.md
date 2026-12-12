# 4-1 Scrapyard — original PAL metatile art pilot

Ownership: `expansion/nes-art-4-6`. Base: `f902fa6bdd7118e74bc320138ba554307c7f1318`.

`tools/pal_scrapyard_stock_art.py` generates **ten distinct, stage-local diagnostic screens** from the existing 4-1 blueprint. It reuses original *indices* from the exact Europe PAL source (`CHR page 15`, stock block/metatile table at ROM `0xC010`), including gantries, beams, worn metal, grilles, large cog silhouettes and pipes. Screens include nine main rooms and bonus `B01`. Background design uses stock non-solid IDs `0x40..0x9F` (except `0x93`) in the verified **first-stage diagnostic** and the stock solid/platform codes `0xD3/0xD8`, `0xC0`. No new tile pixels, extracted stock graphics, PRG banks or WRAM allocations are embedded in Git.

The local diagnostic copies a newly selected 16-byte steel/bronze background palette into the original stage-1 palette slot **in memory only**. All changes to the playable original ROM are ephemeral and private; the only released source is the recipe. No original audio/graphics/ROM/savestate is included.

## Reproduction (user-owned PAL ROM and pinned Nestopia)

```sh
cd source
python tools/validate_blueprints.py
python tools/verify_pal_scrapyard_stock_art.py --rom /absolute/private/original-Europe-PAL.nes --core ../core/nestopia_libretro.so
```

The verifier boots the PAL ROM, loads each of the 10 screens *separately* through the original 1-1 loader, replays a start/right/jump controller schedule, compares 300 frames of gameplay RAM against a visually neutral screen with the **same palette**, and checks that visual checkpoints differ. This is a true Nestopia PAL video + controller test, **not** a new-campaign screen-to-screen traversal, successful enemy pickup, mechanics test, or boss proof. No ROM or screenshot is written by the verifier.

**For runtime integration:** bind this artwork with the coordinator-approved new stage configuration/CHR provenance; verify the stage-specific metatile collision table, sprite CHR compatibility, placement of item tiles, streaming between rooms and camera boundaries. The diagnostic uses the original stage-1 collision assumptions only. Room `S03` crane and `S06` carrier are static visuals until the bosses/mechanics worker's approved adapter is connected. `S09` exit/hatch is not a functioning story trigger in this diagnostic.

## 5-2 vertical interface

`design/art/5-2-clock-tower-vertical-plan.json` describes two **proposed** upward 8x8-native-column groups, with the checkpoint-safe boundary `S05→S06` and the separate dial bonus room. Existing 5-2 blueprint links deliberately remain horizontal pending runtime proof. Run `python tools/test_clock_tower_vertical_plan.py` for structural coverage. This does **not** prove hardware upward scrolling or jump reachability. Coordinator/NES-runtime must approve vertical camera and dispatcher behavior before converting any link.
