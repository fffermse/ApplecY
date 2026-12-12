"""Read desktop notifications from the session's Mako notification service."""
from datetime import datetime
import re

from applecy_ui import Gtk, button, label, tr
from gi.repository import Gio, GLib

SERVICE = "org.freedesktop.Notifications"
PATH = "/fr/emersion/Mako"
INTERFACE = "fr.emersion.Mako"


class Notifications:
    def __init__(self, update_badge, run):
        self.update_badge = update_badge
        self.run = run
        self.entries = {}
        self.read = set()
        self.cleared = set()
        self.visible = False
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)

        self.card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.card.set_size_request(326, -1)
        self.card.get_style_context().add_class("applecy-notifications")
        heading = Gtk.Box(spacing=8)
        title = label(tr("Уведомления", "Notifications"))
        title.get_style_context().add_class("applecy-heading")
        heading.pack_start(title, True, True, 0)
        self.clear = button(tr("Очистить", "Clear"), self.clear_all)
        heading.pack_start(self.clear, False, False, 0)
        self.card.pack_start(heading, False, False, 0)
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, min_content_height=180,
                                    max_content_height=320, propagate_natural_height=True)
        self.content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
        scroll.add(self.content)
        self.card.pack_start(scroll, True, True, 0)
        actions = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, column_spacing=6,
                              row_spacing=6, min_children_per_line=2, max_children_per_line=2)
        for ru, en, command in (
            ("Сеть", "Network", ("applecy-network",)),
            ("Звук", "Sound", ("pavucontrol",)),
            ("Настройки", "Settings", ("control", "settings")),
            ("Питание", "Power", ("control", "power")),
        ):
            executable = command if command[0] == "pavucontrol" else ("/usr/local/lib/applecy/" + command[0], *command[1:])
            actions.add(button(tr(ru, en), lambda _button, argv=executable: self.run(*argv)))
        self.card.pack_start(actions, False, False, 0)
        self.render()

    def set_visible(self, visible):
        self.visible = visible
        if visible:
            self.read.update(self.entries)
            self.render()
        self.badge()

    def badge(self):
        self.update_badge(len(self.entries.keys() - self.read - self.cleared))

    def poll(self):
        for method in ("ListNotifications", "ListHistory"):
            self.bus.call(SERVICE, PATH, INTERFACE, method, None, GLib.VariantType.new("(aa{sv})"),
                          Gio.DBusCallFlags.NONE, 1500, None, self.received, method)
        return GLib.SOURCE_CONTINUE

    def received(self, bus, result, _method):
        try:
            rows = bus.call_finish(result).unpack()[0]
        except GLib.Error:
            return
        changed = False
        for row in rows:
            values = tuple(str(row.get(field, ""))[:1000] for field in ("app-name", "summary", "body"))
            if not any(values):
                continue
            key = (row.get("id"), *values)
            if key not in self.entries:
                self.entries[key] = (*values, datetime.now().astimezone().strftime("%H:%M"))
                changed = True
        while len(self.entries) > 60:
            key = next(iter(self.entries))
            self.entries.pop(key)
            self.read.discard(key)
            self.cleared.discard(key)
        if self.visible:
            self.read.update(self.entries)
            if changed:
                self.render()
        self.badge()

    def clear_all(self, _button):
        self.cleared.update(self.entries)
        self.run("makoctl", "dismiss", "--all", "--no-history")
        self.render()
        self.badge()

    def render(self):
        for widget in self.content.get_children():
            widget.destroy()
        ordered = sorted(self.entries, key=lambda key: key[0] or 0, reverse=True)
        entries = [self.entries[key] for key in ordered if key not in self.cleared]
        self.clear.set_sensitive(bool(entries))
        if not entries:
            self.content.add(label(tr("Новых уведомлений нет", "No notifications"), subtitle=True))
        for source, heading, body, time in entries:
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            card.get_style_context().add_class("applecy-notification-card")
            info = Gtk.Box(spacing=8)
            info.pack_start(label(source, subtitle=True), True, True, 0)
            info.pack_start(label(time, subtitle=True), False, False, 0)
            card.add(info)
            if heading:
                title = label(heading)
                title.get_style_context().add_class("applecy-notification-title")
                card.add(title)
            if body:
                card.add(label(re.sub(r"</?(?:b|i|u)>", "", body), subtitle=True))
            for child in card.get_children():
                if isinstance(child, Gtk.Label):
                    child.set_max_width_chars(32)
            self.content.add(card)
        self.content.show_all()
