"""Validate the design tokens and state semantics against the real Rust contracts.

Pass an exact clean checkout of rune-components at the documented SHA. The
temporary harness imports only rune-component-contracts. It never builds Rune
or changes either product's lockfile.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
COMPONENTS_SHA = "76f03286c2d715700f2954274367765aee7808b2"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("components_checkout", type=Path)
    parser.add_argument("--toolchain", default="1.99.1")
    args = parser.parse_args()
    source = args.components_checkout.resolve()
    sha = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
    assert sha == COMPONENTS_SHA
    assert not subprocess.check_output(["git", "-C", str(source), "status", "--porcelain"], text=True).strip()
    palette = {name: (light, dark) for name, light, dark in
               re.findall(r"--([a-z-]+):light-dark\((#[0-9a-f]+),(#[0-9a-f]+)\)",
                          (ROOT / "index.html").read_text())}

    def color(key, index):
        value = palette[key][index][1:]
        if len(value) == 3:
            value = "".join(c * 2 for c in value)
        return "["+",".join(str(int(value[i:i+2], 16)) for i in (0,2,4))+"]"

    code = ["use rune_component_contracts::*;", "fn main() {"]
    for index in (0, 1):
        c = lambda key: color(key,index)
        code.append(f"""
        let theme = SemanticTheme {{
            base: ThemeSpec {{ dark: {str(bool(index)).lower()}, canvas: {c("canvas")}, accent: {c("accent-bg")},
                button_height: 44., control_radius: 8. }},
            palette: SemanticPalette {{ surface: {c("surface")}, text: {c("ink")}, muted: {c("secondary")},
                border: {c("control-border")}, focus: {c("focus")}, on_accent: {c("accent-ink")},
                success: {c("green")}, warning: {c("warning")}, danger: {c("red")} }},
            offline: {c("subtle")}, field_height: 44., text_size: 14., focus_width: 3.,
            progress_height: 8.,
        }};
        theme.validate().expect("actual SemanticTheme validation");
        println!("{{}} palette validated", if theme.base.dark {{ "dark" }} else {{ "light" }});
        """)
    code.append("""
        let mib = 1024 * 1024;
        let partial = ProgressState::measured(92*mib,248*mib).unwrap();
        assert_eq!(partial.message().unwrap(), ProgressMessage::Percent(37));
        let full = ProgressState::measured(248*mib,248*mib).unwrap();
        assert_eq!(full.message().unwrap(), ProgressMessage::AwaitingVerification);
        assert!(!full.is_verified());
        assert_eq!(ProgressState::Verified.message().unwrap(), ProgressMessage::Verified);
        assert_eq!(ProgressState::Unknown.fraction().unwrap(), None);
        assert!(!ButtonState::new(true).with_busy(true).accepts_activation());
        assert!(!ButtonState::new(false).accepts_activation());
        assert!(InputState::new(EditMode::Editable).with_validation(true, true).invalid);
        assert!(!InputState::new(EditMode::Disabled).focusable());
        assert!(matches!(NoticeState::new(NoticeTone::Error,NoticeAnnouncement::Polite).tone,NoticeTone::Error));
        println!("Progress, Button, TextInput and Notice semantic contracts validated");
    }
    """)
    with tempfile.TemporaryDirectory(prefix="roamsend-r1-contracts-") as tmp:
        path = Path(tmp)
        (path/"src").mkdir()
        (path/"Cargo.toml").write_text(
            '[package]\nname="roamsend-r1-design-contract-check"\nversion="0.1.0"\nedition="2024"\n'
            '[dependencies]\nrune-component-contracts={path='+json.dumps(str(source/"crates/contracts"))+'}\n')
        (path/"src/main.rs").write_text("\n".join(code))
        command = ["cargo", "+"+args.toolchain, "run", "--offline", "--quiet"]
        result = subprocess.check_output(command, cwd=path, text=True)
        version = subprocess.check_output(["rustc","+"+args.toolchain,"--version"], text=True).strip()
    receipt = {"component_commit": sha, "toolchain": version,
               "design_source_sha256": hashlib.sha256((ROOT/"index.html").read_bytes()).hexdigest(),
               "contract_only": True, "native_rune": False, "result": result.splitlines()}
    (ROOT/"evidence/contracts.json").write_text(json.dumps(receipt, indent=2)+"\n")
    print(result, end="")


if __name__ == "__main__":
    main()
