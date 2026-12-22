"""Integration checks with a temporary home and a private GTK session."""
from pathlib import Path
import runpy
import sys
import tempfile
import time
import unittest
from unittest.mock import patch, Mock

LIB=Path(__file__).resolve().parents[1]/"iso/includes.chroot/usr/local/lib/applecy"
if not LIB.exists():
    LIB=Path("/usr/local/lib/applecy")
sys.path.insert(0,str(LIB))
files=runpy.run_path(str(LIB/"applecy-files"),run_name="TransferFiles")
web=runpy.run_path(str(LIB/"applecy-egle"),run_name="TransferWeb")
store=runpy.run_path(str(LIB/"applecy-applications"),run_name="TransferApps")
import applecy_documents as docs
from gi.repository import Gio, GLib, Gtk


def file(path):
    return Gio.File.new_for_path(str(path))


class Transfers(unittest.TestCase):
    def test_create_and_copy(self):
        with tempfile.TemporaryDirectory() as root:
            folder=Path(root)/"Новая папка"
            folder.mkdir()
            for template in docs.templates():
                with patch.object(docs,"ask_text",return_value="Отчёт"):
                    target=docs.create(None,file(folder),template)
                    with self.assertRaises(GLib.Error):
                        docs.create(None,file(folder),template)
                self.assertEqual(Path(target.get_path()).read_bytes(),template[-1])
            transfer=files["transfer_item"]
            transfer(file(folder),file(root),False)
            copied=folder.with_name(folder.name+" (2)")
            self.assertEqual(len(list(copied.iterdir())),len(docs.templates()))
            transfer(file(copied/"Отчёт.txt"),file(folder),True)
            self.assertTrue((folder/"Отчёт (2).txt").is_file())
            with self.assertRaises(ValueError):
                transfer(file(folder),file(folder),False)
            self.assertFalse(any(Path(root).glob(".applecy-copy-*")))

    def test_paths(self):
        app=files["FilesApp"]()
        app.set_flags(Gio.ApplicationFlags.NON_UNIQUE)
        self.assertTrue(app.register(None))
        view=files["Files"](file("/"),app)
        def loaded(where):
            deadline=time.monotonic()+3
            while not view.location_ready and time.monotonic()<deadline:
                GLib.MainContext.default().iteration(False)
            self.assertTrue(view.location_ready)
            self.assertEqual(view.location.get_path(),where)
        try:
            loaded("/")
            names={row.file.get_basename() for row in view.list.get_children()}
            self.assertIn("home",names)
            self.assertNotIn("proc",names)
            view.address.set_text("~")
            view.open_address(view.address)
            loaded(str(Path.home()))
            view.previous(None)
            loaded("/")
            view.next_folder(None)
            loaded(str(Path.home()))
            view.address.set_text("Системный диск")
            view.open_address(view.address)
            loaded("/")
        finally:
            view.window.destroy()

    def test_downloads(self):
        name=web["download_name"]
        long=name("письмо"*60+".zip")
        self.assertLessEqual(len(long.encode()),220)
        self.assertTrue(long.endswith(".zip"))
        self.assertEqual(name("../.hidden"),"hidden")
        self.assertEqual(name(".."),"download")
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"письмо.txt"
            path.write_text("старое")
            ui=Mock(downloads={},download_rows=Gtk.Box(),download_empty=Gtk.Label())
            task=Mock()
            web["BrowserWindow"].start_download(ui,task,path.parent,path.name)
            task.set_destination.assert_called_once_with(path.with_name("письмо (2).txt").as_uri())
            task.set_allow_overwrite.assert_called_once_with(False)
            self.assertEqual(path.read_text(),"старое")

    def test_catalog(self):
        app=store["Applications"]()
        container=Gtk.Box()
        app.build_catalog(container)
        app.refresh_catalog()
        self.assertEqual(len(app.catalog_actions),len(store["CATALOG"]))
        for name,action in app.catalog_actions.items():
            present=store["package_installed"](name)
            self.assertEqual(action.get_sensitive(),not present or bool(action.launcher))
            if present and store["desktop_entry"](name):
                self.assertIsNotNone(action.launcher)
        container.destroy()


if __name__=="__main__":
    unittest.main()
