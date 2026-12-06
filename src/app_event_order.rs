//! Resolves ordering between control-task results and the independent event channel.

use super::*;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub(super) enum EventProjection {
    Full,
    MetadataOnly,
    ReadyStarted,
}

/// 所选目标已存在时不可重试；中断的接收任务仍可重试。
pub(crate) fn receive_can_retry(
    phase: TransferPhase,
    retryable: Option<bool>,
    completed_stopped: bool,
) -> bool {
    (phase == TransferPhase::Failed && retryable != Some(false))
        || (phase == TransferPhase::Completed && completed_stopped)
}

/// 原子导出成功或核心 Failed 事件优先于稍晚的 Stop；无终态时按请求取消处理。
pub(crate) fn apply_receive_result_after_stop(
    result_succeeded: bool,
    terminal_event: Option<&TransferEvent>,
) -> bool {
    result_succeeded
        || terminal_event.is_some_and(|event| {
            event.role == Role::Receiver && matches!(event.event, TransferEventData::Failed { .. })
        })
}

/// 取消事件已完成结算时跳过重复结果，仍保留已捕获的失败终态。
pub(crate) fn ignore_settled_receive_error(
    result_failed: bool,
    completed_stopped: bool,
    phase: TransferPhase,
    terminal_failed: bool,
) -> bool {
    result_failed && completed_stopped && phase == TransferPhase::Completed && !terminal_failed
}

/// 接收任务捕获的失败或取消，保留写入历史所需的会话编号。
pub(crate) enum ReceiveTerminal {
    Failed {
        session_id: String,
        error: TransferError,
    },
    Cancelled {
        session_id: String,
    },
}

/// 解析与接收任务结果一起返回的终态。
pub(crate) fn captured_receive_terminal(event: Option<TransferEvent>) -> Option<ReceiveTerminal> {
    let event = event.filter(|event| event.role == Role::Receiver)?;
    let session_id = event.session_id.as_str().to_owned();
    match event.event {
        TransferEventData::Failed { error } => Some(ReceiveTerminal::Failed { session_id, error }),
        TransferEventData::Cancelled => Some(ReceiveTerminal::Cancelled { session_id }),
        _ => None,
    }
}

/// A reaped receiver task and a ready sender handle are stronger evidence than queued events.
pub(super) fn event_projection(
    role: Role,
    receiver_has_owner: bool,
    sender_preparing: bool,
    sender_ready: bool,
    event: &TransferEventData,
) -> EventProjection {
    match role {
        Role::Receiver if !receiver_has_owner => EventProjection::MetadataOnly,
        Role::Sender if !sender_preparing && !sender_ready => EventProjection::MetadataOnly,
        Role::Sender if sender_ready && matches!(event, TransferEventData::Started) => {
            EventProjection::ReadyStarted
        }
        _ => EventProjection::Full,
    }
}

/// Late structured failures fill the recorded failure without replacing its actual outcome.
pub(super) fn enrich_history_metadata(
    entry: &mut HistoryEntry,
    state: &EventSessionState,
    event: &TransferEvent,
) -> bool {
    let role = if event.role == Role::Sender {
        "sender"
    } else {
        "receiver"
    };
    if entry.role != role
        || entry
            .session_id
            .as_deref()
            .is_some_and(|id| id != event.session_id.as_str())
    {
        return false;
    }
    let previous = (
        entry.session_id.clone(),
        entry.error_code.clone(),
        entry.error_phase.clone(),
    );
    entry.session_id = Some(event.session_id.as_str().to_owned());
    if entry.outcome == "failed" && matches!(event.event, TransferEventData::Failed { .. }) {
        entry.error_code = state.error_code.clone();
        entry.error_phase = state.error_phase.clone();
    }
    previous
        != (
            entry.session_id.clone(),
            entry.error_code.clone(),
            entry.error_phase.clone(),
        )
}

#[cfg(test)]
mod tests {
    use super::*;
    use sendmer::{TransferErrorCode, TransferSessionId};

    fn event(sequence: u64, phase: CoreTransferPhase, event: TransferEventData) -> TransferEvent {
        TransferEvent::new(
            TransferSessionId::new(),
            sequence,
            1,
            Role::Receiver,
            phase,
            event,
        )
    }

    #[test]
    fn receive_result_before_queued_events_keeps_the_settled_phase() {
        for settled in [TransferPhase::Completed, TransferPhase::Failed] {
            let mut phase = settled;
            for event in [
                TransferEventData::Started,
                TransferEventData::Progress {
                    processed: 8,
                    total: 8,
                    speed_bytes_per_sec: 1.0,
                },
                TransferEventData::Completed,
            ] {
                let policy = event_projection(Role::Receiver, false, false, false, &event);
                if policy == EventProjection::Full {
                    phase = ui_phase_for_core(Role::Receiver, CoreTransferPhase::Finalizing);
                }
                assert_eq!(policy, EventProjection::MetadataOnly);
                assert_eq!(
                    phase, settled,
                    "queued event must not revive a reaped receive task"
                );
            }
        }
    }

