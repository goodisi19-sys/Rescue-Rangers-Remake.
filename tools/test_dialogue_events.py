import unittest
from dialogue_events import dispatch, complete

class DialogueEventsTest(unittest.TestCase):
    def test_story_gate_and_one_shot(self):
        manifest = {"scenes": [
            {"id": "rescue", "stage": "3-2", "offset": 0, "length": 20,
             "requires": ["mepps_defeated"], "sets": ["zipper_free"]},
            {"id": "finale", "stage": "6-2", "offset": 20, "length": 30,
             "requires": ["zipper_free", "fatcat_defeated"]}]}
        flags, seen = set(), set()
        self.assertIsNone(dispatch(manifest, "rescue", "3-2", flags, seen))
        flags.add("mepps_defeated")
        pending = dispatch(manifest, "rescue", "3-2", flags, seen)
        self.assertNotIn("zipper_free", flags)
        flags, seen = complete(pending, flags, seen)
        self.assertIn("zipper_free", flags)
        self.assertIsNone(dispatch(manifest, "rescue", "3-2", flags, seen))
        self.assertIsNone(dispatch(manifest, "finale", "6-2", flags, seen))
        self.assertIsNotNone(dispatch(manifest, "finale", "6-2",
                                     flags | {"fatcat_defeated"}, seen))
        with self.assertRaises(ValueError):
            dispatch(manifest, "rescue", "1-1", flags, seen)

if __name__ == "__main__":
    unittest.main()
