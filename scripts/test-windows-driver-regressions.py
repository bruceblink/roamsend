"""Portable JSON-pipe regression tests; not Windows native acceptance evidence."""

import importlib.util
import io
import json
import queue
import tempfile
import sys
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from native_ui_windows import WindowsDriver
from native_acceptance_state import locked_sendmer_version, sendmer_version_matches, completed_receive_history_label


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


class TicketCopyRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("native_acceptance", Path(__file__).with_name("test-desktop-native.py"))
        cls.module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = cls.module
        spec.loader.exec_module(cls.module)

    def harness(self, *, copied=True, auto_copy=False):
        sender = object()
        harness = Mock()
        harness.sender, harness.tickets, harness.auto_copy = sender, [], auto_copy
        harness.report = {}
        state = {"text": "", "copy_reads": 0, "pressed": False}
        ticket = "test-ticket"
        harness.value.return_value = ticket

        def request(operation):
            if operation["op"] == "clipboard_write":
                state["text"] = operation["value"]
                return True
            if operation["op"] == "clipboard_read":
                if state["pressed"]:
                    state["copy_reads"] += 1
                    if copied and state["copy_reads"] == 2:
                        state["text"] = ticket
                return state["text"]
            raise AssertionError(operation)

        def press(app, key, identifier, **kwargs):
            if identifier == "send-primary" and auto_copy:
                state["text"] = ticket
            elif identifier == "copy_ticket":
                state["pressed"] = True

        harness.driver.request.side_effect = request
        harness.press.side_effect = press
        harness.ui.side_effect = lambda app, op, **kwargs: press(app, '', 'copy_ticket') if op == 'click_button' else None
        return harness, state

    def test_explicit_copy_requires_fresh_marker_and_waits_for_exact_value(self):
        for automatic in (False, True):
            for platform in ("win32", "linux"):
                with self.subTest(automatic=automatic, platform=platform), patch.object(self.module.sys, "platform", platform):
                    harness, state = self.harness(auto_copy=automatic)
                    self.assertEqual(self.module.Acceptance.start_sender(harness), "test-ticket")
                    self.assertEqual(state["copy_reads"], 2)
                    calls = [call.args[2] for call in harness.press.call_args_list]
                    if platform == "win32":
                        self.assertEqual(calls, ["send-primary", "save_ticket"])
                        harness.ui.assert_called_once_with(harness.sender, "click_button", match=harness.match.return_value)
                        harness.match.assert_called_once_with(harness.sender, "sender.copyToClipboard", "copy_ticket", role="Button")
                    else:
                        self.assertEqual(calls, ["send-primary", "copy_ticket", "save_ticket"])
                        harness.ui.assert_not_called()

    def test_failed_copy_does_not_pass_or_retry(self):
        harness, state = self.harness(copied=False, auto_copy=True)
        original = self.module.wait_for

        def bounded(description, operation, timeout=30):
            return original(description, operation, timeout=min(timeout, 0.16))

        with patch.object(self.module, "wait_for", bounded), patch.object(self.module.sys, "platform", "linux"):
            with self.assertRaisesRegex(AssertionError, "explicit copy"):
                self.module.Acceptance.start_sender(harness)
        self.assertEqual([call.args[2] for call in harness.press.call_args_list],
                         ["send-primary", "copy_ticket"])
        self.assertTrue(state["text"].endswith("-explicit-copy"))
        self.assertTrue(harness.report["explicit_copy_failures"][0]["clipboard_marker_retained"])
        self.assertNotIn("test-ticket", json.dumps(harness.report))

    def test_windows_failed_copy_uses_one_verified_click_and_safe_observation(self):
        harness, state = self.harness(copied=False)
        original = self.module.wait_for
        def bounded(description, operation, timeout=30):
            return original(description, operation, timeout=min(timeout, 0.16))
        with patch.object(self.module, "wait_for", bounded), patch.object(self.module.sys, "platform", "win32"):
            with self.assertRaisesRegex(AssertionError, "explicit copy"):
                self.module.Acceptance.start_sender(harness)
        self.assertEqual([call.args[2] for call in harness.press.call_args_list], ["send-primary"])
        harness.ui.assert_called_once_with(harness.sender, "click_button", match=harness.match.return_value)
        observation = harness.report["explicit_copy_failures"][0]
        self.assertEqual(observation["mechanism"], "verified-pointer")
        self.assertTrue(observation["action_returned"])
        self.assertTrue(observation["clipboard_marker_retained"])
        self.assertFalse(observation["clipboard_matches"])
        self.assertNotIn("test-ticket", json.dumps(harness.report))


class HistoryNameRegression(unittest.TestCase):
    def test_full_localized_row_name_uses_completed_receiver_and_timestamp(self):
        name = "中文-long-" * 15 + ".bin"
        correct = {"path": name, "role": "receiver", "outcome": "completed", "date": "0"}
        same_name_failed = {**correct, "outcome": "failed", "date": "1"}
        same_name_sent = {**correct, "role": "sender", "date": "2"}
        self.assertEqual(completed_receive_history_label(
            [same_name_failed, same_name_sent, correct], name, "详情", "接收", "已完成"),
            f"详情: {name} · 接收 · 已完成 · 1970-01-01 00:00:00 UTC")
        for entries in ([same_name_failed, same_name_sent], [correct, correct]):
            with self.assertRaisesRegex(AssertionError, "missing or ambiguous"):
                completed_receive_history_label(entries, name, "详情", "接收", "已完成")


class DiagnosticVersionRegression(unittest.TestCase):
    def test_current_lock_version_and_exact_report_field(self):
        root = Path(__file__).resolve().parent.parent
        expected = locked_sendmer_version(root / "Cargo.lock")
        self.assertTrue(sendmer_version_matches(f"client=0.8.0 | sendmer={expected} | last_error=none", expected))

    def test_stale_version_and_unrelated_version_rejected(self):
        self.assertFalse(sendmer_version_matches("client=0.14.1 | sendmer=0.13.0", "0.14.1"))

    def test_missing_version_rejected_even_if_unrelated_text_matches(self):
        self.assertFalse(sendmer_version_matches("client=0.14.1 | last_error=sendmer=0.14.1", "0.14.1"))

    def test_duplicate_and_partial_versions_rejected(self):
        for report in ("sendmer=0.14.1 | sendmer=0.14.1", "sendmer=0.14.10", "sendmer=0.14.1-beta"):
            with self.subTest(report=report):
                self.assertFalse(sendmer_version_matches(report, "0.14.1"))

    def test_lockfile_without_unique_sendmer_version_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            lockfile = Path(directory) / "Cargo.lock"
            for text in (
                '[[package]]\nname = "other"\nversion = "1.0.0"\n',
                '[[package]]\nname = "sendmer"\nversion = "0.13.0"\n[[package]]\nname = "sendmer"\nversion = "0.14.1"\n',
            ):
                lockfile.write_text(text, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "exactly one resolved"):
                    locked_sendmer_version(lockfile)


if __name__ == "__main__":
    unittest.main()
