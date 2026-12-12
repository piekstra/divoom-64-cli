//! What every surface (CLI, MCP, daemon) shares: resolving the panel, turning
//! a request into frames, sending them, and remembering what is on screen.

use std::collections::HashMap;
use std::path::{Path, PathBuf};

use pk_cli_config::ConfigStore;
use pk_cli_core::CliError;
use serde::{Deserialize, Serialize};
use serde_json::Value;

use crate::config::{self, Config};
use crate::device::{transport::TransportMode, ApiRevision, Device};
use crate::render::font::Font;
use crate::render::pixelate::PixelOpts;
use crate::render::scene::{self, DeviceText, Scene};
use crate::render::{self, check, color, media::MediaKind, Animation, Summary, DEFAULT_FRAMES};

pub struct App {
    pub store: ConfigStore,
    pub cfg: Config,
    pub verbose: bool,
    host_override: Option<String>,
}

/// Something to put on the panel. Serializable, so the daemon can be handed
/// one and the last one shown can be shown again.
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum What {
    /// A picture, GIF or video: path, URL, data URI or "-".
    Media {
        src: String,
        #[serde(default)]
        pixel: PixelOpts,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        max_frames: Option<usize>,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        speed: Option<f32>,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        start: Option<f32>,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        duration: Option<f32>,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        fps: Option<f32>,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        background: Option<String>,
    },
    /// A designed scene; relative image paths resolve against `base_dir`.
    Scene {
        scene: Scene,
        #[serde(default)]
        base_dir: String,
        #[serde(default, skip_serializing_if = "HashMap::is_empty")]
        vars: HashMap<String, String>,
    },
    /// Words on a plain card.
    Text {
        text: String,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        color: Option<String>,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        background: Option<String>,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        font: Option<Font>,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        scale: Option<u32>,
    },
}

fn scene_ctx(base_dir: &str, vars: &HashMap<String, String>) -> scene::Context {
    let mut ctx = scene::Context::new(base_dir);
    ctx.vars = vars.clone();
    ctx
}

fn scene_prepared(r: scene::Rendered) -> Prepared {
    Prepared {
        anim: Animation {
            frames: r.frames,
            delay_ms: r.delay_ms,
        },
        device_text: r.device_text,
        live: r.live,
        kind: "scene".into(),
        source_size: None,
    }
}

impl Prepared {
    /// The frames with the panel-drawn text approximated on top, for previews.
    pub fn preview_anim(&self) -> Animation {
        self.preview_anim_at(&jiff::Zoned::now())
    }

    /// The same, with the panel's clock and date as at `now`.
    pub fn preview_anim_at(&self, now: &jiff::Zoned) -> Animation {
        let mut a = self.anim.clone();
        crate::render::scene::overlay_device_text(&mut a.frames, &self.device_text, now);
        a
    }
}

pub struct Prepared {
    pub anim: Animation,
    pub device_text: Vec<DeviceText>,
    /// Shows the time: must be redrawn each minute.
    pub live: bool,
    pub kind: String,
    pub source_size: Option<(u32, u32)>,
}

#[derive(Debug, Serialize)]
pub struct ShowResult {
    pub schema: &'static str,
    pub shown: String,
    #[serde(flatten)]
    pub summary: Summary,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub source_size: Option<[u32; 2]>,
    pub device: String,
    pub transport: &'static str,
    /// Device-drawn text items sent with it.
    #[serde(skip_serializing_if = "is_zero")]
    pub device_text: usize,
    /// For a scene showing the time: who keeps it current ("daemon", or "none" — frozen at send time).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub live: Option<&'static str>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub hint: Option<String>,
}

fn is_zero(n: &usize) -> bool {
    *n == 0
}

impl App {
    pub fn load(
        config: Option<&PathBuf>,
        host: Option<String>,
        verbose: bool,
    ) -> Result<Self, CliError> {
        let store = config::store(config);
        let cfg: Config = store.load()?;
        Ok(Self {
            store,
            cfg,
            verbose,
            host_override: host,
        })
    }

    /// Change the config: `change` runs on the file as it is now, under the
    /// config's lock, so a setting or profile another command wrote since
    /// this one loaded its copy is kept. Panel, network and keychain work
    /// comes before this, never inside it.
    pub fn update<R>(
        &mut self,
        change: impl FnOnce(&mut Config) -> Result<R, CliError>,
    ) -> Result<R, CliError> {
        let (cfg, out) = self.store.update(|cfg: &mut Config| {
            let out = change(cfg)?;
            Ok((cfg.clone(), out))
        })?;
        self.cfg = cfg;
        Ok(out)
    }

