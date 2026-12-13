#!/usr/bin/python3
"""Render ApplecY's original glass icons. Requires python3-cairo."""
from pathlib import Path
from math import pi

import cairo

SIZE = 128
OUTPUT = (
    Path(__file__).resolve().parents[1]
    / "iso/includes.chroot/usr/share/applecy/icons"
)


def color(value):
    value = value.lstrip("#")
    channels = [int(value[i:i + 2], 16) / 255 for i in range(0, len(value), 2)]
    return (*channels, 1) if len(channels) == 3 else tuple(channels)


def solid(ctx, value):
    ctx.set_source_rgba(*color(value))


def gradient(ctx, top, bottom, *stops):
    fill = cairo.LinearGradient(0, top, 0, bottom)
    for position, value in stops:
        fill.add_color_stop_rgba(position, *color(value))
    ctx.set_source(fill)


def rounded(ctx, x, y, width, height, radius):
    right, bottom = x + width, y + height
    ctx.new_sub_path()
    ctx.arc(right - radius, y + radius, radius, -pi / 2, 0)
    ctx.arc(right - radius, bottom - radius, radius, 0, pi / 2)
    ctx.arc(x + radius, bottom - radius, radius, pi / 2, pi)
    ctx.arc(x + radius, y + radius, radius, pi, 3 * pi / 2)
    ctx.close_path()


def circle(ctx, x, y, radius):
    ctx.new_sub_path()
    ctx.arc(x, y, radius, 0, 2 * pi)
    ctx.close_path()


def polygon(ctx, points):
    ctx.move_to(*points[0])
    for point in points[1:]:
        ctx.line_to(*point)
    ctx.close_path()


def outline(ctx, value, width):
    solid(ctx, value)
    ctx.set_line_width(width)
    ctx.stroke()


def glass_tile(ctx, light, middle, dark):
    rounded(ctx, 10, 13, 108, 108, 30)
    solid(ctx, "#12365b48")
    ctx.fill()

    rounded(ctx, 9, 8, 110, 108, 29)
    gradient(ctx, 8, 116, (0, light), (0.46, middle), (1, dark))
    ctx.fill_preserve()
    outline(ctx, "#103a6ab8", 2.5)

    rounded(ctx, 13, 12, 102, 43, 25)
    gradient(ctx, 12, 55, (0, "#ffffffae"), (1, "#ffffff00"))
    ctx.fill()
    rounded(ctx, 12, 11, 104, 102, 27)
    outline(ctx, "#ffffff8c", 2)


def symbol(ctx):
    gradient(ctx, 27, 98, (0, "#ffffff"), (1, "#d5faff"))
    ctx.fill_preserve()
    outline(ctx, "#153b60a8", 2.4)


def logo(ctx):
    # A silver droplet and a raised satellite revolve around a diagonal orbital ring.
    ctx.save()
    ctx.translate(64, 69)
    ctx.rotate(-.53)
    ctx.scale(1, .34)
    ctx.arc(0, 0, 53, pi, 2 * pi)
    ctx.restore()
    gradient(ctx, 32, 89, (0, "#cedbe8"), (1, "#586f8a"))
    ctx.set_line_width(4)
    ctx.stroke()

    ctx.move_to(64, 30)
    ctx.curve_to(76, 43, 102, 57, 99, 78)
    ctx.curve_to(97, 100, 79, 113, 56, 110)
    ctx.curve_to(34, 107, 22, 90, 27, 73)
    ctx.curve_to(30, 55, 53, 44, 64, 30)
    ctx.close_path()
    gradient(ctx, 30, 110, (0, "#ffffff"), (.31, "#e0e9f2"), (.62, "#7896b3"), (1, "#244361"))
    ctx.fill_preserve()
    outline(ctx, "#dceaf5", 1.5)

    ctx.save()
    ctx.translate(64, 69)
    ctx.rotate(-.53)
    ctx.scale(1, .34)
    ctx.arc(0, 0, 53, 0, pi)
    ctx.restore()
    gradient(ctx, 47, 105, (0, "#b0c9df"), (.46, "#ffffff"), (1, "#819bb6"))
    ctx.set_line_width(5)
    ctx.stroke()
    circle(ctx, 88, 21, 7)
    gradient(ctx, 14, 28, (0, "#ffffff"), (1, "#7898b8"))
    ctx.fill_preserve()
    outline(ctx, "#dceaf5", 1)


