"""Artwork and audio used while configuring ApplecY."""
from math import sin, tau
from pathlib import Path
from time import monotonic

import cairo
import gi

gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("Gst", "1.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gst, Gtk

ASSETS = Path("/usr/share/applecy")
LANDSCAPE = "/usr/share/backgrounds/applecy/aero-lagoon.jpg"
AMBIENT = ASSETS / "sounds/ambient.ogg"
POP = ASSETS / "sounds/setup-bubble.wav"


class Lagoon(Gtk.DrawingArea):
    BUBBLES = (
        (.08, .11, 24), (.14, .41, 12), (.10, .72, 39),
        (.22, .89, 15), (.84, .06, 21), (.94, .35, 44),
        (.85, .58, 18), (.92, .91, 29), (.75, .81, 11),
    )

    def __init__(self):
        super().__init__()
        try:
            self.landscape = GdkPixbuf.Pixbuf.new_from_file(LANDSCAPE)
        except GLib.Error:
            self.landscape = None
        self.scaled = None
        self.bounds = (0, 0)
        self.timer = 0
        self.frame = monotonic()
        self.connect("draw", self.paint)
        self.connect("destroy", lambda *_: self.motion(False))

    def motion(self, enabled):
        if enabled and not self.timer:
            self.timer = GLib.timeout_add(48, self.tick)
        elif not enabled and self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0
        self.queue_draw()

    def tick(self):
        self.frame = monotonic()
        self.queue_draw()
        return GLib.SOURCE_CONTINUE

    def paint(self, _widget, canvas):
        width, height = self.get_allocated_width(), self.get_allocated_height()
        if self.landscape and self.bounds != (width, height):
            self.bounds = width, height
            original_w, original_h = self.landscape.get_width(), self.landscape.get_height()
            scale = max(width / original_w, height / original_h)
            self.scaled = self.landscape.scale_simple(max(1, round(original_w * scale)),
                                                      max(1, round(original_h * scale)), GdkPixbuf.InterpType.BILINEAR)
        if self.scaled:
            Gdk.cairo_set_source_pixbuf(canvas, self.scaled,
                                       (width - self.scaled.get_width()) / 2, (height - self.scaled.get_height()) / 2)
            canvas.paint()
        wash = cairo.LinearGradient(0, 0, width * .72, height)
        wash.add_color_stop_rgba(0, .11, .13, .36, .86)
        wash.add_color_stop_rgba(.46, .06, .37, .49, .52)
        wash.add_color_stop_rgba(1, .09, .09, .30, .84)
        canvas.set_source(wash)
        canvas.paint()
        scale = min(1.25, height / 680)
        for side, x, y, size in ((1, .13, .66, 1.10), (-1, .87, .30, .91), (-1, .91, .42, .58)):
            sway = sin(self.frame / 3 + x * 7)
            self.dolphin(canvas, width * x, height * y + 9 * sway, scale * size, side, sway)
        for ray in range(5):
            gleam = cairo.LinearGradient(0, 0, 0, height * .74)
            gleam.add_color_stop_rgba(0, .73, .94, 1, .18)
            gleam.add_color_stop_rgba(1, .58, .92, 1, 0)
            start = width * (.12 + ray * .16)
            canvas.move_to(start, 0)
            canvas.line_to(start + width * .022, 0)
            canvas.line_to(start + width * .23, height * .71)
            canvas.close_path()
            canvas.set_source(gleam)
            canvas.fill()
        for index, (x, y, radius) in enumerate(self.BUBBLES):
            phase = self.frame / (2.9 + index * .26) + index
            self.bubble(canvas, width * x + 7 * sin(phase + index),
                        height * y + 15 * sin(phase), radius * scale)
        return False

    @staticmethod
    def dolphin(canvas, x, y, scale, side, sway):
        canvas.save()
        canvas.translate(x, y)
        canvas.rotate(-.16 * side + sway * .07)
        canvas.scale(side * scale, scale)
        canvas.move_to(79, -8)
        canvas.curve_to(65, -12, 68, -29, 42, -29)
        canvas.curve_to(26, -30, 18, -38, 6, -49)
        canvas.curve_to(7, -39, 5, -31, -2, -27)
        canvas.curve_to(-26, -20, -44, -7, -66, 2)
        canvas.curve_to(-79, 10, -93, -3, -107, 9)
        canvas.curve_to(-93, 10, -88, 23, -83, 25)
        canvas.curve_to(-74, 23, -75, 12, -62, 11)
        canvas.curve_to(-37, 9, -23, 12, -3, 10)
        canvas.curve_to(5, 28, 22, 23, 28, 34)
        canvas.curve_to(28, 23, 22, 13, 19, 10)
        canvas.curve_to(45, 7, 47, -1, 65, -1)
        canvas.curve_to(77, 1, 89, -4, 79, -8)
        canvas.close_path()
        glaze = cairo.LinearGradient(12, -49, 12, 30)
        glaze.add_color_stop_rgba(0, .83, .98, 1, .69)
        glaze.add_color_stop_rgba(.45, .34, .84, .89, .41)
        glaze.add_color_stop_rgba(1, .15, .55, .80, .16)
        canvas.set_source(glaze)
        canvas.fill_preserve()
        canvas.set_line_width(1.2)
        canvas.set_source_rgba(.73, .96, 1, .53)
        canvas.stroke()
        canvas.arc(55, -15, 2.4, 0, tau)
        canvas.set_source_rgba(.12, .29, .49, .76)
        canvas.fill()
        canvas.restore()

    @staticmethod
    def bubble(canvas, x, y, radius):
        glare = cairo.RadialGradient(x - radius * .42, y - radius * .52, 1, x, y, radius)
        glare.add_color_stop_rgba(0, .86, 1, 1, .34)
        glare.add_color_stop_rgba(.7, .61, .97, .98, .04)
        glare.add_color_stop_rgba(1, .56, .93, 1, .46)
        canvas.arc(x, y, radius, 0, tau)
        canvas.set_source(glare)
        canvas.fill_preserve()
        canvas.set_source_rgba(.88, 1, 1, .5)
        canvas.set_line_width(1)
        canvas.stroke()
        canvas.arc(x, y, radius * .78, 3.65, 4.6)
        canvas.set_source_rgba(.97, 1, 1, .64)
        canvas.set_line_cap(cairo.LINE_CAP_ROUND)
        canvas.set_line_width(2)
        canvas.stroke()


class SetupAudio:
    """Two independent audio channels. Their lifetime is limited to this wizard."""
    MUSIC_VOLUME = .19
    POP_VOLUME = .20

    def __init__(self):
        Gst.init(None)
        self.music = Gst.ElementFactory.make("playbin", None)
        self.effect = Gst.ElementFactory.make("playbin", None)
        self.path = AMBIENT
        self.music_enabled = True
        self.effects_enabled = True
        self.on_error = None
        self.bus = self.effect_bus = None
        if self.music:
            self.music.set_property("flags", 2)  # Audio only, including audio files with cover portraits.
            self.music.set_property("volume", self.MUSIC_VOLUME)
            self.bus = self.music.get_bus()
            self.bus.add_signal_watch()
            self.bus.connect("message", self.music_message)
        if self.effect:
            self.effect.set_property("flags", 2)
            self.effect.set_property("volume", self.POP_VOLUME)
            self.effect.set_property("uri", POP.as_uri())
            self.effect_bus = self.effect.get_bus()
            self.effect_bus.add_signal_watch()
            self.effect_bus.connect("message::eos", self.finish_effect)
            self.effect_bus.connect("message::error", self.finish_effect)

    def finish_effect(self, _bus, _message):
        self.effect.set_state(Gst.State.NULL)

    def start(self):
        if self.music is not None and self.music_enabled:
            self.music.set_property("uri", self.path.as_uri())
            self.music.set_state(Gst.State.PLAYING)
        return GLib.SOURCE_REMOVE

    def toggle_music(self, enabled):
        self.music_enabled = enabled
        if self.music:
            self.music.set_state(Gst.State.NULL)
        if enabled:
            self.start()

    def choose(self, path):
        self.path = Path(path)
        if self.music:
            self.music.set_state(Gst.State.NULL)
        self.start()

    def pulse(self):
        if self.effect and self.effects_enabled:
            self.effect.set_state(Gst.State.NULL)
            self.effect.set_state(Gst.State.PLAYING)

    def toggle_effects(self, enabled):
        self.effects_enabled = enabled
        if self.effect and not enabled:
            self.effect.set_state(Gst.State.NULL)
        elif enabled:
            self.pulse()

    def music_message(self, _bus, message):
        if not self.music_enabled:
            return
        if message.type == Gst.MessageType.EOS:
            if not self.music.seek_simple(Gst.Format.TIME, Gst.SeekFlags.FLUSH, 0):
                self.music.set_state(Gst.State.NULL)
                self.start()
        elif message.type == Gst.MessageType.ERROR:
            self.music.set_state(Gst.State.NULL)
            if self.on_error is not None:
                self.on_error(self.path)

    def close(self):
        self.music_enabled = False
        for player in (self.music, self.effect):
            if player:
                player.set_state(Gst.State.NULL)
        for bus in (self.bus, self.effect_bus):
            if bus:
                bus.remove_signal_watch()
        self.on_error = None
