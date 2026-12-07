"""Portable JSON-pipe regression tests; not Windows native acceptance evidence."""

import io
import json
import queue
import unittest
from unittest.mock import Mock

from native_ui_windows import WindowsDriver


class WindowsResponseRegression(unittest.TestCase):
    @staticmethod
    def driver(response):
        driver = WindowsDriver.__new__(WindowsDriver)
        driver.process = Mock()
        driver.process.poll.return_value = None
        driver.process.stdin = io.StringIO()
        driver.responses = queue.Queue()
        driver.responses.put(json.dumps(response))
        return driver

    def test_success_preserves_verified_focus(self):
        value = {"id": "receive-primary", "focused": True}
        driver = self.driver({"ok": True, "value": value})
        self.assertEqual(driver.request({"op": "focus"}), value)

    def test_error_retains_source_location_without_request_payload(self):
        driver = self.driver({"ok": False, "error": "failed", "location": {
            "operation": "dialog", "line": 123, "error_id": "NativeFailure",
        }})
        with self.assertRaisesRegex(RuntimeError, r"operation=dialog, line=123, error_id=NativeFailure") as caught:
            driver.request({"op": "dialog", "path": "private-fixture-path"})
        self.assertNotIn("private-fixture-path", str(caught.exception))

    def test_legacy_error(self):
        driver = self.driver({"ok": False, "error": "failed"})
        with self.assertRaisesRegex(RuntimeError, r"^failed$"):
            driver.request({"op": "dialog"})


if __name__ == "__main__":
    unittest.main()
