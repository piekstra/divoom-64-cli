//! What is on the panel, and the ambient scene the daemon keeps current.
//! Kept in `state/state.json` beside the config: no secrets, no personal data
//! beyond what the owner chose to display.

use std::path::PathBuf;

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
    path(app)
        .ok()
        .and_then(|p| std::fs::read_to_string(p).ok())
        .and_then(|s| serde_json::from_str(&s).ok())
        .unwrap_or_default()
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
