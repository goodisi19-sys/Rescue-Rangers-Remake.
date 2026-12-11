#!/usr/bin/env python3
"""Verify stock soundtrack binding through the native packer without a ROM."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from inspect_pal_music import MAIN_AREA_ADDRESSES
from native_campaign_build import STOCK_PROFILE, InstallError, build_campaign, install, _synthetic_source
from engine_pack import CONFIG_BASE, CONFIG_STRIDE, manifest as engine_manifest, CampaignError

class NativeStockMusicTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root=Path(__file__).resolve().parents[1]
        cls.blueprints=[json.loads(path.read_text(encoding="utf-8")) for path in sorted((root/"design/blueprints").glob("*.json"))]
        cls.ids={bp["stage"]:{s["id"]:i+1 for i,s in enumerate(bp["screens"])} for bp in cls.blueprints}
        cls.bindings={".":(0x93,"empty"),"#":(0xd3,"solid"),"=":(0xc0,"platform"),"~":(0xa7,"hazard")}
        cls.template=bytes(25)
        cls.profile=json.loads(STOCK_PROFILE.read_text(encoding="utf-8"))
        # Synthetic distinct values; actual PAL bytes come only from the user's ROM.
        cls.areas={key:{"music_byte":i+1} for i,key in enumerate(MAIN_AREA_ADDRESSES)}
    def test_every_segment_config_and_stage_table(self):
        with patch("pal_campaign_data.inspect_music",return_value=self.areas) as inspect, patch("native_campaign_build.resolve_room_cues",return_value={"bonus":0x1c,"boss_intro":0x0d}) as rooms:
            image,engine,catalog=build_campaign(self.blueprints,self.bindings,self.ids,self.template,source_rom=b"synthetic")
        inspect.assert_called_once_with(b"synthetic")
        rooms.assert_called_once_with(b"synthetic")
        self.assertEqual(len(catalog["order"]),12)
        expected={s:self.areas[self.profile[catalog["stages"][s]["assignments"]["music"]]]["music_byte"] for s in catalog["order"]}
        self.assertEqual(len(image["segments"]),46)
        self.assertEqual(sum(s["kind"]=="bonus" for s in image["segments"]),12)
        for i,segment in enumerate(image["segments"]):
            cue=0x1c if segment["kind"]=="bonus" else expected[segment["stage"]]
            self.assertEqual(segment["music"],cue)
            self.assertEqual(image["configs"][i*CONFIG_STRIDE+19],cue)
            if segment["kind"]=="bonus":
                self.assertEqual(image["segments"][i+1]["stage"],segment["stage"])
                self.assertEqual(image["configs"][(i+1)*CONFIG_STRIDE+19],expected[segment["stage"]])
        for stage,record in zip(catalog["order"],image["stages"]):
            self.assertEqual(record["music"],expected[stage])
        self.assertEqual([s["music"] for s in engine_manifest(image)["segments"]],[s["music"] for s in image["segments"]])
        source=_synthetic_source()
        output,_=install(source,image,engine,check_rom=False)
        start=16+14*0x4000+(CONFIG_BASE-0x8000)
        self.assertEqual(output[start:start+len(image["configs"])],image["configs"])
    def test_private_install_rejects_unexpected_dispatcher(self):
        source = _synthetic_source()
        with patch("native_campaign_build.enable_wram", return_value=b"synthetic"):
            with self.assertRaisesRegex(InstallError, "Unexpected stock sound-command routine"):
                install(source, {}, {})

    def test_no_private_numeric_override(self):
        with self.assertRaises(InstallError):
            build_campaign(self.blueprints,self.bindings,self.ids,self.template,{"1-1":0},source_rom=b"synthetic")
    def test_reject_incomplete_numeric_music(self):
        with self.assertRaises(CampaignError):
            build_campaign(self.blueprints,self.bindings,self.ids,self.template,{"1-1":1})
    def test_source_profile_fail_closed(self):
        with patch("pal_campaign_data.inspect_music",return_value={}):
            with self.assertRaises(ValueError):
                build_campaign(self.blueprints,self.bindings,self.ids,self.template,source_rom=b"synthetic")

if __name__=="__main__":
    unittest.main()
