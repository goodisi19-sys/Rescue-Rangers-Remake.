#!/usr/bin/env python3
"""Host contract tests for the soundtrack adapter; no game ROM."""
import unittest
from unittest.mock import patch
import music_campaign_entry as m

class MusicEntryTest(unittest.TestCase):
    def setUp(self):
        self.catalog={"order":["1-1","1-2"]}
        self.configs={"1-2":bytes(range(25)), "1-1":bytes(reversed(range(25)))}
        self.profile={"bakery":"1-1","cellar":"5-1"}
    def test_only_music_byte_and_order(self):
        with patch.object(m,"build_stage_music",return_value=bytes([3,7])):
            route=m.bind_configs(self.catalog,self.profile,b"test",self.configs)
        for stage,cmd,config in zip(self.catalog["order"],[3,7],route):
            original=self.configs[stage]
            self.assertEqual(config[:19],original[:19])
            self.assertEqual(config[19],cmd)
            self.assertEqual(config[20:],original[20:])
    def test_missing_extra_or_invalid(self):
        with patch.object(m,"build_stage_music",return_value=bytes([3,7])):
            for configs in ({"1-1":bytes(25)},dict(self.configs,extra=bytes(25)),dict(self.configs,**{"1-1":bytes(24)})):
                with self.assertRaises(ValueError):
                    m.bind_configs(self.catalog,self.profile,b"test",configs)
    def test_private_route_receives_bound_configs(self):
        with patch.object(m,"build_stage_music",return_value=bytes([3,7])), patch.object(m,"build_entry",return_value=b"cart") as build:
            self.assertEqual(m.build_music_entry(b"source",self.catalog,self.profile,self.configs,cartridge=b"expanded"),b"cart")
            args,kwargs=build.call_args
            self.assertEqual(args[0],b"source")
            self.assertEqual([x[19] for x in args[1]],[3,7])
            self.assertEqual(kwargs["cartridge"],b"expanded")
    def test_current_selector_limit(self):
        order=[str(i) for i in range(m.MAX_ROUTE+1)]
        with patch.object(m,"build_stage_music",return_value=bytes(len(order))):
            with self.assertRaises(ValueError):
                m.bind_configs({"order":order},{},b"test",{s:bytes(25) for s in order})

if __name__=="__main__":
    unittest.main()
