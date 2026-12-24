//! Single synthetic R0 worker, supervised outside the UI event loop.
use std::{
    cell::{Cell, RefCell},
    sync::{
        Arc, Condvar, Mutex,
        atomic::{AtomicU64, Ordering},
        mpsc::{Receiver, TryRecvError, TrySendError, sync_channel},
    },
    thread::{self, JoinHandle},
    time::{Duration, Instant},
};

pub const EXIT_BUDGET: Duration = Duration::from_secs(2);
const GATE_BUDGET: Duration = Duration::from_secs(15);
static NEXT_ID: AtomicU64 = AtomicU64::new(1);

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Terminal {
    Complete(u64),
    Cancelled,
    Failed,
}
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
struct Event {
    id: u64,
    terminal: Terminal,
}
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Delivery {
    Published,
    ReceiverGone,
    Full,
}
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Receipt {
    pub id: u64,
    pub terminal: Terminal,
    pub joined: bool,
    pub delivery: Delivery,
    pub wake_failed: bool,
}

#[derive(Default)]
struct GateState {
    ready: bool,
    cancelled: bool,
}
#[derive(Default)]
struct Gate {
    state: Mutex<GateState>,
    changed: Condvar,
}
impl Gate {
    fn ready(&self) {
        self.state.lock().unwrap().ready = true;
        self.changed.notify_all();
    }
    fn cancel(&self) {
        self.state.lock().unwrap().cancelled = true;
        self.changed.notify_all();
    }
    fn cancelled(&self) -> bool {
        self.state.lock().unwrap().cancelled
    }
    fn wait_ready(&self, budget: Duration) -> Result<(), Terminal> {
        let guard = self.state.lock().unwrap();
        let (state, _) = self
            .changed
            .wait_timeout_while(guard, budget, |s| !s.cancelled && !s.ready)
            .unwrap();
        if state.cancelled {
            Err(Terminal::Cancelled)
        } else if state.ready {
            Ok(())
        } else {
            Err(Terminal::Failed)
        }
    }
}

type Callback = Box<dyn FnOnce() + Send>;
#[derive(Default)]
struct Completion {
    state: Mutex<(Option<Receipt>, Option<Callback>)>,
}
impl Completion {
    fn publish(&self, receipt: Receipt) {
        let callback = {
            let mut state = self.state.lock().unwrap();
            state.0 = Some(receipt);
            state.1.take()
        };
        if let Some(callback) = callback {
            callback();
        }
    }
    fn after_joined(&self, callback: Callback) {
        let mut state = self.state.lock().unwrap();
        if state.0.is_some() {
            drop(state);
            callback();
        } else {
            // A single Rune cleanup hook is registered for this single-window probe.
            assert!(state.1.is_none(), "duplicate cleanup registration");
            state.1 = Some(callback);
        }
    }
    fn receipt(&self) -> Option<Receipt> {
        self.state.lock().unwrap().0
    }
}

pub struct Client {
    id: u64,
    rx: Option<Receiver<Event>>,
    gate: Arc<Gate>,
    active: bool,
}
impl Client {
    pub fn drain(&mut self) -> Option<Terminal> {
        if !self.active {
            return None;
        }
        let terminal = match self.rx.as_ref().expect("active receiver").try_recv() {
            Ok(event) if event.id == self.id => event.terminal,
            Ok(_) | Err(TryRecvError::Disconnected) => Terminal::Failed,
            Err(TryRecvError::Empty) => return None,
        };
        self.active = false;
        Some(terminal)
    }
}
impl Drop for Client {
    fn drop(&mut self) {
        // Also covers headless/runtime destruction without a close callback.
        drop(self.rx.take());
        self.gate.cancel();
    }
}

