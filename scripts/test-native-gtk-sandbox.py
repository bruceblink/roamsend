#!/usr/bin/env python3
"""Real GTK icon decoding and file chooser fixture, not RoamSend acceptance.

The fixture exposes only its own temporary test state for assertions. All edits
and selection confirmations are real X11 input events; no app state is injected.
Run through test-native-gtk-sandbox.sh on a private non-root desktop.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import gi

from native_x11 import visible_chooser_windows

gi.require_version("Gtk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gtk, GLib, GdkPixbuf, Gio  # noqa: E402

TITLE = "RoamSend GTK sandbox regression"
PORTAL_TITLE = "RoamSend portal directory regression"


def atomic_json(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    temporary.replace(path)


def fixture(root, kind):
    window = Gtk.Window(title="GTK sandbox fixture parent")
    window.set_default_size(800, 600)
    window.connect("destroy", Gtk.main_quit)
    window.show_all()

    def widgets(widget):
        yield widget
        if isinstance(widget, Gtk.Container):
            for child in widget.get_children():
                yield from widgets(child)

    def open_dialog():
        action = Gtk.FileChooserAction.OPEN if kind == "file" else Gtk.FileChooserAction.SELECT_FOLDER
        chooser = Gtk.FileChooserDialog(title=TITLE, transient_for=window, action=action)
        chooser.add_buttons("Cancel", Gtk.ResponseType.CANCEL,
                            "Open" if kind == "file" else "Select", Gtk.ResponseType.OK)
        chooser.set_modal(True)
        chooser.set_current_folder(str(root))

        def observe():
            if chooser.get_mapped():
                focused = chooser.get_focus()
                entries = [node for node in widgets(chooser)
                           if isinstance(node, Gtk.Entry) and node.get_mapped()
                           and node == focused and node.__gtype__.name == "GtkFileChooserEntry"]
                atomic_json(root / "state.json", {
                    "ready": chooser.get_current_folder() == str(root),
                    "location": entries[0].get_text() if len(entries) == 1 else None,
                })
            return True

        source = GLib.timeout_add(80, observe)
        response = chooser.run()
        GLib.source_remove(source)
        selected = chooser.get_filename()
        chooser.destroy()
        window.present()
        atomic_json(root / "result.json", {"response": int(response), "selected": selected})
        return False

    GLib.timeout_add(150, open_dialog)
    Gtk.main()


def portal_fixture(root, accept_label):
    """Request the real portal with the same relevant options as GPUI.

    In particular, omit current_folder: a native GTK fixture that sets it
    directly cannot exercise the initial Recent-mode failure.
    """
    gi.require_version("GdkX11", "3.0")
    from gi.repository import GdkX11  # noqa: F401 -- registers X11 window methods

    window = Gtk.Window(title="Portal sandbox fixture parent")
    window.set_default_size(800, 600)
    window.connect("destroy", Gtk.main_quit)
    window.show_all()
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    token = "roamsend_portal_directory"
    handle = "/org/freedesktop/portal/desktop/request/" + bus.get_unique_name()[1:].replace(".", "_") + "/" + token

    def response(_conn, _sender, _path, _interface, _signal, parameters):
        code, values = parameters.unpack()
        atomic_json(root / "result.json", {"response": code, "uris": values.get("uris", [])})
        window.present()

    bus.signal_subscribe("org.freedesktop.portal.Desktop", "org.freedesktop.portal.Request",
                         "Response", handle, None, Gio.DBusSignalFlags.NONE, response)

    def ask():
        options = {
            "handle_token": GLib.Variant("s", token),
            "directory": GLib.Variant("b", True),
            "multiple": GLib.Variant("b", False),
            "modal": GLib.Variant("b", True),
            "accept_label": GLib.Variant("s", accept_label),
        }
        xid = window.get_window().get_xid()
        try:
            reply = bus.call_sync("org.freedesktop.portal.Desktop",
                                  "/org/freedesktop/portal/desktop",
                                  "org.freedesktop.portal.FileChooser", "OpenFile",
                                  GLib.Variant("(ssa{sv})", (f"x11:{xid:x}", PORTAL_TITLE, options)),
                                  None, Gio.DBusCallFlags.NONE, 10000, None)
            if reply.unpack() != (handle,):
                raise RuntimeError("Portal returned an unexpected request handle")
        except Exception as error:
            atomic_json(root / "result.json", {"error": type(error).__name__})
            Gtk.main_quit()
        return False

    GLib.timeout_add(250, ask)
    Gtk.main()


def run(*args, check=True):
    result = subprocess.run(args, capture_output=True, text=True, timeout=3, check=check)
    return result.stdout.strip()


def wait_for(operation, description, seconds=5):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        result = operation()
        if result:
            return result
        time.sleep(0.08)
    raise RuntimeError(f"Timed out waiting for {description}")


def state(root):
    path = root / "state.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def terminate(process):
    if process is not None and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=3)
            raise RuntimeError("A fixture process needed forced termination")


def fixture_windows(pid):
    result = subprocess.run(["xdotool", "search", "--all", "--onlyvisible", "--pid",
                             str(pid), "--name", f"^{TITLE}$"], capture_output=True,
                            text=True, timeout=3, check=False)
    windows = result.stdout.split()
    if result.returncode == 1 and not windows and not result.stderr.strip():
        return []
    if result.returncode != 0 or not windows or any(not item.isdecimal() for item in windows):
        raise RuntimeError("Cannot verify native GTK fixture windows")
    return windows


def check_chooser(root, kind):
    target = root / ("fixture-测试.txt" if kind == "file" else "folder-测试")
    if kind == "file":
        target.write_text("GTK fixture\n", encoding="utf-8")
    else:
        target.mkdir()
    child = clipboard = None
    try:
        child = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--fixture",
                                  str(root), kind], stdin=subprocess.DEVNULL)
        def modal():
            if child.poll() is not None:
                raise RuntimeError("GTK fixture exited before displaying its chooser")
            windows = fixture_windows(child.pid)
            if len(windows) > 1:
                raise RuntimeError("Ambiguous fixture modal")
            return windows[0] if windows and state(root).get("ready") else None

        handle = wait_for(modal, "the initialized real GTK chooser")
        if run("xdotool", "getwindowpid", handle) != str(child.pid):
            raise RuntimeError("GTK fixture modal PID changed")
        run("xdotool", "windowactivate", "--sync", handle)

        def verified_foreground():
            if (run("xdotool", "getactivewindow") != handle or
                    run("xdotool", "getwindowpid", handle) != str(child.pid) or
                    run("xdotool", "getwindowname", handle) != TITLE):
                raise RuntimeError("GTK fixture modal identity or foreground changed")

        verified_foreground()
        run("xdotool", "key", "--clearmodifiers", "ctrl+l")
        wait_for(lambda: state(root).get("location") is not None, "the actual GTK location entry")
        clipboard = subprocess.Popen(["xclip", "-selection", "clipboard", "-quiet"],
                                     stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        clipboard.stdin.write(str(target).encode("utf-8"))
        clipboard.stdin.close()
        wait_for(lambda: run("xclip", "-selection", "clipboard", "-o", check=False) == str(target),
                 "the fixture clipboard")
        verified_foreground()
        run("xdotool", "key", "--clearmodifiers", "ctrl+a", "ctrl+v")
        def exact_location():
            value = state(root).get("location")
            return value in (str(target), str(target) + "/") if kind == "directory" else value == str(target)

        wait_for(exact_location, "the complete pasted Unicode location")
        verified_foreground()
        run("xdotool", "key", "--clearmodifiers", "Return")
        result_path = root / "result.json"
        wait_for(result_path.exists, "the actual native chooser response")
        result = json.loads(result_path.read_text(encoding="utf-8"))
        if result.get("response") != int(Gtk.ResponseType.OK) or result.get("selected") != str(target):
            raise RuntimeError("Native GTK selection did not return the exact fixture path")
        def closed():
            if child.poll() is not None:
                raise RuntimeError("GTK fixture exited instead of dismissing the chooser")
            return not fixture_windows(child.pid)
        wait_for(closed, "the actual chooser dismissal")
        return {"kind": kind, "unicode_path_selected": True, "modal_dismissed": True}
    finally:
        try:
            terminate(clipboard)
        finally:
            terminate(child)


def check_portal_directory(root, accept_label):
    """Verify an actual portal response, not just GTK dialog disappearance."""
    target = root / "portal-测试"
    target.mkdir()
    child = clipboard = None
    try:
        child = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--portal-fixture",
                                  str(root), accept_label], stdin=subprocess.DEVNULL)

        def portal_modal():
            if child.poll() is not None:
                raise RuntimeError("Portal fixture exited before displaying its chooser")
            result = subprocess.run(["xdotool", "search", "--onlyvisible", "--name", f"^{PORTAL_TITLE}$"],
                                    capture_output=True, text=True, timeout=3, check=False)
            handles = result.stdout.split()
            if result.returncode == 1 and not handles and not result.stderr.strip():
                return None
            if (result.returncode != 0 or result.stderr.strip() or len(handles) != 1
                    or not handles[0].isdecimal()):
                raise RuntimeError("Portal fixture modal is missing or ambiguous")
            return handles[0]

        handle = wait_for(portal_modal, "the real XDG portal chooser", seconds=12)
        owner = run("xdotool", "getwindowpid", handle)
        if not owner.isdecimal() or Path(os.readlink(f"/proc/{owner}/exe")).name != "xdg-desktop-portal-gtk":
            raise RuntimeError("The fixture chooser is not the GTK portal backend")
        run("xdotool", "windowactivate", "--sync", handle)

        def key(*keys):
            if (run("xdotool", "getactivewindow") != handle or
                    run("xdotool", "getwindowpid", handle) != owner or
                    run("xdotool", "getwindowname", handle) != PORTAL_TITLE):
                raise RuntimeError("Portal fixture modal identity or foreground changed")
            run("xdotool", "key", "--clearmodifiers", *keys)

        # The native-driver path waits for an enabled response through
        # AT-SPI. This separate fixture avoids AT-SPI dependencies and
        # independently proves the exact URI returned by a real portal.
        time.sleep(0.3)
        key("alt+Home")
        time.sleep(0.6)
        key("ctrl+l")
        time.sleep(0.3)
        clipboard = subprocess.Popen(["xclip", "-selection", "clipboard", "-quiet"],
                                     stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        text = str(target) + "/"
        clipboard.stdin.write(text.encode("utf-8"))
        clipboard.stdin.close()
        wait_for(lambda: run("xclip", "-selection", "clipboard", "-o", check=False) == text,
                 "the fixture directory clipboard")
        key("ctrl+a", "ctrl+v")
        time.sleep(0.3)
        key("Return")
        result_path = root / "result.json"
        wait_for(result_path.exists, "the native XDG portal response")
        result = json.loads(result_path.read_text(encoding="utf-8"))
        if result != {"response": 0, "uris": [target.as_uri()]}:
            raise RuntimeError("Portal did not return the exact selected directory URI")
        # The response may arrive while X11 tears down the chooser. Track
        # the original validated owner and handle, not a global title search.
        # Failed/partial enumerations must not count as dismissal.
        def original_dismissed():
            if child.poll() is not None:
                raise RuntimeError("Portal fixture exited before verified dismissal")
            return handle not in visible_chooser_windows(int(owner))

        wait_for(original_dismissed, "dismissal of the original portal chooser")
        return {"kind": "portal_directory", "initial_folder_set": False, "home_navigation": True,
                "custom_accept_label": accept_label, "unicode_path_selected": True,
                "portal_response": 0, "modal_dismissed": True}
    finally:
        try:
            terminate(clipboard)
        finally:
            terminate(child)


def main(output):
    # Read-only verification of the wrapper's real process privileges.
    status = dict(line.split(":", 1) for line in Path("/proc/self/status").read_text().splitlines()
                  if ":" in line)
    caps = {key: status[key].strip() for key in ("CapInh", "CapPrm", "CapEff", "CapAmb")}
    if os.getuid() == 0 or any(int(value, 16) for value in caps.values()) or status["NoNewPrivs"].strip() != "1":
        raise RuntimeError("GTK sandbox fixture is not running with verified reduced privileges")
    report = {"scope": "GTK sandbox/chooser fixture only; not RoamSend native acceptance",
              "status": "failed", "capabilities": caps, "no_new_privileges": True, "cases": []}
    wm = None
    try:
        with tempfile.TemporaryDirectory(prefix="roamsend-gtk-fixture-") as directory:
            root = Path(directory)
            # Trusted SVG fixture also exercises the default Glycin/bubblewrap
            # loader on distributions that use it, without disabling sandboxing.
            svg = root / "icon.svg"
            svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16">'
                           '<rect width="16" height="16" fill="#123456"/></svg>', encoding="utf-8")
            image = GdkPixbuf.Pixbuf.new_from_file(str(svg))
            if (image.get_width(), image.get_height()) != (16, 16):
                raise RuntimeError("SVG was not decoded to its exact dimensions")
            report["svg_decoded"] = {"width": 16, "height": 16}
            wm = subprocess.Popen(["openbox", "--sm-disable"], stdout=subprocess.DEVNULL)
            time.sleep(0.4)
            if wm.poll() is not None:
                raise RuntimeError("Private window manager exited")
            for kind in ("file", "directory"):
                subdir = root / kind
                subdir.mkdir()
                report["cases"].append(check_chooser(subdir, kind))
            for index, label in enumerate(("Save to folder:", "Choose a folder for the diagnostic report")):
                subdir = root / f"portal-{index}"
                subdir.mkdir()
                report["cases"].append(check_portal_directory(subdir, label))
            report["status"] = "passed"
    except BaseException as error:
        report["error"] = str(error)
        raise
    finally:
        try:
            terminate(wm)
        except BaseException as error:
            report.update(status="failed", cleanup_error=str(error))
            raise
        finally:
            output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--fixture":
        fixture(Path(sys.argv[2]), sys.argv[3])
    elif len(sys.argv) == 4 and sys.argv[1] == "--portal-fixture":
        portal_fixture(Path(sys.argv[2]), sys.argv[3])
    elif len(sys.argv) == 2:
        main(Path(sys.argv[1]))
    else:
        raise SystemExit("Usage: test-native-gtk-sandbox.py OUTPUT_JSON")
