#!/usr/bin/env python3
"""Fail closed on missing probe evidence; never classify headless as native."""
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"
BINARY = ROOT / "target" / "debug" / "roamsend-rune-r0"

RUNE_URL = "https://github.com/anomalyco/rune.git"
RUNE_REV = "080b6271e3f0d3e15b2d7c0a718265217a6a8084"
COMPONENTS_URL = "https://github.com/bruceblink/rune-components.git"
COMPONENTS_REV = "bc7a5291bcbfc8a2a7564adae6aaf68c41b417f2"

def run(name, command, timeout=60, separate_stderr=False, extra_env=None):
    log = EVIDENCE / (name + ".log")
    try:
        environment = os.environ.copy()
        if extra_env:
            for key, value in extra_env.items():
                if value is None:
                    environment.pop(key, None)
                else:
                    environment[key] = value
        p = subprocess.run([str(x) for x in command], cwd=ROOT, env=environment,
                           stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE if separate_stderr else subprocess.STDOUT,
                           text=True, timeout=timeout)
    except subprocess.TimeoutExpired as error:
        partial = "".join(
            part.decode(errors="replace") if isinstance(part, bytes) else part
            for part in (error.stdout, error.stderr)
            if part
        )
        log.write_text(partial, encoding="utf-8")
        raise
    diagnostics = "".join(part for part in (p.stdout, p.stderr) if part)
    log.write_text(diagnostics, encoding="utf-8")
    if p.returncode:
        raise RuntimeError(f"{name}: exit {p.returncode}: {diagnostics}")
    return p.stdout

def nodes(value):
    if isinstance(value, dict):
        if isinstance(value.get("key"), str):
            yield value
        for item in value.values():
            yield from nodes(item)
    elif isinstance(value, list):
        for item in value:
            yield from nodes(item)

def verify_locked_sources():
    output = run(
        "metadata",
        ["cargo", "metadata", "--locked", "--format-version", "1"],
        separate_stderr=True,
    )
    packages = json.loads(output)["packages"]
    expected = {
        "rune": f"git+{RUNE_URL}?rev={RUNE_REV}#{RUNE_REV}",
        "rune-kit-core": f"git+{RUNE_URL}?rev={RUNE_REV}#{RUNE_REV}",
        "rune-components": f"git+{COMPONENTS_URL}?rev={COMPONENTS_REV}#{COMPONENTS_REV}",
        "rune-component-contracts": f"git+{COMPONENTS_URL}?rev={COMPONENTS_REV}#{COMPONENTS_REV}",
    }
    for name, source in expected.items():
        matches = [p for p in packages if p["name"] == name]
        assert len(matches) == 1, f"{name}: expected one locked package, got {len(matches)}"
        assert matches[0]["source"] == source, (name, matches[0]["source"], source)
    allowed = set(expected.values())
    unexpected = {p["source"] for p in packages
                  if (p["source"] or "").startswith("git+") and p["source"] not in allowed}
    assert not unexpected, f"unexpected Git package sources: {sorted(unexpected)}"
    (EVIDENCE / "source-graph.txt").write_text(
        "\n".join(f"{name} {source}" for name, source in expected.items()) + "\n",
        encoding="utf-8",
    )

def read_png(path):
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", path
    assert data[12:16] == b"IHDR", path
    assert struct.unpack(">II", data[16:24]) == (560, 360), path
    return hashlib.sha256(data).hexdigest()

def verify_text_inputs(snapshot):
    accessibility = list(nodes(snapshot.get("accessibility", {})))
    samples = (
        ("probe-editable", "Sample editable text", set(), {"set-value"}),
        ("probe-readonly", "Read-only sample text", {"read-only"}, set()),
        ("probe-disabled", "Disabled sample text", {"disabled", "read-only"}, set()),
    )
    result = {}
    for key, label, expected_states, expected_actions in samples:
        container = next((node for node in accessibility if node.get("key") == key), None)
        assert container is not None, f"missing accessibility container {key}"
        editor = next((node for node in nodes(container) if node.get("role") == "text-input"), None)
        assert editor is not None, f"missing text input under {key}"
        assert editor.get("name") == label, (key, editor.get("name"), label)
        states = set(editor.get("states", []))
        actions = set(editor.get("actions", []))
        assert expected_states <= states, (key, states)
        assert expected_actions <= actions, (key, actions)
        assert not ("set-value" in actions and states & {"disabled", "read-only"}), (key, editor)
        if key == "probe-readonly":
            assert editor.get("value") == "fixed local sample", editor
            assert "focus" in actions, editor
        if key == "probe-disabled":
            assert "focus" not in actions, editor
        result[key] = {
            "name": editor.get("name"),
            "states": sorted(states),
            "set_value": "set-value" in actions,
        }
    return result

