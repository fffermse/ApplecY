#!/usr/bin/python3
"""Draw ApplecY's shutdown and restart screens. Requires python3-cairo."""
from pathlib import Path
from math import tau

import cairo

ART = Path(__file__).resolve().parents[1] / "iso/includes.chroot/usr/share"
THEME = ART / "plymouth/themes/applecy"
WIDTH, HEIGHT = 960, 540
NAVY = (0.020, 0.075, 0.145)


def text(ctx, value, y, size, color, weight=cairo.FONT_WEIGHT_NORMAL):
    ctx.select_font_face("Noto Sans", cairo.FONT_SLANT_NORMAL, weight)
    ctx.set_font_size(size)
    dimensions = ctx.text_extents(value)
    ctx.move_to((WIDTH - dimensions.width) / 2 - dimensions.x_bearing, y)
    ctx.set_source_rgb(*color)
    ctx.show_text(value)


def screen(filename, headline, details):
    canvas = cairo.ImageSurface(cairo.FORMAT_ARGB32, WIDTH, HEIGHT)
    ctx = cairo.Context(canvas)
    glow = cairo.RadialGradient(480, 199, 10, 480, 252, 345)
    glow.add_color_stop_rgb(0, 0.052, 0.246, 0.359)
    glow.add_color_stop_rgb(0.48, 0.027, 0.139, 0.239)
    glow.add_color_stop_rgb(1, *NAVY)
    ctx.set_source(glow)
    ctx.paint()

    # Soft glass curves frame the centered text.
    for mirror in (1, -1):
        ctx.save()
        ctx.translate(WIDTH / 2, 0)
        ctx.scale(mirror, 1)
        for offset, opacity, width in ((0, 0.38, 1.8), (13, 0.25, 1.15), (-8, 0.12, 4.5)):
            curve = cairo.LinearGradient(70, 0, 410, 0)
            curve.add_color_stop_rgba(0, 0.29, 0.71, 0.83, 0)
            curve.add_color_stop_rgba(0.52, 0.34, 0.83, 0.98, opacity)
            curve.add_color_stop_rgba(1, 0.19, 0.58, 0.81, 0)
            ctx.set_source(curve)
            ctx.set_line_width(width)
            ctx.move_to(76, 254 + offset)
            ctx.curve_to(175, 247 + offset, 171, 106 + offset, 395, 114 + offset)
            ctx.stroke()

        for x, y, radius, opacity in ((217, 134, 9, 0.34), (268, 176, 14, 0.26), (176, 189, 4, 0.37)):
            ctx.arc(x, y, radius, 0, tau)
            bubble = cairo.LinearGradient(x - radius, y - radius, x + radius, y + radius)
            bubble.add_color_stop_rgba(0, 0.61, 0.93, 1, opacity)
            bubble.add_color_stop_rgba(0.45, 0.20, 0.58, 0.72, 0.04)
            bubble.add_color_stop_rgba(1, 0.51, 0.81, 0.96, opacity / 2)
            ctx.set_source(bubble)
            ctx.fill_preserve()
            ctx.set_line_width(1)
            ctx.stroke()
        ctx.restore()

    text(ctx, headline, 268, 46, (0.94, 0.98, 1), cairo.FONT_WEIGHT_BOLD)
    text(ctx, details, 310, 19, (0.67, 0.86, 0.94))
    canvas.write_to_png(str(THEME / filename))


def startup():
    canvas = cairo.ImageSurface(cairo.FORMAT_ARGB32, WIDTH, HEIGHT)
    ctx = cairo.Context(canvas)
    logo = cairo.ImageSurface.create_from_png(str(ART / "applecy/icons/mark.png"))
    ctx.set_source_surface(logo, WIDTH / 2 - 64, 113)
    ctx.paint()
    text(ctx, "ApplecY", 294, 44, (0.94, 0.98, 1), cairo.FONT_WEIGHT_BOLD)
    canvas.write_to_png(str(THEME / "splash.png"))

    ctx.set_operator(cairo.OPERATOR_CLEAR)
    ctx.paint()
    ctx.set_operator(cairo.OPERATOR_OVER)
    text(ctx, "ApplecY", 294, 44, (0.95, 0.95, 0.95), cairo.FONT_WEIGHT_BOLD)
    canvas.write_to_png(str(THEME / "wordmark.png"))
    ctx.set_operator(cairo.OPERATOR_DEST_OVER)
    ctx.set_source_rgb(0.035, 0.039, 0.047)
    ctx.paint()
    canvas.write_to_png(str(THEME / "bootloader.png"))


def bubble():
    canvas = cairo.ImageSurface(cairo.FORMAT_ARGB32, 52, 52)
    ctx = cairo.Context(canvas)
    rim = cairo.LinearGradient(7, 5, 42, 48)
    rim.add_color_stop_rgba(0, .94, 1, 1, .87)
    rim.add_color_stop_rgba(.53, .34, .86, 1, .18)
    rim.add_color_stop_rgba(1, .64, .98, 1, .64)
    ctx.arc(26, 26, 22.5, 0, tau)
    ctx.set_source_rgba(.32, .78, .96, .14)
    ctx.fill_preserve()
    ctx.set_source(rim)
    ctx.set_line_width(1.7)
    ctx.stroke()
    ctx.arc(26, 26, 18, 3.65, 4.65)
    ctx.set_source_rgba(.90, 1, 1, .73)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_width(2)
    ctx.stroke()
    canvas.write_to_png(str(THEME / "glass-bubble.png"))


if __name__ == "__main__":
    bubble()
    startup()
    screen("farewell.png", "See you soon", "Shutting down ApplecY")
    screen("restart.png", "Restarting", "ApplecY")
