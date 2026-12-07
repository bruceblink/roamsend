"""Portable JSON-pipe regression tests; not Windows native acceptance evidence."""

import importlib.util
import io
import json
import queue
import tempfile
from pathlib import Path
from types import SimpleNamespace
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

    def test_leave_edit_retains_actual_focus_evidence(self):
        value = {"id": "receive-primary", "focused": True, "ticket_focus_cleared": True, "tab_sent": True}
        driver = self.driver({"ok": True, "value": value})
        self.assertEqual(driver.request({"op": "leave_edit", "match": {"id": "receive-ticket"}}), value)
        self.assertEqual(json.loads(driver.process.stdin.getvalue())["op"], "leave_edit")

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


class PreferenceRestoreRegression(unittest.TestCase):
    def test_save_precedes_persistence_read(self):
        spec = importlib.util.spec_from_file_location("native_pages", Path(__file__).with_name("capture-native-pages.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        toggle, save, saved = {"id": "set_auto_copy"}, {"id": "save_preferences"}, {"id": "settings-save-status"}
        with tempfile.TemporaryDirectory() as directory:
            profile = Path(directory)
            config = profile / "config"
            config.mkdir()
            preferences = config / "preferences.json"
            preferences.write_text('{"auto_copy_ticket": false}', encoding="utf-8")
            calls = []

            def request(operation):
                calls.append((operation["op"], operation["match"]["id"]))
                if operation["op"] == "toggle":
                    return True
                if operation["match"] == toggle:
                    return {"checked": True}
                if operation["op"] == "activate" and operation["match"] == save:
                    preferences.write_text('{"auto_copy_ticket": true}', encoding="utf-8")
                    return True
                if operation["match"] == saved:
                    return preferences.read_text(encoding="utf-8") == '{"auto_copy_ticket": true}'
                raise AssertionError(operation)

            driver = SimpleNamespace(request=request)
            module.restore_reference_preferences(driver, SimpleNamespace(pid=42), profile,
                                                 toggle, save, saved, {"auto_copy_ticket": True})
            self.assertEqual(calls, [("toggle", "set_auto_copy"), ("find", "set_auto_copy"),
                                     ("activate", "save_preferences"), ("find", "settings-save-status")])


if __name__ == "__main__":
    unittest.main()
