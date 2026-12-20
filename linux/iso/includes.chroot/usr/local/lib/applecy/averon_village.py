"""Small-scale scenery for the playable coast. One source pixel is three screen pixels."""
from functools import lru_cache
from math import sin
from random import Random
import cairo
from averon_islands import PORTS, TREES, WALK, district, ground

VISIBLE = tuple(WALK)

D='221d3e'; S='553452'; W='fff5cf'; B='ab5350'; Y='ffcb53'; T='e66d43'
G='318063'; C='66eee2'; R='ea4050'; L='344276'; O='e99755'

@lru_cache(None)
def color(v):
    return tuple(i/255 for i in bytes.fromhex(v))

class Pen:
    def __init__(self,c):
        self.c=c
        c.set_antialias(cairo.ANTIALIAS_NONE)

    def box(self,x,y,w,h,t):
        self.c.set_source_rgb(*color(t))
        self.c.rectangle(round(x),round(y),w,h)
        self.c.fill()

    def dot(self,x,y,r,t):
        for j in range(-r,r+1):
            w=int((r*r-j*j)**.5+.25)
            self.box(x-w,y+j,w*2+1,1,t)

    def badge(self,x,y,t):
        self.dot(x,y,5,D)
        self.dot(x,y,4,t)
        self.box(x-2,y-2,2,1,W)

    def pine(self,x,y):
        b=self.box
        b(x-8,y-2,17,4,G)
        b(x-3,y-10,7,10,D)
        b(x-1,y-9,3,8,B)
        for k in range(3):
            for j in reversed(range(11)):
                w=10-k*2-j*4//5
                v=y-7-8*k-j
                b(x-w-2,v,2*w+5,2,D)
                b(x-w,v,2*w+1,1,'176065')
                b(x-w,v,w+3,1,'33ad71')
                b(x-w,v,2,1,'9edb55')
            b(x-3,y-9-8*k,1,3,'70ca4b')
        b(x-1,y-34,3,2,G)

    def building(self,i,x,y,late):
        b,d=self.box,self.dot
        roof=(R,'f97189','5376cb','1ebaa8','875398',R)[i]
        b(x-36,y-7,75,11,G)
        b(x-33,y-4,69,9,'9c714e')
        if i==5:
            for j in range(52):
                w=18-j//7
                b(x-w-1,y-j,2*w+2,1,D)
                b(x-w+1,y-j,2*w-2,1,R if j//10%2 else W)
                b(x+w-6,y-j,5,1,B if j//10%2 else 'b69da0')
            b(x-17,y-66,34,17,D)
            for k in range(3):
                b(x-14+10*k,y-63,8,10,Y if late else W)
            for k in range(10): b(x-k*2,y-76+k,4*k+1,1,roof)
            b(x,y-82,1,8,D)
            b(x+1,y-82,8,4,Y)
        elif i==4:
            for a in (-30,29): b(x+a,y-46,4,47,D)
            b(x-36,y-49,73,43,D)
            b(x-34,y-47,69,38,'e7c196')
            b(x-33,y-46,66,34,W)
            for a in range(3):
                d(x-11+a*11,y-29,3,'ce9c83')
            for a in range(5):
                b(x-31+a*14,y-3,10,7,D)
                b(x-30+a*14,y-4,8,5,R)
            return
        else:
            if i==2:
                for j in range(28):
                    for a in (-1,1):
                        b(x+15+a*j//5,y-76+j,2,1,D)
                    if j%6==0:b(x+15-j//5,y-76+j,2*j//5+2,1,R)
                d(x+15,y-77,3,R)
                for a in (-1,1):
                    for j in range(5):b(x+15+a*(6+min(j,4-j)),y-79+j,1,1,W)
            b(x-32,y-34,65,35,D)
            b(x-30,y-32,61,31,W)
            for j in range(6):
                b(x-30,y-4-j*5,61,1,'e8ac81')
            for j in range(16):
                w=27+j//2
                b(x-w-2,y-47+j,2*w+5,4,D)
                b(x-w,y-47+j,2*w+1,2,roof)
                for a in range(-w,w,9):
                    b(x+a,y-47+j,2,1,W if j%6==0 else S if j%6==5 else roof)
            b(x-28,y-47,57,2,Y)
            for a in (-22,12):
                b(x+a-2,y-22,15,16,D)
                b(x+a,y-20,11,11,Y if late else '6890bf')
                b(x+a,y-20,11,2,O if late else L)
                b(x+a+5,y-19,1,11,W)
                b(x+a-3,y-7,17,2,roof)
            if i==1:
                for a in range(9):
                    t=W if a%2 else roof
                    b(x-31+7*a,y-30,7,6,t)
                    d(x-28+7*a,y-24,3,t)
                d(x,y-42,10,D)
                for j in range(9):b(x-j//2,y-33-j,j+1,1,Y)
                d(x,y-44,5,'ff96ac')
                d(x-2,y-46,2,W)
            if i==0:
                b(x-11,y-46,23,14,D)
                b(x-10,y-45,21,11,W)
                for a in range(10):
                    for q in (-1,1):b(x+q*a,y-38-a//2,1,2,B)
                d(x,y-39,2,R)
            if i==3:
                for rad,t in [(9,D),(8,W),(5,R),(3,D)]:d(x,y-39,rad,t)
        b(x-8,y-19,17,19,D)
        b(x-6,y-17,13,16,B)
        b(x-4,y-15,9,5,Y if late else L)
        b(x+3,y-8,2,2,Y)
        b(x-10,y,21,2,O)

    def hero(self,x,y,dx,dy,step,shadow=False,blink=False):
        b,d=self.box,self.dot
        dark='281533' if shadow else D
        for sign in (-1,1):
            shoe=y+sign*step
            b(x+sign*5-4,shoe-4,8,5,dark)
            b(x+sign*5-3,shoe-3,6,3,S if shadow else R)
            b(x+sign*5-3,shoe-1,6,1,W)
        y-=12+abs(step)
        d(x,y,10,dark)
        d(x,y,9,'38213d' if shadow else '1787cf')
        if not shadow:
            d(x-1,y-1,8,'34d5e0')
            d(x-2,y-3,6,'94f5ed')
            b(x-6,y-6,4,2,W)
            b(x-7,y-4,2,2,W)
            b(x+5,y+4,2,2,C)
        if dy!=-1 or shadow:
            for a in (-1,1):
                u=x+dx*3+a*4
                b(u-1,y-2+2*blink,3,1 if blink else 5,W if shadow else D)
                if not blink:b(u,y-1,1,1,R if shadow else W)
            b(x-2+dx*3,y+4,5,1,D)
            b(x-3+dx*3,y+3,1,1,D)
            b(x+3+dx*3,y+3,1,1,D)
        b(x-7,y+8,15,3,dark)
        b(x-6,y+8,13,2,R)
        b(x-(13 if dx>=0 else -6),y+7+step,8,2,R)
        b(x+3,y+8,2,2,Y)

@lru_cache(2)
def terrain(late):
    im=cairo.ImageSurface(cairo.FORMAT_ARGB32,47*16,27*16)
    pen=Pen(cairo.Context(im))
    b=pen.box
    rng=Random(72)
    for y in range(27):
        for x in range(47):
            kind=ground(x,y)
            if kind=='water':continue
            u,v=x*16,y*16
            a,z=PORTS[district((x,y))]
            if kind=='bridge':
                vertical=12<=y<=14
                b(u,v,16,16,D)
                for j in (0,8):
                    p,q=(u,v+j) if vertical else (u+j,v)
                    w,h=(16,7) if vertical else (7,16)
                    b(p,q,w,h,'bc6746')
                    b(p,q,w-1,h-1,'e59557')
                    b(p,q,w,1,'ffd17a')
                    b(p+2,q+2,2,2,B)
                if vertical and (x==a or x==a+1) or not vertical and y in (8,9,21,22):
                    k=0 if (x==a if vertical else y in (8,21)) else 13
                    b(u+k,v,3,16,D) if vertical else b(u,v+k,16,3,D)
                    b(u+k,v+3,3,5,Y) if vertical else b(u+3,v+k,5,3,Y)
                continue
            b(u,v,16,16,'8fce57')
            for _ in range(6):
                j,k=rng.randrange(14),rng.randrange(14)
                b(u+j,v+k,2,1,rng.choice(('67b651','b3df54','cfeb73')))
            if y==z or x==a or (y==z+1 and x in (a-1,a+1)):
                b(u,v,16,16,'f5cb77')
                for _ in range(6):
                    b(u+rng.randrange(14),v+rng.randrange(15),2,1,rng.choice(('efa664','ffe798')))
            elif rng.random()<.30:
                for j in range(3):
                    px,py=u+rng.randrange(2,14),v+rng.randrange(3,14)
                    b(px,py,1,3,G)
                    b(px-1,py,3,1,W if j%2 else R)
                    b(px,py-1,1,2,Y)
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                if ground(x+dx,y+dy)!='water':continue
                for j,t in enumerate(('96f6c6','f9e593','e69559','f4da80','cee364')):
                    if dx:b(u+(j if dx==-1 else 15-j),v,1,16,t)
                    else:b(u,v+(j if dy==-1 else 15-j),16,1,t)
    for i,(x,y) in enumerate(PORTS):
        pen.building(i,x*16+8,y*16-14,late)
        for j in range(2):
            u,v=(x-4+j*8)*16+8,(y-1)*16+12
            b(u-1,v-18,3,19,D)
            b(u-4,v-19,9,10,D)
            b(u-2,v-17,5,6,Y if late else W)
            b(u-4,v-20,9,2,R)
            b(u-1,v-23,3,3,D)
        if i in (0,1,3):
            for j in range(9):
                u=x*16-54+j*14
                v=y*16-70+int(9*sin(j*.39))
                b(u-2,v,15,1,D)
                for k in range(4):b(u+k,v+1+k,7-2*k,1,(W,R,Y,C)[j%4])
    return im

def draw_world(w,t,peers):
    x,y,left,top=w.camera()
    im=cairo.ImageSurface(cairo.FORMAT_RGB24,320,180)
    c=cairo.Context(im)
    p=Pen(c)
    b,d=p.box,p.dot
    b(0,0,320,180,'2989b5')
    for j in range(12):
        b(0,j*16-top%16,320,7,'2d96bb')
        for k in range(7):
            u=(j*37+k*57-left+int(t*4))%352-16
            v=j*16-top%16+(k*11)%16
            b(u,v,6+k,1,'6acbd1')
            b(u+6,v+2,3,1,'b5e7db')
    c.translate(-left,-top)
    late=w.day>=7 or w.slot%3==2
    c.set_source_surface(terrain(late),0,0)
    c.paint()
    for a,z in w.closed:
        b(a*16,z*16,16,16,'2989b5')
        b(a*16,z*16+8,13,1,W)
        b(a*16+4,z*16-3,8,4,R)
    for a,z in sorted(TREES):
        if left-16<a*16<left+335 and top-16<z*16<top+210:p.pine(a*16+8,z*16+10)
    for i,(a,z) in enumerate(PORTS):
        u,v=a*16+8,z*16-7
        if not (left-25<u<left+345 and top-20<v<top+222):continue
        if i!=5 or w.slot>=33:
            peer=peers(i)
            c.save()
            c.translate(u-13,v-30+int(sin(t*3+i)))
            c.scale(26/peer.get_width(),26/peer.get_height())
            c.set_source_surface(peer)
            c.get_source().set_filter(cairo.FILTER_NEAREST)
            c.paint()
            c.restore()
        if (a,z)==w.target and not w.pieces:
            v-=43+round(sin(t*4)*2)
            d(u,v,7,D)
            d(u,v,6,Y)
            b(u-1,v-4,3,5,D)
            b(u-1,v+2,3,2,D)
    if w.veil:
        # Everything disappears except the strip of floor one can still cross.
        # The smile stays in the camera while the shadow walks in world space.
        b(left,top,320,180,'09070f')
        for a,z in VISIBLE:
            if left-16<a*16<left+320 and top-16<z*16<top+180 and (a,z) not in w.closed:
                b(a*16+1,z*16+1,15,15,'271427' if (a+z)%2 else '211021')
                b(a*16+3,z*16+2,6,1,'441d33')
        centre=left+160+(w.target[0]-w.pos[0])*3
        jaw=top+35+round(2*sin(t*2))
        for j in range(-18,19):
            u,v=centre+4*j,jaw+18-j*j//13
            h=6-abs(j)//4
            b(u,v,3,h,'dbc7a9')
            b(u,v,2,1,W)
            b(u,v+h+2+len(w.picked)*2,3,h,'997e78')
        if w.picked:
            for a in (-1,1):
                u=centre+a*42
                d(u,jaw-10,9,D)
                d(u,jaw-10,7,'ba947d')
                d(u-a*3,jaw-10,6,'09070f')
                b(u-a*3-2,jaw-13,2,2,W)
    guard=w.guard()
    if guard:
        a,z=guard
        p.hero(a*16+8,z*16+8,0,1,int(t*8)%2,w.day>=7)
    if w.scrap and not w.veil:
        a,z=w.scrap
        u,v=a*16+8,z*16+round(sin(t*4))
        b(u-7,v-4,15,11,D)
        b(u-6,v-3,13,6,W)
        for k in (-3,3):d(u+k,v,2,L)
        b(u-4,v+4,9,1,R)
        b(u+8,v-7,1,5,W)
        b(u+6,v-5,5,1,W)
    if w.path:
        for i,(a,z) in enumerate(w.path):
            if i%2==0:d(a*16+8,z*16+8,1,W)
        a,z=w.path[-1]
        p.badge(a*16+8,z*16+8,C)
    b(x-9,y-2,19,4,'594553')
    p.hero(x,y,*w.facing,(-1 if w.walked%2 else 1) if w.progress else 0,blink=t%4>3.83)
    if w.fade and w.trail and not w.veil:
        a,z=w.trail[0]
        p.hero(a*16+8,z*16+8,0,1,0,True)
    if not w.veil and (late or w.broken or w.slot%3==1):
        c.set_source_rgba(*color('19091f' if w.broken else '271747' if late else 'ff7840'),
                          .48 if w.broken else .29 if late else .13)
        c.paint()
        if late or w.broken:
            for a,z in PORTS:
                for k in (-4,4):
                    u,v=(a+k)*16+8,(z-1)*16-2
                    d(u,v,3,'fa6962' if w.broken else Y)
                    b(u-1,v-1,3,3,W)
    for j,(a,z) in enumerate(w.pieces):
        u,v=a*16+8,z*16+6+round(sin(t*4+j)*2)
        b(u-6,v+6,13,2,D)
        if w.puzzle=='letter':
            b(u-8,v-6,17,12,D)
            b(u-7,v-5,15,10,W)
            for k in range(7):
                b(u-k,v-k//2,1,1,B)
                b(u+k,v-k//2,1,1,B)
            d(u,v,2,R)
        elif w.puzzle=='lamp':
            number=('010110010010111','111001111100111','111001111001111')[j+len(w.picked)]
            d(u,v,8,D)
            d(u,v,7,Y if j==0 else W)
            for k,digit in enumerate(number):
                if digit=='1':b(u-3+2*(k%3),v-5+2*(k//3),2,2,D)
        elif w.puzzle=='shell':
            d(u,v,7,D)
            d(u,v,6,Y)
            d(u,v,4,T)
            b(u-1,v-3,2,6,W)
        else:
            d(u,v,8,D)
            d(u,v,7,W)
            for dx,dy in ((-3,-3),(-3,3),(3,3),(3,-3)):d(u+dx,v+dy,2,D)
            b(u+5,v+6,6,2,R)
        b(u-2,v-13,5,1,W)
        b(u,v-15,1,5,W)
    if w.broken:
        for j in range(55):
            b(left+(31*j-int(t*23))%320,top+(11*j+int(t*45))%180,1,2,'ce9090')
    return im
