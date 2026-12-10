"""Encode resolved segment edges for a future PAL runtime dispatcher.

Format v1: count (u16 LE), then eight bytes per edge:
stage, source segment, source X/Y packed, source ordinal,
event kind, target segment, target X/Y packed, target ordinal.
No runtime hook is installed by this module.
"""
KINDS = {"right_boundary": 1, "event": 2, "door": 3, "return": 4}


def encode_routes(routes):
    payload = bytearray()
    keys = set()
    for expected, route in enumerate(routes):
        stage = route["stage_index"]
        if type(stage) is not int or stage != expected or stage > 255:
            raise ValueError("Invalid stage index")
        for edge in route["edges"]:
            source, x, y, ordinal = edge["from_slot"]
            target, tx, ty, to = edge["to_slot"]
            kind = KINDS.get(edge["kind"])
            if kind is None:
                raise ValueError("Invalid edge kind")
            if any(type(v) is not int or not 0 <= v <= 255 for v in (source, target)):
                raise ValueError("Invalid segment index")
            if any(type(v) is not int or not 0 <= v < 8 for v in (x,y,ordinal,tx,ty,to)):
                raise ValueError("Invalid native cell")
            key = (stage, source, x, y, kind)
            if key in keys:
                raise ValueError("Ambiguous runtime transition")
            keys.add(key)
            payload.extend((stage, source, x | (y << 4), ordinal,
                            kind, target, tx | (ty << 4), to))
    count = len(payload) // 8
    if count > 65535:
        raise ValueError("Too many transitions")
    return count.to_bytes(2, "little") + payload


def decode_routes(data):
    if len(data) < 2 or len(data) != 2 + 8 * int.from_bytes(data[:2], "little"):
        raise ValueError("Invalid route table length")
    result = []
    keys = set()
    for offset in range(2, len(data), 8):
        stage, source, cell, ordinal, kind, target, dest, to = data[offset:offset+8]
        if kind not in KINDS.values() or any(v >= 8 for v in
                (cell & 15, cell >> 4, dest & 15, dest >> 4, ordinal, to)):
            raise ValueError("Invalid route record")
        key = (stage, source, cell, kind)
        if key in keys:
            raise ValueError("Ambiguous runtime transition")
        keys.add(key)
        result.append((stage, source, cell, ordinal, kind, target, dest, to))
    return result
