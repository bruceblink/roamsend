"""Portable regression of strict X11 enumeration; not native window evidence."""
import unittest
from unittest.mock import patch

from native_x11 import visible_chooser_windows


class X11ChooserEnumerationRegression(unittest.TestCase):
    def test_window_enumeration_failure_is_not_dismissal(self):
        from types import SimpleNamespace
        with patch("native_x11.subprocess.run") as run:
            run.return_value = SimpleNamespace(returncode=1, stdout="", stderr="")
            self.assertEqual(visible_chooser_windows(77), set())
            run.return_value = SimpleNamespace(returncode=1, stdout="", stderr="Cannot open display")
            with self.assertRaisesRegex(RuntimeError, "Cannot verify"):
                visible_chooser_windows(77)
            run.return_value = SimpleNamespace(returncode=0, stdout="20\n30\n", stderr="")
            self.assertEqual(visible_chooser_windows(77), {"20", "30"})

    def test_window_enumeration_retries_partial_x11_results(self):
        from types import SimpleNamespace
        complete = SimpleNamespace(returncode=0, stdout="20\n30\n", stderr="")
        partial = SimpleNamespace(returncode=0, stdout="30\n", stderr="BadWindow")
        vanished = SimpleNamespace(returncode=1, stdout="", stderr="BadWindow")
        with patch("native_x11.subprocess.run", side_effect=[partial, vanished, complete]) as run, \
             patch("native_x11.time.sleep"):
            self.assertEqual(visible_chooser_windows(77), {"20", "30"})
            self.assertEqual(run.call_count, 3)
        with patch("native_x11.subprocess.run", return_value=partial), \
             patch("native_x11.time.sleep"), self.assertRaisesRegex(RuntimeError, "x11_diagnostic"):
            visible_chooser_windows(77)

    def test_original_window_identity_distinguished_from_other_windows(self):
        from types import SimpleNamespace
        with patch("native_x11.subprocess.run", side_effect=[
            SimpleNamespace(returncode=0, stdout="20\n30\n", stderr=""),
            SimpleNamespace(returncode=0, stdout="30\n", stderr=""),
        ]) as run:
            self.assertIn("20", visible_chooser_windows(77))
            self.assertNotIn("20", visible_chooser_windows(77))
            self.assertEqual(run.call_args.args[0], ["xdotool", "search", "--onlyvisible", "--pid", "77"])


if __name__ == "__main__":
    unittest.main()