def folder_shape(ctx):
    ctx.move_to(27, 48)
    ctx.line_to(27, 41)
    ctx.curve_to(27, 37, 31, 35, 35, 35)
    ctx.line_to(52, 35)
    ctx.line_to(62, 44)
    ctx.line_to(92, 44)
    ctx.curve_to(97, 44, 100, 48, 100, 53)
    ctx.line_to(100, 84)
    ctx.curve_to(100, 90, 97, 93, 92, 93)
    ctx.line_to(35, 93)
    ctx.curve_to(30, 93, 27, 90, 27, 84)
    ctx.close_path()
    gradient(ctx, 35, 93, (0, "#fff9c9"), (0.47, "#ffe793"), (1, "#f4b545"))
    ctx.fill_preserve()
    outline(ctx, "#865322c9", 2.5)
    ctx.move_to(31, 54)
    ctx.line_to(97, 54)
    outline(ctx, "#ffffffaa", 2)


def home(ctx):
    glass_tile(ctx, "#d6f6ff", "#59bcf4", "#2971c5")
    folder_shape(ctx)
    polygon(ctx, [(51, 72), (64, 59), (77, 72), (73, 72),
                  (73, 84), (66, 84), (66, 77), (62, 77),
                  (62, 84), (55, 84), (55, 72)])
    solid(ctx, "#245993")
    ctx.fill()


def files(ctx):
    glass_tile(ctx, "#fff3c9", "#ffc465", "#d27b25")
    folder_shape(ctx)
    rounded(ctx, 64, 62, 23, 19, 4)
    solid(ctx, "#fff9d6")
    ctx.fill()
    for y in (68, 74):
        ctx.move_to(69, y)
        ctx.line_to(81, y)
    outline(ctx, "#a46935", 2)


def computer(ctx):
    glass_tile(ctx, "#e1dcff", "#91a0ef", "#4b5cb3")
    rounded(ctx, 56, 76, 16, 15, 3)
    symbol(ctx)
    rounded(ctx, 45, 91, 38, 6, 3)
    symbol(ctx)
    rounded(ctx, 26, 30, 76, 50, 8)
    symbol(ctx)
    rounded(ctx, 31, 35, 66, 40, 5)
    gradient(ctx, 35, 75, (0, "#89f8f2"), (1, "#2287c6"))
    ctx.fill()
    polygon(ctx, [(32, 36), (77, 36), (54, 55), (32, 55)])
    solid(ctx, "#ffffff54")
    ctx.fill()


def settings(ctx):
    glass_tile(ctx, "#e3ffd3", "#9cdd66", "#438a37")
    for x, y in ((41, 49), (64, 76), (87, 57)):
        ctx.move_to(x, 35)
        ctx.line_to(x, 90)
        outline(ctx, "#285c49", 5)
        circle(ctx, x, y, 9)
        symbol(ctx)


def window(ctx):
    polygon(ctx, [(64, 15), (103, 37), (103, 81), (64, 108), (25, 81), (25, 37)])
    gradient(ctx, 15, 108, (0, "#e5faff"), (0.46, "#76d7f0"), (1, "#346ba9"))
    ctx.fill_preserve()
    outline(ctx, "#19466b", 5)
    polygon(ctx, [(64, 27), (91, 43), (64, 60), (37, 43)])
    solid(ctx, "#efffff")
    ctx.fill()
    polygon(ctx, [(64, 62), (91, 45), (91, 75), (64, 94)])
    gradient(ctx, 45, 94, (0, "#c8f89d"), (1, "#5caa64"))
    ctx.fill()


def network(ctx):
    glass_tile(ctx, "#d5fbff", "#64c4ed", "#2565a4")
    for radius in (36, 24, 12):
        ctx.arc(64, 81, radius, 3.93, 5.50)
        outline(ctx, "#efffff", 6)
    circle(ctx, 64, 84, 5)
    symbol(ctx)


