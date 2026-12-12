#!/usr/bin/env python3
"""Measure persistent native reward RAM deltas, without guessing HUD semantics."""
import argparse
from pathlib import Path
from contextlib import redirect_stdout
import io
import json
from nes_core_smoke import run
from verify_pal_native_prizes import make_probe, GAME_STATE, CELL


def verify(core, rom):
    def keys(f):
        if 120 <= f <= 640 and f % 90 < 12:
            return {3}
        if 750 <= f < 815:
            return {7, 0} if 780 <= f < 795 else {7}
        return ()
    expected = {None: (0, 3), 4: (0, 3), 5: (1, 3),
                6: (0, 3), 7: (0, 4), 9: (1, 3)}
    result = {}
    for kind, effect in expected.items():
        samples = {}
        def observe(f, ram):
            if f in (739, 779, 790, 814, 869, 999):
                samples[f] = (ram[GAME_STATE], ram[CELL], ram[0xa3], ram[0xa7])
        rows = [] if kind is None else [(4, kind * 16 + 12)]
        with redirect_stdout(io.StringIO()):
            run(core, make_probe(rom, rows), 1000, False,
                input_schedule=keys, observe_ram=observe)
        if samples[739][2:] != (0, 3):
            raise RuntimeError('Initial counters differ')
        for f in (814, 869, 999):
            if samples[f] != (4, 0x93, *effect):
                raise RuntimeError(f'{kind}: unexpected effect at {f}: {samples[f]}')
        result[str(kind)] = samples
    return {'scope': 'isolated PAL diagnostic, counter semantics not established',
            'fields': ['game_state', 'cell', 'ram_a3', 'ram_a7'], 'samples': result}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('rom', type=Path)
    p.add_argument('core', type=Path)
    a = p.parse_args()
    print(json.dumps(verify(a.core, a.rom.read_bytes()), indent=2))
