"""Launch packaged games on the active desktop without switching monitor modes."""
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile

GAMES = ("freedoom1", "freedoom2", "neverball", "lbreakouthd")


def settings(path, values, separator):
    """Update video keys only, retaining scores, controls and unrelated options."""
    path.parent.mkdir(parents=True, exist_ok=True)
    old = path.read_text(errors="surrogateescape") if path.exists() else ""
    text = old
    for key, value in values.items():
        pattern = r"(?m)^[ \t]*" + key + r"(?:[ \t]*=|[ \t]+).*"
        line = key + separator + str(value)
        text, count = re.subn(pattern, line, text)
        if not count:
            text += ("" if not text or text.endswith("\n") else "\n") + line + "\n"
    if text != old:
        with tempfile.NamedTemporaryFile("w", dir=path.parent, errors="surrogateescape", delete=False) as f:
            f.write(text)
        Path(f.name).replace(path)


def command(game, width, height, home):
    if game not in GAMES:
        raise ValueError(game)
    if game.startswith("freedoom"):
        (home / ".local/share/dsda-doom").mkdir(parents=True, exist_ok=True)
        return ["/usr/games/dsda-doom", "-iwad", "/usr/share/games/doom/" + game + ".wad",
                "-fullscreen", "-width", str(width), "-height", str(height)]
    if game == "neverball":
        settings(home / ".neverball/neverballrc",
                 {"fullscreen": 1, "width": width, "height": height}, " ")
    else:
        folder = home / ".lbreakouthd"
        for name in ("themes", "levels"):
            (folder / name).mkdir(parents=True, exist_ok=True)
        settings(folder / "lbreakouthd.conf", {"mode": 0}, "=")
    return ["/usr/games/" + game]


def main(game):
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk
    from applecy_ui import tr
    display = Gdk.Display.get_default()
    monitor = display.get_primary_monitor() or display.get_monitor(0)
    rect = monitor.get_geometry()
    try:
        args = command(game, rect.width, rect.height, Path.home())
        drivers = [d for d, key in (("wayland", "WAYLAND_DISPLAY"), ("x11", "DISPLAY")) if os.getenv(key)]
        for driver in drivers or [None]:
            env = os.environ.copy()
            if driver:
                env["SDL_VIDEODRIVER"] = driver
            env["SDL_VIDEO_HIGHDPI_DISABLED"] = "1"
            process = subprocess.Popen(args, env=env)
            try:
                if process.wait(timeout=5) == 0:
                    return 0
            except subprocess.TimeoutExpired:
                return process.wait()
    except OSError as exc:
        print(exc, file=sys.stderr)
    dialog = Gtk.MessageDialog(message_type=Gtk.MessageType.ERROR, buttons=Gtk.ButtonsType.CLOSE,
                               text=tr("Не удалось запустить игру", "Game could not start"))
    dialog.format_secondary_text(f"{game} · {rect.width} × {rect.height}")
    dialog.run()
    dialog.destroy()
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
