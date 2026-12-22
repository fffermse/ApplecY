"""Run on the Live image or a Debian test machine with python3-libarchive-c and 7zip."""
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "iso/includes.chroot/usr/local/lib/applecy"))
from applecy_archives import extract, ExtractionError


class Archives(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cancel = threading.Event()
        self.archive = self.root / "Мой архив.zip"

    def test_duplicates(self):
        with ZipFile(self.archive, "w") as archive:
            archive.writestr("Пример/данные.txt", "Привет")
        for suffix in ("", " (2)"):
            folder = extract(self.archive, self.root, self.cancel)
            self.assertEqual(folder.name, "Мой архив" + suffix)
            self.assertEqual((folder / "Пример/данные.txt").read_text(), "Привет")

    def test_7z(self):
        (self.root / "a.txt").write_text("ok")
        subprocess.run(["7z", "a", "sample.7z", "a.txt"], cwd=self.root, check=True, stdout=subprocess.DEVNULL)
        folder = extract(self.root / "sample.7z", self.root, self.cancel)
        self.assertEqual((folder / "a.txt").read_text(), "ok")

    def test_unsafe(self):
        with ZipFile(self.archive, "w") as archive:
            archive.writestr("first", "one")
            archive.writestr("../out.txt", "two")
        with self.assertRaisesRegex(ExtractionError, "unsafe"):
            extract(self.archive, self.root, self.cancel)
        self.assertEqual(list(self.root.iterdir()), [self.archive])

    def test_cancelled(self):
        with ZipFile(self.archive, "w") as archive:
            archive.writestr("first", "one")
        self.cancel.set()
        with self.assertRaisesRegex(ExtractionError, "cancelled"):
            extract(self.archive, self.root, self.cancel)
        self.assertEqual(list(self.root.iterdir()), [self.archive])

    def test_download(self):
        self.archive.write_text("<html>error</html>")
        with self.assertRaisesRegex(ExtractionError, "download"):
            extract(self.archive, self.root, self.cancel)


if __name__ == "__main__":
    unittest.main()
