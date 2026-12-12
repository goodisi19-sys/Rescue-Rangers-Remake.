#!/usr/bin/env python3
"""Real PAL/MMC1 Nestopia regression of separately loaded 5-2 rooms."""
import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys
from pal_clock_tower_stock_art import compile_art, make_room
from verify_pal_assembly_line_stock_art import verify_stock_rooms

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom', required=True, type=Path)
    p.add_argument('--core', required=True, type=Path)
    p.add_argument('--blueprint', type=Path, default=Path(__file__).resolve().parents[1] / 'design/blueprints/5-2-clock-tower.json')
    a = p.parse_args()
    with redirect_stdout(sys.stderr):
        result = verify_stock_rooms(a.core, a.rom.read_bytes(), json.loads(a.blueprint.read_text(encoding='utf-8')), compile_art, make_room)
    print(json.dumps(result, ensure_ascii=False, indent=2))
