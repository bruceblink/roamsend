# RoamSend Rune R0 capability probe

Status: **in-progress / not accepted**. This is a standalone Cargo workspace for R0 of
[the Rune rebuild plan](../../docs/MAINLINE.md), not a product client. It does not
change the approved prototype, production manifest, old client, sendmer integration,
existing CI, or release workflows. No real file, network, ticket, or user data is used.

## Frozen candidate

- Rune: [anomalyco/rune @ 75744cec4665b9e11516d1a69f31c588cdef3e9a](https://github.com/anomalyco/rune/tree/75744cec4665b9e11516d1a69f31c588cdef3e9a), MIT.
- Rust and Cargo: 1.99.1, as specified by the candidate Rune revision.
- Features: Rune default features for the capability probe, not an approved production feature set.
- Tokio: 1.54.1 with only the `rt` feature; runs on a dedicated worker thread.
- Target: macOS native first; Linux headless and unit checks are supplemental.
- Existing production client remains unchanged. R4 will reproduce the approved prototype;
  the diagnostic probe's appearance is not a proposed product design.

## Boundary under test

A single UI-owned state contains a keyed switch and one terminal worker status.
An isolated Tokio runtime completes one synthetic result, publishes it through a bounded
channel, then calls the Rune waker. The Rune poll hook consumes without blocking, projects
the result once, and stops polling when no work remains. The worker does not access UI
state, and a disconnected channel becomes an explicit terminal failure.

The native smoke mode waits for Rune's native first-frame callback before publishing the
worker completion, then requests graceful shutdown. A timeout or missing/out-of-order
marker fails verification. The separate headless run replays a keyed tap and checks the
before/after tree and PNG hashes; it is not native-window evidence.

## Reproduce (from this directory)

Only the first resolution may use an unlocked command. Review and commit the resulting
Cargo.lock before acceptance. Once tracked, do not regenerate it implicitly.

```sh
cargo generate-lockfile  # only if Cargo.lock is absent
cargo fmt --check
cargo metadata --locked --format-version 1
cargo check --locked --all-targets
cargo test --locked
cargo clippy --locked --all-targets -- -D warnings
cargo build --locked
cargo run --locked       # interactive native window; close normally
python3 scripts/verify.py headless
python3 scripts/verify.py native  # native desktop session required
```

The isolated GitHub Actions workflow uses a clean macOS runner and publishes environment
and toolchain provenance, metadata, feature graph, logs, screenshots, tree files and
headless hash results. If the tracked lock is absent, it only produces a lock candidate
artifact and intentionally fails the gate; no floating resolution can pass R0.

## Acceptance record (2026-12-23)

- Parent design: PR #9 at `a073c577be17219466dcbe7ea9cb049457611735`; not merged.
  Its existing Windows/Linux native workflow is failing. Preserve that gate.
- Local Linux isolated Sprite: Rust and Cargo 1.99.1 available.
- Passed static checks: rustfmt, Python verifier syntax, JSON script parsing.
- Pending/blocked: resolved tracked lock and locked dependency build/test; actual macOS
  clean-checkout verification, headless tap/tree and native first frame/wake/shutdown.
  No R0 runtime acceptance is claimed here.
- The current branch is an isolated candidate stacked on the design branch. Do not merge
  it or start R1 until PR #9 and all R0 exit criteria are satisfied.
- On acceptance, record CI head/tree, OS/SDK, hardware/target, features, elapsed build
  resources, fixture hashes, command outcomes, evidence artifact links and review.
