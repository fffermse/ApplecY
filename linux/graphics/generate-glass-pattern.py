#!/usr/bin/python3
"""Paint the translucent wave ornament shared by ApplecY's panels."""
from math import tau
from pathlib import Path

import cairo

target = Path(__file__).resolve().parents[1] / "iso/includes.chroot/usr/share/applecy/glass-waves.png"
surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 660, 140)
canvas = cairo.Context(surface)
for offset, line_width, opacity in ((0, 20, .09), (13, 3, .31), (26, 1, .34), (40, 4, .18), (51, 1, .2)):
    color = cairo.LinearGradient(35, 0, 640, 0)
    color.add_color_stop_rgba(0, .6, .99, 1, 0)
    color.add_color_stop_rgba(.37, .82, 1, 1, opacity)
    color.add_color_stop_rgba(.77, .35, .91, .86, opacity * .85)
    color.add_color_stop_rgba(1, .85, .99, 1, 0)
    canvas.set_source(color)
    canvas.set_line_width(line_width)
    canvas.move_to(16, 99 + offset)
    canvas.curve_to(202, 111 + offset, 237, -19 + offset, 488, 25 + offset)
    canvas.curve_to(532, 35 + offset, 582, 49 + offset, 658, 8 + offset)
    canvas.stroke()
for x, y, radius in ((296, 19, 6), (331, 13, 3), (434, 56, 9), (542, 39, 5), (575, 27, 8)):
    canvas.arc(x, y, radius, 0, tau)
    canvas.set_source_rgba(.88, 1, 1, .25)
    canvas.set_line_width(1)
    canvas.stroke()
surface.write_to_png(str(target))
