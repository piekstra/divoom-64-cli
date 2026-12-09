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
        /// Already on the panel (the command line sent it): record it,
        /// send nothing.
        #[serde(default)]
        drawn: bool,
    },
    Ambient {
        what: Option<What>,
    },
    Clear,
    /// Send the panel-drawn text again: the panel drops it when some
    /// settings change (the hour format, at least).
    RedrawText,
    /// The panel shows one of its own screens (a clock face, the
    /// visualizer, the timer): draw nothing over it until something is shown
    /// again, the ambient scene changes or is resumed, or a notification ends.
    Hold {
        screen: String,
    },
    /// End a hold (only the named one, given a screen) and draw what the
    /// daemon would be showing.
    Resume {
        screen: Option<String>,
    },
}

/// The longest screen name `/hold` takes.
const HOLD_NAME_MAX: usize = 32;

fn valid_screen(screen: &str) -> bool {
    !screen.is_empty()
        && screen.len() <= HOLD_NAME_MAX
        && screen
            .chars()
            .all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == '-')
}

/// The HTTP status for a refused request: 404 for an endpoint this daemon
/// does not have, so a newer command line can tell it is talking to an
/// older daemon.
fn refusal_status(e: &CliError) -> u16 {
    if matches!(e, CliError::NotFound(_)) {
        404
    } else {
        400
    }
}

/// Whether a refusal means the daemon is older than this command line: a
/// 404, or the 400 with "no endpoint" that daemons before `refusal_status`
/// sent.
fn from_older_daemon(status: u16, body: &Value) -> bool {
    status == 404
        || (status == 400
            && body["error"]
                .as_str()
                .is_some_and(|e| e.starts_with("no endpoint")))
}

#[derive(Debug, Clone, Serialize, Default)]
pub struct Status {
    pub schema: &'static str,
    pub version: &'static str,
    pub pid: u32,
    pub started_at: String,
    pub device: String,
    /// What is on screen: "ambient", "feed:<name>", "webhook", "shown" (sent
    /// by the command line), "notification", "panel:<screen>" (held off
    /// under `/hold`: one of the panel's own screens, or a picture the
    /// daemon cannot draw again), or "nothing".
    pub showing: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub showing_detail: Option<String>,
    pub ambient: bool,
    pub feeds: Vec<FeedStatus>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub last_error: Option<String>,
    /// Why the hold could not be saved: a restart may then draw over the
    /// panel's screen, or leave it held when it should draw.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub hold_error: Option<String>,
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

/// What asking for the daemon's status found.
enum Probe {
    Running(Value),
    /// Nothing listens on the port: the connection was refused.
    Absent,
    /// Something listens but gave no status: too slow, a token it refused,
    /// another reply. A daemon may well be running.
    Unanswered(String),
}

fn probe(app: &App) -> Probe {
    let c = match local_client() {
        Ok(c) => c,
        Err(e) => return Probe::Unanswered(e.message().to_string()),
    };
    match with_token(c.get(url(app.cfg.webhook_port(), "/status"))).send() {
        Err(e) if e.is_connect() && !e.is_timeout() => Probe::Absent,
        Err(e) => Probe::Unanswered(e.to_string()),
        Ok(r) if r.status().is_success() => match r.json() {
            Ok(v) => Probe::Running(v),
            Err(e) => Probe::Unanswered(e.to_string()),
        },
        Ok(r) => Probe::Unanswered(format!("it answered {}", r.status())),
    }
}

/// The running daemon's status, or None when none answers.
pub fn status(app: &App) -> Option<Value> {
    match probe(app) {
        Probe::Running(v) => Some(v),
        _ => None,
    }
}

/// Whether no daemon runs: nothing listens on its port. A daemon that
/// answers badly is not absent, so the command line leaves its hold alone.
pub fn absent(app: &App) -> bool {
    matches!(probe(app), Probe::Absent)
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
    if from_older_daemon(status.as_u16(), &v) {
        return Err(CliError::Upstream(format!(
            "the running daemon does not take {path}: it is older than this pixoo"
        ))
        .with_remedy("restart it so it runs this build: `pixoo daemon install`"));
    }
    if !status.is_success() {
        return Err(CliError::Upstream(format!(
            "the daemon refused the request (HTTP {status}): {}",
            v["error"].as_str().unwrap_or("")
        )));
    }
    Ok(v)
}

/// What became of asking a running daemon to hold off the panel.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Hold {
    /// The daemon stopped drawing.
    Taken,
    /// The daemon took the request but did not report stopping in time.
    Unconfirmed,
    /// The daemon refused the request: nothing is held.
    Refused,
}

