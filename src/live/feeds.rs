//! Running a feed once: fetch its data, turn it into something to show.

use std::collections::hash_map::DefaultHasher;
use std::collections::HashMap;
use std::hash::{Hash, Hasher};
use std::io::Read;
use std::process::{Command, Stdio};
use std::time::{Duration, Instant};

use pk_cli_core::CliError;
use serde::Serialize;
use serde_json::{Map, Value};

use super::music::{self, Track};
use super::notify::Notification;
use crate::app::What;
use crate::config::{Feed, FeedSource, MusicMode};
use crate::render::scene::{Scene, SCHEMA};
use crate::render::templates;

/// What one poll produced. Short-lived, so its size does not matter.
#[derive(Debug)]
#[allow(clippy::large_enum_variant)]
pub enum Update {
    /// New content for the panel. `key` identifies it, so unchanged data is not resent.
    Show {
        what: What,
        key: u64,
        summary: String,
    },
    Notify(Notification),
    /// The source has nothing to show (music stopped): give the panel back.
    Idle,
    /// Music started (true) or stopped (false); the ambient scene shows or
    /// drops its music layers.
    Music(bool),
}

const COMMAND_TIMEOUT: Duration = Duration::from_secs(30);
const MAX_OUTPUT: usize = 1024 * 1024;

pub fn default_interval(f: &Feed) -> u64 {
    f.interval.unwrap_or(match f.source {
        FeedSource::Music { .. } => 3,
        _ => 60,
    })
}

fn hash_of(v: &impl Hash) -> u64 {
    let mut h = DefaultHasher::new();
    v.hash(&mut h);
    h.finish()
}

pub fn run_command(cmd: &str) -> Result<String, CliError> {
    let mut child = Command::new("/bin/sh")
        .arg("-c")
        .arg(cmd)
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|e| CliError::Other(format!("running the feed command: {e}")))?;
    let mut stdout = child.stdout.take().expect("piped");
    let reader = std::thread::spawn(move || {
        let mut buf = Vec::new();
        let _ = (&mut stdout).take(MAX_OUTPUT as u64).read_to_end(&mut buf);
        buf
    });
    let start = Instant::now();
    let status = loop {
        if let Some(s) = child
            .try_wait()
            .map_err(|e| CliError::Other(e.to_string()))?
        {
            break s;
        }
        if start.elapsed() > COMMAND_TIMEOUT {
            let _ = child.kill();
            let _ = child.wait();
            return Err(CliError::Upstream(format!(
                "the feed command ran longer than {}s",
                COMMAND_TIMEOUT.as_secs()
            )));
        }
        std::thread::sleep(Duration::from_millis(50));
    };
    let out = reader.join().unwrap_or_default();
    if !status.success() {
        let mut err = String::new();
        if let Some(mut e) = child.stderr.take() {
            let _ = e.read_to_string(&mut err);
        }
        return Err(CliError::Upstream(format!(
            "the feed command exited {}: {}",
            status.code().unwrap_or(-1),
            err.lines().next().unwrap_or("").trim()
        )));
    }
    Ok(String::from_utf8_lossy(&out).into_owned())
}

fn fetch_http(url: &str, header_env: Option<&str>) -> Result<Value, CliError> {
    if header_env.is_some() {
        // A credential travels with this request: never over plain HTTP to another host.
        pk_cli_core::transport::require_secure_url(url)?;
    }
    let client = pk_cli_http::client("pixoo", env!("CARGO_PKG_VERSION"))?;
    let mut req = client.get(url);
    if let Some(var) = header_env {
        let h = std::env::var(var)
            .map_err(|_| CliError::Usage(format!("environment variable {var} is not set")))?;
        let (name, value) = h
            .split_once(':')
            .ok_or_else(|| CliError::Usage(format!("{var} must hold \"Header-Name: value\"")))?;
        req = req.header(name.trim(), value.trim());
    }
    let resp = req
        .send()
        .map_err(|e| CliError::Upstream(format!("fetching the feed: {e}")))?;
    pk_cli_http::json_response(resp)
}

/// Flatten JSON into {placeholder} values: `a`, `a.b`, `list.0`.
pub fn flatten(v: &Value) -> HashMap<String, String> {
    fn walk(prefix: &str, v: &Value, out: &mut HashMap<String, String>) {
        match v {
            Value::Object(m) => {
                for (k, x) in m {
                    let key = if prefix.is_empty() {
                        k.clone()
                    } else {
                        format!("{prefix}.{k}")
                    };
                    walk(&key, x, out);
                }
            }
            Value::Array(a) => {
                for (i, x) in a.iter().enumerate().take(50) {
                    walk(&format!("{prefix}.{i}"), x, out);
                }
            }
            Value::String(s) => {
                out.insert(prefix.to_string(), s.clone());
            }
            Value::Null => {}
            other => {
                out.insert(prefix.to_string(), other.to_string());
            }
        }
    }
    let mut out = HashMap::new();
    walk("", v, &mut out);
    out
}

