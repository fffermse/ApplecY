"""Shared components for the ApplecY desktop tools."""
import os
from functools import lru_cache
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf, Gtk
import applecy_theme  # install live palette before constructing windows

ICONS = Path("/usr/share/applecy/icons")
LANGUAGE = os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG", "")


def tr(ru, en):
    return ru if LANGUAGE.startswith("ru") else en


@lru_cache(maxsize=80)
def icon_pixels(name, size):
    return GdkPixbuf.Pixbuf.new_from_file_at_scale(str(ICONS / f"{name}.png"), size, size, True)


def image(name, size):
    return Gtk.Image.new_from_pixbuf(icon_pixels(name, size))


def label(text="", subtitle=False):
    widget = Gtk.Label(label=text, xalign=0, wrap=True)
    if subtitle:
        widget.get_style_context().add_class("applecy-muted")
    return widget



def animations_enabled():
    from applecy_state import load
    return load("preferences.json", {}).get("animations") is not False

def window(title, icon, width, height, application):
    Gtk.Settings.get_default().set_property("gtk-enable-animations", animations_enabled())
    view = Gtk.ApplicationWindow(application=application, title=title)
    view.set_icon_from_file(str(ICONS / f"{icon}.png"))
    header = Gtk.HeaderBar(title=title, show_close_button=True, decoration_layout=":minimize,maximize,close")
    header.pack_start(image(icon, 22))
    view.set_titlebar(header)
    def update_header(source, _change):
        current = source.get_title()
        if header.get_title() != current:
            header.set_title(current)
    view.connect("notify::title", update_header)
    view.set_default_size(width, height)
    view.get_style_context().add_class("applecy-window")
    content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=18)
    view.add(content)
    return view, content


def button(text, callback, primary=False):
    widget = Gtk.Button(label=text)
    if primary:
        widget.get_style_context().add_class("suggested-action")
    widget.connect("clicked", callback)
    return widget


def ask_text(parent, title, caption, current="", password=False):
    dialog = Gtk.Dialog(title=title, transient_for=parent, modal=True, use_header_bar=True)
    dialog.add_button(tr("Отмена", "Cancel"), Gtk.ResponseType.CANCEL)
    submit = dialog.add_button(tr("Готово", "Done"), Gtk.ResponseType.OK)
    submit.get_style_context().add_class("suggested-action")
    dialog.set_default_response(Gtk.ResponseType.OK)
    body = dialog.get_content_area()
    body.set_spacing(8)
    body.set_border_width(15)
    body.add(label(caption))
    field = Gtk.Entry(text=current, visibility=not password, activates_default=True, width_chars=32)
    if password:
        field.set_input_purpose(Gtk.InputPurpose.PASSWORD)
    body.add(field)
    dialog.show_all()
    value = field.get_text() if dialog.run() == Gtk.ResponseType.OK else None
    dialog.destroy()
    return value
