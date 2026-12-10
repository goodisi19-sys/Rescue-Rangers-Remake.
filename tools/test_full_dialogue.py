import json
import unittest
from pathlib import Path
from build_campaign_dialogue import build
from pack_dialogue_events import pack_events

class FullDialogueTest(unittest.TestCase):
    def test_authored_campaign(self):
        root = Path(__file__).resolve().parents[1]
        catalog = json.loads((root / "localization/golden_passage_ru.json").read_text(encoding="utf-8"))
        font = json.loads((root / "localization/font_ru_uppercase_8x8.json").read_text(encoding="utf-8"))
        order = ["1-1","1-2","2-1","2-2","3-1","3-2","4-1","4-2","5-1","5-2","6-1","6-2"]
        chr_data, payload, manifest = build(catalog, font)
        events, flags = pack_events(manifest, order)
        self.assertEqual(len(chr_data), 640)
        self.assertEqual(len(manifest["scenes"]), 14)
        self.assertEqual(len(events), 113)
        self.assertEqual(events[0], 14)
        for i, scene in enumerate(manifest["scenes"]):
            record = events[1+8*i:9+8*i]
            self.assertEqual(record[0], 255 if scene["stage"] is None else order.index(scene["stage"]))
            self.assertEqual(int.from_bytes(record[1:3], "little"), scene["offset"])
            self.assertEqual(int.from_bytes(record[3:5], "little"), scene["length"])
            self.assertLessEqual(scene["offset"] + scene["length"], len(payload))
        self.assertIn("zipper_free", flags)

if __name__ == "__main__":
    unittest.main()
