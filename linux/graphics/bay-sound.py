"""Generate original cartridge dialogue tones."""
from math import sin, tau
from pathlib import Path
from array import array
from random import Random
import subprocess

root=Path(__file__).resolve().parents[1]/'iso/includes.chroot/usr/share/applecy/bay'
rate=24000


def render(name,duration,base,period):
    rnd=Random(name)
    out=array('h')
    phase=0
    seq=[rnd.uniform(.83,1.18) for _ in range(90)]
    for i in range(round(duration*rate)):
        t=i/rate
        step=int(t/period)
        u=t/period-step
        hz=base*seq[step%90]
        env=min(1,t*55,(duration-t)*7)
        phase+=tau*hz*(1+.14*sin(tau*u))/rate
        a=sin(phase)+.27*sin(phase*2+sin(phase))+.17*sin(phase*3)
        a*=max(0,sin(u*4.4))**.45*(step%9!=7)
        out.append(int(max(-1,min(1,a))*env*17400))
    subprocess.run(['ffmpeg','-y','-loglevel','error','-f','s16le','-ar',str(rate),'-ac','1','-i','-',
                    '-c:a','libvorbis','-q:a','4',str(root/(name+'.ogg'))],input=out.tobytes(),check=True)


for i,hz in enumerate((335,520,124,412)):
    render('voice-'+str(i),4,hz,(.086,.072,.126,.103)[i])
