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

def run(name, command, timeout=60):
    log = EVIDENCE / (name + ".log")
    try:
        p = subprocess.run([str(x) for x in command], cwd=ROOT,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           text=True, timeout=timeout)
    except subprocess.TimeoutExpired as error:
        partial = error.stdout or b""
        log.write_bytes(partial if isinstance(partial, bytes) else partial.encode())
        raise
    log.write_text(p.stdout, encoding="utf-8")
    if p.returncode:
        raise RuntimeError(f"{name}: exit {p.returncode}: {p.stdout}")
    return p.stdout

def keys(value):
    if isinstance(value, dict):
        if isinstance(value.get("key"), str):
            yield value["key"]
        for item in value.values():
            yield from keys(item)
    elif isinstance(value, list):
        for item in value:
            yield from keys(item)

def read_png(path):
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", path
    assert data[12:16] == b"IHDR", path
    assert struct.unpack(">II", data[16:24]) == (560, 320), path
    return hashlib.sha256(data).hexdigest()

def headless():
    evidence = {}
    for name, args, expected, excluded in (
        ("initial", [], "probe-toggle-off", "probe-toggle-on"),
        ("toggled", ["--script", ROOT / "scripts/toggle.json", "--at", "0.4"],
         "probe-toggle-on", "probe-toggle-off"),
    ):
        snap, tree = EVIDENCE / (name + ".png"), EVIDENCE / (name + ".json")
        snap.unlink(missing_ok=True)
        tree.unlink(missing_ok=True)
        run(name, [BINARY, "--size", "560x320", "--scale", "1",
                   "--snap", snap, "--tree", tree, *args])
        keyset = set(keys(json.loads(tree.read_text(encoding="utf-8"))))
        assert {"probe-toggle", expected} <= keyset and excluded not in keyset, keyset
        evidence[name] = {"png_sha256": read_png(snap),
                          "tree_sha256": hashlib.sha256(tree.read_bytes()).hexdigest()}
    assert evidence["initial"]["png_sha256"] != evidence["toggled"]["png_sha256"]
    (EVIDENCE / "headless-result.json").write_text(json.dumps(evidence, indent=2) + "\n")

def native():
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
