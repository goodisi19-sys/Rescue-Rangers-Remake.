#!/usr/bin/env python3
"""Validate semantic design maps; does not validate engine physics or ROM addresses."""
import json
from pathlib import Path

def validate(data):
    if data["schema"]!=1 or data["kind"]!="semantic_level_blueprint" or data["status"]!="design_only":
        raise ValueError("Unsupported blueprint")
    w,h=data["dimensions"]["width"],data["dimensions"]["height"]
    if (w,h)!=(16,15): raise ValueError("Expected 16x15 metatiles")
    screens=data["screens"]
    ids={s["id"]:s for s in screens}
    if not screens or len(ids)!=len(screens): raise ValueError("Duplicate or absent screen")
    for s in screens:
        if len(s["rows"])!=h or any(len(row)!=w or any(c not in data["legend"] for c in row) for row in s["rows"]):
            raise ValueError("Invalid grid: "+s["id"])
    def marked(c):
        return [s["id"] for s in screens for row in s["rows"] for v in row if v==c]
    starts,ends=marked("P"),marked("X")
    if len(starts)!=1 or len(ends)!=1: raise ValueError("Need one entry and one exit")
    if ids[starts[0]]["role"]!="entry" or ids[ends[0]]["role"]!="exit": raise ValueError("Wrong entry/exit role")
    graph={i:set() for i in ids}
    main={i:set() for i in ids}
    for l in data["links"]:
        a,b=l["from"],l["to"]
        if a not in ids or b not in ids or a==b: raise ValueError("Invalid connection")
        if l["type"] not in ("main","optional","return"): raise ValueError("Unknown link type")
        graph[a].add(b)
        if l["type"]=="main": main[a].add(b)
    def reachable(g,start):
        seen=set(); queue=[start]
        while queue:
            s=queue.pop()
            if s in seen: continue
            seen.add(s);queue.extend(g[s]-seen)
        return seen
    if reachable(graph,starts[0])!=set(ids): raise ValueError("Unreachable screen")
    required={i for i,s in ids.items() if s["role"]!="bonus"}
    if reachable(main,starts[0])!=required: raise ValueError("Main route incomplete or requires bonus")
    for i in ids:
        if ends[0] not in reachable(graph,i): raise ValueError("No route to exit: "+i)
    return len(screens)

if __name__=="__main__":
    root=Path(__file__).resolve().parents[1]
    files=sorted((root/"design"/"blueprints").glob("*.json"))
    if not files: raise SystemExit("No design blueprints")
    for f in files:
        print(f"PASS {f.name}: {validate(json.loads(f.read_text(encoding='utf-8')))} logical screens; structure only")
