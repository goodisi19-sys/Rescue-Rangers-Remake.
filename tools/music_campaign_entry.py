#!/usr/bin/env python3
"""Bind a complete native stage route to the stock PAL fallback soundtrack.

No changes to the classic ROM file. The result is a separate private cart.
All inputs are native stage configs, not generated music or proof of playability.
"""
import argparse
import json
from pathlib import Path
from pal_campaign_data import build_stage_music, set_config_music
from pal_campaign_entry import build_entry, MAX_ROUTE
from inspect_pal_music import CONFIG_SIZE

DEFAULT_PROFILE=Path(__file__).resolve().parents[1]/"audio"/"pal_stock_profile.json"

def bind_configs(catalog, profile, source, configs):
    commands=build_stage_music(catalog,profile,source)
    order=catalog["order"]
    if len(order)>MAX_ROUTE:
        raise ValueError("Current runtime selector cannot address this many stages")
    if set(configs)!=set(order):
        raise ValueError("Native configs must cover the exact complete campaign")
    route=[]
    for stage,command in zip(order,commands):
        config=configs[stage]
        if not isinstance(config,bytes) or len(config)!=CONFIG_SIZE:
            raise ValueError(f"{stage}: expected a native {CONFIG_SIZE}-byte config")
        route.append(set_config_music(config,command))
    return route

def build_music_entry(source,catalog,profile,configs,*,cartridge=None):
    return build_entry(source,bind_configs(catalog,profile,source,configs),cartridge=cartridge)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom",type=Path)
    parser.add_argument("catalog",type=Path)
    parser.add_argument("configs",type=Path,help="Local JSON mapping stage ID to native config file")
    parser.add_argument("output",type=Path)
    parser.add_argument("--profile",type=Path,default=DEFAULT_PROFILE)
    parser.add_argument("--cartridge",type=Path,help="Optional expanded cart with native maps, before route hook")
    args=parser.parse_args()
    try:
        if args.output.suffix.lower()!=".nes":
            raise ValueError("Choose a separate .nes output")
        manifest=json.loads(args.configs.read_text(encoding="utf-8"))
        if not isinstance(manifest,dict) or not all(isinstance(v,str) for v in manifest.values()):
            raise ValueError("Expected stage to native config file mapping")
        configs={stage:(args.configs.parent / path).read_bytes() for stage,path in manifest.items()}
        image=build_music_entry(args.rom.read_bytes(),
            json.loads(args.catalog.read_text(encoding="utf-8")),
            json.loads(args.profile.read_text(encoding="utf-8")),configs,
            cartridge=args.cartridge.read_bytes() if args.cartridge else None)
        with args.output.open("xb") as f:
            f.write(image)
    except (OSError,ValueError,TypeError,KeyError) as e:
        parser.error(str(e))
    print("Private route built with stage music commands; gameplay and event cues require separate tests.")

if __name__=="__main__":
    main()
