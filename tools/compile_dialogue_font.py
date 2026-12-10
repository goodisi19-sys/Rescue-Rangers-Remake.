"""Convert an explicitly authored 8x8 monochrome font into NES CHR tiles.

No ROM offsets or free CHR banks are assumed. Placement is a separate
runtime integration step.
"""
import json
import argparse

def compile_font(font, first_tile=0):
    if type(first_tile) is not int or not 0 <= first_tile < 256:
        raise ValueError("Invalid first tile")
    if len(font) + first_tile > 256:
        raise ValueError("Font exceeds tile page")
    mapping, data = {}, bytearray()
    for char, rows in font.items():
        if len(char) != 1 or len(rows) != 8:
            raise ValueError("Expected one character and eight rows")
        if any(len(row) != 8 or set(row) - {"0", "1"} for row in rows):
            raise ValueError(f"Invalid bitmap for {char!r}")
        mapping[char] = first_tile + len(mapping)
        data.extend(int(row, 2) for row in rows)
        data.extend(bytes(8))
    return mapping, bytes(data)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("font")
    parser.add_argument("chr")
    parser.add_argument("mapping")
    parser.add_argument("--first-tile", type=int, default=0)
    args = parser.parse_args()
    with open(args.font, encoding="utf-8") as source:
        mapping, data = compile_font(json.load(source), args.first_tile)
    with open(args.chr, "wb") as target:
        target.write(data)
    with open(args.mapping, "w", encoding="utf-8") as target:
        json.dump(mapping, target, ensure_ascii=False, indent=2)