/// Before the panel shows one of its own screens (a clock face, the
/// visualizer, a tool), tell a running daemon to stop drawing over it, and
/// wait until it has: an upload it was making stops at its next frame.
/// Returns `None` when no daemon runs.
pub fn hold(app: &App, screen: &str) -> Option<Hold> {
    match probe(app) {
        Probe::Running(_) => {}
        Probe::Absent => return None,
        Probe::Unanswered(why) => {
            eprintln!(
                "a daemon may be running but gave no status ({why}); it may draw over the {screen}. \
                 PIXOO_WEBHOOK_TOKEN must match the daemon's"
            );
            return Some(Hold::Refused);
        }
    }
    if let Err(e) = post(app, "/hold", &json!({"screen": screen})) {
        let remedy = e.remedy().map(|r| format!("; {r}")).unwrap_or_default();
        eprintln!(
            "the daemon may draw over the {screen}: {}{remedy}",
            e.message()
        );
        return Some(Hold::Refused);
    }
    let want = format!("panel:{screen}");
    let deadline = std::time::Instant::now() + std::time::Duration::from_secs(10);
    while std::time::Instant::now() < deadline {
        if status(app).is_some_and(|s| s["showing"] == want.as_str()) {
            return Some(Hold::Taken);
        }
        std::thread::sleep(std::time::Duration::from_millis(200));
    }
    eprintln!("the daemon did not stop drawing within 10 s; it may draw over the {screen}");
    Some(Hold::Unconfirmed)
}

/// Run `send` with a running daemon held off `screen` (when given), so it
/// does not draw over what `send` puts on the panel. If `send` fails, the
/// hold it took is ended rather than left over a screen that never
/// appeared. Returns `send`'s value and whether the daemon was held (`None`
/// when none runs or no screen was given).
pub fn with_hold<T>(
    app: &App,
    screen: Option<&str>,
    send: impl FnOnce() -> Result<T, CliError>,
) -> Result<(T, Option<bool>), CliError> {
    let hold = screen.and_then(|s| hold(app, s).map(|h| (s, h)));
    match send() {
        Ok(v) => {
            if let (Some(s), None) = (screen, hold) {
                // No daemon runs: the panel's screen is saved as the hold a
                // daemon started later finds; a picture ends any saved hold.
                drawn_without_daemon(app, (s != crate::app::SHOWN_HOLD).then_some(s));
            }
            Ok((v, hold.map(|(_, h)| h == Hold::Taken)))
        }
        Err(e) => {
            if let Some((s, Hold::Taken | Hold::Unconfirmed)) = hold {
                // Named, so only this command's hold ends.
                if let Err(r) = post(app, "/resume", &json!({"screen": s})) {
                    eprintln!(
                        "the daemon is still holding off the panel ({}); `pixoo ambient resume` hands it back",
                        r.message()
                    );
                }
            }
            Err(e)
        }
    }
}

/// With no daemon running, the command line put `screen` (one of the
/// panel's own) or a picture (`None`) on the panel. Saved as the hold a
/// daemon started later finds, so it neither draws over that screen nor
/// stays held off a picture that replaced it.
pub fn drawn_without_daemon(app: &App, screen: Option<&str>) {
    if let Err(e) = crate::state::update(app, |st| st.held = screen.map(str::to_string)) {
        eprintln!(
            "could not save what is on the panel ({}); a daemon started later may draw over it",
            e.message()
        );
    }
}

