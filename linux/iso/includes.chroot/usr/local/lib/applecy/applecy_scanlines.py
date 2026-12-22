"""A static, click-through CRT texture per connected output."""
import cairo
from gi.repository import Gdk, Gtk, GtkLayerShell


def paint(window, cr):
    cr.set_operator(cairo.OPERATOR_SOURCE)
    cr.set_source_rgba(0, 0, 0, 0)
    cr.paint()
    cr.set_source_rgba(.01, .07, .13, .032)
    width = window.get_allocated_width()
    for y in range(2, window.get_allocated_height(), 4):
        cr.rectangle(0, y, width, 1)
    cr.fill()
    return True


class Scanlines:
    def __init__(self):
        self.layers = {}
        self.display = Gdk.Display.get_default()
        self.enabled = False
        for signal in ("monitor-added", "monitor-removed"):
            self.display.connect(signal, self.sync)

    def set_enabled(self, enabled):
        self.enabled = enabled
        self.sync()

    def sync(self, *_):
        outputs = {self.display.get_monitor(i) for i in range(self.display.get_n_monitors())} if self.enabled else set()
        for screen in self.layers.keys() - outputs:
            self.layers.pop(screen).destroy()
        for screen in outputs - self.layers.keys():
            layer = Gtk.Window()
            visual = layer.get_screen().get_rgba_visual()
            if not visual:
                layer.destroy()
                continue
            layer.set_visual(visual)
            layer.set_app_paintable(True)
            layer.set_accept_focus(False)
            GtkLayerShell.init_for_window(layer)
            GtkLayerShell.set_namespace(layer, "applecy-scanlines")
            GtkLayerShell.set_layer(layer, GtkLayerShell.Layer.OVERLAY)
            GtkLayerShell.set_monitor(layer, screen)
            GtkLayerShell.set_keyboard_mode(layer, GtkLayerShell.KeyboardMode.NONE)
            GtkLayerShell.set_exclusive_zone(layer, -1)
            for edge in (GtkLayerShell.Edge.TOP, GtkLayerShell.Edge.BOTTOM,
                         GtkLayerShell.Edge.LEFT, GtkLayerShell.Edge.RIGHT):
                GtkLayerShell.set_anchor(layer, edge, True)
            layer.connect("realize", lambda w: w.input_shape_combine_region(cairo.Region()))
            layer.connect("draw", paint)
            self.layers[screen] = layer
            layer.show()
