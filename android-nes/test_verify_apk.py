"""Exercise both packaging modes with synthetic ZIP entries."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from verify_apk import PRIVATE_FILES, PRIVATE_PREFIX, REQUIRED_FILES, verify_apk


class VerifyApkTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.apk = self.directory / "fixture.apk"
        self.entries = dict.fromkeys(REQUIRED_FILES, b"fixture")

    def write_apk(self):
        with ZipFile(self.apk, "w") as archive:
            for name, content in self.entries.items():
                archive.writestr(name, content)

    def test_rom_free_apk_rejects_cartridge_and_private_metadata(self):
        self.write_apk()
        verify_apk(self.apk)
        for name in ("assets/other.NES", PRIVATE_PREFIX + "expansion.sha256", "assets/test.ips"):
            with self.subTest(name=name):
                self.entries[name] = b"unexpected"
                self.write_apk()
                with self.assertRaisesRegex(ValueError, "Unexpected game data"):
                    verify_apk(self.apk)
                del self.entries[name]

    def test_private_apk_requires_exact_entries_and_content(self):
        for name in PRIVATE_FILES:
            data = name.encode("ascii")
            (self.directory / name).write_bytes(data)
            self.entries[PRIVATE_PREFIX + name] = data
        self.entries[PRIVATE_PREFIX] = b""
        self.write_apk()
        verify_apk(self.apk, self.directory)

        self.entries[PRIVATE_PREFIX + "expansion.nes"] = b"changed"
        self.write_apk()
        with self.assertRaisesRegex(ValueError, "differs from its verified input"):
            verify_apk(self.apk, self.directory)

        del self.entries[PRIVATE_PREFIX + "original.nes"]
        self.write_apk()
        with self.assertRaisesRegex(ValueError, "Expected one APK entry"):
            verify_apk(self.apk, self.directory)


if __name__ == "__main__":
    unittest.main()