def terminal(ctx):
    glass_tile(ctx, "#cef9ff", "#49c7da", "#16768c")
    rounded(ctx, 25, 34, 78, 59, 9)
    gradient(ctx, 34, 93, (0, "#234a68"), (1, "#112e4b"))
    ctx.fill_preserve()
    outline(ctx, "#ebfdffe0", 3)
    ctx.move_to(40, 54)
    ctx.line_to(51, 63)
    ctx.line_to(40, 72)
    outline(ctx, "#d6ff9e", 4)
    ctx.move_to(60, 74)
    ctx.line_to(78, 74)
    outline(ctx, "#9feefb", 4)


def editor(ctx):
    glass_tile(ctx, "#fff1d2", "#fcab82", "#c65d56")
    rounded(ctx, 31, 28, 57, 72, 6)
    symbol(ctx)
    for y in (47, 59, 71, 83):
        ctx.move_to(40, y)
        ctx.line_to(65, y)
    outline(ctx, "#85b8d7", 2.5)
    polygon(ctx, [(63, 86), (69, 69), (91, 44), (102, 53), (80, 80)])
    gradient(ctx, 43, 86, (0, "#fff6af"), (1, "#ffb241"))
    ctx.fill_preserve()
    outline(ctx, "#924e42", 2.5)


def egle(ctx):
    glass_tile(ctx, "#d4fff8", "#3ac6c5", "#17558e")
    circle(ctx, 64, 63, 35)
    gradient(ctx, 29, 98, (0, "#edfffa"), (0.53, "#85e0f0"), (1, "#1c7bb6"))
    ctx.fill_preserve()
    outline(ctx, "#e9ffff", 3)
    ctx.arc(64, 62, 25, 0.14 * pi, 0.86 * pi)
    outline(ctx, "#286d9bce", 1.8)
    polygon(ctx, [(42, 84), (56, 55), (85, 40), (71, 72)])
    gradient(ctx, 40, 84, (0, "#f5ffbc"), (1, "#76d776"))
    ctx.fill_preserve()
    outline(ctx, "#225f6a", 3)
    polygon(ctx, [(56, 55), (85, 40), (64, 64)])
    solid(ctx, "#fcfff0")
    ctx.fill()
    circle(ctx, 64, 63, 5)
    symbol(ctx)


def calculator(ctx):
    glass_tile(ctx, "#eeeaff", "#a9a0ef", "#5d51ad")
    rounded(ctx, 33, 25, 62, 78, 10)
    symbol(ctx)
    rounded(ctx, 42, 35, 44, 16, 5)
    solid(ctx, "#8ccfc6")
    ctx.fill()
    for x in (43, 61, 79):
        for y in (61, 75, 89):
            rounded(ctx, x, y, 10, 7, 3)
            solid(ctx, "#6960b4" if x < 79 else "#318d88")
            ctx.fill()


def photos(ctx):
    glass_tile(ctx, "#dcfff0", "#78d8ba", "#217f86")
    rounded(ctx, 25, 31, 78, 64, 10)
    symbol(ctx)
    rounded(ctx, 32, 38, 64, 50, 5)
    gradient(ctx, 38, 88, (0, "#9feeff"), (1, "#44a6da"))
    ctx.fill()
    circle(ctx, 77, 52, 7)
    solid(ctx, "#ffed9a")
    ctx.fill()
    polygon(ctx, [(33, 85), (51, 57), (66, 75), (77, 65), (95, 85)])
    gradient(ctx, 59, 85, (0, "#cefbab"), (1, "#4ebd81"))
    ctx.fill()


def pdf(ctx):
    glass_tile(ctx, "#fff0df", "#f99a87", "#b94c5d")
    polygon(ctx, [(36, 24), (72, 24), (92, 45), (92, 102), (36, 102)])
    symbol(ctx)
    polygon(ctx, [(72, 24), (92, 45), (72, 45)])
    solid(ctx, "#ffc5b4")
    ctx.fill()
    ctx.move_to(56, 76)
    ctx.curve_to(57, 57, 72, 53, 70, 61)
    ctx.curve_to(67, 76, 51, 93, 49, 85)
    ctx.curve_to(46, 78, 77, 73, 79, 81)
    outline(ctx, "#bc4c63", 4)