/// Turn a feed's data into an update.
pub fn interpret(feed: &Feed, data: Value) -> Result<Option<Update>, CliError> {
    if let Value::Object(m) = &data {
        if let Some(n) = m.get("notify") {
            let n: Notification = serde_json::from_value(n.clone())
                .map_err(|e| CliError::Usage(format!("`notify` in the feed output: {e}")))?;
            return Ok(Some(Update::Notify(n)));
        }
        if let Some(s) = m
            .get("scene")
            .or_else(|| m.contains_key("layers").then_some(&data))
        {
            let scene = Scene::parse(s.clone())?;
            let key = hash_of(&s.to_string());
            return Ok(Some(Update::Show {
                what: What::Scene {
                    scene,
                    base_dir: crate::app::cwd().display().to_string(),
                    vars: HashMap::new(),
                },
                key,
                summary: "scene".into(),
            }));
        }
    }
    let mut vars = flatten(&data);
    if vars.is_empty() {
        return Ok(None);
    }
    vars.entry("label".into())
        .or_insert_with(|| feed.name.clone());
    let scene_value = match &feed.scene {
        Some(s) => s.clone(),
        None => {
            let name = feed.template.as_deref().unwrap_or("status");
            let t = templates::TEMPLATES
                .iter()
                .find(|t| t.name == name)
                .ok_or_else(|| {
                    CliError::Usage(format!("feed `{}`: no template `{name}`", feed.name))
                })?;
            let params: HashMap<String, String> = vars
                .iter()
                .filter(|(k, _)| t.params.contains(&k.as_str()))
                .map(|(k, v)| (k.clone(), v.clone()))
                .collect();
            templates::build(name, &params)?
        }
    };
    let scene = Scene::parse(scene_value)?;
    let mut sorted: Vec<(&String, &String)> = vars.iter().collect();
    sorted.sort();
    let key = hash_of(&(feed.name.clone(), format!("{sorted:?}")));
    let summary = vars
        .get("value")
        .or_else(|| vars.get("text"))
        .cloned()
        .unwrap_or_default();
    Ok(Some(Update::Show {
        what: What::Scene {
            scene,
            base_dir: crate::app::cwd().display().to_string(),
            vars,
        },
        key,
        summary,
    }))
}

/// Text output becomes {text}, {value} (its first line) and {detail} (the rest).
pub fn text_to_value(out: &str) -> Value {
    let t = out.trim();
    if t.is_empty() {
        return Value::Null;
    }
    if let Ok(v) = serde_json::from_str::<Value>(t) {
        if v.is_object() {
            return v;
        }
    }
    let mut lines = t.lines();
    let first = lines.next().unwrap_or("").trim().to_string();
    let rest: Vec<&str> = lines.collect();
    let mut m = Map::new();
    m.insert("text".into(), Value::String(t.to_string()));
    m.insert("value".into(), Value::String(first));
    if !rest.is_empty() {
        m.insert(
            "detail".into(),
            Value::String(rest.join(" ").trim().to_string()),
        );
    }
    Value::Object(m)
}

/// What the music watcher remembers between polls.
#[derive(Default)]
pub struct MusicMemo {
    pub track: Option<Track>,
    pub gif: Option<String>,
}

/// Why a music feed in `ambient` mode would change nothing on the panel
/// now, if it would: it only adds the ambient scene's `music_layers`.
pub fn ambient_music_gap(app: &crate::app::App, feed: &Feed) -> Option<String> {
    if !matches!(
        feed.source,
        FeedSource::Music {
            mode: MusicMode::Ambient,
            ..
        }
    ) {
        return None;
    }
    match crate::state::load(app).ambient {
        Some(What::Scene { scene, .. }) if !scene.music_layers.is_empty() => None,
        Some(_) => Some("the ambient scene has no music_layers, so mode ambient changes nothing yet; @fireplace has notes".into()),
        None => Some("no ambient scene is set, so mode ambient changes nothing yet: `pixoo ambient set @fireplace`".into()),
    }
}

