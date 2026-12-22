"""Resolve a user-selected data drive without writing into an unmounted path."""
from pathlib import Path

from applecy_state import load, save
from gi.repository import GLib

STATE = "data-drive.json"
FOLDER = "Averon Files"


def selected_mount():
    state = load(STATE, {})
    path = state.get("mount")
    return Path(path) if isinstance(path, str) and path.startswith("/") else None


def data_folder(mount):
    if not mount.is_mount() or mount == Path("/"):
        raise OSError("drive is not mounted")
    legacy = mount / "ApplecY Files"
    folder = mount / FOLDER
    if legacy.is_dir() and not folder.exists():
        folder = legacy
    if folder.resolve().parent != mount.resolve() or folder.is_symlink():
        raise OSError("invalid data folder")
    return folder


def drive_downloads(mount):
    parent = data_folder(mount)
    folder = parent / "Downloads"
    if folder.is_symlink() or folder.resolve().parent != parent.resolve():
        raise OSError("invalid downloads folder")
    return folder


def select_drive(mount):
    folder = drive_downloads(mount)
    folder.mkdir(parents=True, exist_ok=True)
    if not save(STATE, {"mount": str(mount)}):
        raise OSError("could not save the selected drive")
    return folder.parent


def use_profile():
    return save(STATE, {})


def download_folder():
    mount = selected_mount()
    if mount:
        return drive_downloads(mount)
    directory = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD)
    return Path(directory) if directory and Path(directory) != Path.home() else Path.home() / "Downloads"
