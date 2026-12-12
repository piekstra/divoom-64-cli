//! `pixoo mcp`: the panel as MCP tools for Claude and other clients.
//!
//! One read for state, one offline render for designing, and one write per
//! kind of change: show something, notify, change a setting, set up what the
//! daemon keeps running.

use std::collections::HashMap;
use std::path::PathBuf;
use std::time::Duration;

use pk_cli_core::CliError;
use pk_cli_mcp::{
    parse_args, SendDeadline, Server, SystemClock, ToolDef, ToolError, ToolOutput, Toolset,
};
use schemars::JsonSchema;
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};

use crate::app::{App, What};
use crate::config::{Feed, FeedSource, MusicMode, MusicPlayer};
use crate::live::{daemon, feeds, notify::Notification, service};
use crate::render::check::Purpose;
use crate::render::pixelate::PixelOpts;
use crate::render::preview::{self, PreviewOpts};
use crate::render::{scene, templates};

pub struct PixooTools {
    config: Option<PathBuf>,
    device: Option<String>,
}

impl PixooTools {
    pub fn new(config: Option<PathBuf>, device: Option<String>) -> Self {
        Self { config, device }
    }
    fn app(&self) -> Result<App, ToolError> {
        Ok(App::load(self.config.as_ref(), self.device.clone(), false)?)
    }
}

const STATUS: &str = "pixoo_status";
const PREVIEW: &str = "pixoo_preview";
const SHOW: &str = "pixoo_show";
const NOTIFY: &str = "pixoo_notify";
const SETTINGS: &str = "pixoo_settings";
const AUTOMATE: &str = "pixoo_automate";

/// Writes leave room for their upload and read-back inside the 120 s a host waits.
const SEND_DEADLINE: Duration = Duration::from_secs(60);

#[derive(Debug, Deserialize, JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct StatusArgs {}

#[derive(Debug, Default, Deserialize, JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct DisplayArgs {
    /// Picture/GIF/video: absolute path, URL or data: URI.
    #[serde(default)]
    pub src: Option<String>,
    /// A pixoo-scene/v1 object.
    #[serde(default)]
    pub scene: Option<Value>,
    /// A built-in scene name.
    #[serde(default)]
    pub template: Option<String>,
    /// Template or scene placeholder values.
    #[serde(default)]
    pub params: Option<HashMap<String, String>>,
    /// Words on a card.
    #[serde(default)]
    pub text: Option<String>,
    /// For src: {style, fit, focus, colors, palette, dither, saturation, contrast, brightness, outline}.
    #[serde(default)]
    pub pixel: Option<Value>,
    /// src: frame cap, 1-60.
    #[serde(default)]
    pub max_frames: Option<usize>,
    /// Draw the scene's music_layers.
    #[serde(default)]
    pub music: Option<bool>,
    /// Send despite check errors.
    #[serde(default)]
    pub override_check: Option<bool>,
}

#[derive(Debug, Deserialize, JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct PreviewArgs {
    /// Picture/GIF/video: absolute path, URL or data: URI.
    #[serde(default)]
    pub src: Option<String>,
    /// A pixoo-scene/v1 object.
    #[serde(default)]
    pub scene: Option<Value>,
    /// A built-in scene name.
    #[serde(default)]
    pub template: Option<String>,
    /// Template or scene placeholder values.
    #[serde(default)]
    pub params: Option<HashMap<String, String>>,
    /// Words on a card.
    #[serde(default)]
    pub text: Option<String>,
    /// For src: as for pixoo_show.
    #[serde(default)]
    pub pixel: Option<Value>,
    /// src: frame cap, 1-60.
    #[serde(default)]
    pub max_frames: Option<usize>,
    /// png (default, up to 8 frames) or gif.
    #[serde(default)]
    pub format: Option<String>,
    /// Coordinate grid (png default).
    #[serde(default)]
    pub grid: Option<bool>,
    /// Draw the scene's music_layers.
    #[serde(default)]
    pub music: Option<bool>,
}

