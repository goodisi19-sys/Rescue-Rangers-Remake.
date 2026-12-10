"""Host-side event table: count, then 8-byte records.
Record: stage (255=intro), offset LE16, length LE16,
required flags, set flags, scene index. Seen scenes use a separate bitset.
No runtime hook or RAM allocation is implied.
"""
def pack_events(manifest, stage_order):
    if len(set(stage_order)) != len(stage_order) or len(stage_order) > 255:
        raise ValueError("Invalid stage order")
    scenes = manifest["scenes"]
    flags = sorted({flag for s in scenes for key in ("requires", "sets")
                    for flag in s.get(key, [])})
    if len(flags) > 8 or len(scenes) > 255:
        raise ValueError("Event table capacity exceeded")
    bits = {flag: 1 << i for i, flag in enumerate(flags)}
    def mask(values):
        result = 0
        for value in values:
            result |= bits[value]
        return result
    output = bytearray([len(scenes)])
    ids = set()
    for i, scene in enumerate(scenes):
        if scene["id"] in ids:
            raise ValueError("Duplicate scene")
        ids.add(scene["id"])
        stage = scene.get("stage")
        index = 255 if stage is None else stage_order.index(stage)
        offset, length = scene["offset"], scene["length"]
        if not 0 <= offset <= 65535 or not 1 <= length <= 65535 or offset + length > 65536:
            raise ValueError("Scene outside payload address range")
        output.append(index)
        output.extend(offset.to_bytes(2, "little"))
        output.extend(length.to_bytes(2, "little"))
        output.extend((mask(scene.get("requires", [])), mask(scene.get("sets", [])), i))
    return bytes(output), bits
