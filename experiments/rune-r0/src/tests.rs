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
    let (sender, receiver) = std::sync::mpsc::sync_channel(1);
    let mut state = State::default();
    state.supervisor.ready();
    state.completion = Some(
        state
            .supervisor
            .start(move || sender.send(()).unwrap())
            .unwrap(),
    );
    receiver.recv_timeout(Duration::from_secs(5)).unwrap();
    assert!(drain_completion(&mut state));
    assert_eq!(state.worker, WorkerStatus::Complete(42));
    assert!(!drain_completion(&mut state));
    assert!(state.supervisor.finish().unwrap().unwrap().joined);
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
fn close_scope_rejects_pending_and_joins_outside_ui() {
    let mut state = State::default();
    state.completion = Some(state.supervisor.start(|| {}).unwrap());
    close_scope(&mut state);
    close_scope(&mut state);
    assert_eq!(state.worker, WorkerStatus::Cancelled);
    assert!(!drain_completion(&mut state));
    assert!(state.supervisor.finish().unwrap().unwrap().joined);
}

#[test]
fn headless_accepted_quit_invalidates_projection_and_waits_for_cleanup() {
    let mut runtime = App::new(AppSpec::new(
        "Lifecycle",
        (560.0, 360.0),
        State::default,
        view,
    ))
    .on_close(|state, _| close_scope(state))
    .on_quit(|state, _| close_scope(state))
    .on_quit_cleanup(worker::EXIT_BUDGET, |state, token, _| {
        state.supervisor.after_worker_joined(move || token.finish());
    })
    .headless_runtime((560.0, 360.0), Env::default());
    runtime.state.completion = Some(runtime.state.supervisor.start(|| {}).unwrap());
    runtime.frame(0.0);
    assert_eq!(
        runtime.request_quit(rune::QuitReason::User),
        rune::QuitResponse::Quit
    );
    assert!(runtime.state.closing);
    assert!(!drain_completion(&mut runtime.state));
    assert!(runtime.state.supervisor.finish().unwrap().unwrap().joined);
    runtime.frame(0.0);
    assert_eq!(
        runtime.quit_cleanup_status(),
        rune::QuitCleanupStatus::Completed
    );
    assert!(runtime.window_closed());
}

#[test]
fn headless_quit_before_first_frame_joins_pending_worker() {
    let mut runtime = App::new(AppSpec::new(
        "Pre-ready lifecycle",
        (560.0, 360.0),
        State::default,
        view,
    ))
    .on_close(|state, _| close_scope(state))
    .on_quit(|state, _| close_scope(state))
    .on_quit_cleanup(worker::EXIT_BUDGET, |state, token, _| {
        state.supervisor.after_worker_joined(move || token.finish());
    })
    .headless_runtime((560.0, 360.0), Env::default());
    runtime.state.completion = Some(runtime.state.supervisor.start(|| {}).unwrap());
    // No frame has run yet; this exercises the accepted quit boundary.
    assert_eq!(
        runtime.request_quit(rune::QuitReason::User),
        rune::QuitResponse::Quit
    );
    assert!(runtime.state.closing);
    assert!(!drain_completion(&mut runtime.state));
    let receipt = runtime.state.supervisor.finish().unwrap().unwrap();
    assert!(receipt.joined);
    assert_eq!(receipt.terminal, worker::Terminal::Cancelled);
    runtime.frame(0.0);
    assert_eq!(
        runtime.quit_cleanup_status(),
        rune::QuitCleanupStatus::Completed
    );
    assert!(runtime.window_closed());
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
