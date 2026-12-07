//! What is playing on this Mac (Spotify or Apple Music), and a GIF to match.
//!
//! Asking a player needs macOS Automation permission for whichever program
//! runs `pixoo` (a terminal, or the daemon itself). macOS asks once; until
//! someone answers, the call waits. Callers stop asking after the first
//! refusal or timeout rather than raising the request again.

use std::io::Read;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::time::{Duration, Instant};

use pk_cli_core::CliError;
use serde::Serialize;

use crate::config::MusicPlayer;

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct Track {
    pub player: &'static str,
    pub id: String,
    pub title: String,
    pub artist: String,
    pub album: String,
    /// URL (Spotify) or file path (Music) of the cover; empty when none.
    pub art: String,
}

#[derive(Debug)]
pub enum MusicError {
    /// macOS refused Automation access, or nobody answered its prompt in time.
    Permission(String),
    Other(String),
}

impl From<MusicError> for CliError {
    fn from(e: MusicError) -> Self {
        match e {
            MusicError::Permission(m) => CliError::Auth(m).with_remedy(
                "allow it under System Settings → Privacy & Security → Automation, then try again",
            ),
            MusicError::Other(m) => CliError::Other(m),
        }
    }
}

fn app_installed(name: &str) -> bool {
    let home = std::env::var_os("HOME")
        .map(PathBuf::from)
        .unwrap_or_default();
    [
        PathBuf::from("/Applications"),
        home.join("Applications"),
        PathBuf::from("/System/Applications"),
    ]
    .iter()
    .any(|d| d.join(format!("{name}.app")).exists())
}

/// Run AppleScript with a timeout; a hung prompt does not hang the caller.
fn osascript(script: &str, timeout: Duration) -> Result<String, MusicError> {
    let mut child = Command::new("/usr/bin/osascript")
        .arg("-e")
        .arg(script)
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|e| MusicError::Other(format!("running osascript: {e}")))?;
    let start = Instant::now();
    loop {
        match child.try_wait() {
            Ok(Some(status)) => {
                let mut out = String::new();
                let mut err = String::new();
                if let Some(mut s) = child.stdout.take() {
                    let _ = s.read_to_string(&mut out);
                }
                if let Some(mut s) = child.stderr.take() {
                    let _ = s.read_to_string(&mut err);
                }
                if status.success() {
                    return Ok(out.trim_end_matches('\n').to_string());
                }
                if err.contains("-1743") || err.contains("Not authorized") {
                    return Err(MusicError::Permission(
                        "macOS has not allowed pixoo to read what your music player is playing"
                            .into(),
                    ));
                }
                return Err(MusicError::Other(format!("osascript: {}", err.trim())));
            }
            Ok(None) if start.elapsed() > timeout => {
                let _ = child.kill();
                let _ = child.wait();
                return Err(MusicError::Permission(
                    "asking the music player timed out — macOS is probably waiting for someone to allow Automation access".into(),
                ));
            }
            Ok(None) => std::thread::sleep(Duration::from_millis(50)),
            Err(e) => return Err(MusicError::Other(e.to_string())),
        }
    }
}

const SEP: char = '\u{1F}';

fn spotify() -> Result<Option<Track>, MusicError> {
    if !app_installed("Spotify") {
        return Ok(None);
    }
    let script = format!(
        r#"if application "Spotify" is running then
  tell application "Spotify"
    if player state is playing then
      set t to current track
      return (id of t) & "{s}" & (name of t) & "{s}" & (artist of t) & "{s}" & (album of t) & "{s}" & (artwork url of t)
    end if
  end tell
end if
return """#,
        s = SEP
    );
    let out = osascript(&script, Duration::from_secs(20))?;
    Ok(parse("spotify", &out))
}

fn apple_music(art_dir: &Path) -> Result<Option<Track>, MusicError> {
    let art = art_dir.join("music-art.bin");
    let script = format!(
        r#"if application "Music" is running then
  tell application "Music"
    if player state is playing then
      set t to current track
      set artPath to ""
      try
        set d to raw data of artwork 1 of t
        set f to open for access POSIX file "{art}" with write permission
        set eof f to 0
        write d to f
        close access f
        set artPath to "{art}"
      end try
      return (persistent ID of t) & "{s}" & (name of t) & "{s}" & (artist of t) & "{s}" & (album of t) & "{s}" & artPath
    end if
  end tell
end if
return """#,
        s = SEP,
        art = art.display()
    );
    let out = osascript(&script, Duration::from_secs(20))?;
    Ok(parse("music", &out))
}

