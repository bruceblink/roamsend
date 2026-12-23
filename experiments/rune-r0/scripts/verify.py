#!/usr/bin/env python3
"""Fail closed on missing probe evidence; never classify headless as native."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"
BINARY = ROOT / "target" / "debug" / "roamsend-rune-r0"

RUNE_URL = "https://github.com/anomalyco/rune.git"
RUNE_REV = "080b6271e3f0d3e15b2d7c0a718265217a6a8084"
COMPONENTS_URL = "https://github.com/bruceblink/rune-components.git"
COMPONENTS_REV = "bc7a5291bcbfc8a2a7564adae6aaf68c41b417f2"

def run(name, command, timeout=60, separate_stderr=False):
    log = EVIDENCE / (name + ".log")
    try:
        p = subprocess.run([str(x) for x in command], cwd=ROOT,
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
    assert struct.unpack(">II", data[16:24]) == (560, 320), path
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
        run(name, [BINARY, "--size", "560x320", "--scale", "1",
                   "--snap", snap, "--tree", tree, *args])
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
                          "text_inputs": text_inputs}
    assert evidence["initial"]["png_sha256"] != evidence["toggled"]["png_sha256"]
    (EVIDENCE / "headless-result.json").write_text(json.dumps(evidence, indent=2) + "\n")

def native():
    verify_locked_sources()
    output = run("native", [BINARY, "--native-smoke"], timeout=60)
    markers = ["R0_NATIVE_WINDOW_READY", "R0_NATIVE_TOKIO_PROJECTED",
               "R0_NATIVE_QUIT", "R0_NATIVE_SHUTDOWN"]
    lines = output.splitlines()
    assert all(lines.count(marker) == 1 for marker in markers), output
    assert [lines.index(marker) for marker in markers] == sorted(lines.index(marker) for marker in markers), output

if __name__ == "__main__":
    EVIDENCE.mkdir(exist_ok=True)
    if sys.argv[1:] == ["headless"]:
        headless()
    elif sys.argv[1:] == ["native"]:
        native()
    else:
        raise SystemExit("usage: verify.py headless|native")
