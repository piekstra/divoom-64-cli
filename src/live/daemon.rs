//! `pixoo daemon run`: the one process that owns the panel while it runs.
//!
//! It polls the configured feeds, keeps the ambient scene's clock current,
//! shows notifications over whatever is on screen and then restores it, and
//! listens on 127.0.0.1 for apps to post notifications, pictures and scenes.
//!
//! What is on screen: the latest feed or webhook content ("base"); with
//! none, the ambient scene; a notification covers either until it expires.

use std::io::Read;
use std::sync::mpsc::{self, Receiver, Sender};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

use pk_cli_core::CliError;
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};

use super::feeds::{self, MusicMemo, Update};
use super::music;
use super::notify::Notification;
use crate::app::{App, What};
use crate::config::{Feed, FeedSource};
use crate::device::Device;
use std::sync::atomic::{AtomicBool, Ordering};

pub const TOKEN_ENV: &str = "PIXOO_WEBHOOK_TOKEN";
const MAX_BODY: u64 = 2 * 1024 * 1024;

/// A request the webhook hands to the main loop.
#[derive(Debug, Deserialize)]
#[serde(tag = "op", rename_all = "snake_case")]
pub enum Event {
    Notify(Notification),
    Show {
        what: What,
    },
    Ambient {
        what: Option<What>,
    },
    Clear,
    /// Send the panel-drawn text again: the panel drops it when some
    /// settings change (the hour format, at least).
    RedrawText,
}

#[derive(Debug, Clone, Serialize, Default)]
pub struct Status {
    pub schema: &'static str,
    pub version: &'static str,
    pub pid: u32,
    pub started_at: String,
    pub device: String,
    /// What is on screen: "ambient", "feed:<name>", "webhook", "notification", or "nothing".
    pub showing: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub showing_detail: Option<String>,
    pub ambient: bool,
    pub feeds: Vec<FeedStatus>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub last_error: Option<String>,
}

#[derive(Debug, Clone, Serialize)]
pub struct FeedStatus {
    pub name: String,
    pub kind: &'static str,
    pub interval: u64,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub last_value: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub last_error: Option<String>,
    /// Set when the feed stopped itself (a permission it was refused).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub stopped: Option<String>,
}

struct Runner {
    feed: Feed,
    next: Instant,
    last_key: Option<u64>,
    memo: MusicMemo,
    status: FeedStatus,
}

impl Runner {
    /// Stop polling until the daemon restarts. A stopped feed hears
    /// nothing, so its music no longer counts as playing.
    fn stop(&mut self, why: String) {
        self.status.stopped = Some(why);
        self.memo.track = None;
    }

    /// A running music feed in `ambient` mode that hears a track.
    fn hears_music(&self) -> bool {
        matches!(
            self.feed.source,
            FeedSource::Music {
                mode: crate::config::MusicMode::Ambient,
                ..
            }
        ) && self.status.stopped.is_none()
            && self.memo.track.is_some()
    }
}

/// Whether the ambient scene should show its music layers: some feed hears
/// music. Derived from the feeds each time, so one that stops or fails
/// cannot leave the notes up, and one feed stopping does not hide another's.
fn music_playing(runners: &[Runner]) -> bool {
    runners.iter().any(Runner::hears_music)
}

fn kind_of(f: &Feed) -> &'static str {
    match f.source {
        FeedSource::Command { .. } => "command",
        FeedSource::Http { .. } => "http",
        FeedSource::Music { .. } => "music",
    }
}

fn url(port: u16, path: &str) -> String {
    format!("http://127.0.0.1:{port}{path}")
}

fn local_client() -> Result<reqwest::blocking::Client, CliError> {
    reqwest::blocking::Client::builder()
        .timeout(Duration::from_millis(1500))
        .no_proxy()
        .build()
        .map_err(|e| CliError::Other(e.to_string()))
}

fn with_token(req: reqwest::blocking::RequestBuilder) -> reqwest::blocking::RequestBuilder {
    match std::env::var(TOKEN_ENV).ok().filter(|t| !t.is_empty()) {
        Some(t) => req.bearer_auth(t),
        None => req,
    }
}