fn parse(player: &'static str, out: &str) -> Option<Track> {
    let parts: Vec<&str> = out.split(SEP).collect();
    if parts.len() < 5 || parts[0].is_empty() {
        return None;
    }
    Some(Track {
        player,
        id: parts[0].to_string(),
        title: parts[1].to_string(),
        artist: parts[2].to_string(),
        album: parts[3].to_string(),
        art: parts[4].to_string(),
    })
}

/// The playing track, if any. `art_dir` receives Apple Music's cover file.
pub fn now_playing(player: MusicPlayer, art_dir: &Path) -> Result<Option<Track>, MusicError> {
    if !cfg!(target_os = "macos") {
        return Err(MusicError::Other(
            "now-playing detection works on macOS only".into(),
        ));
    }
    let _ = std::fs::create_dir_all(art_dir);
    match player {
        MusicPlayer::Spotify => spotify(),
        MusicPlayer::Music => apple_music(art_dir),
        MusicPlayer::Auto => match spotify()? {
            Some(t) => Ok(Some(t)),
            None => apple_music(art_dir),
        },
    }
}

/// A GIF for the track from GIPHY: the artist and title first, then the
/// artist, then something generic. Returns the GIF's URL.
pub fn find_gif(key: &str, t: &Track) -> Result<Option<String>, CliError> {
    let client = pk_cli_http::client("pixoo", env!("CARGO_PKG_VERSION"))?;
    let queries = [
        format!("{} {}", t.artist, t.title),
        t.artist.clone(),
        "music dance".to_string(),
    ];
    for q in queries.iter().filter(|q| !q.trim().is_empty()) {
        let resp = client
            .get("https://api.giphy.com/v1/gifs/search")
            .query(&[
                ("api_key", key),
                ("q", q.as_str()),
                ("limit", "5"),
                ("rating", "pg"),
                ("lang", "en"),
            ])
            .send()
            .map_err(|_| CliError::Upstream("GIPHY search failed (network)".into()))?;
        match resp.status().as_u16() {
            401 | 403 => {
                return Err(CliError::Auth("GIPHY refused the API key".into())
                    .with_remedy("store a valid key with `pixoo auth set-credential --stdin`"))
            }
            429 => {
                return Err(CliError::Upstream(
                    "GIPHY rate limit reached; try again later".into(),
                ))
            }
            s if s >= 400 => {
                return Err(CliError::Upstream(format!(
                    "GIPHY search answered HTTP {s}"
                )))
            }
            _ => {}
        }
        let v: serde_json::Value = resp.json().map_err(|_| {
            CliError::Upstream("GIPHY answered with something other than JSON".into())
        })?;
        if let Some(url) = pick_gif(&v) {
            return Ok(Some(url));
        }
    }
    Ok(None)
}

/// The best rendition for a 64-pixel panel: small but not tiny.
pub fn pick_gif(v: &serde_json::Value) -> Option<String> {
    let first = v["data"].as_array()?.first()?;
    for r in ["fixed_width", "fixed_height", "downsized", "original"] {
        if let Some(u) = first["images"][r]["url"].as_str() {
            if !u.is_empty() {
                return Some(u.to_string());
            }
        }
    }
    None
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn parses_player_output() {
        let line = format!("id1{SEP}Song{SEP}Band{SEP}Album{SEP}https://example.com/a.jpg");
        let t = parse("spotify", &line).unwrap();
        assert_eq!(t.title, "Song");
        assert_eq!(t.art, "https://example.com/a.jpg");
        assert!(parse("spotify", "").is_none());
    }

    #[test]
    fn picks_the_fixed_width_rendition() {
        let v = json!({"data": [{"images": {"original": {"url": "https://example.com/o.gif"}, "fixed_width": {"url": "https://example.com/w.gif"}}}]});
        assert_eq!(pick_gif(&v).unwrap(), "https://example.com/w.gif");
        assert!(pick_gif(&json!({"data": []})).is_none());
    }
}
