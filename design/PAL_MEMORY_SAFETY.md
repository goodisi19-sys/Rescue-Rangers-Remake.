# Real PAL memory safety: CHR and actor/dialogue state

Exact Europe ROM SHA-256 317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da; pinned Nestopia revision 42058b8d0dd3f1cad84dce3ada9cc42724b57e69, archive checksums verified.

## Original memory conflict — measured, not inferred

17 direct stock-room selections (route slots 0,6,13,19,20,31,33,38,43,9,10,5,14,32,37,42,50). Each ran 1250 frames on the actual PAL core using START and right/jump input; 620 active-gameplay frames per case. Only the first route config pointer was substituted in memory. All 128 bytes of the proposed actor/dialogue state range $0680-$06FF varied across the sampled runs. Restaurant alone: 28/64 actor bytes and 64/64 dialogue bytes vary; several rooms vary all 128. This disproves the assumed private internal-RAM allocation. Do not write actor or dialogue state there. Magic bytes do not protect from native writes. Snapshot sampling cannot prove absence of writes between samples or availability elsewhere.

CHR inventory: 32 distinct 4 KiB pages, none blank, 455/640 nonzero bytes in the proposed font region (page 30, 8 KiB bank 15). The active-room snapshot union includes 25 pages; title/opening also use other pages. Unobserved pages are not free. Standard MMC1 has 5-bit CHR registers and the original 128 KiB fills its addressing range. Do not overwrite or pretend doubling the CHR header alone adds addressable font space. A verified scene-only allocation or a carefully isolated compatible mapper/core extension is still required.

## Safe memory expansion proof

The original NES2 header declares zero PRG RAM. Set only header byte 10 to 7 on the private expanded cartridge (8 KiB volatile WRAM, no battery/NVRAM). Retain all original PRG and CHR bytes. No change to Nestopia needed.

Actual local tests:
- Unmodified original vs ordinary expanded PRG vs expanded PRG with WRAM: all 1250 video hashes, per-frame PCM hashes and complete 2 KiB CPU RAM snapshots equal for all three variants.
- A guarded reset-only diagnostic in the actual fixed bank calls original mapper routine $C2C5 and writes distinct bytes to $6000, $60FF, $7FFF. Reads after switching banks 0,8,14,2: all four triples exactly 39 A7 5C. Identical control without WRAM returned 60 60 7F repeated (not stored data).
- Real core, no proprietary ROM, CHR, save state or audio distributed.

Recommended integration: reserve $6000-$603F for actor state and $6040-$607F for dialogue state, subject to tracing native accesses to WRAM and testing persistence across death/reload, mapper changes and save/restore. Change all assembly, constants, synthetic fixtures, assertions and save paths consistently. Ensure PRG register bit 4 does not disable WRAM during execution. Do not enable the unsafe current internal-RAM runtime just because a diagnostic passes. Actor/dialogue relocation, real campaign load, actual Cyrillic placement and save-state WRAM persistence not yet verified.

## Reproduction
```bash
python tools/pal_memory_safety.py CORE ROM
python tools/pal_memory_safety.py CORE ROM --rooms
python tools/test_pal_memory_safety.py
```

Local standalone equivalent used full frame/audio comparisons. Repository helper adds shared harness save-state observation (every 10 frames), checks all internal-RAM frames and 17 video checkpoints, and repeats the mapper diagnostic; independent exact-wrapper reproduction pending. ROM-free CI tests cover header-only patch, rejection of modified graphics/PRG and snapshot parsing. This branch is isolated from DeepSeek's working branch; do not merge without integration review.
