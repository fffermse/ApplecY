"""One preferences monitor per GTK process. Atomic writes replace the JSON file."""
from pathlib import Path
from gi.repository import Gdk, Gio, GLib, Gtk
from applecy_state import load

callbacks = []
current = {}
provider = Gtk.CssProvider()


def watch(callback):
    callbacks.append(callback)
    callback(current)


def update(*_):
    values = load("preferences.json", {})
    if values == current and _:
        return
    screen = Gdk.Screen.get_default()
    night = values.get("night") is True
    if night != current.get("night", False):
        if night:
            provider.load_from_path("/etc/applecy/night.css")
            Gtk.StyleContext.add_provider_for_screen(screen, provider, 805)
        else:
            Gtk.StyleContext.remove_provider_for_screen(screen, provider)
    current.clear()
    current.update(values)
    Gtk.Settings.get_default().set_property("gtk-enable-animations", values.get("animations", True) is not False)
    for callback in callbacks:
        callback(current)


def changed(monitor, source, destination, event):
    if any(f and f.get_basename() == "preferences.json" for f in (source, destination)):
        GLib.idle_add(update, event)


if Gdk.Screen.get_default():
    folder = Path(GLib.get_user_config_dir(), "applecy")
    try:
        folder.mkdir(parents=True, exist_ok=True)
        monitor = Gio.File.new_for_path(str(folder)).monitor_directory(Gio.FileMonitorFlags.NONE, None)
        monitor.connect("changed", changed)
    except (OSError, GLib.Error):
        pass
    update()
