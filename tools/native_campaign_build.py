#!/usr/bin/env python3
"""Build and install the native campaign engine into a private PAL cartridge.

Two entry points:

``build``
    ROM-free: compile the blueprints, pack the campaign, assemble the engine and
    write bank images plus a manifest.  Used by CI.

``install``
    Private/local: validate the exact Europe PAL cartridge, expand MMC1 PRG to
    16 banks, place the campaign banks, overlay the engine and patch the four
    verified call sites with byte guards.  The ROM and the output stay local.

The installer is deliberately strict: it checks the source SHA-256 (through
``rom_patch.validate_rom``), the exact bytes at each hook site and the 0xFF
padding used by the fixed-bank stubs.  If any check fails it writes nothing.

Capability status of an installed cartridge is reported by the manifest.  The
screen/layout/object stream readers still need the ROM-level trace described in
``design/NATIVE_ENGINE.md``; the dispatcher, banks, config selection, trigger
routing, doors, checkpoints, stage advance and finish path are complete and are
executed by ``tools/sim_engine.py`` on a synthetic cartridge.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
from pathlib import Path

import actor_pack
import dialogue_assets
import stock_music
from bind_level_metatiles import bind_metatiles
import campaign_memory
from build_engine import FIXED_BASE, FIXED_END, build as build_engine
from compile_campaign import build as compile_catalog
from compile_level_blueprint import compile_blueprint
from engine_pack import CODE_BASE, CONFIG_BASE, build as pack_campaign
from expand_prg import BANK, HEADER, expand
from pal_campaign_layout import bind_campaign_layout
from inspect_pal_music import CONFIG_SIZE, TABLE_ENTRIES
from music_native_events import verify_dispatcher
from music_stock_rooms import resolve_room_cues
from pal_campaign_data import build_stage_music
from pal_memory_safety import enable_wram
from restaurant_layout import FIRST_CONFIG, TABLE, read_range, word
from rom_patch import digest, validate_rom

ROOT = Path(__file__).resolve().parents[1]
STOCK_PROFILE = ROOT / "audio/pal_stock_profile.json"
SELECTOR_SITE = 0xD8BD
SELECTOR_LENGTH = 6
CONFIG_BANK_SITES = ((0xD907, 5), (0xD9AD, 5), (0xD9CF, 5))
TICK_SITE = 0xD17A
TICK_LENGTH = 3
TICK_ORIGINAL = bytes.fromhex("2008b5")  # jsr $B508, verified by pal_route_transition
SCREEN_SITE = 0xCA81
SCREEN_LENGTH = 3
# sha256 of the original three bytes, recorded by tools/probe_runtime_screen.py
SCREEN_DIGEST = "a092d24785a474165d918233aef5943e78b3eb4c7b3ce0616ead8c478529000f"
CONFIG_BANK = 14
CONFIG_ADDRESS = CONFIG_BASE

STATUS = {
    "selector": "IMPLEMENTED",
    "config_banks": "IMPLEMENTED",
    "trigger_router": "IMPLEMENTED",
    "door_roundtrip": "IMPLEMENTED",
    "checkpoints": "IMPLEMENTED (segment granularity, native respawn)",
    "stage_advance": "IMPLEMENTED (native completion routine)",
    "finish_path": "IMPLEMENTED (restart vector)",
    "screen_pages": "PACKED; fx_screen implemented and synthetically verified; install with --enable-screen-hook once the layout reader is traced",
    "layouts": "PACKED; native reader bank selection not verified",
    "objects_prizes": "PACKED; native stream reader bank selection not verified",
}


class InstallError(ValueError):
    """Raised when a guard or placement check fails."""


def _bank_offset(bank):
    return HEADER + bank * BANK


def _cpu_offset(address):
    return _bank_offset(15) + address - 0xC000


def _call(address):
    return b"\x20" + address.to_bytes(2, "little")


def _expect(image, offset, expected, label):
    if image[offset:offset + len(expected)] != expected:
        raise InstallError(f"{label}: guard failed at file offset {offset:#x}")


def _write(image, offset, payload, label, *, padding=None):
    if padding is not None and image[offset:offset + len(payload)] != padding * len(payload):
        raise InstallError(f"{label}: target is not empty padding")
    image[offset:offset + len(payload)] = payload


def config_template(source):
    """Read the verified first-stage native config used as a field template."""
    config = read_range(source, FIRST_CONFIG, CONFIG_SIZE)
    if config[2] >= 8 or config[3] >= 8:
        raise InstallError("Unexpected first-stage config cell")
    return bytes(config)


def build_campaign(blueprints, bindings_profile, native_ids, template, music=None,
                   actors=None, dialogue=True, *, source_rom=None, native_pages=None,
                   actors_post=False):
    """Compile the campaign and resolve stock cues from the exact PAL ROM when provided."""
    _, catalog = compile_catalog(blueprints, "1-1", native_screen_ids=native_ids)
    bonus_music = None
    if source_rom is not None:
        if music is not None:
            raise InstallError("Private builds use the approved stock soundtrack")
        profile = json.loads(STOCK_PROFILE.read_text(encoding="utf-8"))
        commands = build_stage_music(catalog, profile, source_rom)
        music = dict(zip(catalog["order"], commands, strict=True))
        bonus_music = resolve_room_cues(source_rom)["bonus"]
    _, layouts = bind_campaign_layout(catalog, native_ids)
    bundles = {bp["stage"]: compile_blueprint(bp) for bp in blueprints}
    if native_pages is None:
        profile = {}
        for symbol, entry in bindings_profile.items():
            if isinstance(entry, dict):
                tile, kind = entry["metatile"], entry["collision"]
            else:
                tile, kind = entry
            profile[symbol] = {"metatile": tile, "collision": kind}
        native_pages = {stage: bind_metatiles(bundle, profile) for stage, bundle in bundles.items()}
    elif bindings_profile is not None or source_rom is None:
        raise InstallError("Prebound native pages require the exact PAL source and no symbolic profile")
    actor_tables = None
    boss_rows = None
    if actors is not None:
        actor_tables, actor_manifest = actor_pack.build(catalog["order"], actors)
        boss_rows = actor_manifest["rows"]
    if music is None:
        music = stock_music.resolve(blueprints)
    assets = dialogue_assets.load_defaults(catalog["order"]) if dialogue else None
    image = pack_campaign(catalog, layouts, native_pages, bundles, template, music=music, bonus_music=bonus_music,
                          actor_tables=actor_tables, boss_rows=boss_rows,
                          dialogue=assets)
    if assets is not None:
        image["dialogue"] = assets
    engine = build_engine({"total": image["total"], "stages": image["stages"]}, ROOT,
                          fixed_name="fixed_actors.s" if actors_post else "fixed.s")
    return image, engine, catalog


def plan(image, engine):
    """Return the placement and patch plan without touching a cartridge."""
    return {
        "banks": {str(bank): {"size": len(data),
                              "sha256": hashlib.sha256(data).hexdigest()}
                  for bank, data in sorted(image["banks"].items())},
        "configBank": CONFIG_BANK,
        "configAddress": CONFIG_ADDRESS,
        "configBytes": len(image["configs"]),
        "workRam": {"start": campaign_memory.WRAM_BASE,
                    "bytes": campaign_memory.WRAM_END - campaign_memory.WRAM_BASE,
                    "actors": campaign_memory.ACTOR_STATE,
                    "dialogue": campaign_memory.DIALOGUE_STATE},
        "engineCode": engine["manifest"]["bankCode"],
        "fixedCode": engine["manifest"]["fixedCode"],
        "patches": [
            {"name": "selector", "address": SELECTOR_SITE, "length": SELECTOR_LENGTH},
            *({"name": f"config_bank_{index}", "address": address, "length": length}
              for index, (address, length) in enumerate(CONFIG_BANK_SITES)),
            {"name": "tick", "address": TICK_SITE, "length": TICK_LENGTH},
        ],
        "status": STATUS,
        "actors": {"table": 0x9300, "pool": 0x9340, "rows": 0x9A00, "boss": 0x9B00},
        "dialogue": {"payload": 0xB000, "events": 0xB600, "story": 0xB700,
                     "boss": 0xB800, "fontChrBank": campaign_memory.FONT_CHR_BANK,
                     "sizes": {key: len(value) for key, value in image.get("dialogue", {}).items()
                               if key in ("chr", "payload", "events", "story", "boss")}},
    }


def write_configs(cartridge, configs):
    """Place config records in banks 14 (steps 0-127) and 12 (128-255)."""
    if len(configs) > 2 * 0x1000:
        raise InstallError("Campaign configs exceed the two config banks")
    for page, bank in enumerate((14, 12)):
        chunk = configs[page * 0x1000:(page + 1) * 0x1000]
        if not chunk:
            continue
        offset = _bank_offset(bank) + (CONFIG_ADDRESS - 0x8000)
        if cartridge[offset:offset + len(chunk)] != b"\xff" * len(chunk):
            raise InstallError(f"config bank {bank} is not empty padding")
        cartridge[offset:offset + len(chunk)] = chunk


def install(source, image, engine, *, check_rom=True, enable_screen_hook=False, enable_tick_hook=True,
            dma_hook=False):
    """Return a private expanded cartridge with the engine installed."""
    if check_rom:
        cartridge = bytearray(enable_wram(source))
        try:
            verify_dispatcher(source)
        except ValueError as error:
            raise InstallError(str(error)) from error
        for index in range(TABLE_ENTRIES):
            pointer = word(source, TABLE + 2 * index)
            if CONFIG_ADDRESS <= pointer < CONFIG_ADDRESS + 0x1000:
                raise InstallError("Expanded config address overlaps a stock route pointer")
    else:
        # The synthetic fixture has the same geometry and an empty PRG RAM declaration.
        cartridge = bytearray(expand(source))
        if cartridge[10] != 0:
            raise InstallError("Synthetic cartridge already declares PRG RAM")
        cartridge[10] = 7

    # Campaign data banks.
    for bank, data in image["banks"].items():
        if not 8 <= bank <= 14 or len(data) != BANK:
            raise InstallError(f"Unexpected campaign bank {bank}")
        cartridge[_bank_offset(bank):_bank_offset(bank) + BANK] = data
    write_configs(cartridge, image["configs"])
    # Engine code overlays the packed tables in bank 13.
    code = engine["bank"].data
    start = _bank_offset(13) + CODE_BASE - 0x8000
    cartridge[start:start + len(code)] = code
    # Fixed-bank stubs must land in verified 0xFF padding.
    fixed = engine["fixed"].data
    if FIXED_BASE + len(fixed) > FIXED_END:
        raise InstallError("Fixed stubs exceed the reserved span")
    _write(cartridge, _cpu_offset(FIXED_BASE), fixed, "fixed stubs", padding=b"\xff")
    stubs = engine["manifest"]["fixedStubs"]
    # Hooks, each guarded against the exact original bytes.
    replacements = [
        (SELECTOR_SITE, SELECTOR_LENGTH, _call(stubs["fx_selector"]), "selector"),
        *((address, length, _call(stubs["fx_config_bank"]), f"config_bank_{index}")
          for index, (address, length) in enumerate(CONFIG_BANK_SITES)),
    ]
    if enable_tick_hook:
        replacements.append((TICK_SITE, TICK_LENGTH, _call(stubs["fx_tick"]), "tick"))
    if enable_screen_hook:
        offset = _cpu_offset(SCREEN_SITE)
        original = source[_bank_offset(7) + SCREEN_SITE - 0xC000:
                          _bank_offset(7) + SCREEN_SITE - 0xC000 + SCREEN_LENGTH]
        if hashlib.sha256(original).hexdigest() != SCREEN_DIGEST:
            raise InstallError("screen site: unexpected original screen read bytes")
        _write(cartridge, offset, _call(stubs["fx_screen"]), "screen")
    if dma_hook:
        address, length = 0xC012, 5
        original = b"\xa9\x06\x8d\x14\x40"
        offset = _cpu_offset(address)
        _expect(cartridge, offset, original, "dma original")
        _write(cartridge, offset, _call(stubs["fx_dma"]) + b"\xea" * (length - 3), "dma")
    for address, length, call, label in replacements:
        offset = _cpu_offset(address)
        original = source[_bank_offset(7) + address - 0xC000:
                          _bank_offset(7) + address - 0xC000 + length]
        if len(original) != length or len(call) + 3 > length + 3:
            raise InstallError(f"{label}: invalid patch length")
        _expect(cartridge, offset, original, f"{label} original")
        if label == "tick" and original != TICK_ORIGINAL:
            raise InstallError("tick: unexpected original active tick call")
        payload = call + b"\xea" * (length - len(call))
        _write(cartridge, offset, payload, label)
    if image.get("dialogue"):
        font = image["dialogue"]["chr"]
        bank = campaign_memory.FONT_CHR_BANK
        offset = HEADER + 16 * BANK + bank * 0x2000
        if offset + len(font) > len(cartridge):
            raise InstallError("Font CHR bank is outside the cartridge")
        original_font_region = cartridge[offset:offset + len(font)]
        if original_font_region not in (bytes(len(font)), b"\xff" * len(font)):
            raise InstallError("Font CHR target contains original graphics; a verified unused allocation is required")
        cartridge[offset:offset + len(font)] = font
    output = bytes(cartridge)
    manifest = plan(image, engine)
    manifest["patches"] = [
        {"name": label, "address": address, "length": length}
        for address, length, _, label in replacements
    ]
    if enable_screen_hook:
        manifest["patches"].append({"name": "screen", "address": SCREEN_SITE, "length": SCREEN_LENGTH})
    manifest.update({
        "screenHook": enable_screen_hook,
        "dmaHook": dma_hook,
        "tickHook": enable_tick_hook,
        "outputSize": len(output),
        "outputSha256": digest(output),
        "sourceSha256": digest(source),
        "romRuns": False,
        "notes": [
            "Private local build: never commit the ROM or the output.",
            "Only bank 14 keeps the original 128 KiB image byte-identical.",
            "Screen, layout and object stream readers remain unwired; see status.",
        ],
    })
    return output, manifest


def _synthetic_source():
    header = b"NES\x1a\x08\x10\x10\x08" + bytes(8)
    banks = [bytes([index]) * BANK for index in range(8)]
    banks[7] = bytearray(banks[7])
    banks[7][FIXED_BASE - 0xC000:FIXED_END - 0xC000] = b"\xff" * (FIXED_END - FIXED_BASE)
    banks[7][TICK_SITE - 0xC000:TICK_SITE - 0xC000 + TICK_LENGTH] = TICK_ORIGINAL
    chr_data = bytearray([0xA5]) * (16 * 0x2000)
    start = campaign_memory.FONT_CHR_BANK * 0x2000
    chr_data[start:start + 0x2000] = bytes(0x2000)
    return header + b"".join(bytes(bank) for bank in banks) + bytes(chr_data)


def self_test():
    from engine_pack import SCREEN_SIZE
    source = _synthetic_source()
    blueprints = [json.loads(Path(path).read_text(encoding="utf-8"))
                  for path in sorted(glob.glob(str(ROOT / "design/blueprints/*.json")))]
    ids = {bp["stage"]: {screen["id"]: index + 1
                         for index, screen in enumerate(bp["screens"])}
           for bp in blueprints}
    profile = {".": (0x93, "empty"), "#": (0xD3, "solid"),
               "=": (0xC0, "platform"), "~": (0xA7, "hazard")}
    actors = json.loads((ROOT / "design/actors/campaign_actors.json").read_text(encoding="utf-8"))
    image, engine, _ = build_campaign(blueprints, profile, ids, bytes(25), actors=actors)
    output, manifest = install(source, image, engine, check_rom=False)
    assert len(output) == HEADER + 16 * BANK + 16 * 0x2000, len(output)
    header = bytearray(source[:HEADER])
    header[4] = 16
    header[10] = 7  # 8 KiB volatile WRAM, no battery or NVRAM.
    assert output[:HEADER] == header
    assert manifest["workRam"]["actors"] == 0x6000
    assert manifest["workRam"]["dialogue"] == 0x6040
    assert manifest["patches"][0]["address"] == SELECTOR_SITE
    assert output[_cpu_offset(TICK_SITE):_cpu_offset(TICK_SITE) + 3] == _call(
        engine["manifest"]["fixedStubs"]["fx_tick"])
    assert output[_bank_offset(8):_bank_offset(8) + 0x4000] == image["banks"][8]
    fixed_offset = FIXED_BASE - 0xC000
    assert output[_bank_offset(15) + fixed_offset:][:len(engine["fixed"].data)] == engine["fixed"].data
    font = image["dialogue"]["chr"]
    chr_offset = HEADER + 16 * BANK + campaign_memory.FONT_CHR_BANK * 0x2000
    assert output[chr_offset:chr_offset + len(font)] == font
    occupied = bytearray(source)
    occupied[HEADER + 8 * BANK + campaign_memory.FONT_CHR_BANK * 0x2000] = 0x42
    try:
        install(bytes(occupied), image, engine, check_rom=False)
    except InstallError as error:
        assert "Font CHR target" in str(error)
    else:
        raise AssertionError("Installer overwrote occupied CHR graphics")
    # The guarded screen hook must fail closed on an unexpected image.
    try:
        install(source, image, engine, check_rom=False, enable_screen_hook=True)
    except InstallError:
        pass
    else:
        raise AssertionError("Screen hook installed without the verified digest")
    # Config split: 5000 bytes must land in banks 14 and 12.
    split = bytearray(b"\xff" * (HEADER + 16 * BANK))
    payload = bytearray(b"\x00" * 5000)
    payload[0], payload[4096], payload[4999] = 0x11, 0x22, 0x33
    write_configs(split, bytes(payload))
    offset = CONFIG_ADDRESS - 0x8000
    assert split[_bank_offset(14) + offset] == 0x11
    assert split[_bank_offset(12) + offset] == 0x22
    assert split[_bank_offset(12) + offset + 903] == 0x33
    # A modified source must fail the tick guard.
    broken = bytearray(source)
    broken[_bank_offset(7) + TICK_SITE - 0xC000] ^= 1
    try:
        install(bytes(broken), image, engine, check_rom=False)
    except InstallError:
        pass
    else:
        raise AssertionError("Modified hook site was accepted")
    print("PASS: campaign build, PRG expansion, bank placement, guarded hooks")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("self-test")
    build = sub.add_parser("build", help="ROM-free bank build")
    build.add_argument("--blueprints", type=Path, default=ROOT / "design/blueprints")
    build.add_argument("--bindings", type=Path, required=True,
                       help="Local metatile profile JSON")
    build.add_argument("--native-ids", type=Path, required=True)
    build.add_argument("--music", type=Path)
    build.add_argument("--out", type=Path, required=True)
    private = sub.add_parser("install", help="Local private cartridge")
    private.add_argument("rom", type=Path)
    private.add_argument("--blueprints", type=Path, default=ROOT / "design/blueprints")
    private.add_argument("--bindings", type=Path, required=True)
    private.add_argument("--native-ids", type=Path, required=True)
    private.add_argument("--out", type=Path, required=True)
    private.add_argument("--enable-screen-hook", action="store_true",
                         help="Install the verified $CA81 screen hook (needs a traced layout reader)")
    args = parser.parse_args()
    if args.command == "self-test":
        self_test()
        return
    blueprints = [json.loads(Path(path).read_text(encoding="utf-8"))
                  for path in sorted(glob.glob(str(args.blueprints / "*.json")))]
    ids = json.loads(args.native_ids.read_text(encoding="utf-8"))
    profile = json.loads(args.bindings.read_text(encoding="utf-8"))
    if args.command == "build":
        music = json.loads(args.music.read_text(encoding="utf-8")) if args.music else None
        image, engine, catalog = build_campaign(blueprints, profile, ids, bytes(25), music)
        if args.out.exists():
            raise SystemExit("Choose a new output directory")
        args.out.mkdir()
        for bank, data in image["banks"].items():
            (args.out / f"bank-{bank:02d}.bin").write_bytes(data)
        (args.out / "engine-fixed.bin").write_bytes(engine["fixed"].data)
        (args.out / "manifest.json").write_text(
            json.dumps(plan(image, engine), indent=2) + "\n", encoding="utf-8")
        print(f"PASS: {image['total']} segments, {len(image['banks'])} banks, "
              f"engine {len(engine['bank'].data)} bytes")
        return
    source = args.rom.read_bytes()
    validate_rom(source)
    template = config_template(source)
    actors = json.loads((ROOT / "design/actors/campaign_actors.json").read_text(encoding="utf-8"))
    image, engine, _ = build_campaign(blueprints, profile, ids, template, actors=actors, source_rom=source)
    output, manifest = install(source, image, engine,
                               enable_screen_hook=args.enable_screen_hook)
    if args.out.suffix.lower() != ".nes" or args.out.exists():
        raise SystemExit("Choose a new .nes output")
    args.out.write_bytes(output)
    manifest_path = args.out.with_suffix(".json")
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"PASS: private cartridge written ({len(output)} bytes). "
          "Original campaign and stream readers are still separate work.")


if __name__ == "__main__":
    main()
