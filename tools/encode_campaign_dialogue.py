"""Host-side dialogue encoding, independent of the eventual NES font mapping.

The caller supplies a verified character-to-tile mapping. No stock font
addresses or runtime event hooks are assumed.
"""
def encode_dialogue(catalog, glyphs, width=24):
    if type(width) is not int or not 1 <= width <= 32:
        raise ValueError("Invalid text width")
    if any(not isinstance(k, str) or len(k) != 1 or type(v) is not int
           or not 0 <= v <= 255 for k, v in glyphs.items()):
        raise ValueError("Invalid glyph mapping")
    if len(set(glyphs.values())) != len(glyphs):
        raise ValueError("Ambiguous glyph mapping")
    records = {}
    for scene in catalog["scenes"]:
        key = scene["id"]
        if key in records:
            raise ValueError("Duplicate scene")
        lines = []
        for speaker, text in scene["lines"]:
            for paragraph in (speaker + ":", text):
                row = ""
                for word in paragraph.split():
                    if len(word) > width:
                        raise ValueError(f"{key}: word exceeds text width")
                    if row and len(row) + 1 + len(word) > width:
                        lines.append(row)
                        row = word
                    else:
                        row = (row + " " + word).strip()
                if row:
                    lines.append(row)
        if not 1 <= len(lines) <= 255:
            raise ValueError("Invalid scene line count")
        output = bytearray([len(lines)])
        for line in lines:
            try:
                encoded = bytes(glyphs[c] for c in line)
            except KeyError as error:
                raise ValueError(f"{key}: missing glyph {error.args[0]!r}") from error
            output.append(len(encoded))
            output.extend(encoded)
        records[key] = bytes(output)
    return records
