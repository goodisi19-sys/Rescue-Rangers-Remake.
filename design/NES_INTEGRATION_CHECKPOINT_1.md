# Candidate integration checkpoint 1 — 2026-12-12

Coordinator snapshot of source changes at exact reviewed branch heads. No release claim. Worker branches remain independent.

| Direction | Snapshot SHA |
|---|---|
| runtime | 5b0dfb34357bea411d9a32f7b32e5acf7eab08a6 |
| art-1-3 | cfd96e47076cfe21c6cea0f6c99cfbe7f1b0a65e |
| art-4-6 | c1662132c271e24d588c99fb2ded895d995a2ecd |
| stock-actors | 4c2dd4ded7bf0f489a9f341ed3f3fd76a0beab7b |
| bosses | 8cdefbdeff067b6c44e5b66e721dfd6c9ab89019 |
| story-bonus-audio | 8757073a795af8b1dd4b1e0a3dcb9aa981ce9f09 |

## Evidence and limits
- Runtime Bakery→Cellar real PAL control replay succeeds only with empty object/prize streams and diagnostic empty hazards. Pilot streams boot, but ordinary traversal with them fails. Original tables are overwritten by diagnostic geometry; this is not acceptable as the release path.
- Art recipes for Bakery, Cellar, Rooftops, Scrapyard and Assembly Line are independently tested diagnostic compositions, not yet integrated stage assets.
- Seventeen stock enemy IDs and native prize types tested in isolation. No full combat/animation or HUD semantics accepted yet.
- Boss and mechanism corrections are synthetic; no accepted native hit bridge or four controller victories.
- Optional stock bonus rooms 9/10 return to stock gameplay; not the post-results single-player red-ball mini-game (cue 10). Monty and integrated rewards remain unverified.
- CI is ROM-free; tests requiring PAL_ROM intentionally skip. Local private PAL integration must be tested separately.

## Ownership and release gate
Preserve original layout/scroll at 0xDF7A/0xE1BA and all stock tables and CHR; no scratch claims become release allocations. Runtime owns reader/bank integration, including shared memory map. Coordinator issue #23 comment 7647379495 contains next tasks. First acceptance: real Bakery→Cellar with active stock enemies, crates, actual hazards, ordinary controller input, native health/lives and both original and expansion entry paths isolated. No final APK until complete campaign and physical Android checks.
