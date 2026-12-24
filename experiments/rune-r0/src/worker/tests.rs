use super::*;
use std::sync::mpsc::channel;
const WATCHDOG: Duration = Duration::from_secs(5);

#[test]
fn first_frame_gate_cancels_without_ready() {
    let owner = Supervisor::default();
    let (w, wake) = channel();
    let mut client = owner.start(move || w.send(()).unwrap()).unwrap();
    owner.cancel();
    wake.recv_timeout(WATCHDOG).unwrap();
    assert_eq!(client.drain(), Some(Terminal::Cancelled));
    assert_eq!(client.drain(), None);
    let receipt = owner.finish().unwrap().unwrap();
    assert!(receipt.joined);
    assert_eq!(receipt.terminal, Terminal::Cancelled);
}

#[test]
fn both_ready_and_cancel_before_gate_check_cancel_wins() {
    let gate = Gate::default();
    gate.ready();
    gate.cancel();
    assert_eq!(gate.wait_ready(Duration::ZERO), Err(Terminal::Cancelled));
}

#[test]
fn ready_gate_runs_tokio_then_publishes_once() {
    let owner = Supervisor::default();
    let (w, wake) = channel();
    let mut client = owner.start(move || w.send(()).unwrap()).unwrap();
    owner.ready();
    wake.recv_timeout(WATCHDOG).unwrap();
    assert_eq!(client.drain(), Some(Terminal::Complete(42)));
    assert_eq!(client.drain(), None);
    assert_eq!(
        owner.finish().unwrap().unwrap().terminal,
        Terminal::Complete(42)
    );
}

#[test]
fn close_drops_receiver_while_worker_waits() {
    let owner = Supervisor::default();
    let mut client = Some(
        owner
            .start(|| panic!("closed receiver must not wake"))
            .unwrap(),
    );
    drop(client.take());
    let receipt = owner.finish().unwrap().unwrap();
    assert_eq!(receipt.delivery, Delivery::ReceiverGone);
    assert!(receipt.joined);
    assert_eq!(receipt.terminal, Terminal::Cancelled);
    assert!(!receipt.wake_failed);
}

#[test]
fn completion_before_close_is_reaped_but_late_ui_result_discarded() {
    let owner = Supervisor::default();
    let (w, wake) = channel();
    owner.ready();
    let client = owner.start(move || w.send(()).unwrap()).unwrap();
    wake.recv_timeout(WATCHDOG).unwrap();
    drop(client);
    let receipt = owner.finish().unwrap().unwrap();
    assert_eq!(receipt.terminal, Terminal::Complete(42));
    assert!(receipt.joined);
}

#[test]
fn wrong_task_id_cannot_project_success() {
    let gate = Arc::new(Gate::default());
    let (tx, rx) = sync_channel(1);
    let mut client = Client {
        id: 2,
        rx: Some(rx),
        gate,
        active: true,
    };
    tx.send(Event {
        id: 1,
        terminal: Terminal::Complete(42),
    })
    .unwrap();
    assert_eq!(client.drain(), Some(Terminal::Failed));
    assert_eq!(client.drain(), None);
}

#[test]
fn disconnected_sender_is_terminal_once() {
    let (tx, rx) = sync_channel(1);
    drop(tx);
    let mut client = Client {
        id: 1,
        rx: Some(rx),
        gate: Arc::new(Gate::default()),
        active: true,
    };
    assert_eq!(client.drain(), Some(Terminal::Failed));
    assert_eq!(client.drain(), None);
}

#[test]
fn cleanup_registered_before_join_waits_until_reaped() {
    let owner = Supervisor::default();
    let (start, started) = channel();
    let (release, gate) = channel();
    let client = owner
        .start_job(
            || {},
            move |_| {
                start.send(()).unwrap();
                gate.recv().unwrap();
                Terminal::Complete(42)
            },
        )
        .unwrap();
    started.recv_timeout(WATCHDOG).unwrap();
    let (done, finished) = channel();
    owner.after_worker_joined(move || done.send(()).unwrap());
    assert_eq!(finished.try_recv(), Err(TryRecvError::Empty));
    release.send(()).unwrap();
    finished.recv_timeout(WATCHDOG).unwrap();
    assert!(owner.finish().unwrap().unwrap().joined);
    drop(client);
}

#[test]
fn cleanup_registered_after_join_finishes_immediately() {
    let owner = Supervisor::default();
    owner.ready();
    let _client = owner.start(|| {}).unwrap();
    assert!(owner.finish().unwrap().unwrap().joined);
    let (done, finished) = channel();
    owner.after_worker_joined(move || done.send(()).unwrap());
    assert_eq!(finished.try_recv(), Ok(()));
}

#[test]
fn repeated_quit_does_not_extend_budget_and_timeout_retains_handle() {
    let owner = Supervisor::default();
    let (start, started) = channel();
    let (release, gate) = channel();
    let _client = owner
        .start_job(
            || {},
            move |_| {
                start.send(()).unwrap();
                gate.recv().unwrap();
                Terminal::Complete(42)
            },
        )
        .unwrap();
    started.recv_timeout(WATCHDOG).unwrap();
    owner.cancel();
    let deadline = owner.deadline.get();
    owner.cancel();
    assert_eq!(owner.deadline.get(), deadline);
    owner.deadline.set(Some(Instant::now()));
    assert!(owner.finish().unwrap_err().contains("TimedOut"));
    assert!(owner.coordinator.borrow().is_some());
    release.send(()).unwrap();
    // Explicit test-only recovery: keep the handle and join after releasing the gate.
    owner.coordinator.take().unwrap().join().unwrap();
    assert!(owner.completion.receipt().unwrap().joined);
}

#[test]
fn one_task_only_and_no_admission_after_close() {
    let owner = Supervisor::default();
    let _client = owner.start(|| {}).unwrap();
    assert!(owner.start(|| {}).is_err());
    owner.cancel();
    assert!(owner.start(|| {}).is_err());
    assert!(owner.finish().unwrap().unwrap().joined);
    let closed = Supervisor::default();
    closed.cancel();
    assert!(closed.start(|| {}).is_err());
    assert_eq!(closed.finish().unwrap(), None);
}

#[cfg(unix)]
#[test]
fn owned_socket_closes_before_join_receipt() {
    use std::{io::Read, os::unix::net::UnixStream};
    let (owned, mut peer) = UnixStream::pair().unwrap();
    peer.set_read_timeout(Some(WATCHDOG)).unwrap();
    let owner = Supervisor::default();
    let _client = owner
        .start_job(
            || {},
            move |gate| {
                let _owned = owned;
                gate.wait_ready(GATE_BUDGET).err().unwrap()
            },
        )
        .unwrap();
    owner.cancel();
    let receipt = owner.finish().unwrap().unwrap();
    assert!(receipt.joined);
    assert_eq!(receipt.terminal, Terminal::Cancelled);
    assert_eq!(peer.read(&mut [0]).unwrap(), 0);
}

#[test]
fn panic_is_failed_business_terminal_not_success() {
    let owner = Supervisor::default();
    let _client = owner
        .start_job(|| {}, |_| panic!("synthetic worker panic"))
        .unwrap();
    // A panic unwinds the worker and join observes it, but never reports Complete.
    let receipt = owner.finish().unwrap().unwrap();
    assert!(receipt.joined);
    assert_eq!(receipt.terminal, Terminal::Failed);
}
