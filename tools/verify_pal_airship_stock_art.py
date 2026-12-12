"""Compare separately loaded PAL rooms, not a campaign playthrough."""
import argparse
import json
from pathlib import Path
from pal_airship_stock_art import compile_art, make_room
from verify_pal_assembly_line_stock_art import verify_stock_rooms

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom', required=True, type=Path)
    p.add_argument('--core', required=True, type=Path)
    p.add_argument('--blueprint', required=True, type=Path)
    a = p.parse_args()
    print(json.dumps(verify_stock_rooms(a.core, a.rom.read_bytes(), json.loads(a.blueprint.read_text()), compile_art, make_room), indent=2))
