#![forbid(unsafe_code)]

mod progress_fixture;

use rune::{App, AppSpec, Cx, El, TextEdit, Tx, col, el, text};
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

struct State {
    toggled: bool,
    progress_locale: rune_components::Locale,
    worker: WorkerStatus,
    editable: TextEdit,
    read_only: TextEdit,
    disabled: TextEdit,
    progress: progress_fixture::Stage,
    completion: Option<Receiver<Result<u64, String>>>,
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
            completion: None,
            quit_after: None,
        }
    }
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
    let theme = rune::tok::theme(true);
    let kit = rune_components::kit(rune_component_contracts::roam_theme(true));
    let (notice_tone, notice_message) = match state.worker {
        WorkerStatus::Pending => (rune_components::NoticeTone::Info, "Tokio result pending"),
        WorkerStatus::Complete(42) => (
            rune_components::NoticeTone::Success,
            "Tokio result complete (42)",
        ),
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
    NATIVE_SMOKE.store(
        std::env::args().any(|arg| arg == "--native-smoke"),
        Ordering::Release,
    );
    App::new(AppSpec {
        setup: Some(setup),
        poll: Some(poll),
        ..AppSpec::new("RoamSend Rune R0", (560.0, 360.0), State::default, view)
    })
    .chrome(rune::Chrome {
        full_size_content: false,
        ..rune::Chrome::DEFAULT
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
    use rune::rune_a11y::{Node, NodeId, Role, TreeUpdate};
    use rune::{Env, Ime, Runtime};

    fn text_input_node<'a>(tree: &'a TreeUpdate, parent: &Node) -> Option<(NodeId, &'a Node)> {
        for child_id in parent.children() {
            let Some((id, child)) = tree.nodes.iter().find(|(id, _)| id == child_id) else {
                continue;
            };
            if child.role() == Role::TextInput {
                return Some((*id, child));
            }
            if let Some(input) = text_input_node(tree, child) {
                return Some(input);
            }
        }
        None
    }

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
        use rune::rune_a11y::{Role, Toggled};
        let mut runtime = rune::Runtime::new(
            State::default(),
            view,
            (560.0, 360.0),
            rune::Env {
                system_dark: true,
                scale: 1.0,
            },
        );
        runtime.frame(0.0);
        let tree = runtime.accessibility_tree();
        let toggle = tree
            .nodes
            .iter()
            .find(|(_, node)| node.author_id() == Some("probe-toggle"))
            .map(|(_, node)| node)
            .unwrap();
        assert_eq!(toggle.role(), Role::Switch);
        assert_eq!(toggle.toggled(), Some(Toggled::False));
        let (x, y) = runtime.find("probe-toggle").unwrap();
        runtime.pointer_down(x, y);
        runtime.pointer_up(x, y);
        runtime.frame(1.0 / 60.0);
        assert!(runtime.state.toggled);
        assert!(runtime.find("probe-toggle-on").is_some());
        let tree = runtime.accessibility_tree();
        let toggle = tree
            .nodes
            .iter()
            .find(|(_, node)| node.author_id() == Some("probe-toggle"))
            .map(|(_, node)| node)
            .unwrap();
        assert_eq!(toggle.role(), Role::Switch);
        assert_eq!(toggle.toggled(), Some(Toggled::True));
    }

    #[test]
    fn component_notice_tracks_worker_terminal_status_at_one_stable_key() {
        use rune::rune_a11y::{Live, Role};
        let mut runtime = Runtime::new(
            State::default(),
            view,
            (560.0, 360.0),
            Env {
                system_dark: true,
                scale: 1.0,
            },
        );
        runtime.frame(0.0);
        let tree = runtime.accessibility_tree();
        let (status_id, status) = tree
            .nodes
            .iter()
            .find(|(_, node)| node.author_id() == Some("worker-status"))
            .unwrap();
        assert_eq!(status.role(), Role::Status);
        assert_eq!(status.live(), Some(Live::Polite));
        assert_eq!(status.label(), Some("Tokio result pending"));
        let status_id = *status_id;

        for (state, expected) in [
            (WorkerStatus::Complete(42), "Tokio result complete (42)"),
            (WorkerStatus::Failed, "Tokio worker failed"),
        ] {
            runtime.update(|current, _| current.worker = state);
            runtime.frame(0.1);
            let tree = runtime.accessibility_tree();
            let (id, status) = tree
                .nodes
                .iter()
                .find(|(_, node)| node.author_id() == Some("worker-status"))
                .unwrap();
            assert_eq!(*id, status_id);
            assert_eq!(status.role(), Role::Status);
            assert_eq!(status.live(), Some(Live::Polite));
            assert_eq!(status.label(), Some(expected));
        }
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

    #[test]
    fn shared_text_input_preserves_edit_read_only_and_disabled_semantics() {
        use rune::rune_a11y::Action;

        let mut runtime = Runtime::new(
            State {
                read_only: TextEdit::new("fixed sample"),
                disabled: TextEdit::new("unavailable sample"),
                ..State::default()
            },
            view,
            (560.0, 360.0),
            Env {
                system_dark: true,
                scale: 1.0,
            },
        );
        runtime.frame(0.0);

        for (key, read_only, disabled) in [
            ("probe-editable", false, false),
            ("probe-readonly", true, false),
            ("probe-disabled", false, true),
        ] {
            let tree = runtime.accessibility_tree();
            let node = tree
                .nodes
                .iter()
                .find(|(_, node)| node.author_id() == Some(key))
                .map(|(_, node)| node)
                .unwrap_or_else(|| panic!("missing TextInput container {key}"));
            assert_eq!(node.role(), Role::Group, "{key} container");
            let (_, editor) = text_input_node(&tree, node)
                .unwrap_or_else(|| panic!("missing text editor under {key}"));
            assert_eq!(editor.is_read_only(), read_only || disabled, "{key}");
            assert_eq!(editor.is_disabled(), disabled, "{key}");
            assert_eq!(
                editor.supports_action(Action::SetValue),
                !read_only && !disabled,
                "{key} SetValue availability"
            );
        }

        runtime.update(|_, tx| tx.focus("probe-editable", true));
        runtime.frame(0.016);
        runtime.ime(Ime::Preedit(
            "ni".into(),
            Some(("ni".len(), "ni".len())),
            Vec::new(),
        ));
        runtime.frame(0.032);
        assert!(
            runtime.state.editable.text.is_empty(),
            "preedit remains uncommitted"
        );
        runtime.ime(Ime::Commit("你好 e\u{301} 🧪".into()));
        runtime.frame(0.048);
        assert_eq!(runtime.state.editable.text, "你好 e\u{301} 🧪");

        runtime.update(|_, tx| tx.focus("probe-readonly", true));
        runtime.frame(0.064);
        let tree = runtime.accessibility_tree();
        let read_only_container = tree
            .nodes
            .iter()
            .find(|(_, node)| node.author_id() == Some("probe-readonly"))
            .map(|(_, node)| node)
            .expect("read-only input container stays in the accessibility tree");
        let (read_only_id, read_only_editor) = text_input_node(&tree, read_only_container)
            .expect("read-only editor stays in the accessibility tree");
        assert_eq!(tree.focus, read_only_id, "read-only input stays focusable");
        assert_eq!(read_only_editor.value(), Some("fixed sample"));
        runtime.ime(Ime::Preedit(
            "hànzì".into(),
            Some(("hànzì".len(), "hànzì".len())),
            Vec::new(),
        ));
        runtime.frame(0.080);
        runtime.ime(Ime::Commit("汉字".into()));
        runtime.frame(0.096);
        assert_eq!(runtime.state.read_only.text, "fixed sample");
        let tree = runtime.accessibility_tree();
        let read_only_container = tree
            .nodes
            .iter()
            .find(|(_, node)| node.author_id() == Some("probe-readonly"))
            .map(|(_, node)| node)
            .expect("read-only input container remains visible");
        let (_, read_only_editor) =
            text_input_node(&tree, read_only_container).expect("read-only editor remains visible");
        assert_eq!(read_only_editor.value(), Some("fixed sample"));

        runtime.update(|_, tx| tx.focus("probe-disabled", true));
        runtime.frame(0.112);
        let tree = runtime.accessibility_tree();
        let disabled_container = tree
            .nodes
            .iter()
            .find(|(_, node)| node.author_id() == Some("probe-disabled"))
            .map(|(_, node)| node)
            .expect("disabled input container remains visible");
        let (disabled_id, disabled_editor) =
            text_input_node(&tree, disabled_container).expect("disabled editor remains visible");
        assert_ne!(tree.focus, disabled_id, "disabled input cannot take focus");
        assert!(!disabled_editor.supports_action(Action::Focus));
    }
}
