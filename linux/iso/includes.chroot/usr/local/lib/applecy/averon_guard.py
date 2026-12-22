"""Protect host disks from accidental changes in the Live desktop.

The shared PIN is a UI interlock, not encryption or an administrator password.
"""
import os
from pathlib import Path
import stat
from gi.repository import GLib
from applecy_ui import ask_text, tr


def protected(device):
    node = Path("/sys/dev/block") / f"{os.major(device)}:{os.minor(device)}"
    if not node.exists() or device == os.stat("/").st_dev:
        return False
    node = node.resolve()
    if any(item.startswith("usb") for item in node.parts):
        return False
    for part in (node, node.parent):
        flag = part / "removable"
        if flag.exists() and flag.read_text().strip() == "1":
            return False
    return not node.name.startswith(("loop", "ram", "zram", "sr"))


def permit(parent, path, report, block=False):
    if not path:
        return True
    try:
        info = os.stat(path)
        if block and not stat.S_ISBLK(info.st_mode):
            return False
        device = info.st_rdev if block else info.st_dev
        if not protected(device):
            return True
        if not block and not (os.statvfs(path).f_flag & os.ST_RDONLY):
            report(tr("Диск подключён для записи. Отключите его и подключите в режиме чтения.",
                      "This disk is writable. Reconnect it as read-only."))
            return False
        folder = Path(GLib.get_user_runtime_dir()) / "averon-drives"
        folder.mkdir(mode=0o700, exist_ok=True)
        session = os.getenv("XDG_SESSION_ID") or Path(os.getenv("AVERON_STARTUP", "")).name or str(os.getpid())
        token = folder / f"{session}-{device}"
        if token.is_file():
            return True
        value = ask_text(parent, "Drive Access",
                         tr("Внутренний диск · только чтение\nВведите PIN для доступа до конца сеанса.",
                            "Internal disk · read only\nEnter PIN for access until sign-out."), password=True)
        if value == "1234":
            token.touch(mode=0o600)
            return True
        if value is not None:
            report(tr("Неверный PIN накопителя.", "Incorrect drive PIN."))
    except FileNotFoundError:
        return not block  # let Pathfinder report a missing folder
    except OSError:
        report(tr("Не удалось проверить накопитель.", "Unable to verify the drive."))
    return False
