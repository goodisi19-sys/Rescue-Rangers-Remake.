"""Validate authored decoration bindings against semantic terrain.
Native collision classes must be supplied from independently verified PAL data.
This module does not patch ROM or infer collision from artwork.
"""
# Only bindings proven by the read-only PAL probes belong here.  In
# particular, 0xA7 was used by old diagnostic fixtures as a convenient
# supporting tile; it is not a verified native hazard binding.
PAL_REFERENCE = {".": 0x93, "#": 0xD3, "=": 0xC0}
MARKERS = set("PXbe*DC!")

def bind_screen(rows, art, verified_classes):
    if len(rows) != 15 or any(len(row) != 16 for row in rows):
        raise ValueError("Expected 16x15 semantic screen")
    if len(art) != 240:
        raise ValueError("Expected 240 art indices")
    result = []
    for pos, (symbol, tile) in enumerate(zip("".join(rows), art)):
        if symbol in MARKERS:
            result.append(PAL_REFERENCE["."])
            continue
        if symbol == "~":
            raise ValueError("Native hazard binding is not verified for the PAL tileset")
        if symbol not in PAL_REFERENCE:
            raise ValueError(f"Unknown terrain at {pos}: {symbol}")
        if symbol != "." or tile is None:
            result.append(PAL_REFERENCE[symbol])
            continue
        if type(tile) is not int or not 0 <= tile <= 255:
            raise ValueError(f"Invalid tile at {pos}")
        if verified_classes.get(tile) != ".":
            raise ValueError(f"Unverified empty collision at {pos}: {tile}")
        result.append(tile)
    return bytes(result)

if __name__ == "__main__":
    rows = ["." * 16] * 13 + ["#" * 16] * 2
    assert bind_screen(rows, [7] * 240, {7: "."}) == bytes([7]*208 + [0xD3]*32)
    try:
        bind_screen(rows, [7]*240, {})
    except ValueError:
        pass
    else:
        raise AssertionError("Unverified tile accepted")
    print("Synthetic collision guard checks passed")
