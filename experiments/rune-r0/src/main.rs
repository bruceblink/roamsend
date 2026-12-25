#![forbid(unsafe_code)]

mod progress_fixture;
mod worker;

use rune::{App, AppSpec, Cx, El, TextEdit, Tx, col, el, text};
use std::{
    rc::Rc,
    sync::atomic::{AtomicBool, Ordering},
    time::{Duration, Instant},
};

static NATIVE_SMOKE: AtomicBool = AtomicBool::new(false);
static NATIVE_READY: AtomicBool = AtomicBool::new(false);
static NATIVE_CANCEL: AtomicBool = AtomicBool::new(false);
static NATIVE_MANUAL_CLOSE: AtomicBool = AtomicBool::new(false);
static NATIVE_PRE_READY_CLOSE: AtomicBool = AtomicBool::new(false);

#[derive(Debug, Default, PartialEq, Eq)]
enum WorkerStatus {
    #[default]
    Pending,
    Complete(u64),
    Cancelled,
    Failed,
}

struct State {
    toggled: bool,
    progress_locale: rune_components::Locale,
    worker: WorkerStatus,
    editable: TextEdit,
    read_only: TextEdit,
    disabled: TextEdit,
    progress: progress_fixture::Stage,
    supervisor: Rc<worker::Supervisor>,
    closing: bool,
    completion: Option<worker::Client>,
    quit_after: Option<Instant>,
}

impl Default for State {
    fn default() -> Self {
        let progress_locale = match std::env::var("ROAMSEND_R0_LOCALE").as_deref() {
            Ok("zh-Hans") => rune_components::Locale::ZhHans,
            _ => rune_components::Locale::En,
        };
        Self::with_progress_locale(progress_locale)
    }
}

impl State {
    fn with_progress_locale(progress_locale: rune_components::Locale) -> Self {
        Self {
            toggled: false,
            progress_locale,
            worker: WorkerStatus::Pending,
            editable: TextEdit::default(),
            read_only: TextEdit::new("fixed local sample"),
            disabled: TextEdit::new("unavailable local sample"),
            progress: progress_fixture::Stage::default(),
            supervisor: Rc::new(worker::Supervisor::default()),
            closing: false,
            completion: None,
            quit_after: None,
        }
    }
}

fn setup(state: &mut State, wake: rune::Waker) {
    if state.closing || state.completion.is_some() {
        return;
    }
    if !NATIVE_SMOKE.load(Ordering::Acquire) {
        state.supervisor.ready();
    }
    match state.supervisor.start(move || wake()) {
        Ok(client) => state.completion = Some(client),
        Err(error) => {
            eprintln!("R0 worker startup failed: {error}");
            state.worker = WorkerStatus::Failed;
        }
    }
}

fn close_scope(state: &mut State) {
    if state.closing {
        return;
    }
    state.closing = true;
    state.quit_after = None;
    // Invalidate UI projection before signalling cancellation; never join on the UI thread.
    drop(state.completion.take());
    if state.worker == WorkerStatus::Pending {
        state.worker = WorkerStatus::Cancelled;
    }
    state.supervisor.cancel();
}

fn editable_text(state: &mut State) -> &mut TextEdit {
    &mut state.editable
}

fn read_only_text(state: &mut State) -> &mut TextEdit {
    &mut state.read_only
}

fn disabled_text(state: &mut State) -> &mut TextEdit {
    &mut state.disabled
}

fn probe_switch(state: &State) -> El {
    let theme = rune::tok::theme(true);
    el().key("probe-toggle")
        .role("switch")
        .label("Probe toggle")
        .checked(state.toggled)
        .focusable(true)
        .size(160.0, 40.0)
        .radius(8.0)
        .center()
        .fill(theme.control_off)
        .child(
            text(if state.toggled {
                "Toggle: on"
            } else {
                "Toggle: off"
            })
            .color(theme.text),
        )
        .on_press(|state: &mut State| state.toggled = !state.toggled)
}

fn drain_completion(state: &mut State) -> bool {
    if state.closing {
        return false;
    }
    let Some(result) = state.completion.as_mut().and_then(worker::Client::drain) else {
        return false;
    };
    state.worker = match result {
        worker::Terminal::Complete(value) => WorkerStatus::Complete(value),
        worker::Terminal::Cancelled => WorkerStatus::Cancelled,
        worker::Terminal::Failed => WorkerStatus::Failed,
    };
    drop(state.completion.take());
    true
}

