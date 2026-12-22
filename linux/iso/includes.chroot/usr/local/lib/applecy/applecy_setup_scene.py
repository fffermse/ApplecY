"""Artwork and audio used while configuring Averon."""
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
LANDSCAPE = "/usr/share/backgrounds/applecy/azure-leap.png"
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
        self.backdrop = None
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
        if not self.get_mapped():
            return GLib.SOURCE_CONTINUE
        self.frame = monotonic()
        width, height = self.bounds
        scale = min(1.25, height / 680)
        for x, y, radius in self.BUBBLES:
            pad = int(radius * scale + 24)
            self.queue_draw_area(int(width * x) - pad, int(height * y) - pad, pad * 2, pad * 2)
        return GLib.SOURCE_CONTINUE

    def paint(self, _widget, canvas):
        width, height = self.get_allocated_width(), self.get_allocated_height()
        if self.bounds != (width, height):
            self.bounds = width, height
            self.backdrop = cairo.ImageSurface(cairo.FORMAT_RGB24, width, height)
            self.paint_backdrop(cairo.Context(self.backdrop))
        canvas.set_source_surface(self.backdrop)
        canvas.paint()
        scale = min(1.25, height / 680)
        for index, (x, y, radius) in enumerate(self.BUBBLES):
            phase = self.frame / (2.9 + index * .26) + index
            self.bubble(canvas, width * x + 7 * sin(phase + index),
                        height * y + 15 * sin(phase), radius * scale)
        return False

    def paint_backdrop(self, canvas):
        width, height = self.get_allocated_width(), self.get_allocated_height()
        if self.landscape:
            original_w, original_h = self.landscape.get_width(), self.landscape.get_height()
            scale = max(width / original_w, height / original_h)
            # Scale into the cached target directly. A second full-size
            # panorama can exhaust the Live session on a 4K or portrait output.
            canvas.save()
            canvas.translate((width - original_w * scale) / 2, (height - original_h * scale) / 2)
            canvas.scale(scale, scale)
            Gdk.cairo_set_source_pixbuf(canvas, self.landscape, 0, 0)
            canvas.get_source().set_extend(cairo.EXTEND_PAD)
            canvas.get_source().set_filter(cairo.FILTER_BILINEAR)
            canvas.paint()
            canvas.restore()
        wash = cairo.LinearGradient(0, 0, width * .72, height)
        wash.add_color_stop_rgba(0, .11, .13, .36, .31)
        wash.add_color_stop_rgba(.46, .06, .37, .49, .20)
        wash.add_color_stop_rgba(1, .09, .09, .30, .32)
        canvas.set_source(wash)
        canvas.paint()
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


class Horizon(Lagoon):
    """Resolution-independent curved glass, shared by all setup outputs."""
    def __init__(self):
        Gtk.DrawingArea.__init__(self)
        self.backdrop = None
        self.bounds = (0, 0)
        self.timer = 0
        self.frame = monotonic()
        self.connect("draw", self.paint)
        self.connect("destroy", lambda *_: self.motion(False))

    def paint_backdrop(self, c):
        w, h = self.bounds
        c.scale(w, h)
        sky = cairo.RadialGradient(.45, .35, .01, .48, .48, .8)
        for pos, rgb in [(0, (.04,.72,.92)), (.42,(.02,.52,.86)), (1,(.015,.135,.48))]:
            sky.add_color_stop_rgb(pos, *rgb)
        c.set_source(sky)
        c.paint()
        for i in range(6):
            glow = cairo.LinearGradient(.08,0,.7,.76)
            glow.add_color_stop_rgba(0,.82,1,1,.115)
            glow.add_color_stop_rgba(.75,.82,1,1,0)
            c.set_source(glow)
            c.move_to(.04*i-.15,0)
            c.line_to(.07*i+.05,0)
            c.line_to(.95,.86)
            c.fill()
        for i in range(9):
            y = .71+i*.026
            c.move_to(-.05,y+.17)
            c.curve_to(.45,.28+.06*i,.54,1.22-.02*i,1.05,.55+i*.04)
            c.line_to(1.05,1)
            c.line_to(-.05,1)
            tint = cairo.LinearGradient(0,.65,0,1.04)
            tint.add_color_stop_rgba(0,.29,1,.95,.16)
            tint.add_color_stop_rgba(1,.01,.25,.68,.38)
            c.set_source(tint)
            c.fill_preserve()
            c.set_line_width((3 if i in (0,4) else 1)/h)
            c.set_source_rgba(.73,1,1,.58 if i in (0,4) else .25)
            c.stroke()