    pub fn host(&self) -> Result<String, CliError> {
        self.host_override
            .clone()
            .or_else(|| std::env::var("PIXOO_DEVICE").ok().filter(|s| !s.is_empty()))
            .or_else(|| self.cfg.device.clone())
            .ok_or_else(|| {
                CliError::Usage("no panel configured".into())
                    .with_remedy("run `pixoo discover --save`, or `pixoo config set device <ip>`")
            })
            .and_then(|h| crate::config::valid_host(&h))
    }

    pub fn transport(&self) -> TransportMode {
        match std::env::var("PIXOO_TRANSPORT").ok().as_deref() {
            Some("curl") => TransportMode::Curl,
            Some("native") => TransportMode::Native,
            Some("auto") => TransportMode::Auto,
            _ => self.cfg.transport.unwrap_or_default(),
        }
    }

    pub fn device(&self) -> Result<Device, CliError> {
        let host = self.host()?;
        let rev = self.cfg.api.as_deref().and_then(ApiRevision::parse);
        Device::connect(&host, rev, self.transport(), self.verbose)
    }

    pub fn max_frames(&self) -> usize {
        self.cfg.max_frames.unwrap_or(DEFAULT_FRAMES)
    }

    pub fn state_dir(&self) -> Result<PathBuf, CliError> {
        config::state_dir(&self.store)
    }

    /// Render `what` into frames without touching the panel.
    pub fn prepare(&self, what: &What) -> Result<Prepared, CliError> {
        match what {
            What::Media {
                src,
                pixel,
                max_frames,
                speed,
                start,
                duration,
                fps,
                background,
            } => {
                let mut pixel = pixel.clone();
                if pixel.style.is_none() {
                    pixel.style = self.cfg.style;
                }
                let bg = background
                    .as_deref()
                    .map(color::parse)
                    .transpose()?
                    .unwrap_or([0, 0, 0]);
                let req = render::MediaRequest {
                    src,
                    pixel: &pixel,
                    max_frames: max_frames.unwrap_or(self.max_frames()),
                    speed: speed.unwrap_or(1.0),
                    start: *start,
                    duration: *duration,
                    fps: *fps,
                    background: bg,
                };
                let (anim, kind, size) = render::media_to_animation(&req)?;
                Ok(Prepared {
                    anim,
                    device_text: vec![],
                    live: false,
                    kind: kind_name(kind).into(),
                    source_size: Some(size),
                })
            }
            What::Scene {
                scene: s,
                base_dir,
                vars,
            } => Ok(scene_prepared(scene::render(
                s,
                &scene_ctx(base_dir, vars),
            )?)),
            What::Text {
                text,
                color: fg,
                background,
                font,
                scale,
            } => {
                if text.trim().is_empty() {
                    return Err(CliError::Usage("text is empty".into()));
                }
                let fg = color::parse(fg.as_deref().unwrap_or("white"))?;
                let bg = color::parse(background.as_deref().unwrap_or("black"))?;
                let scale = scale.unwrap_or(1);
                if !(1..=4).contains(&scale) {
                    return Err(CliError::Usage("scale must be 1-4".into()));
                }
                Ok(Prepared {
                    anim: render::text_card(text, fg, bg, font.unwrap_or_default(), scale),
                    device_text: vec![],
                    live: false,
                    kind: "text".into(),
                    source_size: None,
                })
            }
        }
    }

    /// Render `what` and run the scene check (`render::check`) on that
    /// render, so the frames checked are the frames sent and a picture a
    /// scene uses is loaded once. Pictures, GIFs and video are not checked.
    pub fn checked(
        &self,
        what: &What,
        purpose: check::Purpose,
    ) -> Result<(Prepared, check::Report), CliError> {
        match what {
            What::Scene {
                scene: s,
                base_dir,
                vars,
            } => {
                let ctx = scene_ctx(base_dir, vars);
                let tr = scene::trace(s, &ctx)?;
                let report = check::traced(s, &ctx, &tr, purpose)?;
                Ok((scene_prepared(tr.scene.rendered), report))
            }
            What::Text {
                text, font, scale, ..
            } => {
                let p = self.prepare(what)?;
                let report = check::card(text, font.unwrap_or_default(), scale.unwrap_or(1));
                Ok((p, report))
            }
            What::Media { .. } => Ok((self.prepare(what)?, check::Report::media())),
        }
    }

    /// Render and check `what` before it goes to the panel or the gallery:
    /// an error stops it unless `override_check`, and `flag` names the
    /// override in the refusal. Warnings are returned in the report.
    pub fn gate(
        &self,
        what: &What,
        purpose: check::Purpose,
        override_check: bool,
        flag: &str,
    ) -> Result<(Prepared, check::Report), CliError> {
        let (p, r) = self.checked(what, purpose)?;
        r.gate(override_check, flag)?;
        Ok((p, r))
    }

