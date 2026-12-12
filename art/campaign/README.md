# Campaign art acceptance gallery

Each stage directory contains independent authoring pixels, a compiled 2bpp
CHR blob, metatile bindings, a 16-colour palette, a PAL config contract, a
four-screen preview layout, a full-map preview, and four individual screen
previews. The layouts are review-only and do not replace native collision or
object data. Every PNG here is a preliminary headless render, never a claimed
Nestopia screenshot.

Regenerate everything with:

```sh
python tools/generate_campaign_art.py
```

The generated resources are intentionally not ROM patches. Integration must
later allocate CHR banks and preserve each stage's native PAL configuration.

The former `tools/generate_campaign_art.py` output is retained only as a
deprecated batch scaffold. It is not the accepted artwork standard. The
accepted 1-1 work-in-progress is `art/bakery-handcrafted/`, whose explicit
multi-tile props are authored in `tools/bakery_handcrafted_pack.py` and use the
actual `design/blueprints/1-1-bakery.json` geometry.
