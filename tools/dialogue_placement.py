"""Host-side validation of dialogue scene placement in a single 16 KiB PRG bank."""
def validate_placement(manifest, payload, bank, offset):
    if not 8 <= bank <= 14:
        raise ValueError("dialogue must use a reserved expansion bank")
    if not 0 <= offset < 16384 or offset + len(payload) > 16384:
        raise ValueError("dialogue payload crosses PRG bank boundary")
    ranges = []
    for scene in manifest["scenes"]:
        start, length = scene["offset"], scene["length"]
        if start < 0 or length <= 0 or start + length > len(payload):
            raise ValueError("invalid scene extent")
        ranges.append((start, start + length))
    ranges.sort()
    if any(a[1] > b[0] for a, b in zip(ranges, ranges[1:])):
        raise ValueError("overlapping scene extents")
    return {"bank": bank, "offset": offset, "length": len(payload)}

if __name__ == "__main__":
    m = {"scenes": [{"offset": 0, "length": 4}]}
    assert validate_placement(m, bytes(4), 8, 16380)["length"] == 4
    for bank, offset in [(7, 0), (15, 0), (8, 16381)]:
        try:
            validate_placement(m, bytes(4), bank, offset)
        except ValueError:
            continue
        raise AssertionError("invalid placement accepted")
