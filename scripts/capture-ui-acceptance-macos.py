#!/usr/bin/env python3
"""Capture the native macOS window frame and its measured client pixels."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import platform
import signal
import subprocess
import sys
import time

from native_ui_macos import MacOSDriver, sha256, utc_now, wait_for_workspace, window_geometry


def run(*command: str, timeout: float = 15) -> str:
    result = subprocess.run(command, text=True, capture_output=True, timeout=timeout)
    if result.returncode:
        details = (result.stderr or result.stdout).strip()[-4000:]
        raise RuntimeError(f"{Path(command[0]).name} {command[1:]} exited with {result.returncode}: {details}")
    return result.stdout.strip()


def client_pixel_rectangle(geometry: dict, displays: dict, width: int, height: int) -> tuple[float, tuple[int, int, int, int]]:
    """用显示器的实际倍率把客户区从屏幕逻辑点转换为截图像素。"""
    window = geometry["matched_cg_window"]["bounds"]
    client = geometry["client_bounds"]
    containing_displays = [
        entry for entry in displays["displays"]
        if all(entry["bounds"][axis] <= window[axis]
               and window[axis] + window[extent] <= entry["bounds"][axis] + entry["bounds"][extent]
               for axis, extent in (("x", "width"), ("y", "height")))
    ]
    if len(containing_displays) != 1:
        raise RuntimeError("The native frame must be fully inside one active display")
    display_id = containing_displays[0]["id"]
    scales = [screen["backing_scale_factor"] for screen in displays["screens"]
              if screen["display_id"] == display_id]
    if len(scales) != 1 or scales[0] <= 0:
        raise RuntimeError("The active display has no unique backing scale factor")
    scale = scales[0]
    if (width, height) != (window["width"] * scale, window["height"] * scale):
        raise RuntimeError("The screenshot bitmap does not match the measured frame at the display scale")
    rectangle = ((client["x"] - window["x"]) * scale, (client["y"] - window["y"]) * scale,
                 client["width"] * scale, client["height"] * scale)
    x, y, client_width, client_height = rectangle
    if (any(pixel != int(pixel) for pixel in rectangle) or x < 0 or y < 0
            or client_width <= 0 or client_height <= 0 or x + client_width > width or y + client_height > height):
        raise RuntimeError("The measured client bounds do not map to an integral rectangle inside the screenshot")
    return scale, (int(x), int(y), int(client_width), int(client_height))


def capture_workspace(driver, helper, app, output, record, displays):
    """保留完整窗框和无缩放客户区图像，并核验截图期间的窗口边界。"""
    _, before = wait_for_workspace(driver, app, record, activate=True)
    record["geometry"] = before
    if before["status"] != "measured":
        raise RuntimeError(before.get("reason", "The client bounds did not reach the requested size"))
    if not record["last_inspection"]["screen_capture_preflight"]:
        raise RuntimeError("Screen Recording access is unavailable for this capture")
    window = before["matched_cg_window"]
    requested = record["requested_logical_bounds"]
    width, height = requested["width"], requested["height"]
    frame = output / f"workspace-{width}x{height}.png"
    client = output / f"workspace-client-{width}x{height}.png"
    previous, stable = None, 0
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        run("screencapture", "-x", "-o", "-a", "-l", str(window["id"]), str(frame))
        metrics = json.loads(run(str(helper), "image", str(frame)))
        nonblank = metrics["sampled_colors"] >= 16 and metrics["brightness_standard_deviation"] >= 0.01
        signature = metrics["pixel_sha256"]
        stable = stable + 1 if nonblank and previous == signature else 0
        previous = signature if nonblank else None
        if stable >= 2:
            break
        time.sleep(0.35)
    if stable < 2:
        raise RuntimeError("No stable nonblank native macOS frame appeared within 15 seconds")

    tree = driver.request({"op": "tree", "pid": app.pid})
    inspection = driver.request({"op": "probe", "pid": app.pid})
    after = window_geometry(tree, inspection, record["requested_logical_bounds"])
    if (after.get("matched_cg_window") != window
            or after.get("client_bounds") != before["client_bounds"]):
        raise RuntimeError("The window or client bounds changed during screenshot capture")
    scale, rectangle = client_pixel_rectangle(after, displays, metrics["width"], metrics["height"])
    crop = json.loads(run(str(helper), "crop", str(frame), str(client), *map(str, rectangle)))
    if (crop["width"], crop["height"]) != rectangle[2:]:
        raise RuntimeError("The client PNG dimensions do not match the measured pixel rectangle")
    return {
        "file": frame.name, "sha256": sha256(frame), "native_window": window,
        "requested_logical_bounds": record["requested_logical_bounds"],
        "captured_at_utc": utc_now(), "stable_samples": stable + 1, **metrics,
        "client_geometry_verified": True,
        "client": {
            "file": client.name, "sha256": sha256(client), **crop,
            "logical_bounds": after["client_bounds"], "backing_scale_factor": scale,
            "exact_requested_size": (crop["width"], crop["height"]) == (width * scale, height * scale),
            "crop_in_frame_pixels": dict(zip(("x", "y", "width", "height"), rectangle)),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--binary", type=Path)
    parser.add_argument("--prepare-ci-display", action="store_true",
                        help="Temporarily select an advertised usable display mode on the isolated macOS CI runner")
    parser.add_argument("--locale", default="en")
    parser.add_argument("--theme", choices=("dark", "light", "system"), default="dark")
    args = parser.parse_args()
    if sys.platform != "darwin":
        parser.error("This script requires a real macOS desktop")
    if args.prepare_ci_display and (os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_OS") != "macOS"):
        parser.error("Display preparation is restricted to the isolated macOS GitHub Actions runner")
    repo = Path(__file__).resolve().parent.parent
    binary = (args.binary or repo / "target/debug/roamsend").resolve()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    helper = output / "native-macos-inspect"
    report = {
        "status": "failed", "started_at_utc": utc_now(), "platform": platform.platform(),
        "source_revision": run("git", "-C", str(repo), "rev-parse", "HEAD"),
        "source_changes": run("git", "-C", str(repo), "status", "--porcelain").splitlines(),
        "binary_sha256": sha256(binary), "locale": args.locale, "theme": args.theme,
        "scope": "Real macOS launch, stable native frame, measured client pixels, normal quit",
        "limitations": [
            "Frame and client screenshots are both retained; client pixels are cropped without resizing",
            "Requested sizes are logical points; compare only against reference captures at the same viewport and pixel scale",
            "No transfer, native picker, settings interaction, installer, or update workflow is asserted",
        ],
        "screenshots": [], "processes": [],
    }
    app, driver = None, None
    display_preparation_attempted = False
    try:
        compilation = subprocess.run(
            ["swiftc", str(Path(__file__).with_name("native-macos-inspect.swift")), "-o", str(helper)],
            text=True, capture_output=True, timeout=60,
        )
        (output / "native-helper-build.log").write_text(compilation.stdout + compilation.stderr, encoding="utf-8")
        if compilation.returncode:
            raise RuntimeError("The macOS window inspection helper did not compile")
        driver = MacOSDriver(output)
        report["original_display_inventory"] = driver.request({"op": "display_inventory"})
        if args.prepare_ci_display:
            display_preparation_attempted = True
            report["display_preparation"] = driver.request({"op": "ensure_capture_display", "width": 1024, "height": 720})
        report["display_inventory"] = driver.request({"op": "display_inventory"})
        for width, height in ((1024, 720), (760, 560)):
            profile = output / f"profile-{width}x{height}"
            (profile / "config").mkdir(parents=True)
            (profile / "config/locale").write_text(args.locale, encoding="utf-8")
            (profile / "config/theme").write_text(args.theme, encoding="utf-8")
            environment = os.environ.copy()
            environment.update(ALTER_SENDMER_PROFILE_DIR=str(profile), ALTER_SENDMER_WINDOW_SIZE=f"{width}x{height}", GPUI_A11Y_ACTIVE="1", RUST_BACKTRACE="1")
            with (output / f"native-{width}x{height}.log").open("wb") as log:
                app = subprocess.Popen([str(binary)], cwd=repo, env=environment, stdout=log, stderr=subprocess.STDOUT)
            record = {"pid": app.pid, "requested_logical_bounds": {"width": width, "height": height}}
            report["processes"].append(record)
            screenshot = capture_workspace(driver, helper, app, output, record, report["display_inventory"])
            report["screenshots"].append(screenshot)
            requested = driver.request({"op": "close", "pid": app.pid})
            if not requested["normal_quit_requested"]:
                raise RuntimeError("macOS rejected the normal application quit request")
            code = app.wait(timeout=12)
            record["exit_code"] = code
            record["forced"] = False
            if code:
                raise RuntimeError(f"The native application exited with {code}")
            app = None
        # 两种尺寸的实测图都已保留。任何像素尺寸偏差都会使本轮验收失败。
        mismatches = [shot["file"] for shot in report["screenshots"] if not shot["client"]["exact_requested_size"]]
        if mismatches:
            raise RuntimeError(f"Native client dimensions differ from the requested sizes: {', '.join(mismatches)}")
        report["status"] = "passed"
    except BaseException as error:
        report["error"] = f"{type(error).__name__}: {error}"
        report["status"] = "failed"
        print(report["error"], file=sys.stderr, flush=True)
    finally:
        if app is not None and app.poll() is None:
            try:
                result = driver.request({"op": "close", "pid": app.pid})
                if not result["normal_quit_requested"]:
                    raise RuntimeError("macOS rejected normal cleanup quit")
                app.wait(timeout=5)
            except Exception:
                report["forced_cleanup"] = True
                app.terminate()
                try:
                    app.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    app.kill()
                    app.wait(timeout=3)
        if driver is not None:
            if display_preparation_attempted:
                try:
                    restored = driver.request({"op": "restore_capture_display"})
                    report["display_restoration"] = restored
                    if not restored.get("restored"):
                        raise RuntimeError("Original display restoration is unconfirmed")
                except Exception as error:
                    report.update(status="failed", display_restoration_error=str(error))
            try:
                driver.close()
            except Exception as error:
                report.update(status="failed", helper_cleanup_error=str(error))
        report["finished_at_utc"] = utc_now()
        (output / "capture-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "output": str(output)}), flush=True)
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    def interrupted(signum, _frame):
        raise KeyboardInterrupt(f"Native macOS capture interrupted by signal {signum}")
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGINT, interrupted)
    raise SystemExit(main())
