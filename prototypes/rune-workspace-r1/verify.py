"""Reproducible browser-only design-reference checks; no real transfer/native claims."""
from __future__ import annotations

import hashlib
import itertools
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
STATES = ("idle", "selected", "waiting", "transferring", "verifying",
          "verified", "failed", "conflict", "cancelled")
SIZES = ((1024, 720), (760, 560), (390, 844))
SCREENS = (
    ("desktop-send-idle-zh-light", "zh-Hans", "light", "send", "idle", "workspace", SIZES[0]),
    ("desktop-send-waiting-en-light", "en", "light", "send", "waiting", "workspace", SIZES[0]),
    ("desktop-send-transferring-zh-dark", "zh-Hans", "dark", "send", "transferring", "workspace", SIZES[0]),
    ("desktop-receive-verifying-en-dark", "en", "dark", "receive", "verifying", "workspace", SIZES[0]),
    ("desktop-receive-verified-zh-light", "zh-Hans", "light", "receive", "verified", "workspace", SIZES[0]),
    ("desktop-receive-conflict-en-light", "en", "light", "receive", "conflict", "workspace", SIZES[0]),
    ("compact-send-transferring-en-light", "en", "light", "send", "transferring", "workspace", SIZES[1]),
    ("mobile-receive-idle-zh-light", "zh-Hans", "light", "receive", "idle", "workspace", SIZES[2]),
    ("mobile-send-transferring-zh-dark", "zh-Hans", "dark", "send", "transferring", "workspace", SIZES[2]),
    ("mobile-receive-verified-en-dark", "en", "dark", "receive", "verified", "workspace", SIZES[2]),
    ("desktop-activity-zh-light", "zh-Hans", "light", "receive", "verified", "activity", SIZES[0]),
    ("desktop-settings-en-dark", "en", "dark", "send", "idle", "settings", SIZES[0]),
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    evidence = ROOT / "evidence"
    evidence.mkdir(exist_ok=True)
    receipt = {"design_reference_only": True, "native_rune": False,
               "real_transfer": False, "network_requests": 0,
               "source_sha256": digest(ROOT / "index.html"),
               "matrix": [], "screenshots": [], "behavior": []}
    errors = []
    external = []
    with sync_playwright() as pw:
        executable = os.environ.get("CHROMIUM_PATH")
        browser = pw.chromium.launch(executable_path=executable, headless=True,
                                     args=["--disable-dev-shm-usage", "--disable-gpu"])
        receipt["browser_version"] = browser.version
        page = browser.new_page(viewport={"width": 1024, "height": 720},
                                device_scale_factor=1)
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda request: external.append(request.url)
                if request.url.startswith(("http:", "https:")) else None)
        page.route("http://**/*", lambda route: route.abort())
        page.route("https://**/*", lambda route: route.abort())

        def load(lang="zh-Hans", theme="light", mode="send", state="idle",
                 view="workspace", size=SIZES[0]):
            page.set_viewport_size({"width": size[0], "height": size[1]})
            page.goto((ROOT / "index.html").as_uri()
                      + f"?lang={lang}&theme={theme}&mode={mode}&state={state}&view={view}")
            assert page.locator("#heading").is_visible()
            assert page.locator("html").get_attribute("lang") == lang
            assert page.locator('meta[name=color-scheme]').get_attribute("content") == theme
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert page.get_by_role("main").count() == 1
            assert page.get_by_role("heading", level=1).count() == 1

        for size, lang, theme, mode, state in itertools.product(
                SIZES, ("zh-Hans", "en"), ("light", "dark"),
                ("send", "receive"), STATES):
            load(lang, theme, mode, state, size=size)
            primary = page.locator("#page button.primary")
            assert primary.count() <= 1, (size, lang, theme, mode, state, "primary")
            progress = page.locator("progress")
            if state == "waiting":
                assert progress.count() == 1 and progress.get_attribute("value") is None
            if state in ("transferring", "verifying", "verified"):
                assert progress.count() == 1
                assert progress.get_attribute("value") == ("92" if state == "transferring" else "248")
                assert progress.get_attribute("class") == ("verified" if state == "verified" else "")
            if state in ("idle", "selected", "failed", "conflict", "cancelled"):
                assert progress.count() == 0
            if state in ("waiting", "transferring", "verifying"):
                other = "receive" if mode == "send" else "send"
                assert page.locator(f'[data-action="mode-{other}"]').is_disabled()
                assert page.locator("#previewStep").is_visible()
            else:
                assert not page.locator("#previewStep").is_visible()
            if state == "conflict":
                assert page.locator("#page").inner_text().find(
                    "未执行覆盖" if lang == "zh-Hans" else "No overwrite") >= 0
                assert not page.locator("#page button").filter(
                    has_text="重试" if lang == "zh-Hans" else "Retry").count()
            if mode == "receive" and state == "idle":
                assert page.locator("#ticketInput").get_attribute("type") in (None, "text")
                assert page.locator('label[for="ticketInput"]').is_visible()
                assert primary.is_disabled()
            # A visible product CTA may scroll naturally; confirm no horizontal overflow.
            if primary.count():
                primary.scroll_into_view_if_needed()
                box = primary.bounding_box()
                assert box and box["x"] >= -1 and box["x"] + box["width"] <= size[0] + 1
            receipt["matrix"].append({"viewport": list(size), "locale": lang,
                                      "theme": theme, "mode": mode, "state": state})

        load()
        page.get_by_role("button", name="选择示例文件").press("Enter")
        assert page.get_by_text("已准备", exact=True).count()
        page.get_by_role("button", name="开始共享（演示）").click()
        assert page.get_by_text("等待连接", exact=True).count()
        page.get_by_role("button", name="复制示例票据").click()
        assert page.locator("#page").get_by_text("已演示复制交互；未访问真实剪贴板。").is_visible()
        page.get_by_role("button", name="保存示例票据").click()
        assert page.locator("#page").get_by_text("已演示保存交互；未写入真实文件。").is_visible()
        page.locator("#previewStep").click()
        assert page.locator("progress").get_attribute("value") == "92"
        page.get_by_role("button", name="活动", exact=True).click()
        assert page.get_by_text("传输中", exact=True).count()
        page.get_by_role("button", name="传输", exact=True).first.click()
        assert page.locator("progress").get_attribute("value") == "92"
        page.locator("#previewStep").click()
        assert page.locator("progress").get_attribute("value") == "248"
        assert not page.locator("progress").get_attribute("class")
        assert page.locator("#page").get_by_text("等待验证", exact=True).count()
        page.locator("#previewStep").click()
        assert page.locator("progress").get_attribute("class") == "verified"
        page.get_by_role("button", name="查看示例结果").click()
        assert page.get_by_text("已验证", exact=True).count()
        receipt["behavior"].append("keyboard selection, waiting, simulated copy/save, navigation preserves progress, measured completion distinct from Verified, activity outcome")

        load(lang="en",mode="receive",size=SIZES[2])
        submit = page.get_by_role("button", name="Start receiving (demo)")
        assert submit.is_disabled()
        page.get_by_label("Transfer ticket").fill("not-a-demo")
        submit.click()
        assert page.get_by_role("alert").inner_text() == "Only ROAM-DEMO-TICKET is accepted in this prototype."
        page.get_by_role("button", name="Use sample ticket").click()
        page.get_by_role("button", name="Start receiving (demo)").click()
        page.get_by_role("button", name="Stop transfer").click()
        assert page.get_by_text("Cancelled", exact=True).count()
        assert not page.locator("progress").count()
        page.get_by_role("button", name="Activity", exact=True).click()
        assert page.get_by_text("Cancelled", exact=True).count()
        receipt["behavior"].append("receive empty blocked, invalid synthetic ticket rejected, explicit sample acceptance, cancellation not Verified")
        page.get_by_role("button", name="Settings", exact=True).click()
        page.get_by_label("Color scheme").select_option("dark")
        assert page.evaluate("getComputedStyle(document.documentElement).colorScheme") == "dark"
        page.get_by_label("Color scheme").select_option("system")
        assert page.locator('meta[name=color-scheme]').get_attribute("content") == "light dark"
        page.get_by_label("Language").select_option("zh")
        assert page.locator("html").get_attribute("lang") == "zh-Hans"
        page.get_by_label("预览状态").select_option("conflict")
        assert page.get_by_text("目标冲突", exact=True).count()
        receipt["behavior"].append("settings theme light/dark/system and language, conflict fixture exposed via design controls")

        for name, lang, theme, mode, state, view, size in SCREENS:
            load(lang,theme,mode,state,view,size)
            path = evidence / f"{name}.png"
            page.screenshot(path=str(path), animations="disabled")
            receipt["screenshots"].append({"file":path.name,"sha256":digest(path),
                                           "viewport":list(size),"locale":lang,
                                           "theme":theme,"mode":mode,"state":state,"view":view})
        browser.close()
    assert not errors, errors
    assert not external, external
    receipt["network_requests"] = len(external)
    receipt["console_page_errors"] = len(errors)
    receipt["matrix_count"] = len(receipt["matrix"])
    (evidence / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2)+"\n")
    print(f"PASS: {len(receipt['matrix'])} state/viewport/locale/theme cases, "
          f"{len(receipt['behavior'])} scripted workflows, "
          f"{len(receipt['screenshots'])} native-resolution browser screenshots; no external requests")


if __name__ == "__main__":
    main()
