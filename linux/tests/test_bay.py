"""Gameplay and process operations. Does not require a graphical session."""
from collections import deque
from pathlib import Path
import subprocess
import sys
import unittest

LIB=Path(__file__).resolve().parents[1]/'iso/includes.chroot/usr/local/lib/applecy'
sys.path.insert(0,str(LIB))
from averon_story import DAYS,SHIFT,GOALS,Hall,Shift
from averon_tasks import Monitor,process,terminate


def walk(start,goal,neighbors):
    q=deque([(start,[])])
    seen={start}
    while q:
        pos,path=q.popleft()
        if pos==goal:
            return path
        for nxt in neighbors(pos):
            if nxt not in seen:
                seen.add(nxt)
                q.append((nxt,path+[nxt]))
    raise AssertionError('unreachable')


def play(r):
    if r.kind=='route':
        def moves(pos):
            for nxt in (pos+1,pos-1,pos-6,pos+6):
                if 0<=nxt<24 and nxt not in r.blocks and abs(pos%6-nxt%6)<=1:
                    yield nxt
        r.hit(walk(r.pos,r.target,moves)[0])
    elif r.kind=='fish':
        if abs(r.pointer()-r.zone)<.12:
            r.hit()
    elif r.kind=='pairs':
        if not r.face:
            a=next(i for i in range(12) if i not in r.found)
            r.hit(a)
        if len(r.face)==1:
            a=r.face[0]
            r.hit(next(i for i in range(12) if i!=a and r.cards[i]==r.cards[a]))
    elif r.kind=='signal':
        r.needle=r.band()
    else:
        r.hit(r.recipe[r.entered])


class BayTests(unittest.TestCase):
    def test_calendar(self):
        self.assertGreater(len(DAYS)*3*SHIFT,1800)
        for day,chapter in enumerate(DAYS):
            self.assertEqual(len(chapter),10)
            for kind,_,_ in chapter[2:5]:
                r=Shift(kind,day,day)
                while r.time<SHIFT:
                    r.step(.1)
                    play(r)
                self.assertGreaterEqual(r.score,GOALS[kind],(day,kind))

    def test_hall(self):
        for choice in [0,1]:
            hall=Hall([choice]*12)
            def moves(p):
                for dx,dy in hall.directions:
                    x,y=p[0]+dx,p[1]+dy
                    if hall.walls[y][x]!='#':
                        yield x,y
            for target in list(hall.beacons)+[hall.end]:
                for x,y in walk((hall.x,hall.y),target,moves):
                    while hall.directions[hall.facing]!=(x-hall.x,y-hall.y):
                        hall.move(2)
                    done=hall.move(1)
            self.assertTrue(done)

    def test_process_identity(self):
        with subprocess.Popen(['sleep','8']) as child:
            key=process(child.pid)[0]
            self.assertTrue(any(row[0]==key for row in Monitor().read()[3]))
            with self.assertRaises(PermissionError):
                terminate((key[0],key[1]+1))
            self.assertIsNone(child.poll())
            terminate(key)
            self.assertEqual(child.wait(timeout=2),-15)


if __name__=='__main__':
    unittest.main()