pub fn music_update(
    mode: MusicMode,
    track: Option<Track>,
    memo: &mut MusicMemo,
    giphy_key: Option<&str>,
) -> Result<Option<Update>, CliError> {
    if mode == MusicMode::Ambient {
        let was = memo.track.is_some();
        let now = track.is_some();
        memo.track = track;
        return Ok((was != now).then_some(Update::Music(now)));
    }
    let Some(t) = track else {
        let was_playing = memo.track.take().is_some();
        return Ok(was_playing.then_some(Update::Idle));
    };
    if memo.track.as_ref().is_some_and(|m| m.id == t.id) {
        return Ok(None);
    }
    let want_gif = match mode {
        MusicMode::Gif => true,
        MusicMode::Art | MusicMode::Ambient => false,
        MusicMode::Auto => giphy_key.is_some(),
    };
    let mut gif = None;
    if want_gif {
        match giphy_key {
            Some(k) => gif = music::find_gif(k, &t)?,
            None => {
                return Err(
                    CliError::Auth("music mode `gif` needs a GIPHY API key".into()).with_remedy(
                        "store one with `pixoo auth set-credential --stdin`, or set GIPHY_API_KEY",
                    ),
                )
            }
        }
    }
    let mut p = HashMap::new();
    p.insert("title".to_string(), t.title.clone());
    p.insert("artist".to_string(), t.artist.clone());
    let template = match (&gif, t.art.is_empty()) {
        (Some(g), _) => {
            p.insert("gif".to_string(), g.clone());
            "now-playing-gif"
        }
        (None, false) => {
            p.insert("art".to_string(), t.art.clone());
            "now-playing"
        }
        (None, true) => {
            p.insert("label".into(), "NOW PLAYING".into());
            p.insert("value".into(), "♪".into());
            p.insert("detail".into(), format!("{} - {}", t.title, t.artist));
            p.remove("title");
            p.remove("artist");
            "status"
        }
    };
    let scene = Scene::parse(templates::build(template, &p)?)?;
    let key = hash_of(&t.id);
    let summary = format!("{} - {}", t.title, t.artist);
    memo.gif = gif;
    memo.track = Some(t);
    Ok(Some(Update::Show {
        what: What::Scene {
            scene,
            base_dir: String::new(),
            vars: HashMap::new(),
        },
        key,
        summary,
    }))
}

/// Poll a non-music feed once.
pub fn poll(feed: &Feed) -> Result<Option<Update>, CliError> {
    let data = match &feed.source {
        FeedSource::Command { command } => text_to_value(&run_command(command)?),
        FeedSource::Http {
            url,
            header_env,
            select,
        } => {
            let v = fetch_http(url, header_env.as_deref())?;
            match select {
                Some(ptr) => v.pointer(ptr).cloned().ok_or_else(|| {
                    CliError::NotFound(format!(
                        "feed `{}`: nothing at {ptr} in the answer",
                        feed.name
                    ))
                })?,
                None => v,
            }
        }
        FeedSource::Music { .. } => {
            return Err(CliError::Other(
                "music feeds are polled by the music watcher".into(),
            ))
        }
    };
    if data.is_null() {
        return Ok(None);
    }
    interpret(feed, data)
}

#[derive(Debug, Serialize)]
pub struct FeedTest {
    pub schema: &'static str,
    pub feed: String,
    pub result: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub summary: Option<String>,
}

