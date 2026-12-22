"""Run with python3 -B tests/test_riviera.py. No display required."""
from pathlib import Path
import sys
import unittest
import wave

ROOT = Path(__file__).resolve().parents[1] / "iso/includes.chroot"
sys.path.insert(0, str(ROOT / "usr/local/lib/applecy"))
from averon_riviera import Pool, WALL, live, transform
from applecy_wallpapers import GALLERY


class RivieraTest(unittest.TestCase):
    def test_gallery(self):
        self.assertIn(WALL, [str(item[0]) for item in GALLERY])
        self.assertTrue((ROOT / WALL.lstrip("/")).exists())
        self.assertTrue(live(dict(wallpaper=WALL)))
        for key, value in dict(night=True, animations=False, wallpaper="other",
                               placement="tile", rotation="300").items():
            prefs = dict(wallpaper=WALL)
            prefs[key] = value
            self.assertFalse(live(prefs))

    def test_pool_hit_testing_after_crop(self):
        for w, h in [(1280,720), (1024,768), (3440,1440), (600,900)]:
            s, dx, dy = transform(w,h)
            pool = Pool()
            self.assertFalse(pool.touch(w,h,w/2,h/2,0))
            for t in range(20):
                self.assertTrue(pool.touch(w,h,810*s+dx,700*s+dy,t))
            self.assertEqual(len(pool.waves), 6)

    def test_chimes(self):
        for cue in ("drop", "start", "pause", "finish"):
            with wave.open(str(ROOT / f"usr/share/applecy/sounds/riviera-{cue}.wav")) as sound:
                self.assertEqual(sound.getnchannels(), 2)
                self.assertGreater(sound.getnframes(), 4000)


if __name__ == "__main__":
    unittest.main()