impl PreviewArgs {
    fn split(self) -> (DisplayArgs, Option<String>, Option<bool>) {
        (
            DisplayArgs {
                src: self.src,
                scene: self.scene,
                template: self.template,
                params: self.params,
                text: self.text,
                pixel: self.pixel,
                max_frames: self.max_frames,
                music: self.music,
                override_check: None,
            },
            self.format,
            self.grid,
        )
    }
}

#[derive(Debug, Serialize, JsonSchema)]
pub struct RenderInfo {
    pub frames: usize,
    pub delay_ms: u32,
    pub colors: usize,
    pub live: bool,
    pub kind: String,
}

#[derive(Debug, Serialize, JsonSchema)]
pub struct PreviewOut {
    pub path: String,
    pub format: String,
    /// One line per check finding, "error: …" or "warning: …".
    pub findings: Vec<String>,
    #[serde(flatten)]
    pub render: RenderInfo,
}

#[derive(Debug, Serialize, JsonSchema)]
pub struct ShowOut {
    #[serde(flatten)]
    pub render: RenderInfo,
    pub device: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub live_by: Option<String>,
    /// Advice, and the check's warnings.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub hint: Option<String>,
}

#[derive(Debug, Deserialize, JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct NotifyArgs {
    /// The message.
    pub text: String,
    /// Heading.
    #[serde(default)]
    pub title: Option<String>,
    /// Accent colour.
    #[serde(default)]
    pub color: Option<String>,
    /// Seconds, 1-60 (default 8).
    #[serde(default)]
    pub duration: Option<u64>,
    /// Beep.
    #[serde(default)]
    pub sound: Option<bool>,
}

#[derive(Debug, Serialize, JsonSchema)]
pub struct NotifyOut {
    pub via: String,
    pub seconds: u64,
    pub restored: Value,
}

#[derive(Debug, Deserialize, JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct SettingsArgs {
    /// 0-100.
    #[serde(default)]
    pub brightness: Option<u32>,
    /// Display on or off.
    #[serde(default)]
    pub screen_on: Option<bool>,
    /// clock, cloud, visualizer or custom.
    #[serde(default)]
    pub channel: Option<String>,
    /// Clock face id.
    #[serde(default)]
    pub clock_id: Option<u32>,
    /// 12- or 24-hour clocks.
    #[serde(default)]
    pub hours: Option<u32>,
    /// timer 5m|stop, stopwatch start|stop|reset, scoreboard 3-2|reset, noise on|off, visualizer [style 0-11].
    #[serde(default)]
    pub tool: Option<String>,
}

#[derive(Debug, Serialize, JsonSchema)]
pub struct SettingsOut {
    pub brightness: Option<u64>,
    pub channel: String,
    pub clock_id: Option<u64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub screen_on: Option<bool>,
    /// The hour format set (the panel does not report it).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub hours: Option<u8>,
    /// With hours: daemon, resent or none if the panel's clock text was
    /// resent; failed if the scene must be shown again.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub panel_text: Option<&'static str>,
    /// Whether a running daemon stopped drawing over the panel.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub daemon_held: Option<bool>,
    /// After tool: its state.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub tool: Option<Value>,
}

#[derive(Debug, Deserialize, JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct AutomateArgs {
    /// set_ambient, clear_ambient, resume_ambient, add_feed, remove_feed or start_daemon.
    pub action: String,
    /// set_ambient: a scene object.
    #[serde(default)]
    pub scene: Option<Value>,
    /// set_ambient: a template name.
    #[serde(default)]
    pub template: Option<String>,
    /// set_ambient: template parameters.
    #[serde(default)]
    pub params: Option<HashMap<String, String>>,
    /// Feed name.
    #[serde(default)]
    pub name: Option<String>,
    /// add_feed: command, http or music.
    #[serde(default)]
    pub kind: Option<String>,
    /// kind command: a shell command.
    #[serde(default)]
    pub command: Option<String>,
    /// kind http: URL returning JSON.
    #[serde(default)]
    pub url: Option<String>,
    /// kind http: JSON pointer into the answer.
    #[serde(default)]
    pub select: Option<String>,
    /// kind music: auto, spotify or music.
    #[serde(default)]
    pub player: Option<String>,
    /// kind music: auto, art, gif or ambient (music_layers while a track plays).
    #[serde(default)]
    pub mode: Option<String>,
    /// Seconds between polls.
    #[serde(default)]
    pub interval: Option<u64>,
}