def verify_progress(snapshot, locale, expected_state, expected_value, expected_fraction):
    elements = snapshot.get("elements", [])
    progress_element = next(
        (node for node in elements if node.get("key") == "probe-progress"), None
    )
    assert progress_element is not None, "missing visible shared Progress element"
    assert progress_element.get("role") == "progressbar", progress_element
    accessible = list(nodes(snapshot.get("accessibility", {})))
    progress = next(
        (node for node in accessible if node.get("key") == "probe-progress"), None
    )
    assert progress is not None, "missing Progress accessibility node"
    expected_label = "Synthetic progress" if locale == "en" else "合成进度"
    expected_button = "Advance progress" if locale == "en" else "切换进度"
    expected_help = (
        "Advance only the local synthetic progress example."
        if locale == "en" else "仅切换本地合成进度示例。"
    )
    expected_language = "en" if locale == "en" else "zh-Hans"
    assert progress.get("role") == "progress-indicator", progress
    assert progress.get("name") == expected_label, progress
    assert progress.get("value") == expected_value, progress
    assert progress.get("language") == expected_language, progress
    assert not {"click", "focus", "set-value"} & set(progress.get("actions", [])), progress
    if expected_fraction is None:
        assert "range" not in progress, progress
    else:
        value_range = progress.get("range")
        assert isinstance(value_range, list) and len(value_range) >= 3, progress
        assert math.isclose(value_range[0], expected_fraction, abs_tol=1e-9), progress
        assert value_range[1:3] == [0.0, 1.0], progress

    button = next(
        (node for node in accessible if node.get("key") == "probe-progress-advance"), None
    )
    assert button is not None, "missing progress advance accessibility control"
    assert button.get("role") == "button", button
    assert button.get("name") == expected_button, button
    assert button.get("description") == expected_help, button
    assert button.get("language") == expected_language, button
    assert {"click", "focus"} <= set(button.get("actions", [])), button

    fixture = next(
        (node for node in elements if node.get("key") == "probe-progress-fixture"), None
    )
    assert fixture is not None, "missing stable progress fixture row"
    visible_value = any(
        node.get("text") == expected_value
        and str(node.get("path", "")).startswith(progress_element.get("path", "") + "/")
        for node in elements
    )
    assert visible_value, (expected_value, progress_element)

    for node in elements:
        rect = node.get("rect")
        if isinstance(rect, list) and len(rect) == 4:
            x, y, width, height = rect
            assert x >= 0 and y >= 0 and x + width <= 560 and y + height <= 360, node
    for node in (fixture, progress_element):
        bounds = node.get("bounds") or node.get("rect")
        assert isinstance(bounds, list) and len(bounds) == 4, node
        x, y, width, height = bounds
        assert x >= 0 and y >= 0 and x + width <= 560 and y + height <= 360, node
        assert x >= 16 and x + width <= 544, node

    return {
        "locale": locale,
        "state": expected_state,
        "name": progress["name"],
        "value": progress["value"],
        "range": progress.get("range"),
        "button": button["name"],
    }

