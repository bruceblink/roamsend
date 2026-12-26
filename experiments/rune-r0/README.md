# RoamSend Rune R0 capability probe

Status: **the Progress follow-up passed local checks and bilingual native-window smoke; full R0 acceptance is pending**. This is a standalone
Cargo workspace, not a product client. It does not change the approved prototype, production
manifest, existing client, sendmer integration, or release workflows. A separate workflow checks
this experiment. No real file, network, ticket, or user data is used.

## Frozen candidate

- Rune and Rune Kit Core: [anomalyco/rune @ 080b6271e3f0d3e15b2d7c0a718265217a6a8084](https://github.com/anomalyco/rune/tree/080b6271e3f0d3e15b2d7c0a718265217a6a8084), both resolved from the same canonical Git source and revision.
- Rune Components and contracts: [unpublished 0.1.0 development candidate at bc7a5291bcbfc8a2a7564adae6aaf68c41b417f2](https://github.com/bruceblink/rune-components/tree/bc7a5291bcbfc8a2a7564adae6aaf68c41b417f2). The candidate is pinned from Git and is not a crates.io release or product integration.
- Rust and Cargo: 1.99.1, as specified by the candidate Rune revision.
- Features: the probe explicitly enables native Metal, accessibility, headless snapshots and scripts, PNG output, CPU boot, embedded fonts, and test hooks. This is a capability probe feature set, not an approved production feature set.
- Tokio: 1.54.1 with only the `rt` feature; runs on a dedicated worker thread.
- Target: macOS native first; Linux headless and unit checks are supplemental.
- Existing production client remains unchanged. R4 will reproduce the approved prototype;
  the diagnostic probe's appearance is not a proposed product design.

## Boundary under test

A single UI-owned state contains a keyed switch and one terminal worker status. The
existing Rune `switch` keeps its `Role::Switch` and checked state. Rune Components
`Button` exposes a Button toggle, which has different accessibility semantics.
An isolated Tokio runtime completes one synthetic result, publishes it through a bounded
channel, then calls the Rune waker. The Rune poll hook consumes without blocking, projects
the result once, and stops polling when no work remains. The worker does not access UI
state, and a disconnected channel becomes an explicit terminal failure.

The worker state appears through Rune Components `notice_with_locale` under the stable
`worker-status` key. Pending, complete, and failed states use Info, Success, and Error
tones with the Polite announcement policy. The synthetic notice does not affect transfer
or application state.

Three synthetic local fields use Rune Components `input_with_options`: editable text,
read-only sample text, and disabled sample text. Their stable keys are `probe-editable`,
`probe-readonly`, and `probe-disabled`. The read-only field starts with `fixed local sample`.
The editable field does not represent a ticket and performs no file or network action.
No private clipboard content is used.

The shared Rune Components Progress control uses the stable key `probe-progress`. Its
separate `probe-progress-advance` button changes only local synthetic state through
Unknown → measured 0/100 → measured 37/100 → measured 100/100 awaiting verification →
explicitly Verified → Unknown. The measured 100/100 state remains distinct from Verified.
This button accepts pointer and keyboard activation. It does not call the worker, transfer
files, access a network, read a ticket, or grant authorization. English is the default.
Setting `ROAMSEND_R0_LOCALE=zh-Hans` selects Simplified Chinese for the Progress label,
value, button label, help and language metadata only; the other existing examples keep their
documented English strings. The headless verifier captures each lifecycle state in both
locales at 560 × 360 and checks the accessibility role, name, exact value and numeric range.

The native smoke mode waits for Rune's native first-frame callback before publishing the
worker completion, then requests graceful shutdown. A timeout or missing/out-of-order
marker fails verification. The separate headless run replays a keyed tap and checks the
before/after tree and PNG hashes; it is not native-window evidence.

## License notes

RoamSend's repository declares `AGPL-3.0` and includes its license text. Rune Components
declares `GPL-3.0-or-later`; preserve its license and third-party notices if the candidate
is used in a distributed combined work. GPLv3 Section 13 permits combining GPL-covered
work with work under AGPLv3 and applies its network-interaction conditions to the
combined work. This note does not mark the probe or RoamSend as published.
[GNU GPLv3 Section 13](https://www.gnu.org/licenses/gpl-3.0.html#section13)

## Reproduce (from this directory)

Only the first resolution may use an unlocked command. Review and commit the resulting
Cargo.lock before acceptance. Once tracked, do not regenerate it implicitly.

```sh
cargo fmt --check
cargo metadata --locked --format-version 1
cargo tree --locked -e features
cargo check --locked --all-targets
cargo test --locked
cargo clippy --locked --all-targets -- -D warnings
cargo build --locked
cargo run --locked       # interactive native window; close normally
ROAMSEND_R0_LOCALE=zh-Hans cargo run --locked  # Progress in Simplified Chinese
python3 scripts/verify.py headless
python3 scripts/verify.py native  # native desktop session required
```

The isolated GitHub Actions workflow runs for matching pull requests and pushes to `main`.
It uses a clean macOS runner and publishes environment and toolchain provenance, metadata,
feature graph, logs, screenshots, tree files and headless hash results. If the tracked lock
is absent, it produces a lock candidate artifact and fails the check. A floating dependency
resolution cannot pass R0.

## Verify downloaded CI evidence

Use the raw artifact ZIP (not an extracted or repacked directory). Obtain its digest
from the GitHub artifact API independently, and obtain the actual checkout commit
from the job log. A pull request can build a merge commit rather than its head.
Fetch that Git object into a local repository, then run from this directory:

```sh
python3 scripts/verify_archive.py path/to/evidence.zip \
  --sha256 "$ARTIFACT_SHA256" --checkout "$ACTUAL_CHECKOUT_COMMIT"
```

The command verifies the archive digest, exact Git checkout/tree and four source-file
hashes, and all 14 expected headless PNG/tree pairs against their receipt. The result
only establishes archive integrity and evidence completeness, not native, visual,
operational, or release acceptance. The original workflow conclusion, native logs,
and relevant platform gates must still be checked.

## Acceptance record (2026-12-24)

- The probe is an isolated slice on `main`. It does not include the unrelated PR #9 proposal
  or change the approved product prototype and existing production scope. PR #9 is a design
  reference; PR #10 is historical development provenance, not a dependency of this mainline
  experiment.
- The standalone experiment locks Rune and Rune Kit Core to
  `080b6271e3f0d3e15b2d7c0a718265217a6a8084`, and Rune Components plus contracts to the
  unpublished `0.1.0` Git development candidate `bc7a5291bcbfc8a2a7564adae6aaf68c41b417f2`.
  `evidence/source-graph.txt` records the four exact sources. The production manifest
  remains unchanged.
- The initial candidate `c31c9e8` passed a clean-checkout run on macOS 27.2.1 ARM64 / Apple M5 Pro with Rust and
  Cargo 1.99.1. `cargo fmt --check`, `cargo metadata --locked --format-version 1`,
  `cargo tree --locked -e
  features`, `cargo check --locked --all-targets`, `cargo test --locked` (4 passed),
  `cargo clippy --locked --all-targets -- -D warnings`, and `cargo build --locked` passed.
- `python3 scripts/verify.py headless` passed for the initial and scripted switch states.
  This `c31c9e8` check covered the switch role and checked state, the shared `worker-status`
  key and polite live status, the synthetic worker result, and distinct PNG/tree snapshots.
  Hashes are in `evidence/headless-result.json`.
- `RUNE_GPU_LOG=1 python3 scripts/verify.py native` passed on the same macOS host and
  binary. The Metal-backed native window reported first frame, Tokio projection, quit,
  and shutdown markers exactly once and in order. A real-window accessibility check
  confirmed the `worker-status` notice and the existing switch's off/on interaction.
  `evidence/native.log` SHA-256 is
  `d015af57a756f41c80d2ff4d030a79e40764cdc80b6023987f7ff487099b0da4`.
- The tested binary SHA-256 is
  `c4a90dc09d8b6773c77bde72c1d8d2303474117023525617541366645099a09a`; the lock SHA-256
  is `90b0d16297062e4c9cd5b7f2eed410d13f7ce7cb793d3a43b7365045c9900bd8`.
- After adding the synthetic TextInput examples, the current `main` worktree passed
  `cargo fmt --check`, `cargo check --locked --all-targets`, `cargo test --locked`
  (5 passed), `cargo clippy --locked --all-targets -- -D warnings`, and
  `cargo build --locked`, `python3 scripts/verify.py headless` and
  `RUNE_GPU_LOG=1 python3 scripts/verify.py native`. The headless checks covered editable,
  read-only and disabled field states. Their accessibility names, read-only state, value,
  focus and `set-value` availability were checked. The updated binary SHA-256 is
  `d3565edb7fe6f7a31c3d5c4729abafc8193e8290488ef2d8bf5bcacbeb4aeded`. After source commit,
  repeat this set from a clean checkout.
- The `shared_text_input_preserves_edit_read_only_and_disabled_semantics` test passed as
  part of `cargo test --locked` (5 passed). It sends synthetic Rune IME preedit and commit
  events to the editable field, verifies Unicode text is committed, focuses the read-only
  field and confirms its value stays fixed, and confirms the disabled field cannot take
  focus. This Runtime test does not verify a physical OS input method or screen-reader speech.
- The updated binary's native window reported first frame, Tokio projection, quit and
  shutdown in order. The Metal log SHA-256 remains
  `d015af57a756f41c80d2ff4d030a79e40764cdc80b6023987f7ff487099b0da4`.
- A separate CUA real-window check used the TextInput candidate binary with SHA-256
  `d3565edb7fe6f7a31c3d5c4729abafc8193e8290488ef2d8bf5bcacbeb4aeded`. The macOS
  Simplified Chinese input method showed `ni hao` as preedit while AX Value stayed empty.
  Space committed `你好`. Switching to ABC and typing `abc` produced `你好abc`. On the
  read-only `fixed local sample`, AX `SetValue`, keyboard input and paste attempts kept the
  displayed value. The disabled sample did not receive focus. Toggling the switch preserved
  all three field values and the worker Notice. The interaction log SHA-256 is
  `d160c2a35f45eca883cf92c8c2b4755812fcecd266101b303b8826afc30f76e5`. Rune reported an
  IMK mach-port wake warning during this session. The preedit and commit completed. This
  check covers the observed window and input sequence, not other input methods or screen readers.
- A regression check used a temporary Cargo wrapper that wrote a package-cache lock
  diagnostic to stderr while returning valid metadata JSON on stdout. The verifier parsed
  the JSON, retained the diagnostic in `metadata.log`, and completed headless verification.
- After the same experiment was restored to `main`, the local checks passed again. The
  lock, binary, headless result and Metal log hashes matched the clean-checkout evidence.
- The Progress follow-up uses the existing pinned `progress_with_locale` facade and one
  stable `probe-progress` accessibility key. Its `probe-progress-advance` button changes only
  local synthetic state: Unknown, measured 0/100, measured 37/100, measured 100/100 awaiting
  verification, explicit Verified, then Unknown. The measured-complete and Verified states stay
  distinct. English is the default. `ROAMSEND_R0_LOCALE=zh-Hans` changes only the Progress label,
  value, button label, help and language metadata to Simplified Chinese.
- The final Progress candidate passed `cargo fmt --check`, locked metadata and feature tree,
  `cargo check --locked --all-targets`, `cargo test --locked` (6 passed),
  `cargo clippy --locked --all-targets -- -D warnings`, `cargo build --locked`,
  `python3 -m py_compile scripts/verify.py` and `python3 scripts/verify.py headless`.
  The headless receipt retains the initial switch, TextInput and worker Notice checks, then records
  all six Progress states in both languages. It verifies exact accessibility role, name, value,
  language, numeric range, stable keys and visible text in the 560 × 360 viewport. The regenerated
  `evidence/headless-result.json` SHA-256 is
  `b1527d7cd24f888ba9dccefd2428cc84e2ce2d9d5c41689f3bc2de546fde91fd`.
- A macOS 27.2.1 ARM64 / Apple M5 Pro Metal CUA check used the final binary with SHA-256
  `dbb25998eb9f0c4f9474033b07188256a9050ca7bf026c6525cd7e29fd9b7794`. Separate English and
  Simplified Chinese windows showed the complete Progress value and aligned it with the TextInput
  column. Pointer activation moved Unknown to measured 0/100. Space advanced through measured
  37/100, measured 100/100 awaiting verification, Verified and reset to Unknown. Native
  accessibility reported the localized Progress role, label, value and stable identifier. The
  interaction receipt SHA-256 is
  `ca916ef5530cdf7a617cd14f3e422edb0c7fb8fe610f56e65a065075991cf438`; the English and Chinese
  launch-log hashes are `db48ab3f0af367bc85e1eb157b1043d06617cf7fe3e215e5ef61cd1d0e07c8bf` and
  `82e45a665fdff093ec7137c96f7afeab24a9804a1495941fad18ee09ccbbea16`. The macOS bridge marked
  the Progress value settable; no native `SetValue` action was attempted. The headless Rune tree
  advertises no Progress click, focus or `SetValue` action.
- Separate `ROAMSEND_R0_LOCALE=en` and `ROAMSEND_R0_LOCALE=zh-Hans` runs of
  `python3 scripts/verify.py native` passed in the same candidate. Each Metal log recorded
  exactly one window-ready, Tokio-result, quit and shutdown marker in order. The shared native
  smoke log SHA-256 is
  `d015af57a756f41c80d2ff4d030a79e40764cdc80b6023987f7ff487099b0da4`.
- The local clean-checkout probe passed. R0 remains **open / not accepted overall** until
  the new hosted workflow result and remaining R0 exit conditions are verified. Windows/Linux
  native behavior, mobile targets, real transfers, tickets and profile data were not
  exercised. The Tokio result is synthetic and does not represent production integration.

## R0 worker lifecycle follow-up (candidate, 2026-12-24)

The single synthetic worker now has a non-reused task ID, a one-result bounded
slot, a cancellable first-frame gate, and an owned coordinator. The coordinator
starts and joins the actual worker, then publishes the result and wakes Rune.
The probe calls `rune::orderly_exit()` before starting the app: the pinned Rune
defaults to fast process exit even with `App::try_run`, which would skip the
post-loop join and receipt. The application retains the coordinator handle
across `App::try_run`; accepted
close/quit invalidates the projection and signals cancellation. Rune's
`on_quit_cleanup` token is released after the worker join and final wake, and the
outer application performs a bounded coordinator join outside the UI loop.
The 2-second deadline is set on first shutdown and does not extend on repeat;
timeout reports failure, does not claim recovery, and does not discard the live
handle before process termination. There is no real transfer, persistent
business side effect or shared-runtime migration in this slice.

The existing native verifier now additionally requires a joined receipt after
the normal quit markers. A second `--native-cancel-smoke` run holds the worker's
first-frame gate closed and requests a programmatic quit after the window-ready
callback. It requires shutdown and a reaped Cancelled receipt, with no successful
projection. It is **not** a real OS close-button or pre-first-frame native test.
A Rune headless candidate exercises accepted quit, projection invalidation and
the cleanup token; it is separate from L0.

Evidence on the exact standalone `src/worker.rs` and `src/worker/tests.rs`,
Linux x86_64 Sprite, Rust/Cargo 1.99.1, Tokio 1.54.1 (`rt` only), isolated
temporary Cargo package: 13/13 unit tests passed, strict Clippy passed, 30
additional default-parallel runs passed (403 test executions including the
first final-source run). Earlier Clippy caught deprecated `fetch_update`, fixed
to `try_update`. Formatting and Python syntax checks passed; synthetic native
marker validation passed one positive and four negative cases. Exact source
SHA-256: worker `5e83bc911255da50cd0837f9c958520b2196cd420d239b07f34c3f5df7222e64`,
worker tests `a07f341a3c7fbaae0b1ab2c9029d3cee550f95c9ac054e9ec6be13ddeadb3c4d`.
No change to tracked manifest/lock or production client. The Rune integration
has been source-checked against the current pinned revision but full locked
Rune compilation, headless execution and native execution are NOT_RUN in this
local environment; require current-head hosted evidence before acceptance.
Existing P0 / R0 overall status and gates remain unchanged.

## R0 native window-close and pre-ready lifecycle follow-up (2026-12-26)

This extends the existing worker candidate, not the production application or the
approved mint-green workspace prototype. Frozen dependencies and lock are unchanged.

The native verifier now includes a pre-ready initialization case:
`--native-pre-ready-close-smoke` admits a synthetic worker with its gate held closed
and enqueues the window close from native host initialization before readiness is
reported. It requires actual window-close, shutdown and joined Cancelled receipt,
and rejects successful projection. A late readiness callback is allowed only after
the close has been accepted. The observed native Metal log includes a surface-drawing
message before close and a delayed readiness callback after shutdown; therefore this
is not proof that no native frame was rendered or submitted. The new L1 headless
regression explicitly requests quit before the first runtime frame and verifies
pending projection invalidation, actual worker join and completed cleanup.

An additional optional, authorized local device check
`RUNE_GPU_LOG=1 python3 scripts/verify.py native-system-close`
starts a dedicated pending-worker native window, waits for the first-ready marker,
matches the **exact child PID and single window title** `RoamSend Rune R0`, and invokes
the real macOS window close button through its OS Accessibility `AXCloseButton`
`AXPress` action. It does not issue Rune's programmatic quit, click other windows,
or request additional Accessibility permissions. A missing permission/window,
timeout, unexpected title or process failure rejects the check; any fallback
termination only reclaims the test-owned child and is not graceful-close evidence.
On the tested Mac the actual AX action returned `AX_CLOSE_PRESSED` and the process
exited 0 after window-close, shutdown and `R0_NATIVE_WORKER_REAPED Cancelled`.
This is real native OS close-button action evidence, not physical mouse-coordinate
input or a screen-reader test; hosted job permissions may not support this
optional check.

Actual local candidate checks: macOS 27.2.1 ARM64, Apple M5 Pro Metal,
Rust/Cargo 1.99.1; locked fmt/check/test (21/21)/strict Clippy/build,
Python verifier syntax, headless, normal native and pending programmatic smoke,
pre-ready native close and system AX close all passed. Source hashes:
`src/main.rs` d9c692f6b3468bb414f203d064a500d8b7a17fbfc136fdbc39812e8fe6c05390,
`src/tests.rs` 73539c4159c97f68ac74b9d68be83e1a1aff4df26942695f7ee0439d92bc9545,
`scripts/verify.py` 542d7d0e28f166690dc72f11d9ab0aeaa58af79e6c8951ee66de7c120134e929.
The tested binary SHA-256 was
`809a2b37e86b2515ab784c3ddf995b281527e1526f47fa79f6b5574904035d75`;
headless receipt `b1527d7cd24f888ba9dccefd2428cc84e2ce2d9d5c41689f3bc2de546fde91fd`;
native pre-ready log `a5fb8ed5297b7857f27e24256e6c4cf4c956f24ad1a88ecb4d636eb0ed68ad70`;
native system-close log `912964dec2c0f41e27b0ca4fb961f7774e6996915ac35e0be4b10759434906f8`;
AX action log `9ac664bee9574a5b5fc56d8f5eeb2db6d94a2613c7f3d18b17c68dab3125c99b`;
test log `cd8fba480bf651161cfbc07291259e9bff6c8e5476f01c6c4e9c5f24ad2dcacb`.
This evidence is for synthetic worker cancellation and join, not a real file
transfer, network operation, persistence, complete process-tree termination,
or physical pre-first-frame user close. R0 remains open pending exact-head
hosted Rune and product CI (including existing Linux/Windows native blockers)
and remaining platform/physical pre-frame evidence.