#[derive(Debug, Serialize, JsonSchema)]
pub struct AutomateOut {
    pub action: String,
    pub done: String,
    pub daemon_running: bool,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub next_step: Option<String>,
}

impl DisplayArgs {
    fn what(&self, app: &App) -> Result<What, ToolError> {
        let given = [
            self.src.is_some(),
            self.scene.is_some(),
            self.template.is_some(),
            self.text.is_some(),
        ];
        if given.iter().filter(|b| **b).count() != 1 {
            return Err(ToolError::usage(
                "give exactly one of src, scene, template or text",
            ));
        }
        let params = self.params.clone().unwrap_or_default();
        let base = crate::app::cwd().display().to_string();
        let music = self.music.unwrap_or(false);
        if music && self.template.is_none() && self.scene.is_none() {
            return Err(ToolError::usage("music applies to scene and template"));
        }
        let with_music = |s: scene::Scene| if music { s.with_music() } else { s };
        if let Some(t) = &self.template {
            let v = templates::build(t, &params)?;
            return Ok(What::Scene {
                scene: with_music(scene::Scene::parse(v)?),
                base_dir: base,
                vars: HashMap::new(),
            });
        }
        if let Some(s) = &self.scene {
            return Ok(What::Scene {
                scene: with_music(scene::Scene::parse(s.clone())?),
                base_dir: base,
                vars: params,
            });
        }
        if let Some(text) = &self.text {
            return Ok(What::Text {
                text: text.clone(),
                color: None,
                background: None,
                font: None,
                scale: None,
            });
        }
        let src = self.src.clone().expect("checked above");
        if !(src.starts_with('/')
            || src.starts_with("~/")
            || src.starts_with("http://")
            || src.starts_with("https://")
            || src.starts_with("data:"))
        {
            return Err(ToolError::usage(
                "src must be an absolute path, an http(s) URL, or a data: URI",
            ));
        }
        let _ = app;
        let pixel: PixelOpts = match &self.pixel {
            Some(v) => serde_json::from_value(v.clone())
                .map_err(|e| ToolError::usage(format!("pixel: {e}")))?,
            None => PixelOpts::default(),
        };
        pixel.resolve()?;
        Ok(What::Media {
            src,
            pixel,
            max_frames: self.max_frames,
            speed: None,
            start: None,
            duration: None,
            fps: None,
            background: None,
        })
    }
}

fn info(p: &crate::app::Prepared) -> RenderInfo {
    let s = p.anim.summary();
    RenderInfo {
        frames: s.frames,
        delay_ms: s.delay_ms,
        colors: s.colors,
        live: p.live,
        kind: p.kind.clone(),
    }
}

/// What the server asks the user to run when a Divoom sign-in is missing.
const SIGN_IN: &str = "pixoo --profile <NAME> auth login --account <account>";

impl Toolset for PixooTools {
    fn server(&self) -> Server {
        Server::new(crate::config::BIN, env!("CARGO_PKG_VERSION"), "Pixoo 64", "pixoo")
            // A Divoom sign-in belongs to a profile; there is no default one.
            .sign_in_command(SIGN_IN)
            .instructions(format!(
            "These tools drive the user's Divoom Pixoo 64 LED panel on their home network. Design with pixoo_preview \
             (offline, returns an image path you can open) before pixoo_show. Paths are on the user's computer.\n\n{}\n\
             Built-in designs, each a `template` (and `<name>-art`, the same picture with no clock): {}.",
            crate::guide::SCENE_GUIDE,
            templates::design_names().join(", ")
        ))
    }