fn poll(state: &mut State, _: f64, tx: &mut Tx) -> bool {
    if state.closing {
        return false;
    }
    let changed = drain_completion(state);
    if NATIVE_MANUAL_CLOSE.load(Ordering::Acquire) || NATIVE_PRE_READY_CLOSE.load(Ordering::Acquire)
    {
        // Never request a quit from this poll hook. The external system close
        // button or native-created hook owns the close request.
        return changed;
    }
    if NATIVE_CANCEL.load(Ordering::Acquire) {
        // Keep the first-frame gate closed; the native loop drives a real quit while pending.
        if NATIVE_READY.load(Ordering::Acquire) {
            println!("R0_NATIVE_CANCEL_QUIT");
            tx.quit();
        } else {
            tx.wake_after(Duration::from_millis(10));
        }
        return changed;
    }
    if NATIVE_SMOKE.load(Ordering::Acquire) {
        if changed && state.worker == WorkerStatus::Complete(42) {
            println!("R0_NATIVE_TOKIO_PROJECTED");
            state.quit_after = Some(Instant::now() + Duration::from_millis(250));
        }
        if let Some(deadline) = state.quit_after {
            if NATIVE_READY.load(Ordering::Acquire) && Instant::now() >= deadline {
                println!("R0_NATIVE_QUIT");
                tx.quit();
            } else {
                tx.wake_after(Duration::from_millis(50));
            }
        }
    }
    changed
}

fn view(state: &State, _: &mut Cx<State>) -> El {
    let theme = rune::tok::theme(true);
    let kit = rune_components::kit(rune_component_contracts::roam_theme(true));
    let (notice_tone, notice_message) = match state.worker {
        WorkerStatus::Pending => (rune_components::NoticeTone::Info, "Tokio result pending"),
        WorkerStatus::Complete(42) => (
            rune_components::NoticeTone::Success,
            "Tokio result complete (42)",
        ),
        WorkerStatus::Cancelled => (rune_components::NoticeTone::Info, "Tokio worker cancelled"),
        WorkerStatus::Complete(_) | WorkerStatus::Failed => {
            (rune_components::NoticeTone::Error, "Tokio worker failed")
        }
    };
    let status = rune_components::notice_with_locale(
        "worker-status",
        notice_message,
        rune_components::NoticeState::new(notice_tone, rune_components::NoticeAnnouncement::Polite),
        rune_components::Locale::En,
        &kit,
    )
    .expect("synthetic R0 worker status has a nonblank key and message");
    let editable = rune_components::input_with_options(
        "probe-editable",
        "Sample editable text",
        &state.editable,
        rune_component_contracts::InputState::new(rune_component_contracts::EditMode::Editable),
        rune_components::InputOptions {
            placeholder: "Synthetic text only",
            description: Some("Editable local sample. No ticket or network request."),
        },
        &kit,
        editable_text,
    );
    let read_only = rune_components::input_with_options(
        "probe-readonly",
        "Read-only sample text",
        &state.read_only,
        rune_component_contracts::InputState::new(rune_component_contracts::EditMode::ReadOnly),
        rune_components::InputOptions {
            placeholder: "Read-only local sample",
            description: Some("This example cannot be edited."),
        },
        &kit,
        read_only_text,
    );
    let disabled = rune_components::input_with_options(
        "probe-disabled",
        "Disabled sample text",
        &state.disabled,
        rune_component_contracts::InputState::new(rune_component_contracts::EditMode::Disabled),
        rune_components::InputOptions {
            placeholder: "Disabled local sample",
            description: Some("This example is not available for input."),
        },
        &kit,
        disabled_text,
    );
    let (progress_label, advance_label, advance_help) =
        progress_fixture::labels(state.progress_locale);
    let progress = rune_components::progress_with_locale(
        "probe-progress",
        progress_label,
        state.progress.state(),
        state.progress_locale,
        &kit,
    )
    .expect("synthetic progress lifecycle has valid states");
    let advance = rune_components::button_with_presentation(
        "probe-progress-advance",
        advance_label,
        rune_components::ButtonState::new(true),
        rune_components::ButtonPresentation {
            size: rune_components::ControlSize::Small,
            help: Some(advance_help),
            ..Default::default()
        },
        &kit,
        |state: &mut State| state.progress = state.progress.next(),
    )
    .lang(state.progress_locale.tag());
    let progress = rune::col()
        .key("probe-progress-fixture")
        .w(280.0)
        .max_w_full()
        .items_center()
        .gap(8.0)
        .child(advance)
        .child(progress);
    col()
        .w_full()
        .h_full()
        .center()
        .gap(8.0)
        .fill(theme.bg)
        .child(text("RoamSend / Rune R0 capability probe").color(theme.text))
        .child(probe_switch(state))
        .child(editable)
        .child(read_only)
        .child(disabled)
        .child(progress)
        .child(
            el().key(if state.toggled {
                "probe-toggle-on"
            } else {
                "probe-toggle-off"
            })
            .child(text(if state.toggled { "On" } else { "Off" }).color(theme.text)),
        )
        .child(status)
}

