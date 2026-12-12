"""Regression for P1-CAP: correct libretro format, pitch and frame ownership."""
import tempfile
from pathlib import Path
import unittest
from PIL import Image

from verify_pal_runtime_route import _capture_writer


class CaptureWriterTest(unittest.TestCase):
    def test_pixel_formats_pitch_and_no_duplicate_labels(self):
        # Packed red/green pixels, two rows, with deliberately nonzero padding.
        cases = (
            (0, bytes.fromhex("007c e003"), 2),  # 0RGB1555
            (1, bytes((0, 0, 255, 0, 0, 255, 0, 0)), 4),  # XRGB8888
            (2, bytes.fromhex("00f8 e007"), 2),  # RGB565
        )
        for fmt, row, stride in cases:
            with self.subTest(format=fmt), tempfile.TemporaryDirectory() as temp:
                capture, paths = _capture_writer(Path(temp))
                pitch = 2 * stride + 4
                pixels = (row + b"\x7f" * 4) * 2
                capture(699, pixels, 2, 2, pitch, fmt)
                self.assertEqual(paths, [])
                capture(700, pixels, 2, 2, pitch, fmt)
                capture(700, bytes(pitch * 2), 2, 2, pitch, fmt)
                self.assertEqual(len(paths), 1)
                with Image.open(paths[0]) as image:
                    self.assertEqual(image.size, (2, 2))
                    for y in range(2):
                        self.assertEqual(image.getpixel((0, y)), (255, 0, 0))
                        self.assertEqual(image.getpixel((1, y)), (0, 255, 0))


if __name__ == "__main__":
    unittest.main()
