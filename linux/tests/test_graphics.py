"""Graphics session lifecycle with a fake compositor, no GPU or login needed."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

LAUNCH = Path(__file__).resolve().parents[1] / "iso/includes.chroot/usr/local/lib/applecy/graphics-session"


class Graphics(unittest.TestCase):
    def simulate(self, action):
        with tempfile.TemporaryDirectory() as tmp:
            compositor = Path(tmp, "labwc")
            compositor.write_text("""#!/bin/sh
set -eu
if [ "$1" = --exit ]; then echo exit; exit; fi
echo "$AVERON_GRAPHICS ${WLR_RENDERER:-auto}"
case "$ACTION" in
  fail) exit 1 ;;
  normal) exit 0 ;;
esac
touch "$AVERON_STARTUP/started"
if [ "$ACTION" = setup ]; then touch "$AVERON_STARTUP/setup"; fi
"$LAUNCH" --recover
""")
            compositor.chmod(0o755)
            return subprocess.run([LAUNCH], capture_output=True, text=True, timeout=4,
                                  env=dict(PATH=tmp + ":/usr/bin:/bin", XDG_RUNTIME_DIR=tmp,
                                           LAUNCH=str(LAUNCH), ACTION=action))

    def test_setup_shortcut_restarts_once(self):
        result = self.simulate("setup")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), ["normal auto", "exit", "safe pixman"])

    def test_no_retry_loop_on_driver_failure(self):
        result = self.simulate("fail")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout.splitlines(), ["normal auto", "safe pixman"])

    def test_desktop_shortcut_and_normal_logout_do_not_restart(self):
        for action in ("desktop", "normal"):
            result = self.simulate(action)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.splitlines(), ["normal auto"])


if __name__ == "__main__":
    unittest.main()
