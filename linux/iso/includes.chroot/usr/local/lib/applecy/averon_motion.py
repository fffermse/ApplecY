"""Cairo rendering of the Plymouth composition in logical 1280 × 720 units."""
import cairo
from math import sin, cos, pi
from pathlib import Path

THEME = Path("/usr/share/plymouth/themes/applecy")


def ease(x):
    x = min(1., max(0., x))
    return x*x*(3-2*x)


class Scene:
    def __init__(self, mode, directory=THEME):
        self.mode = mode
        def art(name):
            return cairo.ImageSurface.create_from_png(str(directory / (name + ".png")))
        self.sky, self.title = map(art, {
            "boot": ("splash", "wordmark"),
            "poweroff": ("farewell", "goodbye"),
            "reboot": ("restart", "reboot"),
        }[mode])
        if mode == "boot":
            self.badge, self.dot = art("apex"), art("dot")
            self.shine = [art(f"shine-{i}") for i in range(42)]
        else:
            self.glass, self.light = art("glass-bubble"), art("flare")
        self.size = None

    def draw(self, c, w, h, t):
        if self.size != (w,h):
            self.back = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
            base = cairo.Context(self.back)
            base.scale(w/1280, h/720)
            base.set_source_surface(self.sky)
            base.get_source().set_extend(cairo.EXTEND_PAD)
            base.paint()
            self.size = (w,h)
        boot = self.mode == "boot"
        down = self.mode == "poweroff"
        a = ease((t-.45)/1.25) if boot else 1.
        if a < 1:
            c.set_source_rgb(.021,.028,.052)
            c.paint()
        c.set_source_surface(self.back)
        c.paint_with_alpha(a)
        c.save()
        c.translate(w/2,h/2)
        scale = min(w/1280,h/720)
        c.scale(scale,scale)

        def sprite(im, x, y, width, opacity=1):
            c.save()
            c.translate(x,y)
            ratio = width/im.get_width()
            c.scale(ratio,ratio)
            c.set_source_surface(im,0,0)
            c.paint_with_alpha(opacity)
            c.restore()

        if boot:
            sprite(self.badge,-231-13*(1-a),-94,148,a**3)
            phase=(round(t*30)+48)%96
            if phase<42:
                sprite(self.shine[phase],-231-13*(1-a),-94,148,a**3)
            for i in range(3):
                sprite(self.dot,(i-1)*25-5.5,58,11,a*(.6+.4*cos(t*4.2-i*1.24)))
            sprite(self.title,-325.5+74.5*a,-53-19*a,660,.94+.06*cos(t*4.4))
            c.restore()
            return
        for i in range(12):
            p = (t/8.8+i*67/264)%1
            x = (1-2*(i%2))*(216+((i*5)%11)*30+27*sin(6.283*p+i))
            y = 287-564*p
            sprite(self.glass,x,-y if down else y,16+i%5*10,a*.68*sin(pi*p))
        for i in range(2):
            u=(t/4.9+i*83/147)%1
            if i:
                u=1-u
            v=1-u
            x=-10*v**3+978*v*v*u+2700*v*u*u+1290*u**3
            y=(466+135*i)*v**3+2010*v*v*u+1761*v*u*u+(421+136*i)*u**3
            c.save()
            c.translate((x/1280-.5)*w/scale, (y/720-.5)*h/scale)
            c.scale(1,26/158)
            sprite(self.light,-79,-79,158,a*.94*sin(pi*u))
            c.restore()
        for i in range(7):
            angle = t*3.4-i*.09 if self.mode=="reboot" else t*2.35-i*.077
            x,y = 81*sin(angle),65+8*cos(angle)
            if down:
                x,y = 110*sin(angle*.72),68+8*cos(angle*.72)
            r=42-i*4.5
            sprite(self.light,x-r,y-r,2*r,a*(1-i/7))
        sprite(self.title,-330,-74,660,.94+.06*cos(t*4.4))
        c.restore()