def headless():
    verify_locked_sources()
    evidence = {}
    for name, args, expected, inactive in (
        ("initial", [], "probe-toggle-off", "probe-toggle-on"),
        ("toggled", ["--script", ROOT / "scripts/toggle.json", "--at", "0.4"],
         "probe-toggle-on", "probe-toggle-off"),
    ):
        snap, tree = EVIDENCE / (name + ".png"), EVIDENCE / (name + ".json")
        snap.unlink(missing_ok=True)
        tree.unlink(missing_ok=True)
        run(name, [BINARY, "--size", "560x360", "--scale", "1",
                   "--snap", snap, "--tree", tree, *args],
            extra_env={"ROAMSEND_R0_LOCALE": None})
        snapshot = json.loads(tree.read_text(encoding="utf-8"))
        tree_nodes = list(snapshot.get("elements", []))
        keyset = {node["key"] for node in tree_nodes if isinstance(node.get("key"), str)}
        assert {"probe-toggle", expected} <= keyset, keyset
        toggle = next(node for node in tree_nodes if node.get("key") == "probe-toggle")
        assert toggle.get("role") == "switch", toggle
        accessible_toggle = next(
            node for node in nodes(snapshot.get("accessibility", {}))
            if node.get("key") == "probe-toggle"
        )
        assert accessible_toggle.get("role") == "switch", accessible_toggle
        assert ("checked" in accessible_toggle.get("states", [])) == (name == "toggled"), accessible_toggle
        text_inputs = verify_text_inputs(snapshot)
        progress = verify_progress(snapshot, "en", "unknown", "Waiting", None)
        state_nodes = [node for node in tree_nodes
                       if node.get("key") in {expected, inactive}]
        active_keys = {node["key"] for node in state_nodes if not node.get("inert", False)}
        assert active_keys == {expected}, state_nodes
        layout_statuses = [node for node in tree_nodes if node.get("key") == "worker-status"]
        accessible_statuses = [
            node for node in nodes(snapshot.get("accessibility", {}))
            if node.get("key") == "worker-status"
        ]
        assert len(layout_statuses) == 1, layout_statuses
        assert len(accessible_statuses) == 1, accessible_statuses
        status = layout_statuses[0]
        accessible_status = accessible_statuses[0]
        assert status.get("role") == "status", status
        assert status.get("label") in {
            "Tokio result pending",
            "Tokio result complete (42)",
        }, status
        assert accessible_status.get("role") == "status", accessible_status
        assert accessible_status.get("name") == status["label"], accessible_status
        assert "live-polite" in accessible_status.get("states", []), accessible_status
        evidence[name] = {"png_sha256": read_png(snap),
                          "tree_sha256": hashlib.sha256(tree.read_bytes()).hexdigest(),
                          "worker_notice_label": status["label"],
                          "text_inputs": text_inputs,
                          "progress": progress}
    assert evidence["initial"]["png_sha256"] != evidence["toggled"]["png_sha256"]

    progress_stages = [
        ("unknown", "Waiting", "等待进度", None),
        ("measured_zero", "0 / 100", "0 / 100", 0.0),
        ("measured_partial", "37 / 100", "37 / 100", 0.37),
        ("awaiting_verification", "Awaiting verification", "等待验证", 1.0),
        ("verified", "Verified", "已验证", 1.0),
        ("reset_unknown", "Waiting", "等待进度", None),
    ]
    cycle_evidence = {}
    for locale, env in (("en", {}), ("zh-Hans", {"ROAMSEND_R0_LOCALE": "zh-Hans"})):
        snapshots = []
        for index, (state, english, chinese, fraction) in enumerate(progress_stages):
            key = f"{locale}-{state}"
            snap, tree = EVIDENCE / f"progress-{key}.png", EVIDENCE / f"progress-{key}.json"
            snap.unlink(missing_ok=True)
            tree.unlink(missing_ok=True)
            args = [] if index == 0 else [
                "--script", ROOT / "scripts/progress-cycle.json",
                "--at", f"{0.25 + (index - 1) * 0.24:.2f}",
            ]
            run(key, [BINARY, "--size", "560x360", "--scale", "1",
                      "--snap", snap, "--tree", tree, *args],
                extra_env=env or {"ROAMSEND_R0_LOCALE": None})
            snapshot = json.loads(tree.read_text(encoding="utf-8"))
            expected_value = english if locale == "en" else chinese
            progress = verify_progress(snapshot, locale, state, expected_value, fraction)
            snapshots.append({
                **progress,
                "png_sha256": read_png(snap),
                "tree_sha256": hashlib.sha256(tree.read_bytes()).hexdigest(),
            })
        cycle_evidence[locale] = snapshots
    evidence["progress_cycles"] = cycle_evidence
    (EVIDENCE / "headless-result.json").write_text(json.dumps(evidence, indent=2) + "\n")

def verify_native_markers(output, markers, excluded=()):
    lines = output.splitlines()
    assert all(lines.count(marker) == 1 for marker in markers), output
    assert [lines.index(marker) for marker in markers] == sorted(lines.index(marker) for marker in markers), output
    assert all(marker not in lines for marker in excluded), output