def calendar(ctx):
    glass_tile(ctx, "#d5faff", "#69c2ed", "#3467af")
    rounded(ctx, 27, 35, 74, 62, 9)
    symbol(ctx)
    rounded(ctx, 30, 39, 68, 16, 5)
    gradient(ctx, 39, 55, (0, "#76dbea"), (1, "#3d88c5"))
    ctx.fill()
    for x in (45, 83):
        ctx.move_to(x, 30)
        ctx.line_to(x, 48)
    outline(ctx, "#f7ffff", 5)
    rounded(ctx, 56, 70, 16, 15, 4)
    solid(ctx, "#83cd83")
    ctx.fill()
    for x, y in ((46, 64), (64, 64), (82, 64), (46, 78), (82, 78)):
        circle(ctx, x, y, 3.4)
        solid(ctx, "#85b8d7")
        ctx.fill()


def music(ctx):
    glass_tile(ctx, "#d8fffb", "#48c4dc", "#3262a5")
    circle(ctx, 55, 81, 13)
    symbol(ctx)
    ctx.move_to(67, 79)
    ctx.line_to(67, 39)
    ctx.curve_to(79, 45, 93, 46, 94, 58)
    outline(ctx, "#efffff", 8)


def trash(ctx):
    glass_tile(ctx, "#d2f6ff", "#59c1e1", "#2461a7")
    polygon(ctx, [(40, 50), (88, 50), (82, 91), (46, 91)])
    solid(ctx, "#b9edff")
    ctx.fill_preserve()
    outline(ctx, "#f0ffff", 3)
    rounded(ctx, 36, 41, 56, 10, 4)
    symbol(ctx)
    rounded(ctx, 55, 33, 18, 8, 3)
    symbol(ctx)
    for x in (55, 64, 73):
        ctx.move_to(x, 58)
        ctx.line_to(x, 82)
    outline(ctx, "#559ac4", 2.5)


def temperature(ctx):
    glass_tile(ctx, "#fff1c7", "#efaa64", "#be5d57")
    rounded(ctx, 52, 31, 24, 55, 12)
    circle(ctx, 64, 81, 18)
    ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    symbol(ctx)
    ctx.move_to(64, 48)
    ctx.line_to(64, 81)
    outline(ctx, "#f16a56", 7)
    circle(ctx, 64, 81, 9)
    solid(ctx, "#f16a56")
    ctx.fill()


def bluetooth(ctx):
    glass_tile(ctx, "#c2faff", "#58b4f1", "#3e5eaf")
    for shade, width in (("#305592", 11), ("#e7fbff", 7)):
        ctx.move_to(41, 46)
        ctx.line_to(81, 79)
        ctx.line_to(63, 96)
        ctx.line_to(63, 31)
        ctx.line_to(81, 46)
        ctx.line_to(41, 80)
        outline(ctx, shade, width)


def keyboard(ctx):
    glass_tile(ctx, "#e4ffeb", "#77d7bc", "#2c8e96")
    rounded(ctx, 28, 40, 72, 48, 9)
    symbol(ctx)
    for x in (40, 52, 64, 76, 88):
        for y in (54, 65):
            rounded(ctx, x - 3, y - 2, 6, 4, 1.4)
    rounded(ctx, 49, 74, 30, 5, 2)
    solid(ctx, "#397f91")
    ctx.fill()


def power(ctx):
    glass_tile(ctx, "#ffe0cd", "#f8907e", "#c44f5e")
    ctx.arc(64, 65, 25, -pi / 4, 5 * pi / 4)
    outline(ctx, "#8c344c", 10)
    ctx.arc(64, 64, 25, -pi / 4, 5 * pi / 4)
    outline(ctx, "#fff8ec", 7)
    ctx.move_to(64, 37)
    ctx.line_to(64, 61)
    outline(ctx, "#fff8ec", 7)


for name, draw in {
    "mark": logo,
    "home": home,
    "files": files,
    "computer": computer,
    "settings": settings,
    "window": window,
    "network": network,
    "terminal": terminal,
    "editor": editor,
    "egle": egle,
    "calculator": calculator,
    "photos": photos,
    "pdf": pdf,
    "calendar": calendar,
    "music": music,
    "trash": trash,
    "temperature": temperature,
    "bluetooth": bluetooth,
    "keyboard": keyboard,
    "power": power,
}.items():
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, SIZE, SIZE)
    context = cairo.Context(surface)
    context.set_line_cap(cairo.LINE_CAP_ROUND)
    context.set_line_join(cairo.LINE_JOIN_ROUND)
    draw(context)
    surface.write_to_png(str(OUTPUT / f"{name}.png"))