/// The running daemon's status, or None when none answers.
pub fn status(app: &App) -> Option<Value> {
    let c = local_client().ok()?;
    let r = with_token(c.get(url(app.cfg.webhook_port(), "/status")))
        .send()
        .ok()?;
    r.status().is_success().then(|| r.json().ok()).flatten()
}

/// Post an event to a running daemon.
pub fn post(app: &App, path: &str, body: &Value) -> Result<Value, CliError> {
    let c = local_client()?;
    let r = with_token(c.post(url(app.cfg.webhook_port(), path)).json(body))
        .send()
        .map_err(|_| {
            CliError::Upstream("the pixoo daemon is not running".into())
                .with_remedy("start it with `pixoo daemon install` (or `pixoo daemon run`)")
        })?;
    let status = r.status();
    let v: Value = r.json().unwrap_or(Value::Null);
    if !status.is_success() {
        return Err(CliError::Upstream(format!(
            "the daemon refused the request (HTTP {status}): {}",
            v["error"].as_str().unwrap_or("")
        )));
    }
    Ok(v)
}

pub fn hand_ambient(app: &App, what: &What) -> Result<(), CliError> {
    post(app, "/ambient", &json!({"what": what})).map(|_| ())
}

fn giphy_key() -> Option<String> {
    // Read once, off the main loop, with a bound: a keychain dialog nobody
    // answers must not stall the panel.
    let (tx, rx) = mpsc::channel();
    std::thread::spawn(move || {
        let _ = tx.send(crate::secrets::giphy_key());
    });
    rx.recv_timeout(Duration::from_secs(20)).ok().flatten()
}

pub fn run(app: App) -> Result<(), CliError> {
    let port = app.cfg.webhook_port();
    let server = tiny_http::Server::http(("127.0.0.1", port)).map_err(|e| {
        CliError::Other(format!("cannot listen on 127.0.0.1:{port}: {e}")).with_remedy(
            "another pixoo daemon may be running (`pixoo daemon status`), or set `webhook_port`",
        )
    })?;
    let host = app.host()?;
    let state = Arc::new(Mutex::new(Status {
        schema: "pixoo-daemon-status/v1",
        version: env!("CARGO_PKG_VERSION"),
        pid: std::process::id(),
        started_at: crate::config::now_rfc3339(),
        device: host,
        showing: "nothing".into(),
        ..Default::default()
    }));
    let (tx, rx) = mpsc::channel::<Event>();
    let urgent = Arc::new(AtomicBool::new(false));
    {
        let (state, urgent) = (state.clone(), urgent.clone());
        std::thread::spawn(move || serve(server, port, tx, state, urgent));
    }
    log(&format!("listening on 127.0.0.1:{port}"));
    Daemon::new(app, state, urgent).run(rx)
}

fn log(msg: &str) {
    eprintln!("{} {msg}", jiff::Zoned::now().strftime("%Y-%m-%d %H:%M:%S"));
}

struct Daemon {
    app: App,
    dev: Option<Device>,
    state: Arc<Mutex<Status>>,
    runners: Vec<Runner>,
    base: Option<(What, String)>,
    ambient: Option<What>,
    notification_until: Option<Instant>,
    /// Minute last drawn, for live scenes.
    drawn_minute: Option<i8>,
    on_screen_live: bool,
    /// The panel-drawn text of what is on screen, for `RedrawText`.
    on_screen_text: Vec<crate::render::scene::DeviceText>,
    giphy: Option<Option<String>>,
    /// A notification is waiting: stop uploading anything else.
    urgent: Arc<AtomicBool>,
    /// Whether the ambient scene was last drawn with its music layers.
    music_drawn: bool,
}

