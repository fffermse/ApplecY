"""Riviera pool choreography in coordinates of the original 1672 × 941 plate."""
from math import cos, sin, pi, atan2
from time import monotonic

W, H = 1672, 941
WALL = "/usr/share/backgrounds/applecy/riviera.png"


def transform(w, h):
    scale = max(w / W, h / H)
    return scale, (w - W * scale) / 2, (h - H * scale) / 2


def live(values):
    return (values.get("wallpaper") == WALL and not values.get("night")
            and values.get("animations", True) and values.get("rotation", "0") == "0"
            and values.get("placement", "fill") == "fill")


def koi(c, t, i):
    # Tangent to an elliptical path, with increasing lateral flex towards the tail.
    a = t * (.21 + .032*i) + i*2.35
    rx, ry = 256-39*i, 86-12*i
    x, y = 827 + rx*cos(a), 795 + ry*sin(a) + 10*i
    c.save()
    c.translate(x, y)
    c.scale(1, .67)
    c.rotate(atan2(ry*cos(a), -rx*sin(a)))
    size = 1.04 - .15*i
    c.scale(size, size)
    phase = t*6 + i
    bend = 7*sin(phase)
    tip = 15*sin(phase-1)
    c.set_source_rgba(0, .23, .36, .23)
    c.arc(-3, 10, 12, 0, 2*pi)
    c.fill()
    c.set_source_rgba(.94, 1, 1, .65)
    c.move_to(-29, bend)
    c.curve_to(-41, bend, -44, tip-10, -55, tip-9)
    c.line_to(-49, tip)
    c.line_to(-55, tip+9)
    c.curve_to(-42, tip+8, -39, bend, -29, bend+3)
    c.fill()
    for side in (-1, 1):
        c.move_to(10, side*6)
        c.rel_curve_to(-4, side*17, -16+4*sin(phase), side*18, -15, 0)
        c.fill()
    c.move_to(26, 0)
    c.curve_to(25, -19, -10, -16, -35, bend-2)
    c.line_to(-35, bend+2)
    c.curve_to(-10, 15, 25, 19, 26, 0)
    c.set_source_rgba(1, .98, .83, .86)
    c.fill_preserve()
    c.clip()
    for j, (u, v, r) in enumerate(((15,-3,8),(2,6,9),(-14,-4,8),(-22,6,5))):
        c.set_source_rgba(*((.05,.23,.33) if j == i+1 else (1,.32+.12*i,.04)), .86)
        c.arc(u, v+bend*(u < 0)*.45, r, 0, 2*pi)
        c.fill()
    for side in (-1, 1):
        c.set_source_rgb(.04,.14,.2)
        c.arc(19, side*7, 1.6, 0, 2*pi)
        c.fill()
    c.restore()


class Pool:
    def __init__(self):
        self.waves = []

    def touch(self, w, h, x, y, t):
        s, dx, dy = transform(w, h)
        x, y = (x-dx)/s, (y-dy)/s
        if y < 570 or abs(x-810) > 156 + (y-570)*2.33:
            return False
        self.waves = self.waves[-5:] + [(x,y,t)]
        return True

    def draw(self, c, w, h, t):
        s, dx, dy = transform(w,h)
        c.save()
        c.translate(dx,dy)
        c.scale(s,s)
        c.move_to(654,570)
        c.line_to(966,570)
        c.line_to(1830,H)
        c.line_to(-210,H)
        c.close_path()
        c.clip()
        for i in range(3):
            koi(c,t,i)
        for i in range(115):
            y = 577 + i*97 % 365
            x = 807 + (136+2.3*(y-570))*sin(37*i) + 10*sin(t+i)
            p = .5+.5*sin(i*137+t*(1.7+i%4*.4))
            r = (y-350)*.016
            c.set_source_rgba(.92,1,1,.75*p**4)
            c.move_to(x-r*2,y)
            c.rel_curve_to(r,-p*3,2*r,p*3,4*r,0)
            c.rel_curve_to(-r,0,-2*r,4*p,-4*r,0)
            c.fill()
            if p > .9 and i%3 == 0:
                c.move_to(x,y-r)
                c.rel_line_to(1,r)
                c.rel_line_to(-1,r)
                c.rel_line_to(-1,-r)
                c.fill()
        for x,y,start in self.waves:
            for delay in (0,.18,.38):
                u = (t-start-delay)/1.6
                if 0 < u < 1:
                    c.save()
                    c.translate(x,y)
                    c.scale(1,.38)
                    c.set_line_width(3-u)
                    c.set_source_rgba(.9,1,1,(1-u)**2)
                    c.arc(0,0,124*u**.65,0,2*pi)
                    c.stroke()
                    c.restore()
        c.restore()


class DesktopPool:
    """Only invalidate the water strip. No running source on other wallpapers."""
    def __init__(self, area):
        self.area = area
        self.pool = Pool()
        self.timer = 0
        area.connect("draw", self.draw)

    def update(self, values):
        from gi.repository import GLib
        if live(values) and not self.timer:
            self.timer = GLib.timeout_add(66, self.frame)
        elif not live(values) and self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0
            self.area.queue_draw()

    def frame(self):
        w,h = self.area.get_allocated_width(),self.area.get_allocated_height()
        s,_,dy = transform(w,h)
        y = max(0,int(570*s+dy)-1)
        if h > y and self.area.get_mapped():
            self.area.queue_draw_area(0,y,w,h-y)
        return True

    def draw(self, widget, c):
        if self.timer:
            self.pool.draw(c,widget.get_allocated_width(),widget.get_allocated_height(),monotonic())

    def click(self, event):
        if self.timer:
            self.pool.touch(self.area.get_allocated_width(),self.area.get_allocated_height(),
                            event.x,event.y,monotonic())
