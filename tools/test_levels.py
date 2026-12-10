#!/usr/bin/env python3
"""Regression tests for level structure, visuals, music and the readiness matrix."""
import unittest

import level_audit
import level_matrix
import level_preview
import stock_music


class LevelAuditTest(unittest.TestCase):
    def test_all_twelve_levels(self):
        level_audit.self_test()
        self.assertTrue(True)

    def test_visual_themes(self):
        level_preview.self_test()
        self.assertTrue(True)

    def test_stock_music(self):
        stock_music.self_test()
        self.assertTrue(True)

    def test_readiness_matrix(self):
        level_matrix.self_test()
        matrix = level_matrix.build()
        self.assertEqual(len(matrix["levels"]), 12)
        self.assertEqual(sum(1 for row in matrix["levels"] if row["boss"]), 4)
        self.assertTrue(all(row["checks"]["music"] == "PASS_STATIC"
                            for row in matrix["levels"]))
        self.assertTrue(all(row["checks"]["geometry"] == "PASS_STATIC"
                            for row in matrix["levels"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
