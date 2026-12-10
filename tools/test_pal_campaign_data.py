import unittest
from unittest.mock import patch

from pal_campaign_data import build_stage_music, set_config_music


class PalCampaignMusicTest(unittest.TestCase):
    def setUp(self):
        self.catalog = {
            "schema": 1,
            "entry": "1-1",
            "order": ["1-1", "1-2"],
            "unresolvedNext": None,
            "stages": {
                "1-1": {"exitTo": "1-2", "assignments": {"music": "bakery"}},
                "1-2": {"exitTo": None, "assignments": {"music": "cellar"}},
            },
        }
        self.profile = {"bakery": "1-1", "cellar": "2-1"}
        self.sources = {"1-1": {"music_byte": 4}, "2-1": {"music_byte": 8}}

    def test_emits_music_in_campaign_order(self):
        with patch("pal_campaign_data.inspect_music", return_value=self.sources) as inspect:
            self.assertEqual(build_stage_music(self.catalog, self.profile, b"source"), b"\x04\x08")
            inspect.assert_called_once_with(b"source")

    def test_rejects_unbound_cue_and_missing_original_area(self):
        with patch("pal_campaign_data.inspect_music", return_value=self.sources):
            with self.assertRaisesRegex(ValueError, "unbound music cue"):
                build_stage_music(self.catalog, {"bakery": "1-1"}, b"source")
            with self.assertRaisesRegex(ValueError, "unknown original PAL area"):
                build_stage_music(self.catalog, {"bakery": "0-0"}, b"source")

    def test_rejects_partial_or_wrong_order_catalog(self):
        self.catalog["unresolvedNext"] = "2-1"
        with self.assertRaisesRegex(ValueError, "complete campaign"):
            build_stage_music(self.catalog, self.profile, b"source")
        self.catalog["unresolvedNext"] = None
        self.catalog["order"].reverse()
        with self.assertRaisesRegex(ValueError, "does not match"):
            build_stage_music(self.catalog, self.profile, b"source")

    def test_updates_only_native_music_byte(self):
        config = bytes(range(25))
        self.assertEqual(set_config_music(config, 63), config[:19] + b"\x3f" + config[20:])
        with self.assertRaisesRegex(ValueError, "25-byte"):
            set_config_music(config[:-1], 63)
        with self.assertRaisesRegex(ValueError, "configuration byte"):
            set_config_music(config, True)


if __name__ == "__main__":
    unittest.main()
