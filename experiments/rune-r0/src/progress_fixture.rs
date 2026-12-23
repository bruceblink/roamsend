//! Explicit synthetic progress lifecycle for the isolated R0 component probe.
use rune_components::{Locale, ProgressState};

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(super) enum Stage {
    #[default]
    Unknown,
    MeasuredZero,
    MeasuredPartial,
    AwaitingVerification,
    Verified,
}

impl Stage {
    pub(super) const fn next(self) -> Self {
        match self {
            Self::Unknown => Self::MeasuredZero,
            Self::MeasuredZero => Self::MeasuredPartial,
            Self::MeasuredPartial => Self::AwaitingVerification,
            Self::AwaitingVerification => Self::Verified,
            Self::Verified => Self::Unknown,
        }
    }

    pub(super) const fn state(self) -> ProgressState {
        match self {
            Self::Unknown => ProgressState::Unknown,
            Self::MeasuredZero => ProgressState::Measured {
                done: 0,
                total: 100,
            },
            Self::MeasuredPartial => ProgressState::Measured {
                done: 37,
                total: 100,
            },
            Self::AwaitingVerification => ProgressState::Measured {
                done: 100,
                total: 100,
            },
            Self::Verified => ProgressState::Verified,
        }
    }
}

/// Return the localized copy for this probe's explicitly selected locale.
pub(super) const fn labels(locale: Locale) -> (&'static str, &'static str, &'static str) {
    match locale {
        Locale::ZhHans => ("合成进度", "切换进度", "仅切换本地合成进度示例。"),
        Locale::En | Locale::ZhHant | Locale::Ja => (
            "Synthetic progress",
            "Advance progress",
            "Advance only the local synthetic progress example.",
        ),
    }
}

#[cfg(test)]
mod tests {
    use super::{Stage, labels};
    use crate::{State, WorkerStatus, view};
    use rune::rune_a11y::{Action, Role};
    use rune::{Env, Key, KeyEvent, Mods, Runtime};
    use rune_components::Locale;
    fn assert_runtime_cycle(locale: Locale) {
        let mut runtime = Runtime::new(
            State::with_progress_locale(locale),
            view,
            (560.0, 360.0),
            Env {
                system_dark: true,
                scale: 1.0,
            },
        );
        runtime.frame(0.0);
        let (label, button_label, help) = labels(locale);
        let expected = [
            (Stage::Unknown, None, "Waiting", "等待进度"),
            (Stage::MeasuredZero, Some(0.0), "0 / 100", "0 / 100"),
            (Stage::MeasuredPartial, Some(0.37), "37 / 100", "37 / 100"),
            (
                Stage::AwaitingVerification,
                Some(1.0),
                "Awaiting verification",
                "等待验证",
            ),
            (Stage::Verified, Some(1.0), "Verified", "已验证"),
            (Stage::Unknown, None, "Waiting", "等待进度"),
        ];
        let mut progress_id = None;
        let mut button_id = None;

        for (index, (stage, fraction, english, chinese)) in expected.iter().copied().enumerate() {
            assert_eq!(runtime.state.progress, stage);
            let value_text = match locale {
                Locale::En => english,
                Locale::ZhHans => chinese,
                Locale::ZhHant | Locale::Ja => unreachable!(),
            };
            let tree = runtime.accessibility_tree();
            let (id, progress) = tree
                .nodes
                .iter()
                .find(|(_, node)| node.author_id() == Some("probe-progress"))
                .expect("shared Progress has a stable accessibility node");
            if let Some(expected_id) = progress_id {
                assert_eq!(*id, expected_id, "Progress node remains stable");
            } else {
                progress_id = Some(*id);
            }
            assert_eq!(progress.role(), Role::ProgressIndicator);
            assert_eq!(progress.label(), Some(label));
            assert_eq!(progress.language(), Some(locale.tag()));
            assert_eq!(progress.numeric_value(), fraction);
            assert_eq!(progress.min_numeric_value(), fraction.map(|_| 0.0));
            assert_eq!(progress.max_numeric_value(), fraction.map(|_| 1.0));
            assert_eq!(progress.value(), Some(value_text));
            assert!(!progress.supports_action(Action::Focus));
            assert!(!progress.supports_action(Action::SetValue));
            assert!(!progress.supports_action(Action::Click));
            if stage == Stage::AwaitingVerification {
                assert_eq!(progress.numeric_value(), Some(1.0));
                assert_ne!(progress.value(), Some("Verified"));
                assert_ne!(progress.value(), Some("已验证"));
            }

            let (id, button) = tree
                .nodes
                .iter()
                .find(|(_, node)| node.author_id() == Some("probe-progress-advance"))
                .expect("progress advance button has a stable key");
            if let Some(expected_id) = button_id {
                assert_eq!(*id, expected_id, "advance button remains stable");
            } else {
                button_id = Some(*id);
            }
            assert_eq!(button.role(), Role::Button);
            assert_eq!(button.label(), Some(button_label));
            assert_eq!(button.language(), Some(locale.tag()));
            assert_eq!(button.description(), Some(help));
            assert!(button.supports_action(Action::Click));
            assert!(button.supports_action(Action::Focus));

            if index == 0 {
                runtime.update(|_, tx| tx.focus("probe-progress-advance", true));
                runtime.frame((index as f64 + 1.0) / 120.0);
                runtime.key(KeyEvent {
                    key: Key::Text(" ".into()),
                    mods: Mods::default(),
                });
                runtime.key_up(KeyEvent {
                    key: Key::Text(" ".into()),
                    mods: Mods::default(),
                });
                runtime.frame((index as f64 + 1.0) / 60.0);
            } else if index < expected.len() - 1 {
                let (x, y) = runtime.find("probe-progress-advance").unwrap();
                runtime.pointer_down(x, y);
                runtime.pointer_up(x, y);
                runtime.frame((index as f64 + 1.0) / 60.0);
            }
        }

        assert_eq!(runtime.state.progress, Stage::Unknown);
        assert_eq!(runtime.state.worker, WorkerStatus::Pending);
        assert!(runtime.state.editable.text.is_empty());
        assert_eq!(runtime.state.read_only.text, "fixed local sample");
        assert_eq!(runtime.state.disabled.text, "unavailable local sample");
    }

    #[test]
    fn shared_progress_control_exposes_each_synthetic_measurement_and_reset() {
        for locale in [Locale::En, Locale::ZhHans] {
            assert_runtime_cycle(locale);
        }
    }
}
