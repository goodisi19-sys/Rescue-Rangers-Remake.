# Golden Passage campaign authoring format

Create one UTF-8 JSON file per stage in `design/blueprints/`. The Night Bakery is the reference. The format is compatible with existing version 1 blueprints.

| Field | Contract |
|---|---|
| `schema`, `kind`, `status` | `1`, `semantic_level_blueprint`, `design_only` |
| `stage`, `exitTo` | Positive zone and stage numbers joined by a hyphen, for example `1-2`. Set `exitTo` to JSON null only at the campaign finale. |
| `dimensions` | Width 16 and height 15 in metatiles per screen. |
| `legend` | Map from terrain and marker characters to readable descriptions. |
| `screens` | Screen IDs are unique three-character ASCII strings within the level. Each screen has a role and exactly 15 rows of 16 characters. |
| `links` | Directed edges with `from`, `to`, `type` and `direction`. Main route edges use `main`. Secret branches use `optional` and a `return` to the main route. |
| `assignments` | Optional object containing `music` (symbolic cue ID) `events` (screen ID to symbolic scene or boss event ID), and `objects` (screen ID to a list of `{x,y,id}` entries that name specific marker variants). |
| Other fields | Design commentary for contributors. Tools only compile the fields listed above. |

| Terrain | Collision contract |
|---|---|
| `.` | Empty |
| `#` | Solid |
| `=` | Platform |
| `~` | Hazard |

Markers reserve a cell with empty terrain underneath. Use `P` for spawn, `X` for exit, `b` for a box, `e` for an enemy position, `*` for a collectible, `D` for a door, `C` for a checkpoint and `!` for a stage-specific event. Exactly one screen contains `P` with role `entry` and one contains `X` with role `exit`. A `bonus` screen must be reachable and have a return route. Main edges must reach every required screen without passing through a bonus. Object assignments refer to existing markers and use zero-based metatile coordinates. Their IDs are symbolic, so collaborators can name enemies, collectibles, checkpoints and secrets before the corresponding engine binding is verified. Defined engine object numbers, collision behavior and events require separate PAL verification.

## Build and validate

```bash
python tools/compile_campaign.py design/blueprints/*.json --out build/campaign
```

Use `--allow-incomplete` for a connected route whose final edge points to a pending stage. The catalog records that unresolved target. Cycles, duplicate stages and disconnected files are errors in both modes. Compilation verifies the geometry and marker round trip and preserves intra-level routes in the catalog.

The default records reuse GPB1. It stores a five-byte header followed by seven bytes per directory entry and then screen payloads. Each payload contains 240 row-major terrain codes, a marker count, and two bytes per marker for linear cell position and kind. The marker index order is `PXbe*DC!`. Directory offsets are little-endian and relative to the payload area. See `tools/pack_authoring_bank.py` for the encoder and decoder.

Occupied PRG banks 8 through 14 are written as separate 16 KiB files filled with `FF` beyond their contents. Records are contiguous and never straddle a bank boundary. `catalog.json` indexes `<stage>/authoring` with mapper bank, byte offset, CPU address in the `$8000–$BFFF` window, size and per-bank hash. The allocator keeps classic banks 0 through 7 and fixed bank 15 outside the allocation.

An optional `--bindings` JSON file maps each used terrain character to a `metatile` byte and a `collision` label (`empty`, `solid`, `platform` or `hazard`). This adds an independent 240-byte row-major `<stage>/<screen>` record. The profile must come from local verification of the target metatile set. Keep proprietary data local.

Use `--native-screen-ids path/to/profile.json` to pack the layout and scroll records alongside the authoring data. The local profile maps each compiled stage ID to all its logical screen IDs and their configured native screen bytes (integers from 1 through 255). Each `<stage>/layout/<index>` record contains the 64-byte layout table followed by the 64-byte scroll table. The stage catalog's `nativeLayout.rows` lists each record and its logical screen slots as `[x, y, localPrizeOrdinal]`. Its `nativeLayout.transitions` lists explicit dispatcher edges as `[source, target, action]` for row boundaries, events, bonus doors and returns. The stage's existing `exitTo` field identifies its successor. A runtime adapter must still load the records and execute the transitions.

The 16x15 grid, object and prize position conventions, and stage metadata build on the CadEditor v4.8 format notes and the project's existing PAL diagnostics. GPB1 remains project authoring data. The stage catalog and symbolic objects, scripts, music and links still need runtime engine adapters. The optional bound terrain records can be exercised with the local bank-read diagnostic in PR #8.

[CadEditor format notes](https://github.com/spiiin/CadEditor/blob/v4.8/CadEditor/settings_chip_and_dale_2/cad2_level_format.txt)