impl Daemon {
    fn new(app: App, state: Arc<Mutex<Status>>, urgent: Arc<AtomicBool>) -> Self {
        let st = crate::state::load(&app);
        let runners = app
            .cfg
            .feeds
            .iter()
            .filter(|f| f.enabled)
            .map(|f| Runner {
                feed: f.clone(),
                next: Instant::now(),
                last_key: None,
                memo: MusicMemo::default(),
                status: FeedStatus {
                    name: f.name.clone(),
                    kind: kind_of(f),
                    interval: feeds::default_interval(f),
                    last_value: None,
                    last_error: None,
                    stopped: None,
                },
            })
            .collect();
        Self {
            app,
            dev: None,
            state,
            runners,
            base: None,
            ambient: st.ambient,
            notification_until: None,
            drawn_minute: None,
            on_screen_live: false,
            on_screen_text: Vec::new(),
            giphy: None,
            urgent,
            music_drawn: false,
        }
    }

    fn device(&mut self) -> Result<&Device, CliError> {
        if self.dev.is_none() {
            self.dev = Some(self.app.device()?);
        }
        Ok(self.dev.as_ref().expect("just set"))
    }

    fn display(&mut self, what: &What, label: &str, detail: Option<String>) {
        self.display_as(what, what, label, detail)
    }

    /// Show `what`, recording `record` as what was last shown.
    fn display_as(&mut self, what: &What, record: &What, label: &str, detail: Option<String>) {
        let started = std::time::Instant::now();
        let is_notification = label == "notification";
        if is_notification {
            self.urgent.store(false, Ordering::SeqCst);
        }
        let urgent = self.urgent.clone();
        let abort = move || !is_notification && urgent.load(Ordering::SeqCst);
        let result = self.app.prepare(what).and_then(|p| {
            let dev = self.device()?;
            let done = dev.present_unless(&p.anim, &p.device_text, &abort)?;
            Ok((done, p.live, p.anim.frames.len(), p.device_text))
        });
        let result = match result {
            Ok((false, ..)) => {
                // The notification is shown next; this is redrawn when it ends.
                log(&format!("stopped showing {label} for a notification"));
                return;
            }
            Ok((true, live, frames, text)) => Ok((live, frames, text)),
            Err(e) => Err(e),
        };
        let mut st = self.state.lock().expect("status lock");
        match result {
            Ok((live, frames, text)) => {
                log(&format!(
                    "showing {label}: {frames} frame(s) in {:.1} s",
                    started.elapsed().as_secs_f32()
                ));
                self.on_screen_live = live;
                self.on_screen_text = text;
                self.drawn_minute = Some(jiff::Zoned::now().minute());
                st.showing = label.to_string();
                st.showing_detail = detail;
                st.last_error = None;
                drop(st);
                if label != "notification" {
                    crate::state::record_shown(&self.app, record);
                }
            }
            Err(e) => {
                log(&format!("could not show {label}: {}", e.message()));
                st.last_error = Some(e.message().to_string());
                // Reconnect next time: the panel may have restarted or moved.
                self.dev = None;
            }
        }
    }

    fn music_playing(&self) -> bool {
        music_playing(&self.runners)
    }

    fn ambient_has_music(&self) -> bool {
        matches!(&self.ambient, Some(What::Scene { scene, .. }) if !scene.music_layers.is_empty())
    }

    fn show_current(&mut self) {
        if let Some((what, label)) = self.base.clone() {
            self.display(&what, &label, None);
        } else if let Some(a) = self.ambient.clone() {
            let music = self.music_playing() && self.ambient_has_music();
            self.music_drawn = music;
            match &a {
                What::Scene {
                    scene,
                    base_dir,
                    vars,
                } if music => {
                    let drawn = What::Scene {
                        scene: scene.with_music(),
                        base_dir: base_dir.clone(),
                        vars: vars.clone(),
                    };
                    // Recorded as the scene with its music layers still
                    // conditional, so a later restore does not keep the notes.
                    self.display_as(&drawn, &a, "ambient", Some("music playing".into()));
                }
                _ => self.display(&a, "ambient", None),
            }
        } else {
            self.state.lock().expect("status lock").showing = "nothing".into();
        }
    }