    fn tools(&self) -> Vec<ToolDef> {
        vec![
            ToolDef::read(
                STATUS,
                "Panel status",
                "Reports reachability, settings, what was last shown and the daemon; not the timer, stopwatch or scoreboard, \
                 as reading one shows it. Use it first. Returns device, reachable, brightness, channel, clock_id, screen_on, tools, last_shown, ambient, daemon, \
                 feeds.",
            )
            .input::<StatusArgs>()
            .output::<Value>(),
            ToolDef::read(
                PREVIEW,
                "Preview a design",
                "Renders src, scene, template or text as the panel would, to an image, offline, and checks it for visible \
                 mistakes. Use it before pixoo_show. Returns path, format, findings and the render.",
            )
            .open_world(true)
            .input::<PreviewArgs>()
            .output::<PreviewOut>(),
            ToolDef::write(
                SHOW,
                "Show on the panel",
                "Puts src, a scene, a template or text on the panel as pixel art, refusing check errors unless override_check. Use \
                 it once pixoo_preview looks right. Returns the render, device, live_by and hint.",
                false,
            )
            .idempotent(true)
            .open_world(true)
            .input::<DisplayArgs>()
            .output::<ShowOut>(),
            ToolDef::write(
                NOTIFY,
                "Notify on the panel",
                "Shows a notification card for some seconds, then restores the screen. Use it for alerts the user asked for. \
                 Returns via, seconds, restored.",
                false,
            )
            .input::<NotifyArgs>()
            .output::<NotifyOut>(),
            ToolDef::write(
                SETTINGS,
                "Panel settings",
                "Sets brightness, screen, channel, clock face or 12/24-hour time, or runs the timer, stopwatch, scoreboard, noise \
                 meter or visualizer. Use it to dim or show a clock or tool. Returns what it set.",
                false,
            )
            // A repeated `timer 5m` restarts the countdown.
            .idempotent(false)
            .input::<SettingsArgs>()
            .output::<SettingsOut>(),
            ToolDef::write(
                AUTOMATE,
                "Automate the panel",
                "Configures the daemon: a live ambient scene, feeds from a command, URL or music player, and starting at login. \
                 Use it for live clocks, app status, or a GIF per song. Returns action, done, daemon_running, next_step.",
                false,
            )
            .input::<AutomateArgs>()
            .output::<AutomateOut>(),
        ]
    }

