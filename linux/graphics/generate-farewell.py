#!/usr/bin/python3
"""Averon motion layers. Regenerate with python3-cairo and DejaVu Sans."""
from pathlib import Path
from math import tau, sin, pi
from random import Random
import cairo

ART = Path(__file__).resolve().parents[1] / "iso/includes.chroot/usr/share"
THEME = ART / "plymouth/themes/applecy"


def canvas(w, h, opaque=False):
    return cairo.Context(cairo.ImageSurface(cairo.FORMAT_RGB24 if opaque else cairo.FORMAT_ARGB32, w, h))


def export(c, name):
    c.get_target().write_to_png(str(THEME / (name + ".png")))


def halo(c, x, y, radius, rgb, alpha):
    light = cairo.RadialGradient(x, y, 0, x, y, radius)
    for t, strength in ((0,1),(.24,.54),(.6,.15),(1,0)):
        light.add_color_stop_rgba(t, *rgb, alpha*strength)
    c.set_source(light)
    c.rectangle(x-radius, y-radius, radius*2, radius*2)
    c.fill()


def sky(name, hue, horizon):
    c = canvas(1280,720,True)
    base = cairo.LinearGradient(0,0,0,720)
    for t, rgb in [(0,(.015,.034,.105)),(.54,hue),(.79,horizon),(1,(.016,.055,.15))]:
        base.add_color_stop_rgb(t,*rgb)
    c.set_source(base)
    c.paint()
    halo(c,640,585,620,(.11,.61,1),.47)
    halo(c,640,588,203,(1,.84,.57) if name=="farewell" else (.5,1,1),.65)
    rng=Random(81)
    for _ in range(125):
        x,y=rng.uniform(0,1280),rng.uniform(0,535)
        if abs(x-640)<200 and y>145:
            continue
        c.set_source_rgba(.75,.95,1,rng.uniform(.17,.8))
        c.arc(x,y,rng.uniform(.35,1.3),0,tau)
        c.fill()
    # Long-exposure ribbons along the edge of the horizon.
    for j in range(3):
        for i in range(38):
            t=i/37
            c.move_to(-10,466+135*j+86*t)
            c.curve_to(326,670-106*t,900,636+98*(t-.5),1290,421+136*j-156*t)
            c.set_line_width(1.3 if i else 2)
            c.set_source_rgba(.42+.52*t,.92,1,.04+.24*t**5 if i else .66)
            c.stroke()
    export(c,name)


def heading(name, text, size, tracking):
    c=canvas(660,108)
    c.select_font_face("DejaVu Sans",cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_NORMAL)
    if name=="wordmark":
        c.select_font_face("DejaVu Sans",cairo.FONT_SLANT_OBLIQUE,cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(size)
    advances=[c.text_extents(letter).x_advance for letter in text]
    x=(660-sum(advances)-tracking*(len(text)-1))/2
    for letter,advance in zip(text,advances):
        c.move_to(x,54+size*.35)
        c.text_path(letter)
        x+=advance+tracking
    ink=cairo.LinearGradient(0,15,0,100)
    ink.add_color_stop_rgb(0,1,1,1)
    ink.add_color_stop_rgb(.6,.93,.99,1)
    ink.add_color_stop_rgb(1,.54,.85,1)
    c.set_source(ink)
    c.fill()
    export(c,name)
    return c.get_target()


def generate():
    c=canvas(1280,720,True)
    c.set_source_rgb(.021,.028,.052)
    c.paint()
    c.scale(1,.68)
    halo(c,640,501,503,(.02,.21,.46),.57)
    export(c,"splash")
    c=canvas(24,24)
    c.arc(12,12,10,0,tau)
    c.set_source_rgb(.81,.95,1)
    c.fill()
    export(c,"dot")
    sky("farewell",(.09,.083,.32),(.62,.33,.51))
    sky("restart",(.01,.17,.29),(.01,.56,.58))
    title=heading("wordmark","Averon",76,-3)
    heading("goodbye","До встречи",50,1)
    heading("reboot","Перезагрузка",48,1)

    c=canvas(1280,720,True)
    c.set_source_rgb(.021,.028,.052)
    c.paint()
    c.set_source_surface(title,314,307)
    c.paint()
    export(c,"bootloader")
    c=canvas(144,144)
    halo(c,72,72,72,(.15,.85,1),.93)
    halo(c,72,72,18,(1,.97,.77),1)
    c.set_source_rgb(1,1,1)
    c.arc(72,72,4,0,tau)
    c.fill()
    export(c,"flare")
    c=canvas(240,240)
    source=cairo.ImageSurface.create_from_png(str(ART/"applecy/icons/mark.png"))
    c.scale(240/source.get_width(),240/source.get_height())
    c.set_source_surface(source)
    c.get_source().set_filter(cairo.FILTER_BEST)
    c.paint()
    export(c,"apex")
    beam(c.get_target())
    bubble()


def beam(badge):
    """Only paint inside the folded ribbon, with a gap for the foreground orbit."""
    # Sample the original alpha and blue channel to exclude the amber satellite and orbit.
    mask=canvas(240,240).get_target()
    pixels=badge.get_data()
    alpha=mask.get_data()
    for i in range(0,len(pixels),4):
        b,g,r,a=pixels[i:i+4]
        if b>r or (b>235 and g>235 and r>235):
            alpha[i+3]=a
    mask.mark_dirty()
    for frame in range(42):
        c=canvas(240,240)
        c.push_group()
        for k in reversed(range(10)):
            t=(frame-k*.52)/41
            if t<=0 or t>=1:
                continue
            x=51+136*t
            y=57+285*((t-.5)**2+.004)**.65
            strength=min(1,8*t,8*(1-t))*(1-k/10)
            halo(c,x,y,32,(.55,.97,1),strength*.55)
            halo(c,x,y,11,(1,1,1),strength)
        c.pop_group_to_source()
        c.mask_surface(mask)
        export(c,"shine-"+str(frame))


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
    generate()
