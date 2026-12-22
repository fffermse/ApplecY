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


def game_display(display):
    count = display.get_n_monitors()
    index = int(os.getenv("AVERON_GAME_MONITOR", "0"))
    if not 0 <= index < count:
        index = 0
    windowed = os.getenv("AVERON_GAME_WINDOWED", "1" if count > 1 else "0") == "1"
    return index, display.get_monitor(index).get_geometry(), windowed


def present_game(window):
    index, rect, windowed = game_display(window.get_display())
    if windowed:
        window.set_default_size(min(960, rect.width * 4 // 5), min(540, rect.height * 3 // 4))
    else:
        window.fullscreen_on_monitor(window.get_screen(), index)


def command(game, width, height, home, windowed=False):
    if windowed:
        width, height = min(1280, width * 4 // 5), min(720, height * 3 // 4)
    if game not in GAMES:
        raise ValueError(game)
    if game.startswith("freedoom"):
        (home / ".local/share/dsda-doom").mkdir(parents=True, exist_ok=True)
        return ["/usr/games/dsda-doom", "-iwad", "/usr/share/games/doom/" + game + ".wad",
                "-window" if windowed else "-fullscreen", "-width", str(width), "-height", str(height)]
    if game == "neverball":
        settings(home / ".neverball/neverballrc",
                 {"fullscreen": int(not windowed), "width": width, "height": height}, " ")
    else:
        folder = home / ".lbreakouthd"
        for name in ("themes", "levels"):
            (folder / name).mkdir(parents=True, exist_ok=True)
        settings(folder / "lbreakouthd.conf", {"mode": (2 if width >= 1280 and height >= 720 else 1) if windowed else 0}, "=")
    return ["/usr/games/" + game]


def main(game):
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk
    from applecy_ui import tr
    display = Gdk.Display.get_default()
    index, rect, windowed = game_display(display)
    try:
        args = command(game, rect.width, rect.height, Path.home(), windowed)
        drivers = [d for d, key in (("wayland", "WAYLAND_DISPLAY"), ("x11", "DISPLAY")) if os.getenv(key)]
        for driver in drivers or [None]:
            env = os.environ.copy()
            if driver:
                env["SDL_VIDEODRIVER"] = driver
            env["SDL_VIDEO_HIGHDPI_DISABLED"] = "1"
            env["SDL_VIDEO_FULLSCREEN_DISPLAY"] = str(index)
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
