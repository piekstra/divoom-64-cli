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
    /// The panel's own screen the daemon is held off, such as `clock` (the
    /// daemon reports it as `panel:clock`), so a restarted daemon leaves the
    /// panel on it.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub held: Option<String>,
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

/// Read, change and write the state as one step. The daemon and the
/// command line both write it, so the step holds an exclusive lock on
/// `state.lock` beside it: without one, two writers raced on a shared
/// temporary file, and one's change was lost.
pub fn update(app: &App, change: impl FnOnce(&mut State)) -> Result<(), CliError> {
    update_at(&path(app)?, change)
}

fn update_at(p: &Path, change: impl FnOnce(&mut State)) -> Result<(), CliError> {
    let dir = p.parent().unwrap_or(Path::new("."));
    std::fs::create_dir_all(dir)
        .map_err(|e| CliError::Other(format!("creating {}: {e}", dir.display())))?;
    let lock_path = dir.join("state.lock");
    let lock = std::fs::OpenOptions::new()
        .create(true)
        .truncate(false)
        .write(true)
        .open(&lock_path)
        .map_err(|e| CliError::Other(format!("opening {}: {e}", lock_path.display())))?;
    lock.lock()
        .map_err(|e| CliError::Other(format!("locking {}: {e}", lock_path.display())))?;
    let mut st = load_from(p);
    change(&mut st);
    // Unique per process and call, though the lock already serializes writers.
    static SEQ: std::sync::atomic::AtomicU32 = std::sync::atomic::AtomicU32::new(0);
    let n = SEQ.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
    let tmp = p.with_extension(format!("json.{}-{n}.tmp", std::process::id()));
    let written = std::fs::write(
        &tmp,
        serde_json::to_vec_pretty(&st).expect("state serializes"),
    )
    .and_then(|_| std::fs::rename(&tmp, p));
    if written.is_err() {
        let _ = std::fs::remove_file(&tmp);
    }
    written.map_err(|e| CliError::Other(format!("writing {}: {e}", p.display())))
}

/// Best effort: a failure to remember never fails the display itself.
pub fn record_shown(app: &App, what: &What) {
    let _ = update(app, |st| {
        // A data URI or stdin cannot be replayed; remember nothing rather than a broken entry.
        if let What::Media { src, .. } = what {
            if src == "-" || src.starts_with("data:") {
                st.shown = None;
                return;
            }
        }
        st.shown = Some(what.clone());
        st.shown_at = Some(crate::config::now_rfc3339());
    });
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

    #[test]
    fn concurrent_updates_all_land() {
        let dir = std::env::temp_dir().join(format!("pixoo-state-race-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        let p = dir.join("state.json");
        // Each writer appends to `shown_at`; a lost update drops a mark.
        let threads: Vec<_> = (0..8)
            .map(|i| {
                let p = p.clone();
                std::thread::spawn(move || {
                    for j in 0..20 {
                        update_at(&p, |st| {
                            let mut marks = st.shown_at.take().unwrap_or_default();
                            marks.push_str(&format!("{i}.{j};"));
                            st.shown_at = Some(marks);
                        })
                        .unwrap();
                    }
                })
            })
            .collect();
        for t in threads {
            t.join().unwrap();
        }
        let marks = load_from(&p).shown_at.unwrap();
        assert_eq!(marks.matches(';').count(), 160);
        let leftovers: Vec<_> = std::fs::read_dir(&dir)
            .unwrap()
            .filter_map(|e| e.ok())
            .map(|e| e.file_name().to_string_lossy().to_string())
            .filter(|n| n.ends_with(".tmp"))
            .collect();
        assert!(leftovers.is_empty(), "{leftovers:?}");
        std::fs::remove_dir_all(&dir).unwrap();
    }
}
