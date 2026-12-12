# 1-1 Night Bakery art pack

Authoring assets for the PAL 1-1 campaign slot. This pack is deliberately
separate from engine/gameplay code: collision masks and native object bindings
are inputs, while the generated CHR/metatile data is an output.

The source artwork is original pixel art (not extracted commercial material).
Run `python tools/bakery_art_pack.py` to compile `source/pixels.json` into
`build/bakery.chr`, `build/metatiles.json`, and a contact-sheet PNG when Pillow
is available. The PAL slot/config contract is in `test/pal_1-1.json`.

For local acceptance use `PAL_ROM=/path/to/private/pal.nes
tools/run_bakery_acceptance.sh`. Captures belong in a local, untracked folder;
commercial ROMs and extracted stock resources must not be committed.

Headless full-map preview:
`python tools/render_level_map.py --blueprint design/blueprints/1-1-bakery.json --chr art/bakery/build/bakery.chr --palette art/bakery/build/palette.json --metatiles art/bakery/build/metatiles.json --out art/bakery/previews/1-1-full-map-preview.png`
