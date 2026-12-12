"""Measure authored dialogue resources without assigning shared PRG/CHR addresses."""
import json
from pathlib import Path
from build_campaign_dialogue import build
from pack_dialogue_events import pack_events

ROOT = Path(__file__).resolve().parents[1]
ORDER = [f'{zone}-{part}' for zone in range(1,7) for part in (1,2)]

def requirements(catalog, font):
    chr_data, payload, manifest = build(catalog, font)
    events, flags = pack_events(manifest, ORDER)
    return {'status': 'unallocated', 'prg_payload_bytes': len(payload),
            'prg_event_bytes': len(events), 'chr_bytes': len(chr_data),
            'chr_tiles': len(chr_data)//16, 'scene_count': len(manifest['scenes']),
            'seen_bitset_bytes': (len(manifest['scenes'])+7)//8,
            'story_flag_count': len(flags), 'scenes': manifest['scenes'],
            'lifetime': 'dialogue display only; restore stock CHR mapping on exit',
            'requires': ['approved expansion PRG span', 'approved non-stock CHR span',
                         'runtime bank restore and native scene transition contract']}

if __name__ == '__main__':
    def load(name):
        return json.loads((ROOT/'localization'/name).read_text(encoding='utf-8'))
    print(json.dumps(requirements(load('golden_passage_ru.json'),
                                  load('font_ru_uppercase_8x8.json')), indent=2))
