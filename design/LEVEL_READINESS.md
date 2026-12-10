# Level readiness matrix

Static and synthetic checks only; no real PAL playthrough is claimed.

| Level | Geometry | Visual | Objects | Reachability | Mechanisms | Boss | Story | Music | Completion | Real PAL |
|---|---|---|---|---|---|---|---|---|---|---|
| 1-1 | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_SYNTHETIC | N/A | PASS_SYNTHETIC | PASS_STATIC | PASS_SYNTHETIC | PENDING_REAL |
| 1-2 | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_SYNTHETIC | N/A | PASS_SYNTHETIC | PASS_STATIC | PASS_SYNTHETIC | PENDING_REAL |
| 2-1 | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_SYNTHETIC | PASS_SYNTHETIC | PASS_SYNTHETIC | PASS_STATIC | PASS_SYNTHETIC | PENDING_REAL |
| 2-2 | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_SYNTHETIC | N/A | PASS_SYNTHETIC | PASS_STATIC | PASS_SYNTHETIC | PENDING_REAL |
| 3-1 | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_SYNTHETIC | N/A | PASS_SYNTHETIC | PASS_STATIC | PASS_SYNTHETIC | PENDING_REAL |
| 3-2 | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_SYNTHETIC | PASS_SYNTHETIC | PASS_SYNTHETIC | PASS_STATIC | PASS_SYNTHETIC | PENDING_REAL |
| 4-1 | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_SYNTHETIC | N/A | PASS_SYNTHETIC | PASS_STATIC | PASS_SYNTHETIC | PENDING_REAL |
| 4-2 | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_SYNTHETIC | N/A | PASS_SYNTHETIC | PASS_STATIC | PASS_SYNTHETIC | PENDING_REAL |
| 5-1 | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_SYNTHETIC | PASS_SYNTHETIC | PASS_SYNTHETIC | PASS_STATIC | PASS_SYNTHETIC | PENDING_REAL |
| 5-2 | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_SYNTHETIC | N/A | PASS_SYNTHETIC | PASS_STATIC | PASS_SYNTHETIC | PENDING_REAL |
| 6-1 | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_SYNTHETIC | N/A | PASS_SYNTHETIC | PASS_STATIC | PASS_SYNTHETIC | PENDING_REAL |
| 6-2 | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_STATIC | PASS_SYNTHETIC | PASS_SYNTHETIC | PASS_SYNTHETIC | PASS_STATIC | PASS_SYNTHETIC | PENDING_REAL |

## Per-level notes

- **1-1** — screens 10, enemies 8, boxes 15, hazards 44, mechanisms 3, music byte 3, scenes: bakery_trail; real PAL: PENDING_REAL.
- **1-2** — screens 9, enemies 9, boxes 8, hazards 0, mechanisms 2, music byte 7, scenes: cellar_exit; real PAL: PENDING_REAL.
- **2-1** — screens 11, enemies 8, boxes 10, hazards 0, mechanisms 2, boss: mole, music byte 8, scenes: mole_defeated; real PAL: PENDING_REAL.
- **2-2** — screens 10, enemies 5, boxes 6, hazards 88, mechanisms 3, music byte 4, scenes: sewer_exit; real PAL: PENDING_REAL.
- **3-1** — screens 9, enemies 13, boxes 4, hazards 0, mechanisms 2, music byte 11, scenes: station_exit; real PAL: PENDING_REAL.
- **3-2** — screens 11, enemies 11, boxes 13, hazards 0, mechanisms 3, boss: mepps, music byte 5, scenes: zipper_rescue; real PAL: PENDING_REAL.
- **4-1** — screens 10, enemies 7, boxes 17, hazards 0, mechanisms 2, music byte 7, scenes: scrapyard_exit; real PAL: PENDING_REAL.
- **4-2** — screens 10, enemies 8, boxes 11, hazards 18, mechanisms 4, music byte 6, scenes: assembly_exit; real PAL: PENDING_REAL.
- **5-1** — screens 10, enemies 6, boxes 10, hazards 0, mechanisms 3, boss: robo_cat, music byte 9, scenes: robot_defeated; real PAL: PENDING_REAL.
- **5-2** — screens 10, enemies 11, boxes 5, hazards 0, mechanisms 3, music byte 6, scenes: tower_exit; real PAL: PENDING_REAL.
- **6-1** — screens 10, enemies 10, boxes 6, hazards 4, mechanisms 3, music byte 5, scenes: airship_exit; real PAL: PENDING_REAL.
- **6-2** — screens 11, enemies 7, boxes 14, hazards 6, mechanisms 3, boss: fat_cat, music byte 12, scenes: final_boss_intro, finale; real PAL: PENDING_REAL.

## Status legend

- `PASS_STATIC` — structure, markers, routes and conservative reachability verified offline.
- `PASS_SYNTHETIC` — executed on the local 6502/MMC1 simulator (campaign, actors, dialogue tests).
- `PENDING_REAL` — requires the exact PAL cartridge, native CHR/PPU and controller replay.
- `BLOCKED` — a design or data problem that fails an offline check.
