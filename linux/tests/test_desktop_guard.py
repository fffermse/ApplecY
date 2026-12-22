"""Regression tests for the Live desktop. No actual mounts or output changes."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "iso/includes.chroot/usr/local/lib/applecy"))
import averon_guard as guard
import averon_screen as screen


class GuardTests(unittest.TestCase):
    @patch.object(guard, "protected", return_value=True)
    @patch.object(guard, "ask_text", side_effect=[None, "0000", "1234"])
    def test_pin(self, ask, protected):
        with tempfile.TemporaryDirectory() as path, patch.object(guard.GLib, "get_user_runtime_dir", return_value=path):
            report = Mock()
            with patch.object(os, "statvfs", return_value=Mock(f_flag=os.ST_RDONLY)):
                for expected in [False, False, True, True]:
                    self.assertEqual(guard.permit(None, path, report), expected)
                self.assertEqual(ask.call_count, 3)
            with patch.object(os, "statvfs", return_value=Mock(f_flag=0)):
                self.assertFalse(guard.permit(None, path, report))

    @patch.object(guard, "protected", return_value=False)
    @patch.object(guard, "ask_text")
    def test_external(self, ask, protected):
        self.assertTrue(guard.permit(None, "/", Mock()))
        ask.assert_not_called()

    @patch.object(screen.subprocess, "run")
    def test_never_disable_last_display(self, run):
        screens = [{"name": "A", "enabled": True}, {"name": "B", "enabled": False}]
        for target in ("A", "B", "missing"):
            screen.limit(screens, target)
        run.assert_not_called()
        screens[1]["enabled"] = True
        screen.limit(screens, "B")
        self.assertEqual(run.call_args.args[0], ["wlr-randr", "--output", "B", "--pos", "0,0", "--output", "A", "--off"])


if __name__ == "__main__":
    unittest.main()
