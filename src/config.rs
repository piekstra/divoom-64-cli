//! Non-secret settings (`~/.config/pixoo/config.json`) and run state
//! (`~/.config/pixoo/state/`). No secret is ever written here.

use std::path::PathBuf;

use pk_cli_config::profile::Profiles;
use pk_cli_config::ConfigStore;
use pk_cli_core::CliError;
use serde::{Deserialize, Serialize};
use serde_json::Value;

use crate::device::transport::TransportMode;
use crate::render::pixelate::Style;

pub const BIN: &str = "pixoo";
pub const DEFAULT_WEBHOOK_PORT: u16 = 7464;

#[derive(Debug, Default, Clone, Serialize, Deserialize)]
pub struct Config {
    /// The panel's IP address or host name.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub device: Option<String>,
    /// API revision: current (port 9000) or legacy (port 80). Unset: probe.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub api: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub transport: Option<TransportMode>,
    /// Default frame budget for animations (1-60).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub max_frames: Option<usize>,
    /// Default pixel-art style.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub style: Option<Style>,
    /// Port the daemon's local webhook listens on (127.0.0.1 only).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub webhook_port: Option<u16>,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub feeds: Vec<Feed>,
    /// `pixoo observe`'s camera and crop.
    #[serde(default, skip_serializing_if = "ObserveConfig::is_empty")]
    pub observe: ObserveConfig,
    /// The profiles, one Divoom account each; every account command names
    /// one with `--profile`.
    #[serde(default, skip_serializing_if = "Profiles::is_empty")]
    pub profiles: Profiles,
}

/// `pixoo observe`'s settings: which camera, and where the panel is in its frame.
#[derive(Debug, Default, Clone, Serialize, Deserialize)]
pub struct ObserveConfig {
    /// The camera's index or name.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub camera: Option<String>,
    /// The panel in the camera's frame: x,y,w,h in pixels, or auto.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub crop: Option<String>,
}

impl ObserveConfig {
    fn is_empty(&self) -> bool {
        self.camera.is_none() && self.crop.is_none()
    }
}

pub const CONFIG_KEYS: &[&str] = &[
    "device",
    "api",
    "transport",
    "max_frames",
    "style",
    "webhook_port",
    "observe.camera",
    "observe.crop",
];

impl Config {
    pub fn webhook_port(&self) -> u16 {
        self.webhook_port.unwrap_or(DEFAULT_WEBHOOK_PORT)
    }

    /// Add `feed`, replacing one of the same name.
    pub fn put_feed(&mut self, feed: Feed) {
        self.feeds.retain(|f| f.name != feed.name);
        self.feeds.push(feed);
    }

    pub fn remove_feed(&mut self, name: &str) -> Result<(), CliError> {
        let before = self.feeds.len();
        self.feeds.retain(|f| f.name != name);
        if self.feeds.len() == before {
            return Err(CliError::NotFound(format!("no feed named `{name}`")));
        }
        Ok(())
    }

    pub fn set(&mut self, key: &str, value: &str) -> Result<(), CliError> {
        let bad = |what: &str| CliError::Usage(format!("`{value}` is not {what}"));
        match key {
            "device" => self.device = Some(valid_host(value)?),
            "api" => {
                crate::device::ApiRevision::parse(value).ok_or_else(|| bad("current or legacy"))?;
                self.api = Some(value.to_string())
            }
            "transport" => {
                self.transport = Some(match value {
                    "auto" => TransportMode::Auto,
                    "native" => TransportMode::Native,
                    "curl" => TransportMode::Curl,
                    _ => return Err(bad("auto, native or curl")),
                })
            }
            "max_frames" => {
                let n: usize = value.parse().map_err(|_| bad("a number"))?;
                if n == 0 || n > crate::render::MAX_FRAMES {
                    return Err(bad("1-60"));
                }
                self.max_frames = Some(n)
            }
            "style" => {
                self.style = Some(match value {
                    "photo" => Style::Photo,
                    "pixel" => Style::Pixel,
                    "retro" => Style::Retro,
                    "cartoon" => Style::Cartoon,
                    _ => return Err(bad("photo, pixel, retro or cartoon")),
                })
            }
            "webhook_port" => {
                self.webhook_port = Some(value.parse().map_err(|_| bad("a port number"))?)
            }
            "observe.camera" => {
                self.observe.camera =
                    Some(crate::observe::capture::valid_camera(value).map_err(CliError::Usage)?)
            }
            "observe.crop" => {
                let crop = crate::observe::analyse::Crop::parse(value).map_err(CliError::Usage)?;
                self.observe.crop = Some(crop.map_or("auto".into(), |c| c.text()))
            }
            other => return Err(unknown_key(other)),
        }
        Ok(())
    }