    async fn call(&self, name: &str, args: Value) -> Result<ToolOutput, ToolError> {
        match name {
            STATUS => {
                let _: StatusArgs = parse_args(args)?;
                let app = self.app()?;
                ToolOutput::from_value(crate::cli::status(&app)?)
            }
            PREVIEW => {
                let a: PreviewArgs = parse_args(args)?;
                let (display, format, grid) = a.split();
                let app = self.app()?;
                let what = display.what(&app)?;
                let (p, report) = app.checked(&what, Purpose::Show)?;
                let fmt = format.as_deref().unwrap_or("png");
                if fmt != "png" && fmt != "gif" {
                    return Err(ToolError::usage("format is png or gif"));
                }
                let path = std::env::temp_dir().join(format!("pixoo-preview-{}.{fmt}", {
                    let n = jiff::Zoned::now();
                    format!(
                        "{}{:03}",
                        n.strftime("%Y%m%d-%H%M%S"),
                        n.subsec_nanosecond() / 1_000_000
                    )
                }));
                let grid = grid.unwrap_or(fmt == "png");
                let w = preview::write(
                    &p.preview_anim(),
                    &path,
                    &PreviewOpts {
                        grid,
                        ..Default::default()
                    },
                )?;
                ToolOutput::new(&PreviewOut {
                    path: w.path,
                    format: w.format.into(),
                    findings: report.lines(),
                    render: info(&p),
                })
            }
            SHOW => {
                let deadline = SendDeadline::start(&SystemClock, SEND_DEADLINE);
                let a: DisplayArgs = parse_args(args)?;
                let app = self.app()?;
                let what = a.what(&app)?;
                let (p, report) = app.gate(
                    &what,
                    Purpose::Show,
                    a.override_check.unwrap_or(false),
                    "override_check: true",
                )?;
                deadline.check()?;
                let est = p.anim.upload_secs();
                if est > SEND_DEADLINE.as_secs_f32() - 5.0 {
                    let fit = ((SEND_DEADLINE.as_secs_f32() - 5.0) / est
                        * p.anim.frames.len() as f32)
                        .floor()
                        .max(1.0);
                    return Err(ToolError::usage(format!(
                        "{} frames would take ~{est:.0} s to upload; pass max_frames <= {fit} (or a scene with fewer frames)",
                        p.anim.frames.len()
                    )));
                }
                let res = app.show_prepared(&what, &p)?;
                ToolOutput::new(&ShowOut {
                    render: info(&p),
                    device: res.device,
                    live_by: res.live.map(str::to_string),
                    // The check's warnings ride along with any hint.
                    hint: {
                        let mut h: Vec<String> = res.hint.into_iter().collect();
                        h.extend(report.warning_lines());
                        (!h.is_empty()).then(|| h.join("; "))
                    },
                })
            }
            NOTIFY => {
                let deadline = SendDeadline::start(&SystemClock, SEND_DEADLINE);
                let a: NotifyArgs = parse_args(args)?;
                if a.duration.is_some_and(|d| d > 60) {
                    return Err(ToolError::usage("duration is at most 60 seconds here"));
                }
                let app = self.app()?;
                let n = Notification {
                    text: a.text,
                    title: a.title,
                    color: a.color,
                    duration: a.duration,
                    sound: a.sound,
                };
                n.validate()?;
                deadline.check()?;
                let v = crate::cli::notify(&app, &n, true)?;
                ToolOutput::new(&NotifyOut {
                    via: v["via"].as_str().unwrap_or("").into(),
                    seconds: n.secs(),
                    restored: v["restored"].clone(),
                })
            }
            SETTINGS => {
                let deadline = SendDeadline::start(&SystemClock, SEND_DEADLINE);
                let a: SettingsArgs = parse_args(args)?;
                let brightness = a
                    .brightness
                    .map(|b| {
                        u8::try_from(b)
                            .ok()
                            .filter(|b| *b <= 100)
                            .ok_or_else(|| ToolError::usage("brightness is 0-100"))
                    })
                    .transpose()?;
                let channel = a
                    .channel
                    .as_deref()
                    .map(|c| {
                        crate::device::CHANNELS
                            .iter()
                            .find(|(n, _)| n.eq_ignore_ascii_case(c))
                            .map(|(_, i)| *i)
                            .ok_or_else(|| {
                                ToolError::usage("channel is clock, cloud, visualizer or custom")
                            })
                    })
                    .transpose()?;
                let hours = match a.hours {
                    None => None,
                    Some(12) => Some(12u8),
                    Some(24) => Some(24u8),
                    Some(_) => return Err(ToolError::usage("hours is 12 or 24")),
                };
                let tool = a
                    .tool
                    .as_deref()
                    .map(crate::device::tools::ToolRequest::parse)
                    .transpose()?;
                // Each of these puts its own screen on the panel: one per call.
                let screens = [
                    a.clock_id.is_some(),
                    channel.is_some(),
                    tool.as_ref().is_some_and(|t| t.shows()),
                ];
                if screens.iter().filter(|s| **s).count() > 1 {
                    return Err(ToolError::usage(
                        "give one of clock_id, channel or tool at a time",
                    ));
                }
                if a.brightness.is_none()
                    && a.screen_on.is_none()
                    && channel.is_none()
                    && a.clock_id.is_none()
                    && a.hours.is_none()
                    && tool.is_none()
                {
                    return Err(ToolError::usage(
                        "give at least one of brightness, screen_on, channel, clock_id, hours, tool",
                    ));
                }
                let app = self.app()?;
                let dev = app.device()?;
                deadline.check()?;
                if let Some(b) = brightness {
                    dev.set_brightness(b)?;
                }
                if let Some(on) = a.screen_on {
                    dev.screen(on)?;
                }
                let mut panel_text = None;
                if let Some(h) = hours {
                    dev.set_hour_format(h == 24)?;
                    panel_text = Some(crate::cli::redraw_panel_text(&app, &dev));
                }
                let mut daemon_held = None;
                if let Some(id) = a.clock_id {
                    daemon_held = daemon::with_hold(&app, Some("clock"), || {
                        dev.set_channel(0)?;
                        dev.set_clock(id)
                    })?
                    .1;
                } else if let Some(c) = channel {
                    let name = crate::device::channel_name(u64::from(c));
                    daemon_held = daemon::with_hold(&app, Some(&name), || dev.set_channel(c))?.1;
                }
                let mut tool_state = None;
                if let Some(req) = &tool {
                    let (state, held) = crate::cli::run_tool(&app, req)?;
                    tool_state = Some(state);
                    daemon_held = daemon_held.or(held);
                }
                let shown = dev.showing(a.clock_id)?;
                ToolOutput::new(&SettingsOut {
                    brightness: shown.brightness,
                    channel: crate::device::channel_name(shown.index),
                    clock_id: shown.clock_id,
                    screen_on: a.screen_on,
                    hours,
                    panel_text,
                    daemon_held,
                    tool: tool_state,
                })
            }
            AUTOMATE => {
                let a: AutomateArgs = parse_args(args)?;
                let mut app = self.app()?;
                automate(&mut app, a).map_err(ToolError::from)
            }
            other => Err(ToolError::other(format!("no handler for {other}"))),
        }
    }
}

