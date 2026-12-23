#![forbid(unsafe_code)]

use rune::{App, AppSpec, Cx, El, Tx, col, el, text};
use std::{
    sync::{
        atomic::{AtomicBool, Ordering},
        mpsc::{Receiver, TryRecvError, sync_channel},
    },
    time::{Duration, Instant},
};

static NATIVE_SMOKE: AtomicBool = AtomicBool::new(false);
static NATIVE_READY: AtomicBool = AtomicBool::new(false);

#[derive(Debug, Default, PartialEq, Eq)]
enum WorkerStatus {
    #[default]
    Pending,
    Complete(u64),
    Failed,
}

#[derive(Default)]
struct State {
    toggled: bool,
    worker: WorkerStatus,
    completion: Option<Receiver<Result<u64, String>>>,
    quit_after: Option<Instant>,
}

fn launch_worker(wake: impl FnOnce() + Send + 'static) -> Receiver<Result<u64, String>> {
    let (sender, receiver) = sync_channel(1);
    std::thread::spawn(move || {
        // Native smoke must exercise a wake *after* the actual first frame.
        if NATIVE_SMOKE.load(Ordering::Acquire) {
            let deadline = Instant::now() + Duration::from_secs(15);
            while !NATIVE_READY.load(Ordering::Acquire) {
                if Instant::now() >= deadline {
                    if sender
                        .send(Err("native first frame timed out".into()))
                        .is_ok()
                    {
                        wake();
                    }
                    return;
                }
                std::thread::sleep(Duration::from_millis(10));
            }
        }
        let result = tokio::runtime::Builder::new_current_thread()
            .build()
            .map(|runtime| {
                runtime.block_on(async {
                    tokio::task::yield_now().await;
                    42
                })
            })
            .map_err(|error| error.to_string());
        if sender.send(result).is_ok() {
            wake();
        }
    });
    receiver
}

fn setup(state: &mut State, wake: rune::Waker) {
    state.completion = Some(launch_worker(move || wake()));
}

fn drain_completion(state: &mut State) -> bool {
    let Some(result) = state.completion.as_ref().map(Receiver::try_recv) else {
        return false;
    };
    state.worker = match result {
        Ok(Ok(value)) => WorkerStatus::Complete(value),
        Ok(Err(_)) | Err(TryRecvError::Disconnected) => WorkerStatus::Failed,
        Err(TryRecvError::Empty) => return false,
    };
    state.completion = None;
    true
}

fn poll(state: &mut State, _: f64, tx: &mut Tx) -> bool {
    let changed = drain_completion(state);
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
    let (worker_key, worker_text) = match state.worker {
        WorkerStatus::Pending => ("worker-pending", "Tokio: pending"),
        WorkerStatus::Complete(42) => ("worker-complete", "Tokio: complete (42)"),
        WorkerStatus::Complete(_) | WorkerStatus::Failed => ("worker-failed", "Tokio: failed"),
    };
    let theme = rune::tok::theme(true);
    col()
        .w_full()
        .h_full()
        .center()
        .gap(16.0)
        .fill(theme.bg)
        .child(text("RoamSend / Rune R0 capability probe").color(theme.text))
        .child(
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
                .on_press(|state: &mut State| state.toggled = !state.toggled),
        )
        .child(
            el().key(if state.toggled {
                "probe-toggle-on"
            } else {
                "probe-toggle-off"
            })
            .child(text(if state.toggled { "On" } else { "Off" }).color(theme.text)),
        )
        .child(
            el().key(worker_key)
                .child(text(worker_text).color(theme.text)),
        )
}

fn main() {
    NATIVE_SMOKE.store(
        std::env::args().any(|arg| arg == "--native-smoke"),
        Ordering::Release,
    );
    App::new(AppSpec {
        setup: Some(setup),
        poll: Some(poll),
        ..AppSpec::new("RoamSend Rune R0", (560.0, 320.0), State::default, view)
    })
    .on_ready(|_| {
        if NATIVE_SMOKE.load(Ordering::Acquire) {
            NATIVE_READY.store(true, Ordering::Release);
            println!("R0_NATIVE_WINDOW_READY");
        }
    })
    .on_quit(|_, _| {
        if NATIVE_SMOKE.load(Ordering::Acquire) {
            println!("R0_NATIVE_SHUTDOWN");
        }
    })
    .run();
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn tokio_completion_wakes_and_projects_once() {
        let (sender, receiver) = sync_channel(1);
        let mut state = State {
            completion: Some(launch_worker(move || sender.send(()).unwrap())),
            ..State::default()
        };
        receiver.recv_timeout(Duration::from_secs(5)).unwrap();
        assert!(drain_completion(&mut state));
        assert_eq!(state.worker, WorkerStatus::Complete(42));
        assert!(!drain_completion(&mut state));
    }

    #[test]
    fn rune_pointer_event_updates_state() {
        let mut runtime = rune::Runtime::new(
            State::default(),
            view,
            (560.0, 320.0),
            rune::Env {
                system_dark: true,
                scale: 1.0,
            },
        );
        runtime.frame(0.0);
        let (x, y) = runtime.find("probe-toggle").unwrap();
        runtime.pointer_down(x, y);
        runtime.pointer_up(x, y);
        runtime.frame(1.0 / 60.0);
        assert!(runtime.state.toggled);
        assert!(runtime.find("probe-toggle-on").is_some());
    }

    #[test]
    fn disconnected_worker_is_terminal() {
        let (sender, receiver) = sync_channel(1);
        drop(sender);
        let mut state = State {
            completion: Some(receiver),
            ..State::default()
        };
        assert!(drain_completion(&mut state));
        assert_eq!(state.worker, WorkerStatus::Failed);
        assert!(!drain_completion(&mut state));
    }
}