    fn notify(&mut self, n: Notification) {
        match n.what() {
            Ok(what) => {
                if n.sound.unwrap_or(false) {
                    if let Ok(d) = self.device() {
                        let _ = d.buzz(120, 80, 400);
                    }
                }
                let detail = Some(n.text.clone());
                self.display(&what, "notification", detail);
                self.notification_until = Some(Instant::now() + Duration::from_secs(n.secs()));
            }
            Err(e) => log(&format!("bad notification: {}", e.message())),
        }
    }

    fn handle(&mut self, ev: Event) {
        match ev {
            Event::Notify(n) => self.notify(n),
            Event::Show { what } => {
                self.base = Some((what, "webhook".into()));
                if self.notification_until.is_none() {
                    self.show_current();
                }
            }
            Event::Ambient { what } => {
                let same = what.is_some()
                    && serde_json::to_value(&what).ok() == serde_json::to_value(&self.ambient).ok()
                    && self.base.is_none()
                    && self.notification_until.is_none()
                    && {
                        let st = self.state.lock().expect("status lock");
                        st.showing == "ambient" && st.last_error.is_none()
                    };
                if same {
                    log("ambient unchanged; already on screen");
                    return;
                }
                self.ambient = what;
                let ambient = self.ambient.clone();
                if let Err(e) = crate::state::update(&self.app, |st| st.ambient = ambient) {
                    log(&format!(
                        "could not save the ambient scene: {}",
                        e.message()
                    ));
                }
                self.base = None;
                if self.notification_until.is_none() {
                    self.show_current();
                }
            }
            Event::RedrawText => {
                if self.on_screen_text.is_empty() {
                    return;
                }
                let text = self.on_screen_text.clone();
                let sent = self.device().and_then(|dev| dev.send_items(&text));
                match sent {
                    Ok(()) => log("sent the panel-drawn text again"),
                    Err(e) => log(&format!(
                        "could not send the panel-drawn text again: {}",
                        e.message()
                    )),
                }
            }
            Event::Clear => {
                self.base = None;
                if self.notification_until.is_none() {
                    self.show_current();
                }
            }
        }
    }

    fn poll_feeds(&mut self) {
        let now = Instant::now();
        for i in 0..self.runners.len() {
            if self.runners[i].status.stopped.is_some() || self.runners[i].next > now {
                continue;
            }
            let interval = self.runners[i].status.interval;
            self.runners[i].next = now + Duration::from_secs(interval);
            let feed = self.runners[i].feed.clone();
            let result = match &feed.source {
                FeedSource::Music { player, mode } => {
                    let art_dir = self
                        .app
                        .state_dir()
                        .unwrap_or_else(|_| std::env::temp_dir());
                    match music::now_playing(*player, &art_dir) {
                        Ok(track) => {
                            let wants_gif = matches!(
                                mode,
                                crate::config::MusicMode::Auto | crate::config::MusicMode::Gif
                            );
                            if self.giphy.is_none() && wants_gif {
                                self.giphy = Some(giphy_key());
                            }
                            let key = self.giphy.clone().flatten();
                            feeds::music_update(
                                *mode,
                                track,
                                &mut self.runners[i].memo,
                                key.as_deref(),
                            )
                        }
                        Err(music::MusicError::Permission(m)) => {
                            // Asking again would raise the same macOS prompt: stop until restarted.
                            log(&format!(
                                "feed {}: {m}; music watching stopped until the daemon restarts",
                                feed.name
                            ));
                            self.runners[i].stop(m);
                            continue;
                        }
                        Err(music::MusicError::Other(m)) => Err(CliError::Other(m)),
                    }
                }
                _ => feeds::poll(&feed),
            };
            match result {
                Ok(None) => self.runners[i].status.last_error = None,
                Ok(Some(Update::Show { what, key, summary })) => {
                    self.runners[i].status.last_error = None;
                    if self.runners[i].last_key == Some(key) {
                        continue;
                    }
                    self.runners[i].last_key = Some(key);
                    self.runners[i].status.last_value = Some(summary.clone());
                    let label = format!("feed:{}", feed.name);
                    self.base = Some((what, label.clone()));
                    if self.notification_until.is_none() {
                        let what = self.base.clone().expect("set above").0;
                        self.display(&what, &label, Some(summary));
                    }
                }
                Ok(Some(Update::Notify(n))) => {
                    let key = {
                        use std::hash::{Hash, Hasher};
                        let mut h = std::collections::hash_map::DefaultHasher::new();
                        format!("{n:?}").hash(&mut h);
                        h.finish()
                    };
                    if self.runners[i].last_key != Some(key) {
                        self.runners[i].last_key = Some(key);
                        self.notify(n);
                    }
                }
                Ok(Some(Update::Music(on))) => {
                    self.runners[i].status.last_error = None;
                    self.runners[i].status.last_value =
                        Some(if on { "playing" } else { "stopped" }.into());
                }
                Ok(Some(Update::Idle)) => {
                    self.runners[i].last_key = None;
                    let mine = format!("feed:{}", feed.name);
                    if self.base.as_ref().is_some_and(|(_, l)| *l == mine) {
                        self.base = None;
                        if self.notification_until.is_none() {
                            self.show_current();
                        }
                    }
                }
                Err(e) => {
                    if self.runners[i].status.last_error.as_deref() != Some(e.message()) {
                        log(&format!("feed {}: {}", feed.name, e.message()));
                    }
                    self.runners[i].status.last_error = Some(e.message().to_string());
                    if e.is_auth() {
                        self.runners[i].stop(e.message().to_string());
                    }
                }
            }
        }
        // Redraw the ambient scene when its music layers should come or go.
        let shows_ambient = self.base.is_none() && self.notification_until.is_none();
        if shows_ambient && self.ambient_has_music() && self.music_playing() != self.music_drawn {
            self.show_current();
        }
        let mut st = self.state.lock().expect("status lock");
        st.feeds = self.runners.iter().map(|r| r.status.clone()).collect();
        st.ambient = self.ambient.is_some();
    }