fn main() {
    // Rune defaults to fast process exit, even for try_run. This probe owns
    // a coordinator that must be joined and checked after the event loop returns.
    rune::orderly_exit();
    let cancel_smoke = std::env::args().any(|arg| arg == "--native-cancel-smoke");
    let manual_close = std::env::args().any(|arg| arg == "--native-system-close-smoke");
    let pre_ready_close = std::env::args().any(|arg| arg == "--native-pre-ready-close-smoke");
    let complete_smoke = std::env::args().any(|arg| arg == "--native-smoke");
    if [cancel_smoke, manual_close, pre_ready_close, complete_smoke]
        .into_iter()
        .filter(|enabled| *enabled)
        .count()
        > 1
    {
        eprintln!("R0 native smoke modes are mutually exclusive");
        std::process::exit(2);
    }
    NATIVE_CANCEL.store(cancel_smoke, Ordering::Release);
    NATIVE_MANUAL_CLOSE.store(manual_close, Ordering::Release);
    NATIVE_PRE_READY_CLOSE.store(pre_ready_close, Ordering::Release);
    NATIVE_SMOKE.store(
        cancel_smoke || manual_close || pre_ready_close || complete_smoke,
        Ordering::Release,
    );
    let supervisor = Rc::new(worker::Supervisor::default());
    let setup_owner = supervisor.clone();
    let ready_owner = supervisor.clone();
    let app = App::new(AppSpec {
        setup: Some(setup),
        poll: Some(poll),
        ..AppSpec::new("RoamSend Rune R0", (560.0, 360.0), State::default, view)
    })
    .chrome(rune::Chrome {
        full_size_content: false,
        ..rune::Chrome::DEFAULT
    })
    .on_ready(move |_| {
        if NATIVE_SMOKE.load(Ordering::Acquire) {
            NATIVE_READY.store(true, Ordering::Release);
            println!("R0_NATIVE_WINDOW_READY");
            if !NATIVE_CANCEL.load(Ordering::Acquire)
                && !NATIVE_MANUAL_CLOSE.load(Ordering::Acquire)
                && !NATIVE_PRE_READY_CLOSE.load(Ordering::Acquire)
            {
                ready_owner.ready();
            }
        }
    })
    .on_close(|state, _| {
        if NATIVE_MANUAL_CLOSE.load(Ordering::Acquire)
            || NATIVE_PRE_READY_CLOSE.load(Ordering::Acquire)
        {
            println!("R0_NATIVE_WINDOW_CLOSE");
        }
        close_scope(state);
    })
    .on_quit(|state, _| {
        close_scope(state);
        if NATIVE_SMOKE.load(Ordering::Acquire) {
            println!("R0_NATIVE_SHUTDOWN");
        }
    })
    .on_quit_cleanup(worker::EXIT_BUDGET, |state, token, _| {
        state.supervisor.after_worker_joined(move || token.finish());
    });
    // A native host initialization callback runs before its first ready
    // callback. Admit a synthetic worker and enqueue the close request here.
    // Marker verification must distinguish the request from actual closure.
    let opener = app.handle();
    let result = app
        .init(move || {
            let mut state = State {
                supervisor: setup_owner,
                ..State::default()
            };
            if NATIVE_PRE_READY_CLOSE.load(Ordering::Acquire) {
                match state.supervisor.start(|| {}) {
                    Ok(client) => {
                        state.completion = Some(client);
                        println!("R0_NATIVE_PRE_READY_CLOSE_REQUEST");
                        opener.close();
                    }
                    Err(error) => {
                        eprintln!("R0 pre-ready worker startup failed: {error}");
                        state.worker = WorkerStatus::Failed;
                        opener.close();
                    }
                }
            }
            state
        })
        .try_run();

    // The event loop has returned, including headless and startup-error paths.
    // Finish the coordinator, not just the Rune cleanup token.
    match supervisor.finish() {
        Ok(Some(receipt)) => {
            if !receipt.joined || receipt.wake_failed || receipt.delivery == worker::Delivery::Full
            {
                eprintln!("R0 worker cleanup failed: {receipt:?}");
                std::process::exit(1);
            }
            if NATIVE_SMOKE.load(Ordering::Acquire) {
                println!("R0_NATIVE_WORKER_REAPED {:?}", receipt.terminal);
            }
        }
        Ok(None) if !NATIVE_SMOKE.load(Ordering::Acquire) => {}
        Ok(None) => {
            eprintln!("R0 native smoke missing worker receipt");
            std::process::exit(1);
        }
        Err(error) => {
            eprintln!("R0 worker cleanup failed: {error}");
            std::process::exit(1);
        }
    }
    if let Err(error) = result {
        eprintln!("R0 Rune host failed: {error}");
        std::process::exit(1);
    }
}

#[cfg(test)]
mod tests;