pub fn validate_feed(f: &Feed) -> Result<(), CliError> {
    if f.name.trim().is_empty()
        || !f
            .name
            .chars()
            .all(|c| c.is_ascii_alphanumeric() || c == '-' || c == '_')
    {
        return Err(CliError::Usage(
            "feed names use letters, digits, - and _".into(),
        ));
    }
    if let Some(i) = f.interval {
        if i == 0 || i > 86_400 {
            return Err(CliError::Usage("interval must be 1-86400 seconds".into()));
        }
    }
    if let Some(t) = &f.template {
        if !templates::names().contains(&t.as_str()) {
            return Err(CliError::Usage(format!(
                "no template `{t}` — one of: {}",
                templates::names().join(", ")
            )));
        }
    }
    if let Some(s) = &f.scene {
        let mut s = s.clone();
        if s.get("schema").is_none() {
            s["schema"] = Value::String(SCHEMA.into());
        }
        Scene::parse(s)?;
    }
    match &f.source {
        FeedSource::Command { command } if command.trim().is_empty() => {
            Err(CliError::Usage("command is empty".into()))
        }
        FeedSource::Http {
            url, header_env, ..
        } => {
            if !(url.starts_with("https://") || url.starts_with("http://")) {
                return Err(CliError::Usage(format!("`{url}` is not an http(s) URL")));
            }
            match header_env {
                Some(_) => pk_cli_core::transport::require_secure_url(url).map(|_| ()),
                None => Ok(()),
            }
        }
        _ => Ok(()),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn feed(v: Value) -> Feed {
        serde_json::from_value(v).unwrap()
    }

    fn track(id: &str) -> crate::live::music::Track {
        crate::live::music::Track {
            player: "Spotify",
            id: id.into(),
            title: "Song".into(),
            artist: "Band".into(),
            album: String::new(),
            art: String::new(),
        }
    }

    #[test]
    fn ambient_music_mode_reports_only_starts_and_stops() {
        let mut memo = MusicMemo::default();
        let mut step = |t: Option<&str>| {
            music_update(MusicMode::Ambient, t.map(track), &mut memo, None).unwrap()
        };
        assert!(matches!(step(Some("a")), Some(Update::Music(true))));
        assert!(step(Some("a")).is_none());
        assert!(
            step(Some("b")).is_none(),
            "a new song is still music playing"
        );
        assert!(matches!(step(None), Some(Update::Music(false))));
        assert!(step(None).is_none());
    }

    #[test]
    fn text_output_becomes_value_and_detail() {
        let v = text_to_value("3 open\nreviews waiting on you\n");
        assert_eq!(v["value"], "3 open");
        assert_eq!(v["detail"], "reviews waiting on you");
        assert!(text_to_value("  ").is_null());
        assert_eq!(text_to_value("{\"value\": \"ok\"}")["value"], "ok");
    }

    #[test]
    fn flatten_names_nested_values() {
        let m = flatten(&json!({"a": {"b": 1}, "list": ["x"], "n": null}));
        assert_eq!(m["a.b"], "1");
        assert_eq!(m["list.0"], "x");
        assert!(!m.contains_key("n"));
    }

    #[test]
    fn data_fills_the_status_template() {
        let f = feed(json!({"name": "ci", "kind": "command", "command": "true"}));
        let u = interpret(
            &f,
            json!({"value": "PASS", "detail": "main is green", "color": "#00ff00"}),
        )
        .unwrap()
        .unwrap();
        match u {
            Update::Show {
                what: What::Scene { scene, vars, .. },
                summary,
                ..
            } => {
                assert_eq!(summary, "PASS");
                assert_eq!(vars["label"], "ci");
                assert!(!scene.layers.is_empty());
            }
            other => panic!("{other:?}"),
        }
    }

    #[test]
    fn notify_and_scene_outputs_are_recognised() {
        let f = feed(json!({"name": "app", "kind": "command", "command": "true"}));
        assert!(matches!(
            interpret(&f, json!({"notify": {"text": "hi"}})).unwrap(),
            Some(Update::Notify(_))
        ));
        let u = interpret(&f, json!({"layers": [{"type": "rect", "color": "red"}]})).unwrap();
        assert!(matches!(u, Some(Update::Show { summary, .. }) if summary == "scene"));
    }

    #[test]
    fn same_data_same_key() {
        let f = feed(json!({"name": "a", "kind": "command", "command": "true"}));
        let k = |v: Value| match interpret(&f, v).unwrap().unwrap() {
            Update::Show { key, .. } => key,
            _ => 0,
        };
        assert_eq!(
            k(json!({"value": "1", "x": "2"})),
            k(json!({"x": "2", "value": "1"}))
        );
        assert_ne!(k(json!({"value": "1"})), k(json!({"value": "2"})));
    }

    #[test]
    fn feeds_are_validated() {
        assert!(validate_feed(&feed(
            json!({"name": "bad name", "kind": "command", "command": "x"})
        ))
        .is_err());
        assert!(validate_feed(&feed(
            json!({"name": "a", "kind": "http", "url": "http://example.com", "header_env": "TOKEN"})
        ))
        .is_err());
        validate_feed(&feed(
            json!({"name": "a", "kind": "http", "url": "http://192.0.2.10/state"}),
        ))
        .unwrap();
        assert!(validate_feed(&feed(
            json!({"name": "a", "kind": "http", "url": "ftp://x"})
        ))
        .is_err());
        assert!(validate_feed(&feed(
            json!({"name": "a", "kind": "command", "command": "x", "template": "nope"})
        ))
        .is_err());
        assert!(validate_feed(&feed(
            json!({"name": "a", "kind": "command", "command": "x", "interval": 0})
        ))
        .is_err());
        validate_feed(&feed(json!({"name": "a", "kind": "music"}))).unwrap();
    }

    #[test]
    fn commands_run_with_a_shell() {
        assert_eq!(run_command("printf hi").unwrap(), "hi");
        assert!(run_command("exit 3").is_err());
    }
}
