"""Determine the exact glyph repertoire required by authored scenes."""
import json
import sys

def required_glyphs(catalog):
    return sorted({char for scene in catalog["scenes"]
                   for speaker, line in scene["lines"]
                   for char in speaker + ": " + line})

if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as source:
        glyphs = required_glyphs(json.load(source))
    print(json.dumps({"count": len(glyphs), "glyphs": glyphs}, ensure_ascii=False))
