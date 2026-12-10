"""Host-side segment routing regression tests."""
import copy
import unittest
from test_pal_campaign_layout import NativeLayoutTest
from pal_campaign_layout import bind_campaign_layout
from pal_segment_routes import resolve_segments


class SegmentRoutesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        NativeLayoutTest.setUpClass()
        cls.order = NativeLayoutTest.catalog["order"]
        _, cls.manifests = bind_campaign_layout(
            NativeLayoutTest.catalog, NativeLayoutTest.bindings)

    def test_all_edges_resolve(self):
        routes = resolve_segments(self.order, self.manifests)
        self.assertEqual(len(routes), 12)
        for i, route in enumerate(routes):
            self.assertEqual(route["stage_index"], i)
            expected = self.order[i + 1] if i + 1 < len(self.order) else None
            self.assertEqual(route["next_stage"], expected)
            manifest = self.manifests[route["stage"]]
            self.assertEqual(len(route["edges"]), len(manifest["transitions"]))
            for edge in route["edges"]:
                for key, screen in (("from_slot", "source"), ("to_slot", "target")):
                    row, x, y, ordinal = edge[key]
                    self.assertEqual(manifest["rows"][row]["slots"][edge[screen]],
                                     (x, y, ordinal))

    def test_missing_door_return_rejected(self):
        manifests = copy.deepcopy(self.manifests)
        for manifest in manifests.values():
            for i, edge in enumerate(manifest["transitions"]):
                if edge[2] == "return":
                    del manifest["transitions"][i]
                    with self.assertRaises(ValueError):
                        resolve_segments(self.order, manifests)
                    return
        self.fail("No bonus return in authored campaign")

    def test_duplicate_stage_rejected(self):
        with self.assertRaises(ValueError):
            resolve_segments(self.order + self.order[:1], self.manifests)


if __name__ == "__main__":
    unittest.main()