    fn run(mut self, rx: Receiver<Event>) -> Result<(), CliError> {
        self.show_current();
        loop {
            while let Ok(ev) = rx.try_recv() {
                self.handle(ev);
            }
            if self.notification_until.is_some_and(|t| Instant::now() >= t) {
                self.notification_until = None;
                self.show_current();
            }
            self.poll_feeds();
            let minute = jiff::Zoned::now().minute();
            if self.notification_until.is_none()
                && self.on_screen_live
                && self.drawn_minute != Some(minute)
            {
                self.show_current();
            }
            match rx.recv_timeout(Duration::from_millis(500)) {
                Ok(ev) => self.handle(ev),
                Err(mpsc::RecvTimeoutError::Timeout) => {}
                Err(mpsc::RecvTimeoutError::Disconnected) => {
                    return Err(CliError::Other("the webhook listener stopped".into()));
                }
            }
        }
    }
}

fn respond(req: tiny_http::Request, code: u16, body: Value) {
    let data = body.to_string();
    let resp = tiny_http::Response::from_string(data)
        .with_status_code(code)
        .with_header(
            tiny_http::Header::from_bytes(&b"Content-Type"[..], &b"application/json"[..])
                .expect("static header"),
        );
    let _ = req.respond(resp);
}

fn header<'a>(req: &'a tiny_http::Request, name: &str) -> Option<&'a str> {
    req.headers()
        .iter()
        .find(|h| h.field.as_str().as_str().eq_ignore_ascii_case(name))
        .map(|h| h.value.as_str())
}

fn constant_time_eq(a: &[u8], b: &[u8]) -> bool {
    a.len() == b.len() && a.iter().zip(b).fold(0u8, |acc, (x, y)| acc | (x ^ y)) == 0
}

