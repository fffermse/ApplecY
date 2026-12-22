"""Run with /usr/bin/python3 -B tests/test_motion.py and python3-cairo."""
import sys
import unittest
from pathlib import Path
import cairo

ROOT = Path(__file__).resolve().parents[1] / "iso/includes.chroot/usr"
if not ROOT.exists():
    ROOT = Path("/usr")
sys.path.insert(0, str(ROOT / "local/lib/applecy"))
from averon_motion import Scene

THEME = ROOT / "share/plymouth/themes/applecy"


class Motion(unittest.TestCase):
    def test_motion_and_modes(self):
        frames = set()
        for mode in ("boot", "poweroff", "reboot"):
            scene = Scene(mode, THEME)
            for w, h in ((640, 360), (480, 360)):
                for t in (2, 2.4, 3):
                    image = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
                    scene.draw(cairo.Context(image), w, h, t)
                    frames.add(bytes(image.get_data()))
        self.assertEqual(len(frames), 18)

    def test_boot_ink_and_dots_share_center(self):
        scene = Scene("boot", THEME)
        for width, height in ((640, 480), (1366, 768), (1440, 900), (2048, 864), (768, 1024)):
            with self.subTest(width=width, height=height):
                image = cairo.ImageSurface(cairo.FORMAT_RGB24, width, height)
                scene.draw(cairo.Context(image), width, height, 1.79)
                data = bytes(image.get_data())
                red, blue = data[2::4], data[::4]
                scale = min(width / 1280, height / 720)
                split = round(height / 2 + 40 * scale)
                # Sample the orange orbit as well as the blue glass, at
                # a phase with equal brightness on the two outside dots.
                for start, end in ((0, split), (split, height)):
                    columns = [x for x in range(width)
                               if any(max(channel[start * width + x:end * width:width]) > 104
                                      for channel in (red, blue))]
                    self.assertTrue(columns)
                    self.assertAlmostEqual((columns[0] + columns[-1] + 1) / 2, width / 2, delta=2)

    def test_shine_follows_ribbon(self):
        scene = Scene("boot", THEME)
        positions = []
        for i in (6, 21, 37):
            glow = scene.shine[i]
            alpha = bytes(glow.get_data())[3::4]
            y, x = divmod(alpha.index(max(alpha)), glow.get_width())
            positions.append((x, y))
        left, top, right = positions
        self.assertTrue(left[0] < top[0] < right[0])
        self.assertLess(top[1], min(left[1], right[1]) - 40)


if __name__ == "__main__":
    unittest.main()
