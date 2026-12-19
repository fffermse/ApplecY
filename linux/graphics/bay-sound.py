"""Generate original cartridge speech, tape hiss and damaged vocal effects."""
from math import sin, tau, tanh, exp
from pathlib import Path
from array import array
from random import Random
import subprocess

root=Path(__file__).resolve().parents[1]/'iso/includes.chroot/usr/share/applecy/bay'
rate=24000


def render(name,duration,base,period,kind):
    rnd=Random(name)
    out=array('h')
    phase=phase2=slow=0
    seq=[rnd.uniform(.83,1.18) for _ in range(90)]
    for i in range(round(duration*rate)):
        t=i/rate
        noise=rnd.uniform(-1,1)
        slow=.92*slow+.08*noise
        step=int(t/period)
        u=t/period-step
        hz=base*seq[step%90]
        env=min(1,t*55,(duration-t)*7)
        if kind=='talk':
            phase+=tau*hz*(1+.14*sin(tau*u))/rate
            a=sin(phase)+.27*sin(phase*2+sin(phase))+.17*sin(phase*3)
            a*=max(0,sin(u*4.4))**.45*(step%9!=7)
        elif kind=='laugh':
            phase+=tau*hz*(1.3-.62*u+.12*sin(40*t))/rate
            a=tanh(2*sin(phase)+sin(phase*3)+noise*.25)*sin(u*3.14)**2
            a*=1-t/duration
        elif kind=='scream':
            # Divergent fundamental, rough subharmonics and a failing motor.
            hz=base*(.4+min(t*6,1)-t*.31+.055*sin(69*t)+.18*slow)
            phase+=tau*hz/rate
            phase2+=tau*(214+t*152+sin(97*t)*22)/rate
            a=tanh(sin(phase)*1.3+.65*sin(phase*3.02)+.52*sin(phase*4.9)+sin(phase2)+slow*3)
            a=(a*.76+noise*.24)*(.72+.18*sin(63*t)+.1*sin(125*t))
            if t>1.55:
                a*=exp(-(t-1.55)*5)
        else:
            a=(noise*.39+slow+sin(t*360)*.23)*(.54+.46*sin(24*t+3*sin(7*t)))
        out.append(int(max(-1,min(1,a))*env*17400))
    subprocess.run(['ffmpeg','-y','-loglevel','error','-f','s16le','-ar',str(rate),'-ac','1','-i','-',
                    '-c:a','libvorbis','-q:a','4',str(root/(name+'.ogg'))],input=out.tobytes(),check=True)


for i,hz in enumerate((335,520,124,412)):
    render('voice-'+str(i),4,hz,(.086,.072,.126,.103)[i],'talk')
render('giggle',1.68,481,.19,'laugh')
render('laugh',2.41,168,.32,'laugh')
render('rip',2.65,535,.17,'scream')
render('snow',3,90,.18,'noise')