/// Why a request is refused, before its body is read.
pub fn refusal(
    method: &str,
    host: Option<&str>,
    origin: Option<&str>,
    content_type: Option<&str>,
    auth: Option<&str>,
    port: u16,
    token: Option<&str>,
) -> Option<(u16, &'static str)> {
    // Browsers send Origin on cross-site requests: a web page must never drive the panel.
    if origin.is_some() {
        return Some((403, "requests from web pages are refused"));
    }
    // A DNS-rebinding page arrives with its own host name.
    let ok_host =
        host.is_some_and(|h| h == format!("127.0.0.1:{port}") || h == format!("localhost:{port}"));
    if !ok_host {
        return Some((403, "unexpected Host header"));
    }
    if let Some(t) = token {
        let given = auth.and_then(|a| a.strip_prefix("Bearer ")).unwrap_or("");
        if !constant_time_eq(given.as_bytes(), t.as_bytes()) {
            return Some((401, "missing or wrong bearer token"));
        }
    }
    if method == "POST" && !content_type.is_some_and(|c| c.starts_with("application/json")) {
        return Some((415, "send Content-Type: application/json"));
    }
    None
}

/// `urgent` is raised for a notification, so an upload in progress gives way to it.
fn serve(
    server: tiny_http::Server,
    port: u16,
    tx: Sender<Event>,
    state: Arc<Mutex<Status>>,
    urgent: Arc<AtomicBool>,
) {
    let token = std::env::var(TOKEN_ENV).ok().filter(|t| !t.is_empty());
    for mut req in server.incoming_requests() {
        let method = req.method().as_str().to_string();
        if let Some((code, why)) = refusal(
            &method,
            header(&req, "Host"),
            header(&req, "Origin"),
            header(&req, "Content-Type"),
            header(&req, "Authorization"),
            port,
            token.as_deref(),
        ) {
            log(&format!("refused {method} {}: {why}", req.url()));
            respond(req, code, json!({"error": why}));
            continue;
        }
        let path = req.url().split('?').next().unwrap_or("").to_string();
        if method == "GET" && path == "/status" {
            let st = state.lock().expect("status lock").clone();
            respond(
                req,
                200,
                serde_json::to_value(st).expect("status serializes"),
            );
            continue;
        }
        if method != "POST" {
            respond(req, 405, json!({"error": "use POST (or GET /status)"}));
            continue;
        }
        let mut body = String::new();
        if req
            .as_reader()
            .take(MAX_BODY)
            .read_to_string(&mut body)
            .is_err()
        {
            respond(req, 400, json!({"error": "unreadable body"}));
            continue;
        }
        let v: Value = match serde_json::from_str(&body) {
            Ok(v) => v,
            Err(e) => {
                respond(req, 400, json!({"error": format!("body is not JSON: {e}")}));
                continue;
            }
        };
        match parse_event(&path, v) {
            Ok(ev) => {
                if matches!(ev, Event::Notify(_)) {
                    urgent.store(true, Ordering::SeqCst);
                }
                let _ = tx.send(ev);
                respond(req, 202, json!({"accepted": true}));
            }
            Err(e) => respond(req, 400, json!({"error": e.message()})),
        }
    }
}

