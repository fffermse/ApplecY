"""Desktop smoke tests. Run in an ApplecY graphical test session."""
from pathlib import Path
import runpy
import sys
import unittest
from io import BytesIO
from zipfile import ZipFile
from xml.etree import ElementTree
from unittest.mock import patch

LIB = Path(__file__).resolve().parents[1] / "iso/includes.chroot/usr/local/lib/applecy"
if not LIB.exists():
    LIB = Path("/usr/local/lib/applecy")
sys.path.insert(0, str(LIB))
from applecy_office import blank
from applecy_ui import Gtk
from gi.repository import Gio


class Ocean(unittest.TestCase):
    def test_templates(self):
        for kind in ("text", "spreadsheet", "presentation"):
            with ZipFile(BytesIO(blank(kind))) as package:
                self.assertEqual(package.namelist()[0], "mimetype")
                self.assertEqual(package.read("mimetype"), b"application/vnd.oasis.opendocument." + kind.encode())
                for name in package.namelist()[1:]:
                    ElementTree.fromstring(package.read(name))

    def test_surf(self):
        game = runpy.run_path(str(LIB / "applecy-surf"))["Surf"]
        with patch.dict(game.__init__.__globals__, load=lambda *_: 0, save=lambda *_: True):
            surf = game()
            self.assertEqual(surf.mode, "banner")
            surf.action()
            surf.action()
            for _ in range(25):
                surf.step(.016)
            self.assertGreater(surf.height, 100)
            surf.objects = [[185, False]]
            surf.step(.01)
            self.assertEqual(surf.score, 5)
            surf.blur()
            self.assertEqual(surf.mode, "pause")
            surf.action()
            surf.height = surf.v = 0
            surf.objects = [[185, True]]
            surf.step(.01)
            self.assertEqual((surf.mode, surf.best), ("over",5))
            surf.action()
            self.assertEqual((surf.score, surf.height), (0,0))
            surf.view.hide()

    def test_find(self):
        app = Gtk.Application(application_id="org.applecy.FolioTest", flags=Gio.ApplicationFlags.NON_UNIQUE)
        app.register(None)
        editor = runpy.run_path(str(LIB / "applecy-editor"))["Editor"](app)
        editor.buffer.set_text("Волна и волна")
        editor.search.set_text("волна")
        for offset in (0, 8, 0):
            editor.find_next(editor.search)
            self.assertEqual(editor.buffer.get_selection_bounds()[0].get_offset(), offset)
        editor.window.destroy()


if __name__ == "__main__":
    unittest.main()
