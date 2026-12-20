<div align="center">

<img src="assets/alter-sendme-mark.svg" width="96" alt="RoamSend logo">

# RoamSend

Open-source, encrypted peer-to-peer file sharing across devices.

[![CI](https://github.com/bruceblink/roamsend/actions/workflows/ci.yml/badge.svg)](https://github.com/bruceblink/roamsend/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/bruceblink/roamsend)](https://github.com/bruceblink/roamsend/releases/latest)
[![License](https://img.shields.io/github/license/bruceblink/roamsend)](LICENSE)

</div>

RoamSend, formerly AlterSendmer, sends files and folders between devices without an account or cloud
storage. It connects peers directly when possible and can relay encrypted traffic when needed.

**Pronounced ROHM-send** (`/ˈroʊmˌsɛnd/` in American English). *Roam* rhymes with *home* and means
to move freely. *Send* means to pass something to another person or device. The name reflects the
idea of sending files between nearby devices or across networks.

**Roam** 意为“自由移动”，**Send** 意为“发送”。RoamSend 表达的是在附近设备之间或跨网络发送文件。

Send and receive controls share the native workspace with live transfer status. The app has dedicated
views for Activity and Settings and supports light, dark, and system themes. The desktop workspace
follows the approved prototype style. [Design prototype](prototypes/native-transfer-workspace/)

![The RoamSend transfer workspace in dark mode on macOS](assets/screenshots/workspace-macos-dark.png)

*macOS development build in Simplified Chinese, captured at 1024 × 720 logical points and 2× scale
(2048 × 1440 pixels).*

## Send and receive

1. Select a file or folder with the system picker or drag it into the workspace.
2. Start sharing, then copy or save the transfer ticket. Share it through a trusted channel.
3. On the receiving device, paste or import the ticket, choose a destination, and start receiving.

The desktop client shows progress, speed, file counts, completion details, and transfer history. You
can stop either side and retry recoverable failures. The receive cache reuses verified data while the
sender and ticket are still available. Settings cover relay fallback, upload limits, ticket copying,
and 21 bundled languages. Diagnostics and signed app updates are available from the desktop client.

## Downloads and platforms

The desktop release `v0.8.0` uses AlterSendmer package names. The screenshot above shows the NSH
workspace developed after that release. [GitHub Releases](https://github.com/bruceblink/roamsend/releases/latest)

| Platform | Architectures | Downloads |
| --- | --- | --- |
| Windows | x64, ARM64 | Installer (`.exe`) and portable ZIP |
| macOS | Apple Silicon | Disk image (`.dmg`) |
| Linux | amd64, ARM64 | AppImage and DEB |

RoamSend is designed for computers and phones. The current repository still builds the NSH/GPUI
desktop client; the published downloads above are desktop-only. [Rune](https://github.com/anomalyco/rune)
is the chosen long-term UI framework for macOS, Windows, Linux, iOS and Android. The migration is
planned, not shipped; mobile apps have not yet passed native acceptance.

## Project direction

RoamSend uses the sendmer library for encrypted transport, integrity checks, and transfer
recovery. [sendmer](https://github.com/bruceblink/sendmer)

The project is a long-term personal project without a fixed delivery deadline. The Rune rebuild will
preserve the sendmer protocol and recovery contracts, separate application logic from UI, validate
mobile file authorization early, and retire NSH/GPUI after equivalent native behavior is verified.
The [mainline design and R0–R14 development plan](docs/MAINLINE.md)
is the authoritative development sequence. The existing [approved UI prototype](prototypes/native-transfer-workspace/)
remains the visual and interaction reference for the Rune implementation on desktop and mobile widths.
The migration changes the framework, not the approved design. Platform and real transfer behavior
exceptions require documented review; the prototype files remain unchanged.

The development plan includes nearby device discovery and receive confirmation inspired by
LocalSend, and short invitation codes for remote transfers inspired by croc.
[Development plan](docs/MAINLINE.md) · [LocalSend](https://github.com/localsend/localsend) · [croc](https://github.com/schollz/croc)

## Development

- Stable Rust with Cargo. The project declares `edition = "2024"`.
- Native GPUI build prerequisites for the target platform
- `cargo-packager` 0.11.8 when producing native packages

```powershell
cargo fmt --all -- --check
cargo check --workspace --all-targets --locked
cargo clippy --workspace --all-targets --all-features --locked -- -D warnings
cargo test --workspace --all-features --locked
cargo run
```

The current NSH baseline uses the published `gpui-kit` 0.11.0 crate with the `gpui-fast` backend and embeds the
NSH 0.7.2 native workspace surface. It consumes the
published [`sendmer`](https://crates.io/crates/sendmer) `0.13.0` crate through its opaque
`SendHandle` lifecycle API and versioned event envelope, so a clean checkout does not depend on a
sibling directory or Git revision.
The `manifest` and `persistent-recovery` features are enabled explicitly because the desktop client
uses TM1 manifests and persistent receive-cache recovery.
The optional upload limit is entered in MiB/s and converted to sendmer's shared payload bytes/s limit;
`Unlimited` remains the default and the desktop client does not implement a separate limiter.
The receive cache is also implemented by sendmer rather than the desktop client. It is enabled by
default with a seven-day TTL; preferences can disable it or select a 1-, 7-, or 30-day TTL for new
entries. Cleanup removes only expired, inactive entries with a recognized cache schema, preserving
active, unknown, and unexpired data. This recovery path does not promise permanent cross-device
resume and is not evidence of kernel-level packet-loss or latency fault injection.

The weak-network acceptance runbook is [docs/weak-network-acceptance.md](docs/weak-network-acceptance.md).
It uses sendmer's cache and retry behavior, records recovery state and final SHA-256, and applies
Linux `tc netem` profiles on a dedicated test interface.

## Packaging

```powershell
cargo install cargo-packager --version 0.11.8 --locked
cargo packager --release --formats nsis --out-dir dist/windows-x86_64
.\scripts\package-portable.ps1 -SkipBuild
```

Use `--formats appimage,deb` on Linux and `--formats app,dmg` on macOS. macOS builds apply and verify
an ad hoc signature on the full application bundle. Gatekeeper may still block an internet download
until the build is signed with Developer ID and notarized.

Release package filenames use `AlterSendmer-<version>-<platform>-<arch>`, for example
`AlterSendmer-0.8.0-macos-arm64.dmg`. Release tags build and sign all three operating-system packages,
generate `latest.json`, `SHA256SUMS`, an SPDX SBOM, Sigstore bundles, and a GitHub provenance
attestation, then publish the complete asset groups. The release workflow builds target packages
only for a pushed `v*` release tag. The minisign private key is stored only in
GitHub Actions secrets.

## Documentation

- [Mainline Design and Development Plan](docs/MAINLINE.md)
- [Migration from the Tauri client](docs/MIGRATION.md)

The repeatable Windows visual check is `scripts/capture-ui-acceptance.ps1`. It finds NSH controls by
semantic names, captures the workspace, receive input, history and settings at 1024x720 and 760x560,
and captures the language menu. Run it against a test instance with the matching UI locale:

```powershell
.\scripts\capture-ui-acceptance.ps1 -ProcessId <process-id> -LocaleCode en
# Clipboard, keyboard focus and ticket-boundary checks; use an empty test instance:
.\scripts\capture-ui-acceptance.ps1 -ProcessId <process-id> -LocaleCode en -ExerciseInput
```

CI starts the Windows test instance with `scripts/test-windows-native-ui.ps1` in an STA PowerShell
process. The Linux rendering check uses a temporary profile, Xvfb and Vulkan llvmpipe:

```sh
cargo build --locked --bin roamsend
bash scripts/capture-ui-acceptance-linux.sh /tmp/alter-sendmer-native
```

The Linux check captures the real workspace at both supported sizes in Simplified Chinese and the
dark theme. It verifies window dimensions and stable, nonblank pixels; it does not exercise input or
transfers. Both CI checks upload screenshots, logs and source/environment metadata as
`native-ui-Windows` and `native-ui-Linux` artifacts. A failed capture is not an acceptance pass.

Workspace tests also mount the real NSH Rust component tree and dispatch host/input events. These
component tests cover UI behavior and approximate layout; they do not certify native rendering,
file pickers, operating-system clipboard integration, input methods, or high DPI. Native acceptance
results are recorded separately in [the mainline plan](docs/MAINLINE.md).

### Native desktop workflows

The functional runner starts two real application processes with independent profiles. It operates
Windows UI Automation or Linux AT-SPI, uses the native file dialogs and clipboard, and verifies
received files against the fixture's frozen SHA-256 inventory. Its report records each case,
process exit, cleanup result, and the workflows that were not exercised.
The extended cases protect an existing conflicting destination, check a real new connection at
zero progress, verify New Transfer, and exercise 16,384/16,385-byte UTF-8 input with a non-BMP
character. Linux's explicitly recorded empty-input probe temporarily edits and undoes the input;
it is separate from ordinary value reads and runs only after checking the reset's other effects.

```powershell
cargo build --locked --bin roamsend
python scripts/test-desktop-native.py <fresh-evidence-directory>
```

```sh
bash scripts/test-desktop-native-linux.sh /tmp/alter-sendmer-functional
```

The Linux wrapper requires Xvfb, an X11 window manager, the AT-SPI Python bindings, xclip,
ImageMagick, a D-Bus session, the GTK desktop portal, and Mesa's software Vulkan driver. The CI
workflow installs these dependencies. macOS has a separate real-window capture command:

```sh
python3 scripts/capture-ui-acceptance-macos.py /tmp/alter-sendmer-macos
```

The macOS capture saves both the full window and a client-area image cropped without resampling.
The report records the accessibility bounds, display scale, and actual pixel dimensions.
Use the client-area image for prototype comparisons at the same size and scale.

`ALTER_SENDMER_PROFILE_DIR` selects an absolute, isolated profile directory. Theme, locale,
preferences, history, recovery metadata, cache, and the default download directory are all rooted
there. Without this variable, the application uses its normal operating-system directories.
`ALTER_SENDMER_WINDOW_SIZE=WIDTHxHEIGHT` is accepted only with an isolated profile, with width
760–3840 and height 560–2160. These options do not replace the native UI or the transfer adapter.

### Prototype screenshot comparison

The authoritative visual reference is the unchanged
[`prototypes/native-transfer-workspace/`](prototypes/native-transfer-workspace/) directory.
[`design-qa.md`](design-qa.md) records the comparison scope, evidence, and unresolved differences.
Capture the reference with Playwright/Chromium, and capture native pages through the real desktop:

```sh
python3 scripts/capture-prototype-reference.py --output /tmp/alter-sendmer-reference
bash scripts/test-desktop-native-linux.sh /tmp/alter-sendmer-pages target/debug/roamsend --capture-pages
python3 scripts/compare-ui-screenshots.py <reference.png> <native.png> \
  --output <comparison-directory> --state-note '<page, locale, theme and content state>'
```

For a Retina capture, pass `--device-scale-factor 2` to the reference script.
`reference-index.json` records the logical viewport and the measured PNG dimensions.

On Windows, use `python scripts/capture-native-pages.py <fresh-evidence-directory>` for native
page captures. The comparison refuses unequal pixel dimensions and never resizes or masks images.
It produces a side-by-side image, a 50% overlay, an amplified difference image, and raw pixel
metrics. Pixel metrics describe differences; they do not automatically establish acceptance.
The prototype's demonstration transfers remain design data. Real desktop captures use actual
application state, and production behavior differences are recorded explicitly.

CI also runs `scripts/capture-visual-evidence.py <native-evidence-directory>` on Windows and Linux.
It captures the unchanged prototype on the same runner, verifies the reference source hashes and
18 static page/theme/size combinations and four functional comparisons (760 × 560 saved settings footer and 1024 × 720 short-ticket rejection, each in both themes), and pairs them with the clean checkout's native images. Browser
dependencies use an isolated temporary runtime outside the uploaded evidence. A
`captured_and_compared` result means all image pairs exist; visual acceptance still requires review.

## Privacy and License

Transfer history contains metadata only and never file contents. RoamSend is licensed under
[AGPL-3.0](LICENSE). See the [privacy policy](PRIVACY.md) for the local data and network services used
by the native application.

Support development through [GitHub Sponsors](https://github.com/sponsors/bruceblink) or
[Buy Me a Coffee](https://buymeacoffee.com/bruceblink).
