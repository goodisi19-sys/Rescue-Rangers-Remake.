import unittest
from build_campaign_dialogue import build

class DialogueBuildTest(unittest.TestCase):
    def setUp(self):
        self.font = {c: ["00000000"] * 8 for c in "АБ: "}
        self.catalog = {"scenes": [
            {"id": "intro", "lines": [["а", "б а"]], "sets": ["seen"]},
            {"id": "exit", "stage": "1-1", "lines": [["б", "а"]],
             "requires": ["seen"]}]}

    def test_roundtrip(self):
        chr_data, payload, manifest = build(self.catalog, self.font, 16)
        self.assertEqual(len(chr_data), 64)
        self.assertEqual(manifest["glyphs"]["А"], 16)
        reverse = {v: k for k, v in manifest["glyphs"].items()}
        decoded = []
        end = 0
        for scene in manifest["scenes"]:
            self.assertEqual(scene["offset"], end)
            end += scene["length"]
            record = payload[scene["offset"]:end]
            pos, rows = 1, []
            for _ in range(record[0]):
                length = record[pos]
                pos += 1
                rows.append("".join(reverse[v] for v in record[pos:pos+length]))
                pos += length
            self.assertEqual(pos, len(record))
            decoded.append(rows)
        self.assertEqual(end, len(payload))
        self.assertEqual(decoded, [["А:", "Б А"], ["Б:", "А"]])
        self.assertEqual(manifest["scenes"][1]["requires"], ["seen"])

    def test_missing_glyph(self):
        del self.font["Б"]
        with self.assertRaises(ValueError):
            build(self.catalog, self.font)

    def test_tile_overflow(self):
        with self.assertRaises(ValueError):
            build(self.catalog, self.font, 254)

if __name__ == "__main__":
    unittest.main()
