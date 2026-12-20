"""Gameplay and process operations. Does not require a graphical session."""
from collections import deque
from pathlib import Path
import subprocess
import sys
import unittest

LIB=Path(__file__).resolve().parents[1]/'iso/includes.chroot/usr/local/lib/applecy'
sys.path.insert(0,str(LIB))
from averon_story import DAYS,Hall,Shift
from averon_islands import Coast, TRIPS, PORTS, WALK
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
    if r.kind=='fish':
        if abs(r.pointer()-r.zone)<.09:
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
        self.assertEqual(len(DAYS)*3,len(TRIPS))
        for day,chapter in enumerate(DAYS):
            self.assertEqual(len(chapter),10)
            for kind,_,_ in chapter[2:5]:
                if kind=='route':
                    continue
                r=Shift(kind,day,day)
                while r.time<90 and r.score<r.goal:
                    r.step(.1)
                    play(r)
                self.assertGreaterEqual(r.score,r.goal,(day,kind))

    def test_walk_every_trip(self):
        for slot in range(36):
            for choice in [0,1]:
                w=Coast(slot,[choice]*(slot//3),[],False)
                self.assertIn(w.pos,WALK)
                for target in [w.scrap]+[PORTS[i] for i,_ in w.trip]:
                    if target!=w.scrap:
                        for _ in range(10):
                            if not w.pieces:break
                            w.click(w.pieces[0])
                            for _ in range(300):
                                w.step(.1)
                                if not w.path and w.pos==w.dest:break
                        self.assertFalse(w.pieces,slot)
                    w.click(target)
                    for _ in range(300):
                        event=w.step(.1)
                        self.assertNotIn(w.pos,w.closed)
                        if event in ('scrap','ready','stamp'):
                            break
                    self.assertEqual(w.pos,target)
                self.assertEqual(event,'ready')

    def test_controls_and_wrong_order(self):
        w=Coast(2,[],[],False)
        w.press('Right')
        w.keys.clear()
        w.step(.1)
        w.step(.1)
        self.assertEqual(w.pos,(24,8))
        w.stage=1
        w.start_puzzle()
        w.pos=w.pieces[1]
        self.assertEqual(w.collect(),'lost')
        self.assertEqual(len(w.pieces),3)
        w.pos=w.pieces[0]
        self.assertEqual(w.collect(),'piece')

    def test_veil_and_soft_mode(self):
        for soft in (True,False):
            w=Coast(30,[0]*10,[],soft)
            w.click(w.target)
            for _ in range(160):
                w.step(.1)
            self.assertEqual(w.veil,not soft)
            if soft:
                self.assertIsNone(w.guard())
                self.assertEqual(w.cut,0)
            else:
                self.assertIsNone(w.route(PORTS[0]))
                w.pos=w.pieces[0]
                w.collect()
                w.pos=w.guard()
                self.assertEqual(w.collect(),'lost')
                self.assertEqual(len(w.pieces),3)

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
