"""Accelerated route and render test. Run in an isolated GTK test session."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import runpy
import cairo
from test_bay import LIB,play
path = LIB if LIB.exists() else Path('/usr/local/lib/applecy')
sys.path.insert(0,str(path))
import averon_bay as game
from gi.repository import Gtk
surf=runpy.run_path(str(path/'applecy-surf'))


class Journey(unittest.TestCase):
    def test_calendar_to_epilogue(self):
        for choices in ([0]*12,[1]*12,[1]*11+[0]):
            with self.subTest(choices=choices), patch.object(game,'save',return_value=True), patch.object(game,'load',return_value={}), patch.object(game.Audio,'change'):
                g=game.Bay(surf['Surf'],surf['title'])
                g.soft=False
                while Gtk.events_pending():
                    Gtk.main_iteration()
                frame=cairo.ImageSurface(cairo.FORMAT_RGB24,960,540)
                def render():
                    g.revealed=True
                    g.draw(g.view,cairo.Context(frame))
                def step():
                    g.last=game.monotonic()-.1001
                    g.tick()
                render()
                g.next()
                for n in range(36):
                    self.assertEqual(g.slot,n)
                    if g.mode=='intro':
                        render()
                        g.next()
                    self.assertEqual(g.mode,'coast')
                    w=g.coast
                    for _ in range(18):
                        render()
                        w.click(w.pieces[0] if w.pieces else w.target)
                        for _ in range(300):
                            step()
                            if g.mode!='coast' or (not w.path and not w.use_on_arrival):
                                break
                        if g.mode=='brief':
                            render()
                            g.next()
                        if g.mode!='coast':
                            break
                    if g.task[0]!='route':
                        self.assertEqual(g.mode,'game')
                        render()
                        for _ in range(900):
                            g.idle=0
                            play(g.round)
                            step()
                            if g.mode!='game':
                                break
                    if g.mode=='interlude':
                        g.elapsed=2
                        render()
                        g.elapsed=4.8
                        step()
                    self.assertEqual(g.mode,'result')
                    render()
                    g.next()
                    if g.mode=='choice':
                        render()
                        g.choose(choices[n//3])
                        render()
                        g.next()
                self.assertEqual(g.mode,'hall')
                render()
                g.hall.beacons.clear()
                g.hall.x,g.hall.y=8,7
                g.walk(1)
                self.assertEqual(g.mode,'fault')
                render()
                g.pause()
                elapsed=g.elapsed
                step()
                self.assertEqual(elapsed,g.elapsed)
                g.pause()
                g.elapsed=19.99
                step()
                render()
                self.assertEqual(g.mode,'restart')
                g.elapsed=3
                step()
                self.assertEqual(g.mode,'end')
                render()
                self.assertTrue(g.finished)
                g.window.hide()
                g.closed=True


if __name__=='__main__':
    unittest.main()
