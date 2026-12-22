"""Run in the GTK test session with Averon assets installed."""
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import Mock
import re

LIB = Path(__file__).resolve().parents[1] / "iso/includes.chroot/usr/local/lib/applecy"
if not LIB.exists():
    LIB = Path("/usr/local/lib/applecy")
sys.path.insert(0, str(LIB))
browser = runpy.run_path(str(LIB / "applecy-egle"), run_name="VeloraTest")
files = runpy.run_path(str(LIB / "applecy-files"), run_name="PathfinderTest")


class Shell(unittest.TestCase):
    def test_home(self):
        for night in (False, True):
            page = browser["BrowserWindow"].home_markup(True, night)
            self.assertEqual(re.findall(r'<a href="([^"]+)"', page), ["https://www.openstreetmap.org/"])
            self.assertNotIn("{{", page)
            self.assertNotIn("data:image", page)
            self.assertIn('class="night"' if night else 'class="day"',page)

    def test_address(self):
        address = browser["address"]
        self.assertEqual(address("example.org"), "https://example.org")
        self.assertIsNone(address("file:///etc/passwd"))
        self.assertTrue(address("Карта мира").startswith("https://duckduckgo.com/?q="))

    def test_info(self):
        ui = Mock()
        field = Mock()
        for value in (" info ", "ИНФО", "/.averon/INFO", "/.applecy/INFO/"):
            with self.subTest(value=value):
                field.get_text.return_value = value
                ui.browse.reset_mock()
                files["Files"].open_address(ui, field)
                ui.browse.assert_called_once()
                self.assertEqual(ui.browse.call_args.args[0].get_path(), "/.averon/INFO")

    def test_service_files(self):
        item = files["system_item"]
        self.assertTrue(item("/", "proc"))
        self.assertTrue(item("/media/disc", "Windows", True))
        self.assertFalse(item("/home/a/Documents", "Windows"))
        self.assertFalse(item("/", "Projects"))

    def test_icons(self):
        root = LIB.parents[2]
        names = set()
        for desktop in (LIB.parents[1] / "share/applications").glob("*.desktop"):
            if not desktop.name.startswith(("org.applecy.", "org.averon.", "applecy-preferences")):
                continue
            icon = re.search(r"^Icon=(.*)", desktop.read_text(), re.M).group(1)
            self.assertNotIn(icon,names)
            self.assertTrue((root / icon.removeprefix("/usr/")).is_file(), icon)
            names.add(icon)
        self.assertGreaterEqual(len(names),16)


if __name__ == "__main__":
    unittest.main()
