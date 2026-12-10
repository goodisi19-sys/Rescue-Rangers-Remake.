"""Build private dialogue assets from authored JSON and explicit font placement."""
import argparse
import json
from pathlib import Path
from compile_dialogue_font import compile_font
from encode_campaign_dialogue import encode_dialogue
from pack_dialogue_events import pack_events

def build(catalog, font, first_tile=0, width=24):
    mapping, chr_data = compile_font(font, first_tile)
    normalized = dict(catalog, scenes=[
        dict(scene, lines=[[speaker.upper(), line.upper()]
                           for speaker, line in scene["lines"]])
        for scene in catalog["scenes"]])
    records = encode_dialogue(normalized, mapping, width)
    manifest = {"schema": 1, "first_tile": first_tile, "width": width,
                "glyphs": mapping, "scenes": []}
    payload = bytearray()
    for scene in catalog["scenes"]:
        record = records[scene["id"]]
        manifest["scenes"].append({
            "id": scene["id"], "stage": scene.get("stage"),
            "requires": scene.get("requires", []), "sets": scene.get("sets", []),
            "offset": len(payload), "length": len(record)})
        payload.extend(record)
    return chr_data, bytes(payload), manifest

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("catalog", type=Path)
    p.add_argument("font", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--first-tile", type=int, default=0)
    p.add_argument("--stage-order", type=Path, help="Compiled campaign catalog containing order")
    args = p.parse_args()
    chr_data, payload, manifest = build(
        json.loads(args.catalog.read_text(encoding="utf-8")),
        json.loads(args.font.read_text(encoding="utf-8")), args.first_tile)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "dialogue.chr").write_bytes(chr_data)
    (args.out / "dialogue.bin").write_bytes(payload)
    if args.stage_order:
        order = json.loads(args.stage_order.read_text(encoding="utf-8"))["order"]
        events, flags = pack_events(manifest, order)
        (args.out / "dialogue-events.bin").write_bytes(events)
        manifest["event_flags"] = flags
        manifest["event_stage_order"] = order
    (args.out / "dialogue.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