/// Map a webhook path and body to an event, validating it fully first.
pub fn parse_event(path: &str, v: Value) -> Result<Event, CliError> {
    let bad = |e: serde_json::Error| CliError::Usage(e.to_string());
    let ev = match path {
        "/notify" => Event::Notify(serde_json::from_value(v).map_err(bad)?),
        "/show" => Event::Show {
            what: serde_json::from_value(v.get("what").cloned().unwrap_or(v)).map_err(bad)?,
        },
        "/ambient" => {
            let w = v.get("what").cloned().unwrap_or(Value::Null);
            Event::Ambient {
                what: if w.is_null() {
                    None
                } else {
                    Some(serde_json::from_value(w).map_err(bad)?)
                },
            }
        }
        "/clear" => Event::Clear,
        "/redraw" => Event::RedrawText,
        other => {
            return Err(CliError::NotFound(format!(
                "no endpoint {other} — /notify, /show, /ambient, /clear, /redraw, /status"
            )))
        }
    };
    match &ev {
        Event::Notify(n) => n.validate()?,
        Event::Show { what } | Event::Ambient { what: Some(what) } => {
            if let What::Scene { scene, .. } = what {
                scene.validate()?;
            }
        }
        _ => {}
    }
    Ok(ev)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::config::{MusicMode, MusicPlayer};

    fn runner(mode: MusicMode, playing: bool) -> Runner {
        let feed = Feed {
            name: "tunes".into(),
            source: FeedSource::Music {
                player: MusicPlayer::Auto,
                mode,
            },
            interval: None,
            template: None,
            scene: None,
            enabled: true,
        };
        Runner {
            next: Instant::now(),
            last_key: None,
            memo: MusicMemo {
                track: playing.then(|| music::Track {
                    player: "Spotify",
                    id: "t".into(),
                    title: "Song".into(),
                    artist: "Band".into(),
                    album: String::new(),
                    art: String::new(),
                }),
                gif: None,
            },
            status: FeedStatus {
                name: feed.name.clone(),
                kind: kind_of(&feed),
                interval: 3,
                last_value: None,
                last_error: None,
                stopped: None,
            },
            feed,
        }
    }

    #[test]
    fn music_counts_only_from_running_ambient_feeds_that_hear_a_track() {
        assert!(!music_playing(&[]));
        assert!(music_playing(&[runner(MusicMode::Ambient, true)]));
        assert!(!music_playing(&[runner(MusicMode::Ambient, false)]));
        // A now-playing feed shows its own picture; it does not add notes.
        assert!(!music_playing(&[runner(MusicMode::Art, true)]));
        assert!(!music_playing(&[runner(MusicMode::Auto, true)]));

        // Stopping a feed (refused permission, failed sign-in) drops its music.
        let mut stopped = runner(MusicMode::Ambient, true);
        stopped.stop("not allowed to control Spotify".into());
        assert!(stopped.memo.track.is_none());
        assert!(!music_playing(&[stopped]));

        // Of two ambient feeds, one stopping leaves the other's music on.
        let mut a = runner(MusicMode::Ambient, true);
        let b = runner(MusicMode::Ambient, true);
        a.stop("refused".into());
        assert!(music_playing(&[a, b]));
    }

    #[test]
    fn web_pages_and_rebinding_are_refused() {
        let ok = |m,
                  o: Option<&str>,
                  h: Option<&str>,
                  ct: Option<&str>,
                  a: Option<&str>,
                  t: Option<&str>| refusal(m, h, o, ct, a, 7464, t);
        assert!(ok(
            "POST",
            None,
            Some("127.0.0.1:7464"),
            Some("application/json"),
            None,
            None
        )
        .is_none());
        assert_eq!(
            ok(
                "POST",
                Some("https://evil.example"),
                Some("127.0.0.1:7464"),
                Some("application/json"),
                None,
                None
            )
            .unwrap()
            .0,
            403
        );
        assert_eq!(
            ok(
                "POST",
                None,
                Some("evil.example:7464"),
                Some("application/json"),
                None,
                None
            )
            .unwrap()
            .0,
            403
        );
        assert_eq!(
            ok(
                "POST",
                None,
                Some("localhost:7464"),
                Some("text/plain"),
                None,
                None
            )
            .unwrap()
            .0,
            415
        );
        assert_eq!(
            ok(
                "GET",
                None,
                Some("localhost:7464"),
                None,
                None,
                Some("s3cret")
            )
            .unwrap()
            .0,
            401
        );
        assert!(ok(
            "GET",
            None,
            Some("localhost:7464"),
            None,
            Some("Bearer s3cret"),
            Some("s3cret")
        )
        .is_none());
    }

    #[test]
    fn events_are_validated() {
        assert!(matches!(
            parse_event("/notify", json!({"text": "hi"})).unwrap(),
            Event::Notify(_)
        ));
        assert!(parse_event("/notify", json!({"text": ""})).is_err());
        assert!(matches!(
            parse_event("/show", json!({"kind": "text", "text": "hi"})).unwrap(),
            Event::Show { .. }
        ));
        assert!(matches!(
            parse_event("/ambient", json!({})).unwrap(),
            Event::Ambient { what: None }
        ));
        assert!(matches!(
            parse_event("/redraw", json!({})).unwrap(),
            Event::RedrawText
        ));
        assert!(parse_event("/nope", json!({})).is_err());
        assert!(parse_event("/show", json!({"kind": "scene", "scene": {"frames": 99}})).is_err());
    }
}