fn parse_player(s: Option<&str>) -> Result<MusicPlayer, CliError> {
    Ok(match s.unwrap_or("auto") {
        "auto" => MusicPlayer::Auto,
        "spotify" => MusicPlayer::Spotify,
        "music" => MusicPlayer::Music,
        o => {
            return Err(CliError::Usage(format!(
                "player is auto, spotify or music, not `{o}`"
            )))
        }
    })
}

fn parse_mode(s: Option<&str>) -> Result<MusicMode, CliError> {
    Ok(match s.unwrap_or("auto") {
        "auto" => MusicMode::Auto,
        "art" => MusicMode::Art,
        "gif" => MusicMode::Gif,
        "ambient" => MusicMode::Ambient,
        o => {
            return Err(CliError::Usage(format!(
                "mode is auto, art, gif or ambient, not `{o}`"
            )))
        }
    })
}

fn automate(app: &mut App, a: AutomateArgs) -> Result<ToolOutput, CliError> {
    let running = daemon::status(app).is_some();
    let start_hint = || {
        (!running).then(|| {
            "the daemon is not running: call pixoo_automate with action start_daemon".to_string()
        })
    };
    let out = match a.action.as_str() {
        "set_ambient" => {
            let scene_v = match (&a.scene, &a.template) {
                (Some(s), None) => s.clone(),
                (None, Some(t)) => templates::build(t, &a.params.clone().unwrap_or_default())?,
                _ => return Err(CliError::Usage("set_ambient takes scene or template".into())),
            };
            let what = What::Scene { scene: scene::Scene::parse(scene_v)?, base_dir: crate::app::cwd().display().to_string(), vars: HashMap::new() };
            // Up for days and redrawn every minute: only a scene that passes,
            // here. `pixoo ambient set --override-check` forces one.
            app.gate(&what, Purpose::Show, false, "`pixoo ambient set --override-check` on the command line")?;
            let done = if running && daemon::hand_ambient(app, &what).is_ok() {
                "the daemon is showing it and keeps it live".to_string()
            } else {
                crate::state::update(app, |st| st.ambient = Some(what))?;
                "saved as the ambient scene".to_string()
            };
            AutomateOut { action: a.action, done, daemon_running: running, next_step: start_hint() }
        }
        "resume_ambient" => {
            let done = if running {
                daemon::post(app, "/clear", &json!({}))?;
                "the daemon is drawing its scene again".to_string()
            } else {
                let what = crate::state::load(app).ambient.ok_or_else(|| {
                    CliError::NotFound("no ambient scene is set".into())
                        .with_remedy("set one with action set_ambient")
                })?;
                app.show(&what)?;
                "shown once; without the daemon a live clock in it does not advance".to_string()
            };
            AutomateOut { action: a.action, done, daemon_running: running, next_step: start_hint() }
        }
        "clear_ambient" => {
            // The daemon saves it itself.
            if running {
                daemon::post(app, "/ambient", &json!({"what": null}))?;
            } else {
                crate::state::update(app, |st| st.ambient = None)?;
            }
            AutomateOut { action: a.action, done: "ambient scene cleared".into(), daemon_running: running, next_step: None }
        }
        "add_feed" => {
            let name = a.name.clone().ok_or_else(|| CliError::Usage("add_feed needs name".into()))?;
            let source = match a.kind.as_deref() {
                Some("command") => FeedSource::Command { command: a.command.clone().ok_or_else(|| CliError::Usage("kind command needs command".into()))? },
                Some("http") => FeedSource::Http { url: a.url.clone().ok_or_else(|| CliError::Usage("kind http needs url".into()))?, header_env: None, select: a.select.clone() },
                Some("music") => FeedSource::Music { player: parse_player(a.player.as_deref())?, mode: parse_mode(a.mode.as_deref())? },
                _ => return Err(CliError::Usage("kind is command, http or music".into())),
            };
            let feed = Feed { name: name.clone(), source, interval: a.interval, template: None, scene: None, enabled: true };
            feeds::validate_feed(&feed)?;
            app.cfg.feeds.retain(|f| f.name != name);
            app.cfg.feeds.push(feed);
            app.save()?;
            let next = if running {
                Some("restart the daemon to load it: call pixoo_automate with action start_daemon".to_string())
            } else {
                start_hint()
            };
            let mut next = next;
            if let Some(w) = app.cfg.feeds.iter().find(|f| f.name == name).and_then(|f| feeds::ambient_music_gap(app, f)) {
                next = Some(w);
            }
            if a.mode.as_deref() == Some("gif") && crate::secrets::giphy_key().is_none() {
                next = Some("music GIFs need a GIPHY API key: ask the user to run `pixoo auth set-credential --stdin` in a terminal".into());
            }
            AutomateOut { action: a.action, done: format!("feed {name} saved"), daemon_running: running, next_step: next }
        }
        "remove_feed" => {
            let name = a.name.clone().ok_or_else(|| CliError::Usage("remove_feed needs name".into()))?;
            let before = app.cfg.feeds.len();
            app.cfg.feeds.retain(|f| f.name != name);
            if before == app.cfg.feeds.len() {
                return Err(CliError::NotFound(format!("no feed named {name}")));
            }
            app.save()?;
            AutomateOut { action: a.action, done: format!("feed {name} removed"), daemon_running: running, next_step: running.then(|| "restart the daemon to apply: action start_daemon".to_string()) }
        }
        "start_daemon" => {
            app.host()?;
            let r = service::install(None)?;
            std::thread::sleep(Duration::from_millis(1500));
            let up = daemon::status(app).is_some();
            AutomateOut {
                action: a.action,
                done: format!("{} service {} ({})", r.manager, if up { "running" } else { "installed but not answering yet" }, r.unit),
                daemon_running: up,
                next_step: (!up).then(|| format!("check its log: {}", r.log)),
            }
        }
        other => return Err(CliError::Usage(format!("unknown action `{other}` — set_ambient, clear_ambient, resume_ambient, add_feed, remove_feed, start_daemon"))),
    };
    ToolOutput::new(&out).map_err(|e| CliError::Other(e.message().to_string()))
}

