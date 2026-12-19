"""User folders and desktop links shared by the ApplecY shell."""
from hashlib import sha256
import fcntl
from pathlib import Path
from time import time_ns

from applecy_ui import tr
from applecy_state import load, save
from applecy_storage import data_folder, download_folder, selected_mount
from gi.repository import Gio, GLib

LIB = "/usr/local/lib/applecy/"
LINKS = "desktop-links.json"


def desktop_dir():
    path = Path(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DESKTOP) or Path.home() / "Desktop")
    # xdg-user-dirs can map a disabled directory to HOME.
    return Path.home() / "Desktop" if path == Path.home() else path


def places():
    home = Path(GLib.get_home_dir())
    rows = [(tr("Мои файлы", "Home"), "home", home)]
    rows.append((tr("Рабочий стол", "Desktop"), "computer", desktop_dir()))
    mount = selected_mount()
    try:
        if mount:
            rows.append((tr("Файлы на диске", "Files on drive"), "computer", data_folder(mount)))
    except OSError:
        pass
    for directory, fallback, icon, ru, en in (
        (GLib.UserDirectory.DIRECTORY_DOCUMENTS, "Documents", "editor", "Документы", "Documents"),
        (GLib.UserDirectory.DIRECTORY_DOWNLOAD, "Downloads", "files", "Загрузки", "Downloads"),
        (GLib.UserDirectory.DIRECTORY_PICTURES, "Pictures", "photos", "Изображения", "Pictures"),
        (GLib.UserDirectory.DIRECTORY_MUSIC, "Music", "music", "Музыка", "Music"),
        (GLib.UserDirectory.DIRECTORY_VIDEOS, "Videos", "window", "Видео", "Videos"),
    ):
        try:
            path = download_folder() if directory == GLib.UserDirectory.DIRECTORY_DOWNLOAD else (
                Path(GLib.get_user_special_dir(directory) or home / fallback))
        except OSError:
            continue
        if path != home:
            rows.append((tr(ru, en), icon, path))
    return rows


def links():
    return {key: value for key, value in load(LINKS, {}).items() if isinstance(value, dict)
            and all(isinstance(value.get(field), str) for field in ("name", "kind", "target"))
            and value["kind"] in {"app", "folder", "file"}}


def pin(name, kind, target):
    state = Path(GLib.get_user_config_dir(), "applecy")
    try:
        state.mkdir(parents=True, exist_ok=True)
        with (state / "desktop-links.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            entries = links()
            key = "link-" + sha256(f"{kind}\0{target}".encode()).hexdigest()[:24]
            if key not in entries and len(entries) >= 50:
                return False
            entries[key] = {"name": name, "kind": kind, "target": target, "pinned": time_ns()}
            return save(LINKS, entries)
    except OSError:
        return False


def open_link(entry, context=None):
    if entry["kind"] == "app":
        app = Gio.DesktopAppInfo.new(entry["target"])
        if app is None:
            return False
        return app.launch([], context)
    file = Gio.File.new_for_uri(entry["target"])
    if entry["kind"] == "folder":
        Gio.Subprocess.new((LIB + "applecy-files", file.get_uri()), Gio.SubprocessFlags.NONE)
        return True
    return Gio.AppInfo.launch_default_for_uri(file.get_uri(), context)