    pub fn unset(&mut self, key: &str) -> Result<(), CliError> {
        match key {
            "device" => self.device = None,
            "api" => self.api = None,
            "transport" => self.transport = None,
            "max_frames" => self.max_frames = None,
            "style" => self.style = None,
            "webhook_port" => self.webhook_port = None,
            "observe.camera" => self.observe.camera = None,
            "observe.crop" => self.observe.crop = None,
            other => return Err(unknown_key(other)),
        }
        Ok(())
    }
}

fn unknown_key(k: &str) -> CliError {
    CliError::Usage(format!(
        "unknown config key `{k}` — one of: {}",
        CONFIG_KEYS.join(", ")
    ))
}

/// A live data source the daemon polls and puts on the panel.
#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct Feed {
    pub name: String,
    #[serde(flatten)]
    pub source: FeedSource,
    /// Seconds between polls (default 60; music 3).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub interval: Option<u64>,
    /// Built-in template the values fill (default: status; music: now-playing).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub template: Option<String>,
    /// A custom pixoo-scene/v1 whose {placeholders} the values fill.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub scene: Option<Value>,
    #[serde(default = "yes", skip_serializing_if = "is_true")]
    pub enabled: bool,
}

fn yes() -> bool {
    true
}
fn is_true(b: &bool) -> bool {
    *b
}

#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum FeedSource {
    /// Run a shell command; its stdout (JSON or text) is the data.
    Command { command: String },
    /// GET a URL returning JSON.
    Http {
        url: String,
        /// Name of an environment variable holding one "Header: value" to send (e.g. a token).
        #[serde(default, skip_serializing_if = "Option::is_none")]
        header_env: Option<String>,
        /// JSON pointer to the part of the answer to use, e.g. /data/0.
        #[serde(default, skip_serializing_if = "Option::is_none")]
        select: Option<String>,
    },
    /// What Spotify or Apple Music is playing on this Mac.
    Music {
        #[serde(default)]
        player: MusicPlayer,
        #[serde(default)]
        mode: MusicMode,
    },
}

#[derive(
    Debug,
    Clone,
    Copy,
    Default,
    PartialEq,
    Eq,
    Serialize,
    Deserialize,
    schemars::JsonSchema,
    clap::ValueEnum,
)]
#[serde(rename_all = "snake_case")]
pub enum MusicPlayer {
    /// Whichever of Spotify / Music is playing.
    #[default]
    Auto,
    Spotify,
    Music,
}

#[derive(
    Debug,
    Clone,
    Copy,
    Default,
    PartialEq,
    Eq,
    Serialize,
    Deserialize,
    schemars::JsonSchema,
    clap::ValueEnum,
)]
#[serde(rename_all = "snake_case")]
pub enum MusicMode {
    /// A GIF matching the song when a GIPHY key is set, else album art.
    #[default]
    Auto,
    /// Pixel-art album cover with equalizer bars.
    Art,
    /// A GIF found for the song on GIPHY (needs a GIPHY API key).
    Gif,
    /// Keep the ambient scene; draw its `music_layers` while a track plays.
    Ambient,
}

