"""320 x 180 cartridge backgrounds. All scenery below is drawn on the integer grid."""
import cairo
from math import sin
from random import Random
from functools import lru_cache

N='191632'
D='373155'
C='fff0bb'
B='8f4852'
R='eb534e'
Y='ffbf50'


@lru_cache(maxsize=32)
def shore(room,broken,frame):
    im=cairo.ImageSurface(cairo.FORMAT_RGB24,320,180)
    c=cairo.Context(im)
    c.set_antialias(cairo.ANTIALIAS_NONE)
    rng=Random(72+room)
    def box(x,y,w,h,col):
        c.set_source_rgb(*(v/255 for v in bytes.fromhex(col)))
        c.rectangle(x,y,w,h)
        c.fill()
    def disc(x,y,r,col):
        for j in range(-r,r+1):
            a=round((r*r-j*j)**.5)
            box(x-a,y+j,2*a+1,1,col)
    def plank(x,y,w,h,col):
        box(x,y,w,h,N)
        box(x+1,y+1,w-2,h-2,col)
        box(x+2,y+1,w-4,1,Y if not broken else B)
    def eye(x,y,r):
        disc(x,y,r,'320f29')
        disc(x,y,r-2,'e6b29a')
        disc(x,y,r//2,R)
        disc(x,y,r//3,N)
        box(x-1,y-2,2,2,C)
        box(x-2,y+r,1,6+frame,R)
        box(x+3,y+r,2,2+frame,B)
    night=room==3
    evening=room==2
    blue=['4565ce','5a9dea','7ad4ea','b3e8df','ffe0a2']
    if night: blue=['131332','22194b','423369','765188','b47898']
    if evening: blue=['683676','ba5c82','ff8660','ffa349','ffe48a']
    if broken: blue=['100e1a','1c1622','461e30','842237','da493f']
    for i,col in enumerate(blue):
        box(0,i*20,320,21,col)
        if i:
            for j in range(0,320,4):
                box(j,i*20-1,2,1,col)
    if night or broken:
        for i in range(85):
            box(rng.randrange(320),rng.randrange(72),1,1,C if i%4==frame else '996282')
    disc(227,48,20,R if broken else C)
    if night and not broken: disc(218,42,18,blue[1])
    if broken: eye(227,48,14)
    for i in range(8):
        x=(i*93+frame)%365-41
        y=19+(i*19)%54
        for dx,r in [(8,6),(15,10),(24,7),(30,5)]:
            disc(x+dx,y,r,blue[2] if night or broken else 'fff6d5')
        box(x-1,y+4,44,6,blue[2])
        box(x-10,y+6,53,1,blue[3])
    for i in range(2):
        for x in range(0,320,2):
            h=max(0,int(25-abs((x+15*i)%(64+i*19)-31)*.72)+rng.randrange(4)-i*9)
            box(x,94-h,2,h+1,('4c4073','282445')[i] if night or broken else ('569ca2','286c79')[i])
    sea=('102348','22497e','44699c') if night else ('2366ab','2096b6','45c9c4')
    if broken: sea=('170f20','3b1a2c','542030')
    for i,col in enumerate(sea):
        box(0,94+16*i,320,80,col)
    for i in range(118):
        x,y=rng.randrange(317),rng.randrange(94,149)
        box(x+((frame+i)%4),y,rng.randrange(2,14),1,Y if abs(x-224)<16 else (B if broken else blue[2]))
    if room in (0,3):
        for j in range(17):
            box(0,81+j*2,76+j*3,3,N if broken else ('413568' if night else '328874'))
            box(1,81+j*2,70+j*3,1,D if night or broken else '9edc63')
        for j in range(42):
            w=8+j//5
            box(49-w,41+j,2*w,1,N)
            box(51-w,41+j,2*w-4,1,(R if not broken else B) if j//10%2 else (D if broken else C))
            box(49+w-5,41+j,3,1,B)
        plank(36,29,26,15,B)
        for x in (39,46,53):
            box(x,32,5,9,Y if frame in (0,1) else C)
        for i in range(9): box(49-i*2,21+i,2+i*4,1,R if not broken else N)
        box(49,16,1,7,N)
        box(50,16,7,3,R)
        box(33,42,32,3,N)
        if broken: eye(49,35,13)
        for i in range(5):
            x=249+i*17
            y=84-(i%3)*5
            box(x,y,18,16,N)
            box(x+1,y,16,13,B if broken else C)
            for k in range(9): box(x+7-k,y-8+k,4+k*2,1,N if broken else R)
            for a in (3,10):
                box(x+a,y+3,4,6,(R if broken else Y if night else D))
        if not broken:
            x,y=150+frame,108+int(frame==1)
            box(x,y-24,1,25,N)
            for j in range(17):
                box(x+2,y-22+j,j+1,1,C if j%5 else R)
            for j in range(6):box(x-12+j,y+j,35-2*j,1,N if j>1 else R)
            for i in range(4):
                x=96+i*24+frame
                y=27+i*5%12
                box(x,y,7,1,N)
                box(x+3,y+1+frame%2,1,1,N)
        else:
            for j in range(24):
                box(156-j*3,97+j*2,8+6*j,3,N)
            plank(142,84,38,61,B)
            box(146,88,30,57,'080817')
            box(148,90,frame+2,55,R)
            box(169,115,3,3,Y)
        for j in range(7):
            plank(-2,137+j*7,324,8,D if night or broken else 'b7614c')
            for k in range(7):box(k*55+j%2*26,138+j*7,2,6,N)
        for x in (18,77,245,298):
            plank(x,119,12,29,B)
            box(x-1,124,14,4,C if not broken else R)
    if room==1:
        for x in (0,252):
            box(x,0,68,180,'904454' if not broken else '371e30')
            for y in (58,92,126):
                plank(x,y,70,6,B)
                for k in range(4):
                    xx=x+5+k*15
                    plank(xx,y-16,11,16,(R,'73dbbb','f3ac48','986bdd')[k] if not broken else B)
                    box(xx+2,y-19,7,3,N)
                    box(xx+2,y-10,7,5,C if not broken else N)
                    if broken: eye(xx+5,y-9,5)
        for x in (69,157,246):plank(x,0,5,139,'ae7757')
        for j in range(20):
            col=(R if j%2 else C) if not broken else (N if j%2 else B)
            disc(j*16+8,26,8,col)
            box(j*16,0,16,27,col)
            if broken:
                for k in range(8):
                    box(j*16+k,30+k*2,16-2*k,2,'dbada0')
        for i in range(8):plank(-1,133+6*i,322,7,B if broken else 'de844f')
        for x in (47,267):
            for i in range(22):box(x-i//2,129-i,1+i,1,Y if not broken else B)
            for i in range(3):disc(x,105-10*i,11,(R,C,'88ddbd')[i] if not broken else '93222f')
            if broken: eye(x,88,10)
    if room==2:
        for x in (0,242):box(x,0,78,180,D)
        box(0,0,320,22,N)
        for i in range(6):plank(70,21+i*4,180,4,B)
        box(0,129,320,51,B)
        for x in (3,244):
            for i in range(2):
                y=42+i*47
                plank(x,y,73,46,'886465')
                box(x+5,y+5,53,35,N)
                for j in range(22):
                    h=int(7+5*sin(j*.7+frame)+4*sin(j*2.7+frame))
                    box(x+9+2*j,y+24-h,1,2*h,'65e39e')
                for j in range(3):disc(x+65,y+10+j*11,4,R if j==frame else N)
                if broken:eye(x+31,y+23,15)
        plank(87,120,143,50,'6d5059')
        for x in (110,207):
            disc(x,144,18,N)
            for j in range(4):
                disc(x+int(10*sin((j+frame/4)*1.57)),144+int(10*sin((j+1+frame/4)*1.57)),4,C)
        box(130,131,56,25,N)
        for i in range(15):box(135+i*3,139,2,9,R if i<frame*4 else B)
        if broken:
            for j in range(7):
                for i in range(240):
                    box(42+i,114+int(12*sin(i*.08+j)+6*sin(i*.12)+j*3),1,3,N)
    return im


@lru_cache(maxsize=12)
def corridor(walls,x,y,facing,lit):
    """Raycast a first-person view on the same low-resolution grid as the port."""
    im=cairo.ImageSurface(cairo.FORMAT_RGB24,320,180)
    c=cairo.Context(im)
    dx,dy=((1,0),(0,1),(-1,0),(0,-1))[facing]
    for j in range(90):
        v=(90-j)//9*.012
        c.set_source_rgb(.04+v,.04+v,.1+v)
        c.rectangle(0,j,320,1)
        c.rectangle(0,179-j,320,1)
        c.fill()
    for i in range(320):
        u=(i-160)/172
        a,b=dx-u*dy,dy+u*dx
        t=.02
        while walls[int(y+.5+b*t)][int(x+.5+a*t)]!='#':
            t+=.012
        h=int(87/t)
        edge=min((a*t+.5)%1,1-(a*t+.5)%1)<.018
        f=((b if edge else a)*t+.5)%1
        shade=(.58 if edge else .86)/(1+t*.39)
        if f<.045 or f>.96:
            shade*=.47
        if lit and t<1.6:
            shade*=1.24
        c.set_source_rgb(shade,shade*.42,shade*.44)
        c.rectangle(i,90-h,1,2*h)
        c.fill()
        for k in (-.88,-.75,.34,.82):
            c.set_source_rgb(shade*.37,.03,.11)
            c.rectangle(i,90+int(k*h),1,max(1,h//22))
            c.fill()
    return im
