# PAL collision review
Scope: exact Europe PAL source, fixed original PRG bank 7. No original bytes included.

Observed replay: stock impact at frame 821; EE67 clears indexed object state.
Static analysis of original code:
- EDE0 selects X from $33 and checks $03D4,X and object state.
- EDFA/EDFC loop selects Y and filters object type/state.
- EE1B calls EEAC; EE1E branches on carry set.
- EEAC checks nonzero $03BC,Y; sums horizontal extents $03B0,X/Y.
- EEBA..EEDE compares two-byte horizontal coordinates ($0314/$0320).
- EEE0..EF06 compares two-byte vertical coordinates ($02FC/$0308) and extents $03BC,X/Y. Carry set indicates overlap under native routine's boundary rules; clear rejects.
- EE4A..EE58 subtracts $03C8,Y from $03D4,X, saturating at zero.
- EE62..EE67 clears Y state except special value 2. This is consumption, not the generic overlap test.

Runtime review request: evaluate EE1E taken path or a separately invoked native overlap routine with verified native slots. Do not patch EE67 globally. X/Y roles, live slot lifetime, scratch $00/$02, processor flags, and bank preservation must be checked before approval. No allocation or hook is claimed here.
Dynamic validation still required: capture carry and X/Y at EE1E for hit/miss/held, native boss-slot representation, HP, player damage, victory and classic isolation.