#[cfg(test)]
mod tests {
    use super::*;
    use pk_cli_mcp::conformance::{assert_conforms, call};

    fn tools() -> PixooTools {
        let dir = std::env::temp_dir().join(format!("pixoo-mcp-test-{}", std::process::id()));
        PixooTools::new(Some(dir.join("config.json")), Some("192.0.2.1".into()))
    }

    #[test]
    fn the_tools_conform_to_the_mcp_profile() {
        assert_conforms(&tools());
    }

    /// The model asks for a sign-in that names a profile: pixoo has no
    /// default one.
    #[test]
    fn the_instructions_name_the_profile_in_the_sign_in() {
        let says = pk_cli_mcp::instructions(&tools());
        assert!(
            says.contains("`pixoo --profile <NAME> auth login"),
            "{says}"
        );
        assert!(!says.contains(concat!("`pixoo ", "auth login")), "{says}");
        let err = pk_cli_mcp::ToolError::auth("expired").render(&tools().server());
        assert!(err.contains("pixoo --profile <NAME> auth login"), "{err}");
    }

    #[test]
    fn preview_renders_a_template_offline() {
        let r = call(&tools(), PREVIEW, json!({"template": "snowfall"}));
        assert!(!r.is_error(), "{}", r.text());
        let v = r.structured().unwrap();
        assert_eq!(v["frames"], 20);
        assert!(std::path::Path::new(v["path"].as_str().unwrap()).exists());
    }

