"""Regression tests for native lifecycle marker evidence; no native claim."""
import unittest
from verify import verify_native_markers


READY = "R0_NATIVE_WINDOW_READY"
PROJECTED = "R0_NATIVE_TOKIO_PROJECTED"
QUIT = "R0_NATIVE_QUIT"
CANCEL_QUIT = "R0_NATIVE_CANCEL_QUIT"
PRE_READY = "R0_NATIVE_PRE_READY_CLOSE_REQUEST"
CLOSE = "R0_NATIVE_WINDOW_CLOSE"
SHUTDOWN = "R0_NATIVE_SHUTDOWN"
REAP_COMPLETE = "R0_NATIVE_WORKER_REAPED Complete(42)"
REAP_CANCELLED = "R0_NATIVE_WORKER_REAPED Cancelled"
REAP_FAILED = "R0_NATIVE_WORKER_REAPED Failed"

VALID = {
    "normal": [READY, PROJECTED, QUIT, SHUTDOWN, REAP_COMPLETE],
    "cancel": [READY, CANCEL_QUIT, SHUTDOWN, REAP_CANCELLED],
    "system-close": [READY, CLOSE, SHUTDOWN, REAP_CANCELLED],
    "pre-ready-close": [PRE_READY, CLOSE, SHUTDOWN, REAP_CANCELLED],
}


def log(markers):
    return "\n".join(["Metal diagnostic", *markers, "other host diagnostic"])


class NativeMarkerTests(unittest.TestCase):
    def test_all_four_valid_modes_accept_unrelated_diagnostics(self):
        for mode, markers in VALID.items():
            with self.subTest(mode=mode):
                verify_native_markers(log(markers), mode)

    def test_pre_ready_optional_ready_after_accepted_close_before_receipt(self):
        original = VALID["pre-ready-close"]
        for position in (2, 3):
            markers = original[:position] + [READY] + original[position:]
            with self.subTest(position=position):
                verify_native_markers(log(markers), "pre-ready-close")

    def test_pre_ready_early_or_after_receipt_ready_is_rejected(self):
        original = VALID["pre-ready-close"]
        for position in (0, 1, 4):
            markers = original[:position] + [READY] + original[position:]
            with self.subTest(position=position), self.assertRaises(RuntimeError):
                verify_native_markers(log(markers), "pre-ready-close")

    def test_pre_ready_duplicate_ready_is_rejected(self):
        original = VALID["pre-ready-close"]
        markers = original[:2] + [READY, READY] + original[2:]
        with self.assertRaises(RuntimeError):
            verify_native_markers(log(markers), "pre-ready-close")

    def test_missing_or_duplicate_required_markers_rejected(self):
        for mode, markers in VALID.items():
            for index, marker in enumerate(markers):
                for candidate in (markers[:index] + markers[index + 1:],
                                  markers + [marker]):
                    with self.subTest(mode=mode, marker=marker), self.assertRaises(RuntimeError):
                        verify_native_markers(log(candidate), mode)

    def test_contradictory_or_unknown_markers_rejected(self):
        for mode, markers in VALID.items():
            for extra in (READY, PROJECTED, QUIT, CANCEL_QUIT, PRE_READY,
                          CLOSE, SHUTDOWN, REAP_COMPLETE, REAP_CANCELLED,
                          REAP_FAILED, "R0_NATIVE_UNKNOWN"):
                # One extra native marker may never be accepted. The sole exception
                # is readiness inserted between close acceptance and the final receipt,
                # covered by a dedicated positive case above.
                with self.subTest(mode=mode, extra=extra), self.assertRaises(RuntimeError):
                    verify_native_markers(log(markers + [extra]), mode)

    def test_adjacent_required_marker_swaps_rejected(self):
        for mode, markers in VALID.items():
            for index in range(len(markers) - 1):
                candidate = list(markers)
                candidate[index], candidate[index + 1] = candidate[index + 1], candidate[index]
                with self.subTest(mode=mode, index=index), self.assertRaises(RuntimeError):
                    verify_native_markers(log(candidate), mode)

    def test_wrong_mode_rejected(self):
        for expected in VALID:
            for actual_mode, markers in VALID.items():
                if expected != actual_mode:
                    with self.subTest(expected=expected, actual=actual_mode), self.assertRaises(RuntimeError):
                        verify_native_markers(log(markers), expected)


if __name__ == "__main__":
    unittest.main()
