//! What is on the panel, and the ambient scene the daemon keeps current.
//! Kept in `state/state.json` beside the config: no secrets, no personal data
//! beyond what the owner chose to display.

use std::path::{Path, PathBuf};

use pk_cli_core::CliError;
use serde::{Deserialize, Serialize};

use crate::app::{App, What};

#[derive(Debug, Default, Serialize, Deserialize)]
pub struct State {
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub shown: Option<What>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub shown_at: Option<String>,
    /// The scene the daemon returns to and keeps live.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub ambient: Option<What>,
}

fn path(app: &App) -> Result<PathBuf, CliError> {
    Ok(app.state_dir()?.join("state.json"))
}

pub fn load(app: &App) -> State {
    path(app).map(|p| load_from(&p)).unwrap_or_default()
}

/// The state in `p`, or none yet. A file this build cannot read (written
/// by another release, or damaged) is moved aside to `state.json.bad` with
/// a note on stderr, rather than silently replaced by the next save.
fn load_from(p: &Path) -> State {
    let Ok(text) = std::fs::read_to_string(p) else {
        return State::default();
    };
    match serde_json::from_str(&text) {
        Ok(st) => st,
        Err(e) => {
            let bad = p.with_extension("json.bad");
            let kept = match std::fs::rename(p, &bad) {
                Ok(()) => format!("kept as {}", bad.display()),
                Err(_) => "left in place".to_string(),
            };
            eprintln!(
                "{} could not be read ({e}); {kept}, starting with no ambient scene",
                p.display()
            );
            State::default()
        }
    }
}

pub fn save(app: &App, st: &State) -> Result<(), CliError> {
    let p = path(app)?;
    if let Some(dir) = p.parent() {
        std::fs::create_dir_all(dir)
            .map_err(|e| CliError::Other(format!("creating {}: {e}", dir.display())))?;
    }
    let tmp = p.with_extension("json.tmp");
    std::fs::write(
        &tmp,
        serde_json::to_vec_pretty(st).expect("state serializes"),
    )
    .and_then(|_| std::fs::rename(&tmp, &p))
    .map_err(|e| CliError::Other(format!("writing {}: {e}", p.display())))
}

/// Best effort: a failure to remember never fails the display itself.
pub fn record_shown(app: &App, what: &What) {
    let mut st = load(app);
    // A data URI or stdin cannot be replayed; remember nothing rather than a broken entry.
    if let What::Media { src, .. } = what {
        if src == "-" || src.starts_with("data:") {
            st.shown = None;
            let _ = save(app, &st);
            return;
        }
    }
    st.shown = Some(what.clone());
    st.shown_at = Some(crate::config::now_rfc3339());
    let _ = save(app, &st);
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn an_unreadable_state_file_is_kept_aside_not_dropped() {
        let dir = std::env::temp_dir().join(format!("pixoo-state-test-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let p = dir.join("state.json");

        assert!(
            load_from(&p).ambient.is_none(),
            "no file yet is an empty state"
        );

        let good = r#"{"ambient": {"kind": "text", "text": "hi"}}"#;
        std::fs::write(&p, good).unwrap();
        assert!(matches!(load_from(&p).ambient, Some(What::Text { .. })));

        // A scene key this build does not know, as a newer release might write.
        let newer =
            r#"{"ambient": {"kind": "scene", "scene": {"layers": [], "sparkle_layers": []}}}"#;
        std::fs::write(&p, newer).unwrap();
        assert!(load_from(&p).ambient.is_none());
        assert!(!p.exists());
        assert_eq!(
            std::fs::read_to_string(dir.join("state.json.bad")).unwrap(),
            newer
        );
        std::fs::remove_dir_all(&dir).unwrap();
    }
}