    #[test]
    fn show_and_set_ambient_refuse_a_scene_that_fails_the_check() {
        // A pine whose trunk ends four rows above the snow.
        let floating = json!({"background": "#101830", "layers": [
            {"type": "rect", "x": 0, "y": 54, "w": 64, "h": 10, "color": "#DCE6F5"},
            {"type": "sprite", "x": 10, "y": 46, "rows": ["..w..", ".ggg.", "ggggg", "..b.."],
             "legend": {"g": "#1F5A3A", "w": "#E8F0FF", "b": "#4A2A14"}}]});
        let r = call(&tools(), SHOW, json!({"scene": floating}));
        assert!(r.is_error() && r.text().contains("floats"), "{}", r.text());
        assert!(r.text().contains("override_check"), "{}", r.text());
        let r = call(
            &tools(),
            AUTOMATE,
            json!({"action": "set_ambient", "scene": floating}),
        );
        assert!(r.is_error() && r.text().contains("floats"), "{}", r.text());
        let r = call(&tools(), PREVIEW, json!({"scene": floating}));
        assert!(!r.is_error(), "{}", r.text());
        let findings = r.structured().unwrap()["findings"].clone();
        assert!(
            findings[0].as_str().unwrap().starts_with("error: "),
            "{findings}"
        );

        // Overridden, it gets past the check. This one, 60 full frames, then
        // stops at the upload estimate, before any panel or daemon is reached.
        let mut long = floating.clone();
        long["frames"] = json!(60);
        let r = call(
            &tools(),
            SHOW,
            json!({"scene": long, "override_check": true}),
        );
        assert!(
            r.is_error() && r.text().contains("to upload"),
            "{}",
            r.text()
        );
        let r = call(&tools(), SHOW, json!({"scene": long}));
        assert!(r.text().contains("floats"), "{}", r.text());
    }

    #[test]
    fn display_args_need_exactly_one_source() {
        let r = call(&tools(), PREVIEW, json!({}));
        assert!(
            r.is_error() && r.text().starts_with("usage:"),
            "{}",
            r.text()
        );
        let r = call(&tools(), PREVIEW, json!({"text": "a", "template": "clock"}));
        assert!(r.is_error());
        let r = call(&tools(), PREVIEW, json!({"src": "relative.png"}));
        assert!(r.text().contains("absolute"), "{}", r.text());
    }

    #[test]
    fn settings_check_arguments_before_the_network() {
        let r = call(&tools(), SETTINGS, json!({"brightness": 101}));
        assert!(r.is_error() && r.text().starts_with("usage:"));
        let r = call(&tools(), SETTINGS, json!({}));
        assert!(r.text().contains("at least one"));
        let r = call(&tools(), SETTINGS, json!({"hours": 13}));
        assert!(
            r.is_error() && r.text().contains("12 or 24"),
            "{}",
            r.text()
        );
        // The panel at 192.0.2.1 never answers: each of these must fail first.
        for (args, says) in [
            (json!({"tool": "visualizer 3", "clock_id": 1}), "one of"),
            (json!({"tool": "timer 5m", "channel": "clock"}), "one of"),
            (json!({"tool": "timer 2h"}), "duration"),
            (json!({"tool": "scoreboard 1000-0"}), "0-999"),
            (json!({"tool": "timer 99999999m"}), "59:59"),
            (json!({"tool": "stopwatch lap"}), "start, stop or reset"),
        ] {
            let r = call(&tools(), SETTINGS, args.clone());
            assert!(
                r.is_error() && r.text().starts_with("usage:") && r.text().contains(says),
                "{args}: {}",
                r.text()
            );
        }
    }
}