def native():
    verify_locked_sources()
    output = run("native", [BINARY, "--native-smoke"], timeout=60)
    verify_native_markers(output, [
        "R0_NATIVE_WINDOW_READY", "R0_NATIVE_TOKIO_PROJECTED",
        "R0_NATIVE_QUIT", "R0_NATIVE_SHUTDOWN", "R0_NATIVE_WORKER_REAPED Complete(42)",
    ])
    cancelled = run("native-cancel", [BINARY, "--native-cancel-smoke"], timeout=60)
    verify_native_markers(cancelled, [
        "R0_NATIVE_WINDOW_READY", "R0_NATIVE_CANCEL_QUIT", "R0_NATIVE_SHUTDOWN",
        "R0_NATIVE_WORKER_REAPED Cancelled",
    ], ["R0_NATIVE_TOKIO_PROJECTED", "R0_NATIVE_WORKER_REAPED Complete(42)"])
    early = run("native-pre-ready-close", [BINARY, "--native-pre-ready-close-smoke"], timeout=60)
    verify_native_markers(early, [
        "R0_NATIVE_PRE_READY_CLOSE_REQUEST", "R0_NATIVE_WINDOW_CLOSE",
        "R0_NATIVE_SHUTDOWN", "R0_NATIVE_WORKER_REAPED Cancelled",
    ], ["R0_NATIVE_TOKIO_PROJECTED", "R0_NATIVE_WORKER_REAPED Complete(42)"])
    lines = early.splitlines()
    # A backend may still deliver its readiness callback after close. That is
    # not proof that no frame was submitted. The accepted close must precede it.
    if "R0_NATIVE_WINDOW_READY" in lines:
        assert lines.count("R0_NATIVE_WINDOW_READY") == 1, early
        assert lines.index("R0_NATIVE_WINDOW_CLOSE") < lines.index("R0_NATIVE_WINDOW_READY"), early


SYSTEM_CLOSE_SCRIPT = """
on run argv
    set targetPID to item 1 of argv as integer
    tell application "System Events"
        set processMatches to every application process whose unix id is targetPID
        if (count of processMatches) is not 1 then error "Target process missing or ambiguous"
        set targetProcess to item 1 of processMatches
        tell targetProcess
            if (count of windows) is not 1 then error "Target window missing or ambiguous"
            set targetWindow to window 1
            if name of targetWindow is not "RoamSend Rune R0" then error "Unexpected target window"
            set closeControl to value of attribute "AXCloseButton" of targetWindow
            if not (exists closeControl) then error "No AXCloseButton"
            perform action "AXPress" of closeControl
        end tell
    end tell
    return "AX_CLOSE_PRESSED"
end run
"""


def native_system_close():
    """Optional, authorized macOS device check. Never clicks another window."""
    verify_locked_sources()
    if sys.platform != "darwin":
        raise RuntimeError("system close check requires a macOS desktop")
    log = EVIDENCE / "native-system-close.log"
    action_log = EVIDENCE / "native-system-close-action.log"
    action_log.unlink(missing_ok=True)
    with log.open("w", encoding="utf-8") as output:
        p = subprocess.Popen(
            [str(BINARY), "--native-system-close-smoke"],
            cwd=ROOT, stdout=output, stderr=subprocess.STDOUT,
        )
        try:
            deadline = time.monotonic() + 15
            while "R0_NATIVE_WINDOW_READY" not in log.read_text():
                if p.poll() is not None or time.monotonic() >= deadline:
                    raise RuntimeError("native window did not become ready")
                time.sleep(0.05)
            action = subprocess.run(
                ["osascript", "-e", SYSTEM_CLOSE_SCRIPT, str(p.pid)],
                capture_output=True, text=True, timeout=10, check=False,
            )
            action_log.write_text(action.stdout + action.stderr)
            assert action.returncode == 0 and action.stdout.strip() == "AX_CLOSE_PRESSED", (
                "System close button not verified; check local Accessibility permissions"
            )
            assert p.wait(timeout=5) == 0, "Native process did not exit cleanly"
        finally:
            if p.poll() is None:
                # Reclaim only this probe's child on timeout/failure. This
                # fallback is never evidence of graceful closure.
                p.terminate()
                try:
                    p.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()
    verify_native_markers(log.read_text(), [
        "R0_NATIVE_WINDOW_READY", "R0_NATIVE_WINDOW_CLOSE",
        "R0_NATIVE_SHUTDOWN", "R0_NATIVE_WORKER_REAPED Cancelled",
    ], ["R0_NATIVE_TOKIO_PROJECTED", "R0_NATIVE_WORKER_REAPED Complete(42)",
        "R0_NATIVE_CANCEL_QUIT", "R0_NATIVE_PRE_READY_CLOSE_REQUEST"])


if __name__ == "__main__":
    EVIDENCE.mkdir(exist_ok=True)
    if sys.argv[1:] == ["headless"]:
        headless()
    elif sys.argv[1:] == ["native"]:
        native()
    elif sys.argv[1:] == ["native-system-close"]:
        native_system_close()
    else:
        raise SystemExit("usage: verify.py headless|native|native-system-close")