/// UI thread owns this control object; main retains it until after App::try_run.
/// The coordinator owns the inner worker JoinHandle and never waits on the UI.
#[derive(Default)]
pub struct Supervisor {
    gate: Arc<Gate>,
    completion: Arc<Completion>,
    coordinator: RefCell<Option<JoinHandle<()>>>,
    started: Cell<bool>,
    deadline: Cell<Option<Instant>>,
}
impl Supervisor {
    pub fn ready(&self) {
        self.gate.ready();
    }
    pub fn start(&self, wake: impl FnOnce() + Send + 'static) -> std::io::Result<Client> {
        self.start_job(wake, run_worker)
    }
    fn start_job(
        &self,
        wake: impl FnOnce() + Send + 'static,
        job: impl FnOnce(Arc<Gate>) -> Terminal + Send + 'static,
    ) -> std::io::Result<Client> {
        if self.started.get() || self.deadline.get().is_some() {
            return Err(std::io::Error::other("worker already started or closing"));
        }
        let id = NEXT_ID
            .try_update(Ordering::Relaxed, Ordering::Relaxed, |id| id.checked_add(1))
            .map_err(|_| std::io::Error::other("task ID exhausted"))?;
        let (tx, rx) = sync_channel(1);
        let gate = self.gate.clone();
        let completion = self.completion.clone();
        // Spawn the coordinator before creating the worker. If coordinator startup fails,
        // no inner worker has been created and no JoinHandle can be lost.
        let coordinator =
            thread::Builder::new()
                .name("r0-coordinator".into())
                .spawn(move || {
                    let (terminal, joined) = match thread::Builder::new()
                        .name("r0-worker".into())
                        .spawn(move || job(gate))
                    {
                        Ok(worker) => (worker.join().unwrap_or(Terminal::Failed), true),
                        Err(_) => (Terminal::Failed, false),
                    };
                    let delivery = match tx.try_send(Event { id, terminal }) {
                        Ok(()) => Delivery::Published,
                        Err(TrySendError::Disconnected(_)) => Delivery::ReceiverGone,
                        Err(TrySendError::Full(_)) => Delivery::Full,
                    };
                    let wake_failed = delivery == Delivery::Published
                        && std::panic::catch_unwind(std::panic::AssertUnwindSafe(wake)).is_err();
                    completion.publish(Receipt {
                        id,
                        terminal,
                        joined,
                        delivery,
                        wake_failed,
                    });
                })?;
        self.coordinator.replace(Some(coordinator));
        self.started.set(true);
        Ok(Client {
            id,
            rx: Some(rx),
            gate: self.gate.clone(),
            active: true,
        })
    }
    pub fn cancel(&self) {
        if self.deadline.get().is_none() {
            self.deadline.set(Some(Instant::now() + EXIT_BUDGET));
        }
        self.gate.cancel();
    }
    /// Register only on the accepted interactive quit path. Callback runs after worker
    /// join and the last result wake; the callback is NOT a business-success receipt.
    pub fn after_worker_joined(&self, callback: impl FnOnce() + Send + 'static) {
        if self.started.get() {
            self.completion.after_joined(Box::new(callback));
        } else {
            callback();
        }
    }
    /// Call outside Rune's event loop. Repeated cancellation never extends the deadline.
    /// On timeout retain the coordinator JoinHandle so the caller can report Unreaped.
    pub fn finish(&self) -> Result<Option<Receipt>, &'static str> {
        self.cancel();
        let deadline = self.deadline.get().expect("cancel sets deadline");
        loop {
            let finished = match self.coordinator.borrow().as_ref() {
                Some(handle) => handle.is_finished(),
                None => return Ok(self.completion.receipt()),
            };
            if finished {
                let handle = self.coordinator.take().expect("owned coordinator");
                handle.join().map_err(|_| "coordinator panicked")?;
                return self
                    .completion
                    .receipt()
                    .map(Some)
                    .ok_or("missing worker receipt");
            }
            let remaining = deadline.saturating_duration_since(Instant::now());
            if remaining.is_zero() {
                return Err("TimedOut: coordinator retained, worker recovery unverified");
            }
            thread::park_timeout(remaining.min(Duration::from_millis(1)));
        }
    }
}

fn run_worker(gate: Arc<Gate>) -> Terminal {
    if let Err(terminal) = gate.wait_ready(GATE_BUDGET) {
        return terminal;
    }
    let Ok(runtime) = tokio::runtime::Builder::new_current_thread().build() else {
        return Terminal::Failed;
    };
    runtime.block_on(async {
        if gate.cancelled() {
            return Terminal::Cancelled;
        }
        tokio::task::yield_now().await;
        if gate.cancelled() {
            Terminal::Cancelled
        } else {
            Terminal::Complete(42)
        }
    })
}

#[cfg(test)]
mod tests;