    #[test]
    fn sender_ready_before_started_keeps_the_ready_control_state() {
        assert_eq!(
            event_projection(
                Role::Sender,
                false,
                false,
                true,
                &TransferEventData::Started
            ),
            EventProjection::ReadyStarted
        );
        assert_eq!(
            event_projection(
                Role::Sender,
                false,
                true,
                false,
                &TransferEventData::Started
            ),
            EventProjection::Full
        );
        assert_eq!(
            event_projection(
                Role::Receiver,
                true,
                false,
                false,
                &TransferEventData::Started
            ),
            EventProjection::Full
        );
        assert_eq!(
            event_projection(
                Role::Sender,
                false,
                false,
                false,
                &TransferEventData::Started
            ),
            EventProjection::MetadataOnly
        );
        assert_eq!(
            event_projection(
                Role::Sender,
                false,
                false,
                false,
                &TransferEventData::Progress {
                    processed: 1,
                    total: 2,
                    speed_bytes_per_sec: 1.0
                }
            ),
            EventProjection::MetadataOnly
        );
    }

    #[test]
    fn late_failure_metadata_enriches_history_without_overwriting_success() {
        let error = TransferError::new(
            TransferErrorCode::TargetConflict,
            CoreTransferPhase::Exporting,
            false,
            "target exists",
        );
        let event = event(
            2,
            CoreTransferPhase::Exporting,
            TransferEventData::Failed { error },
        );
        let state = EventSessionState {
            error_code: Some("target_conflict".into()),
            error_phase: Some("exporting".into()),
            retryable: Some(false),
            ..Default::default()
        };
        let mut entry = HistoryEntry {
            role: "receiver".into(),
            path: "report.txt".into(),
            size: 8,
            duration_ms: 1,
            speed: 8,
            date: "42".into(),
            outcome: "failed".into(),
            ticket: None,
            session_id: None,
            error_code: None,
            error_phase: None,
        };
        assert!(enrich_history_metadata(&mut entry, &state, &event));
        assert_eq!(entry.error_code.as_deref(), Some("target_conflict"));
        assert_eq!(entry.error_phase.as_deref(), Some("exporting"));
        assert_eq!(entry.outcome, "failed");
        entry.outcome = "completed".into();
        entry.error_code = None;
        entry.error_phase = None;
        assert!(!enrich_history_metadata(&mut entry, &state, &event));
        assert_eq!(entry.outcome, "completed");
        assert_eq!(entry.error_code, None);
    }

    #[test]
    fn target_conflict_remains_non_retryable() {
        assert!(!receive_can_retry(
            TransferPhase::Failed,
            Some(false),
            false
        ));
        assert!(receive_can_retry(TransferPhase::Failed, Some(true), false));
        assert!(receive_can_retry(TransferPhase::Completed, None, true));
    }

    #[test]
    fn captured_target_conflict_keeps_error_retry_and_diagnostic_fields() {
        let error = TransferError::new(
            TransferErrorCode::TargetConflict,
            CoreTransferPhase::Exporting,
            false,
            "receive target already exists",
        );
        let event = event(
            1,
            CoreTransferPhase::Exporting,
            TransferEventData::Failed { error },
        );
        assert!(matches!(
            captured_receive_terminal(Some(event)),
            Some(ReceiveTerminal::Failed { error, .. })
                if error.code == TransferErrorCode::TargetConflict
                    && error.phase == CoreTransferPhase::Exporting
                    && !error.retryable
        ));
    }

    #[test]
    fn captured_cancelled_terminal_is_distinguishable_from_failure() {
        let event = event(
            1,
            CoreTransferPhase::Transferring,
            TransferEventData::Cancelled,
        );
        assert!(matches!(
            captured_receive_terminal(Some(event)),
            Some(ReceiveTerminal::Cancelled { .. })
        ));
    }

    #[test]
    fn stop_keeps_atomic_success_and_captured_failure_but_cancels_other_errors() {
        let failed = event(
            1,
            CoreTransferPhase::Exporting,
            TransferEventData::Failed {
                error: TransferError::new(
                    TransferErrorCode::TargetConflict,
                    CoreTransferPhase::Exporting,
                    false,
                    "receive target already exists",
                ),
            },
        );
        let cancelled = event(
            1,
            CoreTransferPhase::Transferring,
            TransferEventData::Cancelled,
        );

        assert!(apply_receive_result_after_stop(true, None));
        assert!(apply_receive_result_after_stop(false, Some(&failed)));
        assert!(!apply_receive_result_after_stop(false, Some(&cancelled)));
        assert!(!apply_receive_result_after_stop(false, None));
    }

    #[test]
    fn already_delivered_cancelled_event_does_not_write_a_second_result() {
        assert!(ignore_settled_receive_error(
            true,
            true,
            TransferPhase::Completed,
            false
        ));
        assert!(!ignore_settled_receive_error(
            true,
            true,
            TransferPhase::Completed,
            true
        ));
        assert!(!ignore_settled_receive_error(
            true,
            true,
            TransferPhase::Stopping,
            false
        ));
    }
}