    /// Send prepared frames, record them as what is on screen.
    pub fn send(&self, dev: &Device, what: &What, p: &Prepared) -> Result<ShowResult, CliError> {
        dev.present(&p.anim, &p.device_text)?;
        crate::state::record_shown(self, what);
        Ok(ShowResult {
            schema: "pixoo-show/v1",
            shown: p.kind.clone(),
            summary: p.anim.summary(),
            source_size: p.source_size.map(|(w, h)| [w, h]),
            device: dev.host.clone(),
            transport: dev.transport_name(),
            device_text: p.device_text.len(),
            live: None,
            hint: None,
        })
    }

    /// Prepare, send, and hand a live scene to the daemon when one runs.
    pub fn show(&self, what: &What) -> Result<ShowResult, CliError> {
        let p = self.prepare(what)?;
        self.show_prepared(what, &p)
    }

    pub fn show_prepared(&self, what: &What, p: &Prepared) -> Result<ShowResult, CliError> {
        let dev = self.device()?;
        if !p.live {
            // A running daemon would cover this at its next minute redraw:
            // hold it off while sending, then hand it what is on the panel.
            let (res, held) = crate::live::daemon::with_hold(self, Some(SHOWN_HOLD), || {
                self.send(&dev, what, p)
            })?;
            if held.is_some() {
                if let Some(warning) = crate::live::daemon::hand_shown(self, what) {
                    eprintln!("{warning}");
                }
            }
            return Ok(res);
        }
        let mut res = self.send(&dev, what, p)?;
        if crate::live::daemon::hand_ambient(self, what).is_ok() {
            res.live = Some("daemon");
        } else {
            if crate::live::daemon::absent(self) {
                crate::live::daemon::drawn_without_daemon(self, None);
            }
            res.live = Some("none");
            res.hint = Some(
                "the clock is drawn at send time and will not advance; keep it current with \
                 `pixoo ambient set <scene>` once the daemon runs (`pixoo daemon install`), \
                 or with `pixoo show --live`"
                    .into(),
            );
        }
        Ok(res)
    }
}

/// The screen name a running daemon is held off under while the command
/// line sends a picture, card or scene.
pub const SHOWN_HOLD: &str = "picture";

/// `what` as another process (the daemon) can render it again: a local path
/// and a scene's `base_dir` made absolute. `None` for what only this process
/// could read: stdin, or a data URI.
pub fn replayable(what: &What) -> Option<What> {
    let absolute = |p: &str| {
        let p = crate::render::media::expand(p);
        std::path::absolute(&p)
            .unwrap_or_else(|_| cwd().join(&p))
            .display()
            .to_string()
    };
    let mut w = what.clone();
    match &mut w {
        What::Media { src, .. } if src == "-" || src.starts_with("data:") => return None,
        What::Media { src, .. } if !crate::render::media::is_url(src) => *src = absolute(src),
        What::Scene { base_dir, .. } => *base_dir = absolute(base_dir),
        _ => {}
    }
    Some(w)
}

pub fn kind_name(k: MediaKind) -> &'static str {
    match k {
        MediaKind::Image => "image",
        MediaKind::Gif => "gif",
        MediaKind::Apng => "apng",
        MediaKind::Webp => "webp",
        MediaKind::Video => "video",
    }
}

/// Read a scene from a file, a JSON string, or stdin ("-").
pub fn load_scene(arg: &str) -> Result<(Scene, PathBuf), CliError> {
    let t = arg.trim_start();
    if t.starts_with('{') {
        let v: Value = serde_json::from_str(t)
            .map_err(|e| CliError::Usage(format!("scene is not JSON: {e}")))?;
        return Ok((Scene::parse(v)?, cwd()));
    }
    if arg == "-" {
        let mut s = String::new();
        std::io::Read::read_to_string(&mut std::io::stdin(), &mut s)
            .map_err(|e| CliError::Other(e.to_string()))?;
        let v: Value = serde_json::from_str(&s)
            .map_err(|e| CliError::Usage(format!("scene on stdin is not JSON: {e}")))?;
        return Ok((Scene::parse(v)?, cwd()));
    }
    let path = Path::new(arg);
    let base = path
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .map(Path::to_path_buf)
        .unwrap_or_else(cwd);
    Ok((Scene::from_file(path)?, base))
}

pub fn cwd() -> PathBuf {
    std::env::current_dir().unwrap_or_else(|_| PathBuf::from("."))
}

/// Does this argument name a scene rather than a picture?
pub fn looks_like_scene(arg: &str) -> bool {
    let t = arg.trim_start();
    t.starts_with('{') || arg.to_ascii_lowercase().ends_with(".json")
}