/// After the command line drew `what` under a hold, hand it to the daemon,
/// which ends the hold, keeps it through the minute redraw and puts it back
/// after a notification. What the daemon could not render again (stdin, a
/// data URI) is not handed over: the hold stays, so the daemon leaves the
/// panel alone until the next show, `ambient resume` or a notification.
/// Returns a warning to print, if any.
pub fn hand_shown(app: &App, what: &What) -> Option<String> {
    let what = crate::app::replayable(what)?;
    post(app, "/show", &json!({"what": what, "drawn": true}))
        .err()
        .map(|e| {
            format!(
                "the daemon could not take what was shown ({}); it leaves the panel alone until \
                 `pixoo ambient resume` or the next show",
                e.message()
            )
        })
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
    /// A notification or a hold is waiting: stop uploading anything else.
    urgent: Arc<AtomicBool>,
    /// Whether the ambient scene was last drawn with its music layers.
    music_drawn: bool,
    /// The panel's own screen the daemon leaves alone, under `/hold`.
    held: Option<String>,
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
            held: st.held,
        }
    }

    /// Hold the daemon off one of the panel's screens, or end the hold, and
    /// save it so a restart keeps it. Saved every time, so a save that
    /// failed before is retried.
    fn set_held(&mut self, held: Option<String>) {
        self.held = held.clone();
        let saved = crate::state::update(&self.app, |st| st.held = held);
        let mut st = self.state.lock().expect("status lock");
        match saved {
            Ok(()) => st.hold_error = None,
            Err(e) => {
                log(&format!("could not save the hold: {}", e.message()));
                st.hold_error = Some(e.message().to_string());
            }
        }
    }

    /// What the daemon does first: leave the panel on the screen a hold kept
    /// it on before a restart, or draw.
    fn start(&mut self) {
        match self.held.clone() {
            Some(screen) => {
                log(&format!(
                    "the panel was left on its {screen}; drawing nothing over it"
                ));
                let mut st = self.state.lock().expect("status lock");
                st.showing = format!("panel:{screen}");
                st.showing_detail = None;
            }
            None => self.show_current(),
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
                // A notification or a hold is handled next.
                log(&format!(
                    "stopped showing {label}: a notification or a hold came in"
                ));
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

    /// Whether the daemon may draw now: no notification is up and the panel
    /// is not showing one of its own screens.
    fn may_draw(&self) -> bool {
        self.notification_until.is_none() && self.held.is_none()
    }

    fn notify(&mut self, n: Notification) {
        match n.what() {
            Ok(what) => {
                // The notification covers the held screen; when it ends the
                // daemon's own scene comes back.
                self.set_held(None);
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
            Event::Show { what, drawn: false } => {
                self.base = Some((what, "webhook".into()));
                self.set_held(None);
                if self.notification_until.is_none() {
                    self.show_current();
                }
            }
            Event::Show { what, drawn: true } => {
                // The command line drew it. Recording it stops the minute
                // redraw from covering it, and a notification puts it back.
                log("showing what the command line sent");
                self.set_held(None);
                self.on_screen_live = false;
                self.on_screen_text = match &what {
                    What::Media { .. } => Vec::new(),
                    // A scene or a card renders in milliseconds; `/redraw`
                    // needs its panel-drawn text.
                    _ => match self.app.prepare(&what) {
                        Ok(p) => p.device_text,
                        Err(e) => {
                            log(&format!(
                                "could not read the panel-drawn text of what was shown: {}",
                                e.message()
                            ));
                            Vec::new()
                        }
                    },
                };
                self.drawn_minute = Some(jiff::Zoned::now().minute());
                self.base = Some((what, "shown".into()));
                let mut st = self.state.lock().expect("status lock");
                st.showing = "shown".into();
                st.showing_detail = None;
                st.last_error = None;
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
                self.set_held(None);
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
                self.set_held(None);
                if self.notification_until.is_none() {
                    self.show_current();
                }
            }
            Event::Resume { screen } => {
                // Only a hold ends here, and given a screen only that one: a
                // command that failed does not end another command's hold.
                let ends = match (&self.held, &screen) {
                    (Some(held), Some(s)) => held == s,
                    (held, None) => held.is_some(),
                    (None, Some(_)) => false,
                };
                if ends {
                    self.set_held(None);
                    if self.notification_until.is_none() {
                        self.show_current();
                    }
                }
            }
            Event::Hold { screen } => {
                log(&format!(
                    "the panel shows its {screen}; drawing nothing over it"
                ));
                // An upload this interrupted has stopped; later ones may run.
                self.urgent.store(false, Ordering::SeqCst);
                self.set_held(Some(screen.clone()));
                self.on_screen_live = false;
                self.on_screen_text.clear();
                let mut st = self.state.lock().expect("status lock");
                st.showing = format!("panel:{screen}");
                st.showing_detail = None;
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
                    if self.may_draw() {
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
                        if self.may_draw() {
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
        let shows_ambient = self.base.is_none() && self.may_draw();
        if shows_ambient && self.ambient_has_music() && self.music_playing() != self.music_drawn {
            self.show_current();
        }
        let mut st = self.state.lock().expect("status lock");
        st.feeds = self.runners.iter().map(|r| r.status.clone()).collect();
        st.ambient = self.ambient.is_some();
    }

    fn run(mut self, rx: Receiver<Event>) -> Result<(), CliError> {
        self.start();
        loop {
            while let Ok(ev) = rx.try_recv() {
                self.handle(ev);
            }
            if self.notification_until.is_some_and(|t| Instant::now() >= t) {
                self.notification_until = None;
                // A hold that came in during the notification keeps the panel's screen.
                if self.held.is_none() {
                    self.show_current();
                }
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

/// `urgent` is raised for a notification or a hold, so an upload in progress
/// gives way to it.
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
                if matches!(ev, Event::Notify(_) | Event::Hold { .. }) {
                    urgent.store(true, Ordering::SeqCst);
                }
                let _ = tx.send(ev);
                respond(req, 202, json!({"accepted": true}));
            }
            Err(e) => respond(req, refusal_status(&e), json!({"error": e.message()})),
        }
    }
}

/// Map a webhook path and body to an event, validating it fully first.
pub fn parse_event(path: &str, v: Value) -> Result<Event, CliError> {
    let bad = |e: serde_json::Error| CliError::Usage(e.to_string());
    let ev = match path {
        "/notify" => Event::Notify(serde_json::from_value(v).map_err(bad)?),
        "/show" => {
            // `drawn` goes beside `what`; a body without `what` is the thing
            // to show.
            let drawn = match (v.get("drawn"), v.get("what")) {
                (None, _) => false,
                (Some(Value::Bool(d)), Some(_)) => *d,
                _ => {
                    return Err(CliError::Usage(
                        "/show takes {\"what\": …, \"drawn\": true|false}, or the thing to show".into(),
                    ))
                }
            };
            Event::Show {
                drawn,
                what: serde_json::from_value(v.get("what").cloned().unwrap_or(v)).map_err(bad)?,
            }
        }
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
        "/resume" => Event::Resume {
            screen: v["screen"].as_str().map(str::to_string),
        },
        "/hold" => Event::Hold {
            screen: v["screen"].as_str().unwrap_or_default().to_string(),
        },
        other => {
            return Err(CliError::NotFound(format!(
                "no endpoint {other} — /notify, /show, /ambient, /clear, /redraw, /hold, /resume, /status"
            )))
        }
    };
    match &ev {
        Event::Notify(n) => n.validate()?,
        Event::Hold { screen } if !valid_screen(screen) => {
            return Err(CliError::Usage(format!(
                "/hold takes {{\"screen\": name}}, 1-{HOLD_NAME_MAX} lower-case letters, digits or dashes"
            )));
        }
        Event::Resume {
            screen: Some(screen),
        } if !valid_screen(screen) => {
            return Err(CliError::Usage(
                "/resume takes no body, or {\"screen\": name} as /hold does".into(),
            ));
        }
        Event::Show { what, .. } | Event::Ambient { what: Some(what) } => {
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

    /// A stand-in daemon on 127.0.0.1: `/status` says it shows `showing`,
    /// the paths in `refuse` answer 400, the rest 202. Hands back each POST's
    /// path and body, before answering it.
    fn stub_daemon(
        showing: &'static str,
        refuse: &'static [&'static str],
    ) -> (App, mpsc::Receiver<(String, Value)>) {
        static N: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);
        let server = tiny_http::Server::http("127.0.0.1:0").unwrap();
        let port = server.server_addr().to_ip().unwrap().port();
        let dir = std::env::temp_dir().join(format!(
            "pixoo-stub-{}-{}",
            std::process::id(),
            N.fetch_add(1, Ordering::SeqCst)
        ));
        std::fs::create_dir_all(&dir).unwrap();
        let cfg = dir.join("config.json");
        std::fs::write(&cfg, json!({"webhook_port": port}).to_string()).unwrap();
        let app = App::load(Some(&cfg), None, false).unwrap();
        let (tx, rx) = mpsc::channel();
        std::thread::spawn(move || {
            for mut req in server.incoming_requests() {
                let path = req.url().to_string();
                let mut body = String::new();
                let _ = std::io::Read::read_to_string(req.as_reader(), &mut body);
                let (code, out) = if *req.method() == tiny_http::Method::Get {
                    (200, json!({"showing": showing}))
                } else {
                    let _ = tx.send((
                        path.clone(),
                        serde_json::from_str(&body).unwrap_or(Value::Null),
                    ));
                    if refuse.contains(&path.as_str()) {
                        (400, json!({"error": "refused"}))
                    } else {
                        (202, json!({"accepted": true}))
                    }
                };
                let _ = req.respond(
                    tiny_http::Response::from_string(out.to_string()).with_status_code(code),
                );
            }
        });
        (app, rx)
    }

    #[test]
    fn a_failed_send_ends_only_the_hold_it_took() {
        let fail =
            || -> Result<(), CliError> { Err(CliError::Upstream("the panel refused".into())) };

        let (app, posts) = stub_daemon("panel:picture", &[]);
        assert!(with_hold(&app, Some("picture"), fail).is_err());
        assert_eq!(
            posts.try_iter().collect::<Vec<_>>(),
            vec![
                ("/hold".to_string(), json!({"screen": "picture"})),
                ("/resume".to_string(), json!({"screen": "picture"})),
            ]
        );

        // A refused hold took nothing, so there is nothing to end.
        let (app, posts) = stub_daemon("ambient", &["/hold"]);
        assert!(with_hold(&app, Some("picture"), fail).is_err());
        assert_eq!(
            posts.try_iter().map(|(p, _)| p).collect::<Vec<_>>(),
            vec!["/hold"]
        );

        // A send that worked keeps the hold, and says it was taken.
        let (app, posts) = stub_daemon("panel:clock", &[]);
        let (_, held) = with_hold(&app, Some("clock"), || Ok(())).unwrap();
        assert_eq!(held, Some(true));
        assert_eq!(
            posts.try_iter().map(|(p, _)| p).collect::<Vec<_>>(),
            vec!["/hold"]
        );
    }

    #[test]
    fn what_was_shown_is_handed_over_only_when_the_daemon_can_draw_it_again() {
        let media = |src: &str| -> What {
            serde_json::from_value(json!({"kind": "media", "src": src})).unwrap()
        };
        let (app, posts) = stub_daemon("panel:picture", &[]);
        assert_eq!(hand_shown(&app, &media("pics/fire.gif")), None);
        let (path, body) = posts.try_recv().unwrap();
        assert_eq!(path, "/show");
        assert_eq!(body["drawn"], true);
        let src = body["what"]["src"].as_str().unwrap();
        assert!(
            std::path::Path::new(src).is_absolute() && src.ends_with("fire.gif"),
            "{src}"
        );
        assert_eq!(hand_shown(&app, &media("https://example.com/a.gif")), None);
        assert_eq!(
            posts.try_recv().unwrap().1["what"]["src"],
            "https://example.com/a.gif"
        );

        // Stdin and data URIs stay with the hold: nothing is posted.
        assert_eq!(hand_shown(&app, &media("-")), None);
        assert_eq!(hand_shown(&app, &media("data:image/png;base64,AA==")), None);
        assert!(posts.try_recv().is_err());

        // A refusal leaves the hold, and the warning says what that means.
        let (app, posts) = stub_daemon("panel:picture", &["/show"]);
        let warning = hand_shown(&app, &media("/tmp/a.png")).unwrap();
        assert!(warning.contains("leaves the panel alone"), "{warning}");
        assert_eq!(
            posts.try_iter().map(|(p, _)| p).collect::<Vec<_>>(),
            vec!["/show"]
        );
    }

    #[test]
    fn a_picture_the_command_line_sent_is_recorded_not_sent_again() {
        let dir = std::env::temp_dir().join(format!("pixoo-drawn-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let cfg = dir.join("config.json");
        // No panel is configured: a send would fail and set last_error.
        std::fs::write(&cfg, "{}").unwrap();
        let app = App::load(Some(&cfg), None, false).unwrap();
        let state = Arc::new(Mutex::new(Status::default()));
        let urgent = Arc::new(AtomicBool::new(false));
        let mut d = Daemon::new(app, state.clone(), urgent);
        d.handle(Event::Hold {
            screen: "picture".into(),
        });
        d.on_screen_live = true;
        let card = What::Text {
            text: "hi".into(),
            color: None,
            background: None,
            font: None,
            scale: None,
        };
        d.handle(Event::Show {
            what: card,
            drawn: true,
        });
        let st = state.lock().unwrap().clone();
        assert_eq!(st.showing, "shown");
        assert_eq!(st.last_error, None, "nothing was sent");
        assert!(d.may_draw(), "the hold ended");
        assert!(!d.on_screen_live, "the minute redraw leaves it alone");
        assert!(
            matches!(&d.base, Some((What::Text { text, .. }, label)) if text == "hi" && label == "shown")
        );
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_hold_stops_drawing_until_the_daemon_is_handed_the_screen_again() {
        let dir = std::env::temp_dir().join(format!("pixoo-hold-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let cfg = dir.join("config.json");
        std::fs::write(&cfg, "{}").unwrap();
        let app = App::load(Some(&cfg), None, false).unwrap();
        let state = Arc::new(Mutex::new(Status::default()));
        let urgent = Arc::new(AtomicBool::new(false));
        let mut d = Daemon::new(app, state.clone(), urgent.clone());
        let showing = || state.lock().unwrap().showing.clone();
        assert!(d.may_draw());

        // The webhook raised `urgent` so an upload in progress gave way.
        urgent.store(true, Ordering::SeqCst);
        d.handle(Event::Hold {
            screen: "timer".into(),
        });
        assert!(!d.may_draw());
        assert!(!urgent.load(Ordering::SeqCst), "later uploads may run");
        assert_eq!(showing(), "panel:timer");

        // Neither the minute redraw nor a feed draws while held; clearing,
        // or a new ambient scene, hands the screen back.
        d.handle(Event::Clear);
        assert!(d.may_draw());
        assert_eq!(showing(), "nothing");
        d.handle(Event::Hold {
            screen: "clock".into(),
        });
        d.handle(Event::Ambient { what: None });
        assert!(d.may_draw());
        d.handle(Event::Hold {
            screen: "stopwatch".into(),
        });
        d.handle(Event::Resume { screen: None });
        assert!(d.may_draw());

        // A named `/resume` ends only that hold: a command that failed does
        // not end another command's.
        d.handle(Event::Hold {
            screen: "timer".into(),
        });
        d.handle(Event::Resume {
            screen: Some("clock".into()),
        });
        assert!(!d.may_draw());
        d.handle(Event::Resume {
            screen: Some("timer".into()),
        });
        assert!(d.may_draw());

        // With no hold, `/resume` leaves the screen alone.
        state.lock().unwrap().showing = "ambient".into();
        d.handle(Event::Resume { screen: None });
        assert_eq!(showing(), "ambient");
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_hold_outlasts_a_restart_until_it_ends() {
        let dir = std::env::temp_dir().join(format!("pixoo-hold-restart-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let cfg = dir.join("config.json");
        std::fs::write(&cfg, "{}").unwrap();
        let daemon = || {
            let app = App::load(Some(&cfg), None, false).unwrap();
            let state = Arc::new(Mutex::new(Status::default()));
            (
                Daemon::new(app, state.clone(), Arc::new(AtomicBool::new(false))),
                state,
            )
        };
        let (mut d, _) = daemon();
        d.handle(Event::Hold {
            screen: "clock".into(),
        });
        drop(d);

        // Restarted, it leaves the panel on its clock and draws nothing.
        let (mut d, state) = daemon();
        assert!(!d.may_draw());
        d.start();
        let st = state.lock().unwrap().clone();
        assert_eq!(st.showing, "panel:clock");
        assert_eq!(st.last_error, None, "nothing was sent");

        // Ending the hold is saved too.
        d.handle(Event::Resume { screen: None });
        drop(d);
        let (d, _) = daemon();
        assert!(d.may_draw());
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn what_the_command_line_draws_with_no_daemon_replaces_a_saved_hold() {
        let dir = std::env::temp_dir().join(format!("pixoo-hold-nodaemon-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        // A port nothing listens on: no daemon runs. It comes from below the
        // ephemeral range (49152 up on macOS, 32768 up on Linux): a port
        // released by binding 0 could be handed to another test's stub
        // daemon, which would then answer for the daemon that is not there.
        let port = (20000..32000u16)
            .find(|p| {
                std::net::TcpStream::connect(("127.0.0.1", *p))
                    .is_err_and(|e| e.kind() == std::io::ErrorKind::ConnectionRefused)
            })
            .expect("a free port below the ephemeral range");
        let cfg = dir.join("config.json");
        std::fs::write(&cfg, json!({"webhook_port": port}).to_string()).unwrap();
        let app = App::load(Some(&cfg), None, false).unwrap();
        assert!(absent(&app));
        let held = || crate::state::load(&app).held;
        crate::state::update(&app, |st| st.held = Some("visualizer".into())).unwrap();

        // A panel screen becomes the saved hold.
        let (_, taken) = with_hold(&app, Some("clock"), || Ok(())).unwrap();
        assert_eq!(taken, None, "no daemon was asked");
        assert_eq!(held().as_deref(), Some("clock"));

        // A send that failed changes nothing.
        let fail = || -> Result<(), CliError> { Err(CliError::Upstream("refused".into())) };
        assert!(with_hold(&app, Some("visualizer"), fail).is_err());
        assert_eq!(held().as_deref(), Some("clock"));

        // A tool that does not come on screen changes nothing.
        with_hold(&app, None, || Ok(())).unwrap();
        assert_eq!(held().as_deref(), Some("clock"));

        // A picture ends it, so a daemon started later draws again.
        with_hold(&app, Some(crate::app::SHOWN_HOLD), || Ok(())).unwrap();
        assert_eq!(held(), None);
        let d = Daemon::new(
            App::load(Some(&cfg), None, false).unwrap(),
            Arc::new(Mutex::new(Status::default())),
            Arc::new(AtomicBool::new(false)),
        );
        assert!(d.may_draw());
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_hold_that_cannot_be_saved_is_reported() {
        let dir = std::env::temp_dir().join(format!("pixoo-hold-unsaved-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let cfg = dir.join("config.json");
        std::fs::write(&cfg, "{}").unwrap();
        let app = App::load(Some(&cfg), None, false).unwrap();
        // A file where the state directory should be: nothing can be saved.
        let state_dir = app.state_dir().unwrap();
        assert_eq!(
            state_dir,
            dir.join("state"),
            "only the test's own directory"
        );
        std::fs::write(&state_dir, "").unwrap();
        let state = Arc::new(Mutex::new(Status::default()));
        let mut d = Daemon::new(app, state.clone(), Arc::new(AtomicBool::new(false)));
        d.handle(Event::Hold {
            screen: "clock".into(),
        });
        assert!(!d.may_draw(), "held in memory all the same");
        assert!(state.lock().unwrap().hold_error.is_some());

        // The same hold again, once the state can be written, is saved.
        std::fs::remove_file(&state_dir).unwrap();
        d.handle(Event::Hold {
            screen: "clock".into(),
        });
        assert_eq!(state.lock().unwrap().hold_error, None);
        assert_eq!(crate::state::load(&d.app).held.as_deref(), Some("clock"));
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_daemon_that_gives_no_status_keeps_its_hold_to_itself() {
        // Something on the port refuses the command line, as a daemon with
        // another PIXOO_WEBHOOK_TOKEN does.
        let server = tiny_http::Server::http("127.0.0.1:0").unwrap();
        let port = server.server_addr().to_ip().unwrap().port();
        std::thread::spawn(move || {
            for req in server.incoming_requests() {
                let _ = req.respond(tiny_http::Response::from_string("{}").with_status_code(401));
            }
        });
        let dir =
            std::env::temp_dir().join(format!("pixoo-hold-unanswered-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let cfg = dir.join("config.json");
        std::fs::write(&cfg, json!({"webhook_port": port}).to_string()).unwrap();
        let app = App::load(Some(&cfg), None, false).unwrap();
        assert!(!absent(&app));
        let (_, held) = with_hold(&app, Some("clock"), || Ok(())).unwrap();
        assert_eq!(held, Some(false), "reported as not held");
        assert_eq!(crate::state::load(&app).held, None, "nothing written");
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn an_older_daemon_is_recognised_by_its_refusal() {
        let unknown = parse_event("/hold-everything", json!({})).unwrap_err();
        assert_eq!(refusal_status(&unknown), 404);
        let bad = parse_event("/hold", json!({"screen": ""})).unwrap_err();
        assert_eq!(refusal_status(&bad), 400);

        assert!(from_older_daemon(404, &json!({})));
        // What daemons before `refusal_status` answered.
        assert!(from_older_daemon(
            400,
            &json!({"error": "no endpoint /hold — /notify, /show, /ambient, /clear, /redraw, /status"})
        ));
        assert!(!from_older_daemon(
            400,
            &json!({"error": "body is not JSON"})
        ));
        assert!(!from_older_daemon(401, &json!({})));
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
            Event::Show { drawn: false, .. }
        ));
        assert!(matches!(
            parse_event(
                "/show",
                json!({"what": {"kind": "text", "text": "hi"}, "drawn": true})
            )
            .unwrap(),
            Event::Show { drawn: true, .. }
        ));
        assert!(matches!(
            parse_event("/show", json!({"what": {"kind": "text", "text": "hi"}})).unwrap(),
            Event::Show { drawn: false, .. }
        ));
        // A misspelt `drawn` would turn a record into a second send: refused.
        for bad in [
            json!({"what": {"kind": "text", "text": "hi"}, "drawn": "true"}),
            json!({"kind": "text", "text": "hi", "drawn": true}),
        ] {
            assert!(parse_event("/show", bad.clone()).is_err(), "{bad}");
        }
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
        assert!(matches!(
            parse_event("/resume", json!({})).unwrap(),
            Event::Resume { screen: None }
        ));
        assert!(matches!(
            parse_event("/resume", json!({"screen": "timer"})).unwrap(),
            Event::Resume { screen: Some(s) } if s == "timer"
        ));
        assert!(parse_event("/resume", json!({"screen": "Timer"})).is_err());
        for name in ["timer", "channel-5"] {
            match parse_event("/hold", json!({"screen": name})).unwrap() {
                Event::Hold { screen } => assert_eq!(screen, name),
                other => panic!("{other:?}"),
            }
        }
        for bad in [
            json!({}),
            json!({"screen": ""}),
            json!({"screen": "Timer"}),
            json!({"screen": "a b"}),
            json!({"screen": "x".repeat(HOLD_NAME_MAX + 1)}),
        ] {
            assert!(parse_event("/hold", bad.clone()).is_err(), "{bad}");
        }
    }
}