/// A panel address: an IPv4 address or a host name, nothing else (no
/// scheme, port or path; the API port is fixed).
pub fn valid_host(s: &str) -> Result<String, CliError> {
    let s = s.trim();
    let bad = || {
        CliError::Usage(format!(
            "`{s}` is not a panel address — give its IPv4 address (e.g. 192.0.2.10) or host name"
        ))
    };
    if s.parse::<std::net::Ipv4Addr>().is_ok() {
        return Ok(s.to_string());
    }
    let numeric = s.chars().all(|c| c.is_ascii_digit() || c == '.');
    let name_ok = !s.is_empty()
        && s.len() <= 253
        && s.split('.').all(|l| {
            !l.is_empty()
                && l.len() <= 63
                && !l.starts_with('-')
                && !l.ends_with('-')
                && l.chars().all(|c| c.is_ascii_alphanumeric() || c == '-')
        });
    if numeric || !name_ok {
        return Err(bad());
    }
    Ok(s.to_string())
}

/// Now, as an RFC 3339 timestamp with the local offset.
pub fn now_rfc3339() -> String {
    jiff::Zoned::now()
        .strftime("%Y-%m-%dT%H:%M:%S%:z")
        .to_string()
}

pub fn store(path: Option<&PathBuf>) -> ConfigStore {
    let store = ConfigStore::new(BIN).with_override(path.cloned());
    // The config lock is in ~/.config/pixoo whatever the config's path: a
    // unit test's goes beside its own file, never in the real directory.
    #[cfg(test)]
    let store = match path.and_then(|p| p.parent()) {
        Some(dir) => store.with_lock_dir(dir),
        None => store,
    };
    store
}

/// The directory beside config.json that holds run state.
pub fn state_dir(store: &ConfigStore) -> Result<PathBuf, CliError> {
    let p = store.path()?;
    Ok(p.parent()
        .map(|d| d.join("state"))
        .unwrap_or_else(|| PathBuf::from("state")))
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn panel_addresses_are_ips_or_host_names() {
        for ok in ["192.0.2.10", "pixoo.local", "pixoo-64"] {
            assert_eq!(valid_host(ok).unwrap(), ok);
        }
        for bad in [
            "999.1.1.1",
            "http://192.0.2.10",
            "192.0.2.10:9000",
            "fe80::1",
            "a b",
            "-x",
            "",
            "x;rm",
        ] {
            assert!(valid_host(bad).is_err(), "{bad}");
        }
    }

    #[test]
    fn set_and_unset_validate_values() {
        let mut c = Config::default();
        c.set("device", "192.0.2.5").unwrap();
        c.set("transport", "curl").unwrap();
        assert!(c.set("transport", "pigeon").is_err());
        assert!(c.set("max_frames", "61").is_err());
        assert!(c.set("colour", "x").is_err());
        c.unset("device").unwrap();
        assert!(c.device.is_none());
        c.set("observe.crop", " 285, 150,600,550").unwrap();
        assert_eq!(c.observe.crop.as_deref(), Some("285,150,600,550"));
        c.set("observe.crop", "AUTO").unwrap();
        assert_eq!(c.observe.crop.as_deref(), Some("auto"));
        assert!(c.set("observe.crop", "1,2,3").is_err());
        c.set("observe.camera", "MacBook Pro Camera").unwrap();
        assert!(c.set("observe.camera", "0:0").is_err());
        let v = serde_json::to_value(&c).unwrap();
        assert_eq!(v["observe"]["camera"], "MacBook Pro Camera");
        c.unset("observe.camera").unwrap();
        c.unset("observe.crop").unwrap();
        let v = serde_json::to_value(&c).unwrap();
        assert!(v.get("observe").is_none());
    }

    #[test]
    fn feeds_round_trip() {
        let f: Feed = serde_json::from_value(
            json!({"name": "ci", "kind": "command", "command": "echo hi", "interval": 30}),
        )
        .unwrap();
        assert!(f.enabled);
        assert!(matches!(f.source, FeedSource::Command { .. }));
        let back = serde_json::to_value(&f).unwrap();
        assert_eq!(back["kind"], "command");
        assert!(back.get("enabled").is_none());
        let m: Feed = serde_json::from_value(json!({"name": "music", "kind": "music"})).unwrap();
        assert!(matches!(
            m.source,
            FeedSource::Music {
                player: MusicPlayer::Auto,
                mode: MusicMode::Auto
            }
        ));
    }
}
