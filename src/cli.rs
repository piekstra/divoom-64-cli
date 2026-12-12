//! The command tree and its handlers.

use std::collections::{BTreeMap, HashMap};
use std::path::PathBuf;
use std::time::Duration;

use clap::{Args, CommandFactory, Parser, Subcommand};
use clap_complete::Shell;
use pk_cli_auth::{AuthStatus, LogoutArgs, SetCredentialArgs};
use pk_cli_config::profile::command::ProfilesCommand;
use pk_cli_config::profile::{ProfileArg, Profiles};
use pk_cli_core::info::{AuthInfo, CliInfo};
use pk_cli_core::{output, CliError, CommonArgs, Reason};
use pk_cli_selfupdate::{SelfUpdateArgs, Updater};
use serde_json::{json, Value};

use crate::account::{Account, Shown, Stores, PF};
use crate::app::{self, App, What};
use crate::config::{Feed, FeedSource, MusicMode, MusicPlayer, BIN, CONFIG_KEYS};
use crate::device::{self, discover, tools};
use crate::live::{daemon, feeds, music, notify::Notification, service};
use crate::render::check::Purpose;
use crate::render::font::{Align, Font};
use crate::render::pixelate::{Dither, Fit, PixelOpts, Style};
use crate::render::preview::{self, PreviewOpts};
use crate::render::{color, effects, scene, templates};

const REPO: &str = "piekstra/divoom-64-cli";

/// Unofficial CLI for the Divoom Pixoo 64: pictures, GIFs and video as pixel
/// art, a scene designer, live feeds, notifications and now-playing music.
#[derive(Parser, Debug)]
#[command(name = BIN, version, long_version = pk_cli_core::version!(), about, long_about = None)]
pub struct Cli {
    #[command(flatten)]
    pub common: CommonArgs,

    #[command(flatten)]
    pub profile: ProfileArg,

    /// The panel's IP address or host name (default: config `device`, or $PIXOO_DEVICE).
    #[arg(long, global = true, value_name = "IP")]
    pub device: Option<String>,

    /// Use this config file instead of ~/.config/pixoo/config.json.
    #[arg(long, global = true, value_name = "PATH")]
    pub config: Option<PathBuf>,

    #[command(subcommand)]
    pub command: Command,
}

#[derive(Subcommand, Debug)]
pub enum Command {
    /// Find Pixoo panels on this network (asks Divoom's lookup service).
    Discover {
        /// Save the first panel found as the default device.
        #[arg(long)]
        save: bool,
    },
    /// The panel's state: reachability, brightness, channel, what is showing, the daemon.
    /// Changes nothing on screen, so it leaves out the timer, stopwatch and
    /// scoreboard: read those with `pixoo timer`, `stopwatch` and `scoreboard`.
    Status,
    /// Watch the panel through the camera and report what it showed: frames,
    /// a contact strip, a picture of each look, and a timeline of segments
    /// (`--match` names them after known designs). `--snapshot` takes one
    /// frame. Needs ffmpeg; on macOS it goes through Terminal when this app
    /// may not use the camera.
    Observe(ObserveArgs),
    /// Show a picture, GIF, video, scene file, inline scene JSON, or @template.
    Show(ShowArgs),
    /// Show words on a card.
    Text(TextArgs),
    /// Render to a PNG or GIF file without touching the panel.
    Preview(PreviewArgs),
    /// Look for what a viewer would see as a mistake: something floating just
    /// above the ground, text cut off, painted over or hard to read, the
    /// panel's clock against a drawing. Exits 1 when it finds an error.
    /// `show`, `text`, `ambient set` and `publish` run it first and stop on
    /// an error (exit 6) unless --override-check.
    Check(CheckArgs),
    /// Write a 64×64 GIF to share: import it in the Divoom app from your phone's photos.
    Export(ExportArgs),
    /// Make a video for Instagram Reels, TikTok and YouTube Shorts: the design playing whole loops with its tune, 1080×1920 (or 1080×1080) MP4; or with --playlist, a playlist's designs to its soundtrack. Needs ffmpeg.
    Video(VideoArgs),
    /// The design library's 8-bit tunes and its playlists' soundtracks: list them, render one to a WAV file as the site plays it, or arrange the soundtracks.
    #[command(subcommand)]
    Tune(TuneCmd),
    /// Publish to the Divoom app's gallery as your account (`--profile <NAME>`, signed in with `auth login`). Asks first unless --force. --queue adds it to the publish queue instead.
    Publish(PublishArgs),
    /// Post a built-in design to the gallery as the library's designs go up, everything from the catalogue: its art version publicly under its title, description, tags and category, then its clock face stored (no gallery post) and shared on DIY Digital Clock 284 with its clock and date colours. Checks both first. Asks first unless --force.
    #[command(name = "publish-design")]
    PublishDesign(PublishDesignArgs),
    /// Posts waiting their turn in the gallery (`publish --queue` adds them): list them, post them paced for the gallery's limit, retry or remove one.
    #[command(subcommand, name = "publish-queue")]
    PublishQueue(PublishQueueCmd),
    /// Remove a drawing you published from the Divoom gallery. Asks first unless --force.
    Unpublish {
        /// The gallery id `publish` reported.
        gallery_id: i64,
        #[arg(long)]
        force: bool,
    },
    /// Clock faces on your Divoom account: the store, My Faces, a face's settings, sharing yours (`--profile <NAME>`, signed in with `auth login`). `pixoo --profile <NAME> clock <id>` shows one.
    Face(FaceArgs),
    /// Playlists on your Divoom account: list and show them, make and change them, play one on the panel, or make them match a file (`--profile <NAME>`, signed in with `auth login`). The panel plays a playlist shuffled, each item once through.
    Playlist(PlaylistArgs),
    /// Custom pages: picture lists the panel plays in order, kept on your Divoom account (`--profile <NAME>`, signed in with `auth login`). PAGE is counted from 1: Custom 1 is page 1.
    Custom(CustomArgs),
    /// Your Divoom profile picture: show it, set a new one from a picture, GIF or scene, or use an existing drawing (`--profile <NAME>`, signed in with `auth login`).
    #[command(subcommand)]
    Avatar(AvatarCmd),
    /// The people around your gallery posts: counts, comments and replies, likes, followers and following, messages, your bio (`--profile <NAME>`, signed in with `auth login`).
    #[command(subcommand)]
    Community(CommunityCmd),
    /// Design scenes: templates, validation, schema, the cheat sheet.
    #[command(subcommand)]
    Scene(SceneCmd),
    /// Show a notification, then put back what was showing.
    Notify(NotifyArgs),
    /// Device-drawn text over the current picture (scrolls when long).
    #[command(subcommand)]
    Overlay(OverlayCmd),
    /// Read or set brightness (0-100).
    Brightness {
        /// New level; omit to read the current one.
        level: Option<u8>,
    },
    /// Read whether the display is on, or turn it on or off.
    Screen {
        /// on or off; omit to read.
        #[arg(value_parser = ["on", "off"])]
        state: Option<String>,
    },
    /// Switch channel: clock, cloud, visualizer, custom (or a number).
    Channel { channel: String },
    /// Switch to the clock channel, optionally choosing a clock face by id. A face goes over this network, or through Divoom's cloud as the signed-in account when the panel does not answer here; `route` in the JSON says which (`lan` or `cloud`). Through the cloud the panel is not read back: `clock_id` is the face sent, `channel` is null and `lan_error` says why.
    Clock {
        id: Option<u32>,
        /// The panel's id on Divoom's cloud (`DeviceId`), for the cloud route on an account with several panels when the configured address does not pick one.
        #[arg(long, requires = "id")]
        device_id: Option<i64>,
    },
    /// Switch to the music visualizer, optionally choosing its style.
    Visualizer {
        /// 0-11 are the built-in styles; 12 and up, visualizers made in the Divoom app.
        style: Option<u8>,
    },
    /// The panel's countdown timer: start or stop it, or read it. Reading
    /// it brings it up on the panel, so a read holds the daemon too.
    Timer {
        #[command(subcommand)]
        action: Option<TimerCmd>,
    },
    /// The panel's stopwatch: start, stop or reset it, or read it. Reading
    /// it may bring it up on the panel (not yet seen), so a read holds the
    /// daemon too.
    Stopwatch {
        #[arg(value_parser = ["start", "stop", "reset"])]
        action: Option<String>,
    },
    /// The panel's red-and-blue scoreboard: set the scores, or read them.
    /// Reading them brings it up on the panel, so a read holds the daemon too.
    Scoreboard {
        /// Red's score, 0-999.
        #[arg(long, value_parser = clap::value_parser!(u16).range(0..=999))]
        red: Option<u16>,
        /// Blue's score, 0-999.
        #[arg(long, value_parser = clap::value_parser!(u16).range(0..=999))]
        blue: Option<u16>,
        /// Set both scores to 0.
        #[arg(long, conflicts_with_all = ["red", "blue"])]
        reset: bool,
    },
    /// The panel's noise meter, which shows the room's loudness from its microphone.
    Noise {
        /// on or off; omit to read.
        #[arg(value_parser = ["on", "off"])]
        state: Option<String>,
    },
    /// Rotate the picture: 0, 90, 180 or 270 degrees.
    Rotate {
        #[arg(value_parser = ["0", "90", "180", "270"])]
        degrees: String,
    },
    /// Mirror the picture horizontally.
    Mirror {
        #[arg(value_parser = ["on", "off"])]
        state: String,
    },
    /// Set the panel's clock from this computer.
    SyncTime,
    /// Show the panel's clocks in 12-hour or 24-hour time.
    TimeFormat { hours: HourFormat },
    /// Sound the panel's buzzer.
    Buzz {
        /// Total milliseconds.
        #[arg(long, default_value_t = 500)]
        ms: u32,
    },
    /// Restart the panel. Asks first unless --force.
    Reboot {
        #[arg(long)]
        force: bool,
    },
    /// The scene the daemon returns to between feeds and keeps live.
    #[command(subcommand)]
    Ambient(AmbientCmd),
    /// Live data feeds the daemon puts on the panel.
    #[command(subcommand)]
    Feed(FeedCmd),
    /// What Spotify / Apple Music is playing (macOS).
    #[command(subcommand)]
    Music(MusicCmd),
    /// The background process that runs feeds, notifications and the webhook.
    #[command(subcommand)]
    Daemon(DaemonCmd),
    /// Send a raw command to the panel, e.g. `pixoo api Channel/GetIndex`, or
    /// with --cloud to Divoom's cloud as the signed-in account. To the panel
    /// it sends exactly what is given, without asking.
    Api {
        /// The command name, e.g. Channel/GetIndex.
        command: String,
        /// Extra JSON fields for the command.
        #[arg(long)]
        data: Option<String>,
        /// Send it to Divoom's cloud with the session of --profile <NAME> (`auth login`), as
        /// the app does: it acts on the account and its panels.
        /// docs/divoom-app.md and docs/divoom-app-commands.md list the
        /// commands. One that docs/divoom-app-commands.md does not mark as
        /// a read, or whose name does not read like one, asks first unless
        /// --force.
        #[arg(long)]
        cloud: bool,
        /// With --cloud: send a command that may change something without asking.
        #[arg(long, requires = "cloud")]
        force: bool,
        /// With --cloud: print the request, its token masked, and send nothing.
        #[arg(long, requires = "cloud")]
        dry_run: bool,
    },
    /// Non-secret settings.
    #[command(subcommand)]
    Config(ConfigCmd),
    /// A profile's Divoom sign-in (login, status, logout, key), and the
    /// optional GIPHY API key (for music GIFs). Every `auth` command needs
    /// --profile.
    #[command(subcommand)]
    Auth(AuthCmd),
    /// The profiles (one Divoom account each) this CLI keeps: list, add,
    /// rename, remove, adopt the sign-in kept before profiles, or find and
    /// remove what is kept for no profile (`leftovers`). Every command that acts on a Divoom account needs `--profile <NAME>`.
    #[command(subcommand)]
    Profiles(ProfilesCommand),
    /// Serve this CLI's tools to Claude and other MCP clients over stdio.
    Mcp(pk_cli_mcp::McpArgs),
    /// Update to the latest release from GitHub.
    SelfUpdate(SelfUpdateArgs),
    /// Print a shell completion script.
    Completions { shell: Shell },
    /// Machine-readable capability discovery (cli-info/v1).
    Info,
}

#[derive(Args, Debug, Clone, Default)]
pub struct PixelArgs {
    /// Preset: photo, pixel (default), retro, cartoon.
    #[arg(long, value_enum)]
    pub style: Option<Style>,
    /// cover (default), contain, stretch.
    #[arg(long, value_enum)]
    pub fit: Option<Fit>,
    /// Crop anchor for cover, "x,y" in 0..1 (e.g. 0.5,0.3 keeps the upper middle).
    #[arg(long, value_name = "X,Y")]
    pub focus: Option<String>,
    /// Reduce to this many colours (0 = full colour).
    #[arg(long)]
    pub colors: Option<u16>,
    /// A named palette: retro16, handheld, cozy, frost, mono, neon.
    #[arg(long)]
    pub palette: Option<String>,
    /// none, ordered, diffuse.
    #[arg(long, value_enum)]
    pub dither: Option<Dither>,
    #[arg(long)]
    pub saturation: Option<f32>,
    #[arg(long)]
    pub contrast: Option<f32>,
    /// Brightness multiplier for the picture (1 = unchanged).
    #[arg(long = "lighten", value_name = "FACTOR")]
    pub brightness: Option<f32>,
    /// Darken strong edges for a drawn look (0-1).
    #[arg(long)]
    pub outline: Option<f32>,
}

impl PixelArgs {
    fn opts(&self) -> Result<PixelOpts, CliError> {
        let focus = self
            .focus
            .as_deref()
            .map(|s| {
                let v: Vec<f32> = s.split(',').filter_map(|n| n.trim().parse().ok()).collect();
                match v.as_slice() {
                    [x, y] => Ok([*x, *y]),
                    _ => Err(CliError::Usage(format!("--focus takes x,y, not `{s}`"))),
                }
            })
            .transpose()?;
        let o = PixelOpts {
            style: self.style,
            fit: self.fit,
            focus,
            colors: self.colors,
            palette: self.palette.clone(),
            dither: self.dither,
            saturation: self.saturation,
            contrast: self.contrast,
            brightness: self.brightness,
            outline: self.outline,
        };
        o.resolve()?;
        Ok(o)
    }
}

#[derive(Args, Debug, Clone)]
pub struct SourceArgs {
    /// A picture/GIF/video (path, URL, data URI, "-"), a scene (.json file or inline JSON), or @template.
    pub src: String,
    #[command(flatten)]
    pub pixel: PixelArgs,
    /// Most frames to send (1-60; default 40).
    #[arg(long)]
    pub frames: Option<usize>,
    /// Playback speed multiplier.
    #[arg(long)]
    pub speed: Option<f32>,
    /// Video: start at this many seconds.
    #[arg(long)]
    pub start: Option<f32>,
    /// Video: take this many seconds.
    #[arg(long)]
    pub duration: Option<f32>,
    /// Video: frames per second to sample.
    #[arg(long)]
    pub fps: Option<f32>,
    /// Colour behind transparent pixels.
    #[arg(long)]
    pub background: Option<String>,
    /// Template parameter or scene placeholder value, key=value (repeatable).
    #[arg(long = "set", value_name = "KEY=VALUE")]
    pub set: Vec<String>,
    /// Draw the scene's `music_layers`, as the daemon does while music plays.
    #[arg(long)]
    pub music: bool,
}

impl SourceArgs {
    /// Just a source, every option left to its default.
    fn of(src: &str) -> Self {
        SourceArgs {
            src: src.to_string(),
            pixel: PixelArgs::default(),
            frames: None,
            speed: None,
            start: None,
            duration: None,
            fps: None,
            background: None,
            set: vec![],
            music: false,
        }
    }
}

#[derive(Args, Debug)]
pub struct ObserveArgs {
    /// Seconds to watch, 1-600.
    #[arg(long, default_value_t = crate::observe::DEFAULT_SECONDS, value_parser = observe_seconds)]
    pub seconds: f64,
    /// Frames a second to keep, 0.2-10 (default 2; with --from, the earlier run's).
    #[arg(long, value_parser = observe_fps)]
    pub fps: Option<f64>,
    /// The camera: its index, or its name from --list-cameras (default: config `observe.camera`, else 0).
    #[arg(long, value_name = "INDEX|NAME", conflicts_with = "from")]
    pub camera: Option<String>,
    /// The folder for the frames, strip and pictures (default: a new one under ~/.cache/pixoo/observe/, where runs older than 7 days are removed). With --from an earlier run's folder, the new analysis replaces the old one there unless this is given.
    #[arg(long, short = 'o', visible_alias = "output", value_name = "DIR")]
    pub out: Option<PathBuf>,
    /// The panel in the camera's 1280×720 frame: x,y,w,h in pixels, or auto to find it as the region coloured unlike the room (default: config `observe.crop`, else auto).
    #[arg(long, value_name = "X,Y,W,H|auto")]
    pub crop: Option<String>,
    /// Known designs (scene JSON, @template, GIF or PNG), rendered as `pixoo preview` renders them: each picture is named after the nearest, with a confidence, or `unknown` when none is close.
    #[arg(long = "match", value_name = "FILE", num_args = 1..)]
    pub matches: Vec<String>,
    /// One frame, for what the panel shows now: prints the path of the panel's cropped PNG.
    #[arg(long, conflicts_with_all = ["seconds", "fps", "threshold"])]
    pub snapshot: bool,
    /// Read frames already taken instead of the camera: an earlier run's folder (its frames, rate and crop), or a folder of JPEG or PNG frames. Writes into that run's folder unless --out.
    #[arg(long, value_name = "DIR", conflicts_with = "seconds")]
    pub from: Option<PathBuf>,
    /// The change between frames that starts a new segment, 0-255 as the mean per colour channel (default: 4 times the median change, kept within 12-30).
    #[arg(long, value_parser = observe_threshold)]
    pub threshold: Option<f32>,
    /// List the cameras ffmpeg can open, and stop.
    #[arg(long, conflicts_with_all = ["snapshot", "from", "matches", "out", "crop", "threshold", "seconds", "fps", "camera"])]
    pub list_cameras: bool,
}

fn observe_seconds(s: &str) -> Result<f64, String> {
    let v: f64 = s
        .parse()
        .map_err(|_| format!("`{s}` is not a number of seconds"))?;
    if !(1.0..=600.0).contains(&v) {
        return Err("--seconds is 1 to 600".into());
    }
    Ok(v)
}

fn observe_fps(s: &str) -> Result<f64, String> {
    let v: f64 = s
        .parse()
        .map_err(|_| format!("`{s}` is not a number of frames a second"))?;
    if !(0.2..=10.0).contains(&v) {
        return Err("--fps is 0.2 to 10".into());
    }
    Ok(v)
}

fn observe_threshold(s: &str) -> Result<f32, String> {
    let v: f32 = s.parse().map_err(|_| format!("`{s}` is not a number"))?;
    if !(v > 0.0 && v <= 255.0) {
        return Err("--threshold is above 0, up to 255".into());
    }
    Ok(v)
}

#[derive(Args, Debug)]
pub struct ShowArgs {
    #[command(flatten)]
    pub source: SourceArgs,
    /// Stay running and redraw a live scene (one showing the time) every minute.
    #[arg(long)]
    pub live: bool,
    /// Render, check and report, but send nothing.
    #[arg(long)]
    pub dry_run: bool,
    /// Send it even when the scene check finds a problem a viewer would see (`pixoo check` lists them).
    #[arg(long)]
    pub override_check: bool,
}

#[derive(Args, Debug)]
pub struct TextArgs {
    pub text: String,
    #[arg(long)]
    pub color: Option<String>,
    #[arg(long)]
    pub background: Option<String>,
    #[arg(long, value_enum)]
    pub font: Option<Font>,
    /// Pixel scale 1-4.
    #[arg(long)]
    pub scale: Option<u32>,
    /// Send it even when the scene check finds a problem a viewer would see (`pixoo check` lists them).
    #[arg(long)]
    pub override_check: bool,
}

#[derive(Args, Debug)]
pub struct CheckArgs {
    #[command(flatten)]
    pub source: SourceArgs,
    /// Check it as `publish` sends it: without the panel-drawn text.
    #[arg(long)]
    pub publish: bool,
}

#[derive(Args, Debug)]
pub struct ExportArgs {
    #[command(flatten)]
    pub source: SourceArgs,
    /// The GIF to write. Default: a temp file.
    #[arg(short, long)]
    pub output: Option<PathBuf>,
    /// Burn the panel-drawn text (clock, date) into the picture as it reads
    /// now. Off by default: in a shared GIF a clock would stand still.
    #[arg(long)]
    pub with_panel_text: bool,
}

#[derive(Args, Debug)]
#[command(mut_arg("src", |a| a.required(false).default_value("").hide_default_value(true)))]
pub struct VideoArgs {
    #[command(flatten)]
    pub source: SourceArgs,
    /// Instead of SRC, a playlist of the design library (its id on the site, as `pixoo tune list` names its soundtrack): its designs in order to its soundtrack, each dissolving into the next as the site's player shows them.
    #[arg(long, value_name = "ID", conflicts_with_all = [
        "src", "length", "tune", "tune_file", "with_panel_text",
        "frames", "speed", "start", "duration", "fps", "background", "set", "music",
        "style", "fit", "focus", "colors", "palette", "dither", "saturation", "contrast",
        "brightness", "outline",
    ])]
    pub playlist: Option<String>,
    /// The MP4 to write. Default: a temp file.
    #[arg(short, long)]
    pub output: Option<PathBuf>,
    /// 9:16 is 1080×1920, for Reels, TikTok and Shorts; 1:1 is 1080×1080.
    #[arg(long, value_enum, default_value = "9:16")]
    pub aspect: crate::video::Aspect,
    /// Seconds to aim for. The video is whole loops of the design ending where a phrase of its tune ends, between 0.8 and 4/3 of this: 12 to 20 seconds for 15.
    #[arg(long, default_value_t = crate::video::TARGET_SECONDS, value_parser = video_length)]
    pub length: f64,
    /// The tune: an id from `pixoo tune list`, or `none`. Default: a built-in design's own (@hearth-art plays hearth's); none for anything else.
    #[arg(long, value_name = "ID")]
    pub tune: Option<String>,
    /// Read --tune from this file of tunes, in site/tunes.json's shape.
    #[arg(long, value_name = "PATH", requires = "tune")]
    pub tune_file: Option<PathBuf>,
    /// A title over the panel: the design's title from the catalogue (the playlist's, with --playlist), or --title=TEXT.
    #[arg(long, num_args = 0..=1, require_equals = true, value_name = "TEXT")]
    pub title: Option<Option<String>>,
    /// The design library's address under the panel, or --site=TEXT instead.
    #[arg(long, num_args = 0..=1, require_equals = true, value_name = "TEXT")]
    pub site: Option<Option<String>>,
    /// The backdrop: a colour, or two as top,bottom. Default: dark shades of the design's own sky and ground, lit by its glow (in a playlist, each design's own, dissolving with it).
    #[arg(long, value_name = "COLOR[,COLOR]")]
    pub backdrop: Option<String>,
    /// The site's volume slider, 0-1: the tune is mixed as the site plays it at this setting (the site starts at 0.35).
    #[arg(long, default_value_t = 0.35)]
    pub volume: f64,
    /// Then this many dB louder, the sound otherwise unchanged. `auto`: the music's RMS at -16 dBFS, its peaks no higher than -1.
    #[arg(long, default_value = "auto", allow_hyphen_values = true)]
    pub gain: crate::video::Gain,
    /// Burn the panel-drawn text (clock, date) in as it reads now. Off by default: in a video a clock would stand still.
    #[arg(long)]
    pub with_panel_text: bool,
}

fn video_length(s: &str) -> Result<f64, String> {
    let v: f64 = s
        .parse()
        .map_err(|_| format!("`{s}` is not a number of seconds"))?;
    if !(5.0..=120.0).contains(&v) {
        return Err("--length is 5 to 120 seconds".into());
    }
    Ok(v)
}

#[derive(Args, Debug)]
pub struct PublishArgs {
    #[command(flatten)]
    pub source: SourceArgs,
    /// The title shown in the gallery.
    #[arg(long)]
    pub title: String,
    /// The text under it; #words become the gallery's tags.
    #[arg(long, default_value = "")]
    pub description: String,
    /// The gallery category.
    #[arg(long, default_value = "default", value_parser = crate::gallery::CATEGORIES.iter().map(|(n, _)| *n).collect::<Vec<_>>())]
    pub category: String,
    /// Visible only to you.
    #[arg(long)]
    pub private: bool,
    /// Others may not edit, save or share it.
    #[arg(long)]
    pub locked: bool,
    /// Burn the panel-drawn text (clock, date) in as it reads now.
    #[arg(long)]
    pub with_panel_text: bool,
    /// Encode it and show what would be sent, without signing in or sending.
    #[arg(long)]
    pub dry_run: bool,
    /// Publish without asking.
    #[arg(long)]
    pub force: bool,
    /// Publish it even when the scene check finds a problem a viewer would see (`pixoo check --publish` lists them).
    #[arg(long)]
    pub override_check: bool,
    /// When the gallery says this account posts too often, wait and try again: 20 minutes, doubling up to 2 hours each time it says so again. It can take hours and stops only when the post goes up (or on Ctrl-C); for several posts use --queue.
    #[arg(long, conflicts_with_all = ["queue", "dry_run"])]
    pub wait: bool,
    /// Add it to the publish queue instead of posting now; `pixoo --profile <NAME> publish-queue run` posts the queue paced for the gallery's limit. Needs no sign-in until then.
    #[arg(long, conflicts_with = "dry_run")]
    pub queue: bool,
    /// Queue it even where the queue holds the same drawing for this account under a storage name no profile of the config has, as after the config was lost.
    #[arg(long, requires = "queue")]
    pub again: bool,
    /// Then share this face with Divoom's face store, as `face share` does: for a clock face whose picture is this drawing.
    #[arg(long, value_name = "FACE_ID")]
    pub share_face: Option<u32>,
    /// The shared face's name.
    #[arg(long, requires = "share_face", value_name = "NAME")]
    pub share_name: Option<String>,
    /// The shared face's text.
    #[arg(long, requires = "share_face", value_name = "TEXT")]
    pub share_description: Option<String>,
    /// ITEM=VALUE changes to the shared face, as `face share` takes them; `{file_id}` in a value is this drawing's FileId, as in ClockImg={file_id}. Repeat it for each.
    #[arg(long = "share-set", requires = "share_face", value_name = "ITEM=VALUE")]
    pub share_set: Vec<String>,
}

#[derive(Args, Debug)]
pub struct PublishDesignArgs {
    /// The design's name in the catalogue (`pixoo scene templates`): hearth, or hearth-art, with or without the @.
    pub design: String,
    /// What to send: both (the default), art (the public post alone) or face (the clock face's share alone, as after an art post whose face failed).
    #[arg(long, value_enum, default_value = "both")]
    pub part: DesignPart,
    /// Render, check and encode both, and show what would be sent and what was sent before, without signing in or sending.
    #[arg(long)]
    pub dry_run: bool,
    /// Send without asking.
    #[arg(long)]
    pub force: bool,
    /// Send it even where this machine's record (state/published-designs.json) says it went out: an art post deleted since, or a share to make again. The gallery still refuses pixels it already has.
    #[arg(long)]
    pub again: bool,
}

/// What `publish-design` sends.
#[derive(clap::ValueEnum, Clone, Copy, Debug, PartialEq, Eq)]
pub enum DesignPart {
    Both,
    Art,
    Face,
}

#[derive(Subcommand, Debug)]
pub enum PublishQueueCmd {
    /// The queue: each post, its state, and when the next can go.
    List {
        /// Also list the posts that are done.
        #[arg(long)]
        all: bool,
    },
    /// Post the jobs queued under --profile <NAME>, one at a time, as that account, --gap apart, waiting out the gallery's refusals (this can take hours), and share the faces they ask for. Other profiles' jobs are left and counted. Stops at a post that fails for another reason. Refuses while jobs queued before profiles wait and no profile has adopted the earlier sign-in, and when a job was queued for another Divoom account than the profile is signed in to. Asks first unless --force.
    Run {
        /// Time between posts: 90s, 5m, 1h30m (a bare number is seconds); at most a week.
        #[arg(long, default_value = "5m")]
        gap: String,
        /// With nothing left, wait this long for more (`publish --queue` from elsewhere) before finishing: 90s, 5m, 1h30m (a bare number is seconds); 0 does not wait.
        #[arg(long, default_value = "0")]
        linger: String,
        /// Post without asking.
        #[arg(long)]
        force: bool,
    },
    /// Put a failed or unknown post back in line, after looking in the Divoom app. With --gallery-id, the post is there after all: only its face share is left.
    Retry {
        /// The job's id (`publish-queue list`).
        id: u32,
        /// The post's gallery id, when it is in the gallery after all (`community posts` lists them).
        #[arg(long, value_name = "ID")]
        gallery_id: Option<i64>,
    },
    /// Take a post out of the queue. One already posted stays in the gallery (`unpublish` removes it).
    Remove {
        /// The job's id (`publish-queue list`).
        id: u32,
    },
    /// Clear out the posts that are done.
    Prune,
}

#[derive(Args, Debug)]
pub struct FaceArgs {
    /// The panel's id on Divoom's cloud (`DeviceId`), for an account with several panels when the configured address does not pick one.
    #[arg(long, global = true)]
    pub device_id: Option<i64>,
    #[command(subcommand)]
    pub cmd: FaceCmd,
}

#[derive(Subcommand, Debug)]
pub enum FaceCmd {
    /// The face store's categories, with the id `face list` takes.
    Categories,
    /// The faces in one of the store's categories.
    List {
        /// A category id from `face categories`.
        category: i64,
    },
    /// My Faces: the faces you added in the app or with `face add`, and your own.
    Mine,
    /// A face's settings on your panel, item by item: what `face set` changes.
    Settings {
        /// The face's id (`face list`, `face mine`).
        id: u32,
    },
    /// Change a face's settings on your panel: ITEM=VALUE, such as HourColor=#ffe9c4 or ClockImg=<FileId>. Asks first unless --force.
    Set {
        /// The face's id.
        id: u32,
        /// ITEM=VALUE pairs; `face settings <id>` lists the items. Switches take 1/on or 0/off, colours #rrggbb or a name, fonts a font id, pictures a FileId.
        #[arg(required = true, value_name = "ITEM=VALUE")]
        changes: Vec<String>,
        /// Change them without asking.
        #[arg(long)]
        force: bool,
        /// Show what would change, without sending it.
        #[arg(long)]
        dry_run: bool,
    },
    /// Add a face to My Faces, so the Divoom app can switch to it. Asks first unless --force.
    Add {
        /// The face's id.
        id: u32,
        /// Add it without asking.
        #[arg(long)]
        force: bool,
    },
    /// Remove a face from My Faces. Asks first unless --force.
    Remove {
        /// The face's id.
        id: u32,
        /// Remove it without asking.
        #[arg(long)]
        force: bool,
    },
    /// Share your settings of a face with Divoom's face store, as the app's "Share config" does. Divoom reviews them and reports the result in the app. Asks first unless --force.
    Share {
        /// The face's id.
        id: u32,
        /// ITEM=VALUE changes made to the shared copy only, as `face set` takes them; the face on your panel keeps its settings.
        #[arg(value_name = "ITEM=VALUE")]
        changes: Vec<String>,
        /// The name it is listed under.
        #[arg(long)]
        name: String,
        /// The text shown with it.
        #[arg(long)]
        description: String,
        /// Share it without asking.
        #[arg(long)]
        force: bool,
        /// Show what would be sent, without sending it.
        #[arg(long)]
        dry_run: bool,
    },
}

/// `--force` and `--dry-run`, as every write of `playlist` and `custom` takes them.
#[derive(Args, Debug, Clone, Copy)]
pub struct WriteArgs {
    /// Make the change without asking.
    #[arg(long)]
    pub force: bool,
    /// Show what would be sent, without sending it.
    #[arg(long)]
    pub dry_run: bool,
}

#[derive(Args, Debug)]
pub struct PlaylistArgs {
    /// The panel's id on Divoom's cloud (`DeviceId`), for `play` on an account with several panels when the configured address does not pick one.
    #[arg(long, global = true)]
    pub device_id: Option<i64>,
    #[command(subcommand)]
    pub cmd: PlaylistCmd,
}

#[derive(Subcommand, Debug)]
pub enum PlaylistCmd {
    /// Your playlists: id, how many items Divoom counts, hidden or on your profile, name.
    List,
    /// A playlist's items. Divoom lists them by gallery id, not in the order they were added.
    Show {
        /// The playlist's id (`playlist list`).
        play_id: i64,
    },
    /// Make a playlist. Others see it on your profile unless --hidden. Asks first unless --force.
    Create {
        /// Its name, at most 32 characters.
        name: String,
        /// Hide it from others.
        #[arg(long)]
        hidden: bool,
        /// The text shown with it, at most 200 characters.
        #[arg(long, value_name = "TEXT")]
        description: Option<String>,
        #[command(flatten)]
        write: WriteArgs,
    },
    /// Add gallery posts, yours or anyone's, in the order given. A playlist without a cover gets the first one's picture, as in the app. Asks first unless --force.
    Add {
        play_id: i64,
        /// Gallery ids (`community posts`, or a post's id in the app).
        #[arg(required = true)]
        gallery_ids: Vec<i64>,
        #[command(flatten)]
        write: WriteArgs,
    },
    /// Take posts out of a playlist. Asks first unless --force.
    Remove {
        play_id: i64,
        #[arg(required = true)]
        gallery_ids: Vec<i64>,
        #[command(flatten)]
        write: WriteArgs,
    },
    /// Rename a playlist. Asks first unless --force.
    Rename {
        play_id: i64,
        /// The new name, at most 32 characters.
        name: String,
        #[command(flatten)]
        write: WriteArgs,
    },
    /// Change a playlist's description; an empty one clears it. Asks first unless --force.
    Describe {
        play_id: i64,
        /// At most 200 characters.
        text: String,
        #[command(flatten)]
        write: WriteArgs,
    },
    /// Make a post's picture the playlist's cover. Asks first unless --force.
    Cover {
        play_id: i64,
        /// A gallery id, or a FileId (group1/M00/…).
        #[arg(value_name = "GALLERY_ID|FILE_ID")]
        item: String,
        #[command(flatten)]
        write: WriteArgs,
    },
    /// Hide a playlist from others. Asks first unless --force.
    Hide {
        play_id: i64,
        #[command(flatten)]
        write: WriteArgs,
    },
    /// Show a playlist to others on your profile. Asks first unless --force.
    Unhide {
        play_id: i64,
        #[command(flatten)]
        write: WriteArgs,
    },
    /// Delete a playlist. The posts stay in the gallery. Asks first unless --force.
    Delete {
        play_id: i64,
        #[command(flatten)]
        write: WriteArgs,
    },
    /// Play a playlist on the panel, yours or anyone's. The panel SHUFFLES it, on and on, until a face or channel is chosen; its status still reports the clock channel meanwhile. Each item shows 30 seconds unless --seconds or --once: the time is set first (`playlist time`) and stays the panel's setting. Asks first unless --force.
    Play {
        play_id: i64,
        /// Seconds each item shows, up to 3600; 0 plays each once through, as --once. The app offers 3, 5, 10, 15, 30 and 60.
        #[arg(long, default_value_t = 30, value_parser = clap::value_parser!(u32).range(0..=3600), conflicts_with = "once")]
        seconds: u32,
        /// Play each item once through instead (an animation's loop, about 2 s for 16 frames).
        #[arg(long)]
        once: bool,
        #[command(flatten)]
        write: WriteArgs,
    },
    /// How long the panel shows each item of a playlist it plays: shows the setting, or sets it with --seconds N or --once (each plays once through). It is the panel's setting for the cloud channel too, and stays until changed. Asks first unless --force.
    Time {
        /// Seconds per item, up to 3600; 0 plays each once through, as --once. The app offers 3, 5, 10, 15, 30 and 60.
        #[arg(long, value_parser = clap::value_parser!(u32).range(0..=3600), conflicts_with = "once")]
        seconds: Option<u32>,
        /// Play each item once through.
        #[arg(long)]
        once: bool,
        /// The "Display time" overlay.
        #[arg(long, value_parser = ["on", "off"])]
        show_time: Option<String>,
        #[command(flatten)]
        write: WriteArgs,
    },
    /// Make your playlists match a pixoo-playlists/v1 file: make the missing ones, add and remove posts, change descriptions and hidden. Posts are added in the file's order, though the panel shuffles. Its "custom_pages" are `custom sync`'s. Prints the plan and changes nothing unless --force.
    Sync {
        /// The file: {"schema": "pixoo-playlists/v1", "playlists": [{"name", "description", "hidden", "items": [gallery id or title of your post, …]}]}.
        file: PathBuf,
        /// Also delete your playlists the file does not name.
        #[arg(long)]
        prune: bool,
        /// Make the changes, without asking.
        #[arg(long)]
        force: bool,
        /// Print the plan and change nothing, as without --force.
        #[arg(long, conflicts_with = "force")]
        dry_run: bool,
    },
}

#[derive(Args, Debug)]
pub struct CustomArgs {
    /// The panel's id on Divoom's cloud (`DeviceId`), for an account with several panels when the configured address does not pick one.
    #[arg(long, global = true)]
    pub device_id: Option<i64>,
    #[command(subcommand)]
    pub cmd: CustomCmd,
}

#[derive(Subcommand, Debug)]
pub enum CustomCmd {
    /// Your custom pages: the page number the other commands take (Custom 1 is page 1), its face id and name.
    Pages,
    /// A page's items in the order it plays them, and its time per item.
    Show {
        /// The page, counted from 1 (`custom pages`).
        page: u32,
    },
    /// Replace a page's items with these, in this order: the page is emptied, then filled. Changing a page makes the panel show it; the command then puts back what the panel showed. Asks first unless --force.
    Set {
        page: u32,
        /// Gallery ids or FileIds (group1/M00/…), in the order to play them.
        #[arg(required = true, value_name = "GALLERY_ID|FILE_ID")]
        items: Vec<String>,
        /// Play them forward, then back without repeating the two ends (a b c d becomes a b c d c b), so the loop never cuts from the last to the first.
        #[arg(long)]
        pingpong: bool,
        #[command(flatten)]
        write: WriteArgs,
    },
    /// Add items to the end of a page. The panel shows the page while it changes, then goes back. Asks first unless --force.
    Add {
        page: u32,
        #[arg(required = true, value_name = "GALLERY_ID|FILE_ID")]
        items: Vec<String>,
        #[command(flatten)]
        write: WriteArgs,
    },
    /// Empty a page. Asks first unless --force.
    Clear {
        page: u32,
        #[command(flatten)]
        write: WriteArgs,
    },
    /// How long each item shows: --seconds N, or --once to play each animation once through. The app offers 3, 5, 10, 15, 30 and 60 seconds. Asks first unless --force.
    Time {
        page: u32,
        /// Seconds per item, up to 3600; 0 plays each once through, as --once. The panel finishes the loop under way, so an item can stay a little longer.
        #[arg(long, value_parser = clap::value_parser!(u32).range(0..=3600), required_unless_present = "once", conflicts_with = "once")]
        seconds: Option<u32>,
        /// Play each animation once through.
        #[arg(long)]
        once: bool,
        /// The items' sound.
        #[arg(long, value_parser = ["on", "off"])]
        sound: Option<String>,
        /// The "Display time" overlay.
        #[arg(long, value_parser = ["on", "off"])]
        show_time: Option<String>,
        #[command(flatten)]
        write: WriteArgs,
    },
    /// Show a page on the panel: selects its face, as `pixoo --profile <NAME> clock <face id>` does, through Divoom's cloud when the panel does not answer on this network (`route`, `clock_id` and `channel` as `clock` reports them). --dry-run asks the panel for its channel and gives the route the send would take, or null when it cannot tell. Asks first unless --force.
    Play {
        page: u32,
        #[command(flatten)]
        write: WriteArgs,
    },
    /// Make your custom pages match a pixoo-playlists/v1 file's "custom_pages": each page named is emptied and filled in order when it differs ("pingpong": true plays the items forward and back), and its seconds and sound set. Its "playlists" are `playlist sync`'s. Prints the plan and changes nothing unless --force.
    Sync {
        /// The file: {"schema": "pixoo-playlists/v1", "custom_pages": [{"page", "seconds", "sound", "items", "pingpong", "show_time"}]}.
        file: PathBuf,
        /// Make the changes, without asking.
        #[arg(long)]
        force: bool,
        /// Print the plan and change nothing, as without --force.
        #[arg(long, conflicts_with = "force")]
        dry_run: bool,
    },
}

#[derive(Subcommand, Debug)]
pub enum CommunityCmd {
    /// Your gallery posts with their likes, comments and views, your follower count, and the totals of the posts listed. `posts list` and `posts get` give the social/v1 shapes.
    #[command(args_conflicts_with_subcommands = true)]
    Posts {
        #[command(subcommand)]
        cmd: Option<PostsCmd>,
        /// The order: newest first, or by views, likes or comments, most first (posts with the same count stay newest first).
        #[arg(long, value_enum, default_value_t = crate::community::PostOrder::Newest)]
        sort: crate::community::PostOrder,
        /// Leave out private posts, such as clock-face shares and profile pictures, which show no views.
        #[arg(long)]
        public: bool,
    },
    /// The account you are signed in as, with its followers (social/v1).
    #[command(subcommand)]
    Accounts(AccountsCmd),
    /// Lately: comments on your posts, likes, new followers, and how many are unread. Reading them marks them read, as opening the app's messages does.
    Inbox,
    /// Who follows you.
    Followers,
    /// Who you follow, and whether each follows you back.
    Following,
    /// Follow someone as your account, in public, or unfollow them with --undo. Their profile is read first and again after, to confirm Divoom shows the change. Asks first unless --force.
    Follow {
        /// Their user id (`community followers`, `community following`).
        user_id: i64,
        /// Unfollow them instead.
        #[arg(long)]
        undo: bool,
        /// Follow or unfollow without asking.
        #[arg(long)]
        force: bool,
        /// Read their profile and show what would be sent, without sending it.
        #[arg(long)]
        dry_run: bool,
    },
    /// Your direct-message threads, newest first: who, when, and the thread's last message, which may be theirs or yours (Divoom does not say). Names come from each person's profile.
    ///
    /// Divoom keeps this list for the app, which writes each thread's latest message to it. It carries no unread count. Reading it left the unread counts of comments, likes and new followers as they were; whether it marks messages read is not known. Messages cannot be sent from here: they go through a separate chat service.
    Messages {
        /// How many threads to list, newest first.
        #[arg(long, default_value_t = 20, value_parser = clap::value_parser!(u32).range(1..=500))]
        limit: u32,
    },
    /// Your profile's bio: `bio` shows it, `bio set <TEXT>` changes it.
    Bio {
        #[command(subcommand)]
        cmd: Option<BioCmd>,
    },
    /// Your level, its cat, your points, the experience to the next level and today's missions, as the app's level screen shows them.
    Rewards {
        /// Also list the points shop, cheapest first, marking what your points buy.
        #[arg(long)]
        shop: bool,
    },
    /// The gallery's running contest: its key, the title an entry takes ("<key>+<name>"), the entries and artists so far, and Divoom's latest announcements with their pages (the posts are pictures, so read them there). Entries must be drawn in the Divoom app.
    Contest,
    /// A post's comments, with the replies under each: `comments <GALLERY_ID>`. `comments list`, `unanswered` and `reply` give the social/v1 shapes.
    #[command(args_conflicts_with_subcommands = true, subcommand_negates_reqs = true)]
    Comments {
        #[command(subcommand)]
        cmd: Option<CommentsCmd>,
        /// The post's gallery id (`community posts`).
        #[arg(required = true)]
        gallery_id: Option<i64>,
    },
    /// Comments on your posts waiting for an answer: by someone else, with no reply of yours after them.
    /// Each line gives the post and comment ids `community reply` takes, then who wrote it and what.
    Unanswered,
    /// Reply to a comment on a post, as your account. Asks first unless --force.
    Reply {
        /// The post's gallery id.
        gallery_id: i64,
        /// The comment answered: one under the post, or a reply in its thread (`community unanswered` lists them).
        comment_id: i64,
        /// What to say.
        text: String,
        /// Like the comment too.
        #[arg(long)]
        like: bool,
        /// Reply without asking.
        #[arg(long)]
        force: bool,
        /// Show what would be sent, without sending it.
        #[arg(long)]
        dry_run: bool,
    },
    /// Like a comment, as your account, without replying to it; --undo takes the like back. The thread is read first, and again after to confirm Divoom shows the change; a comment already so is left alone. Asks first unless --force. (`reply --like` does both at once.)
    Like {
        /// The post's gallery id.
        gallery_id: i64,
        /// The comment to like: one under the post, or a reply in its thread (`community comments <GALLERY_ID>` lists them).
        comment_id: i64,
        /// Take your like back instead.
        #[arg(long)]
        undo: bool,
        /// Like without asking.
        #[arg(long)]
        force: bool,
        /// Read the thread and show what would be sent, without sending it.
        #[arg(long)]
        dry_run: bool,
    },
}

/// `community posts`: the social/v1 profile's post reads.
#[derive(Subcommand, Debug)]
pub enum PostsCmd {
    /// Your gallery posts, newest first, with their views, likes, comments and shares (post-list/v1).
    #[command(visible_alias = "ls")]
    List(#[command(flatten)] pk_cli_core::RangeArgs),
    /// One of your gallery posts with its counts (post/v1).
    Get {
        /// The post's gallery id.
        id: String,
    },
}

/// `community bio`: the profile's bio.
#[derive(Subcommand, Debug)]
pub enum BioCmd {
    /// Change your profile's bio, in public. Divoom shows digits in a bio as `***`, so text with digits is refused: spell numbers out. After sending, the bio is read back and the command says what Divoom shows, which may still be the old one while Divoom reviews the new one. Asks first unless --force.
    Set {
        /// The new bio. An empty one clears it, as emptying the app's box does.
        text: String,
        /// Send digits anyway, though Divoom shows them as `***`.
        #[arg(long)]
        allow_digits: bool,
        /// Change it without asking.
        #[arg(long)]
        force: bool,
        /// Read the current bio and show what would be sent, without sending it.
        #[arg(long)]
        dry_run: bool,
    },
}

/// `community accounts`: the social/v1 profile's account read.
#[derive(Subcommand, Debug)]
pub enum AccountsCmd {
    /// The account you are signed in as: followers, following, posts (account-list/v1).
    #[command(visible_alias = "ls")]
    List,
}

/// `community comments`: the social/v1 profile's comment reads and replies.
#[derive(Subcommand, Debug)]
pub enum CommentsCmd {
    /// A post's comments, each with its replies oldest first and whether you answered it (comment-list/v1).
    #[command(visible_alias = "ls")]
    List {
        /// The post's gallery id.
        post_id: String,
    },
    /// Comments on your posts waiting for an answer: per thread, the last comment by someone else after your last reply (comment-unanswered/v1).
    Unanswered,
    /// Reply to a comment on your post, as your account: `reply <POST_ID> <COMMENT_ID> <TEXT>`, or `reply <COMMENT_ID> <TEXT> --post <POST_ID>` (comment-reply/v1). Asks first unless --force.
    Reply(CommentReplyArgs),
}

#[derive(Args, Debug)]
pub struct CommentReplyArgs {
    /// <POST_ID> <COMMENT_ID> <TEXT>, or <COMMENT_ID> <TEXT> with --post.
    #[arg(num_args = 2..=3, required = true, value_name = "ARGS")]
    words: Vec<String>,
    /// The post's gallery id, when the arguments start at the comment.
    #[arg(long, value_name = "POST_ID")]
    post: Option<String>,
    /// Like the comment too.
    #[arg(long)]
    like: bool,
    /// Reply without asking.
    #[arg(long)]
    force: bool,
    /// Read the thread and show what would be sent, without sending it.
    #[arg(long)]
    dry_run: bool,
}

impl CommentReplyArgs {
    /// The post, the comment and the reply, from either form.
    fn target(&self) -> Result<(i64, i64, &str), CliError> {
        let (post, comment, text) = match (&self.post, self.words.as_slice()) {
            (Some(p), [c, t]) => (p.as_str(), c.as_str(), t.as_str()),
            (None, [p, c, t]) => (p.as_str(), c.as_str(), t.as_str()),
            (Some(_), _) => {
                return Err(CliError::Usage(
                    "with --post, give the comment id and the reply: `reply <COMMENT_ID> <TEXT> --post <POST_ID>`".into(),
                ))
            }
            (None, _) => {
                return Err(CliError::Usage(
                    "give the post id, the comment id and the reply: `reply <POST_ID> <COMMENT_ID> <TEXT>`".into(),
                ))
            }
        };
        Ok((
            crate::social::gallery_id(post, "post")?,
            crate::social::gallery_id(comment, "comment")?,
            text,
        ))
    }
}

#[derive(Subcommand, Debug)]
pub enum AvatarCmd {
    /// Your profile picture's FileId.
    Show,
    /// Post a picture, GIF or scene to the gallery privately, then make it your profile picture. Asks first unless --force.
    Set(Box<AvatarArgs>),
    /// Make an existing drawing your profile picture: a FileId, or a gallery post with --gallery-id. Puts an old picture back, or finishes a `set` that stopped after posting. Asks first unless --force.
    Use {
        /// The drawing's FileId.
        #[arg(required_unless_present = "gallery_id", conflicts_with = "gallery_id")]
        file_id: Option<String>,
        /// A gallery post's id, whose drawing to use.
        #[arg(long)]
        gallery_id: Option<i64>,
        /// Set it without asking.
        #[arg(long)]
        force: bool,
    },
}

#[derive(Args, Debug)]
pub struct AvatarArgs {
    #[command(flatten)]
    pub source: SourceArgs,
    /// The title of the private gallery post that holds it.
    #[arg(long, default_value = "Avatar")]
    pub title: String,
    /// Render and encode it, and show what would be sent, without signing in or sending.
    #[arg(long)]
    pub dry_run: bool,
    /// Post and set it without asking.
    #[arg(long)]
    pub force: bool,
    /// Use it even when the scene check finds a problem a viewer would see.
    #[arg(long)]
    pub override_check: bool,
}

#[derive(Args, Debug)]
pub struct LoginArgs {
    /// What you sign in to the Divoom app with: its e-mail address, phone
    /// number or account name. The app sends it as typed.
    #[arg(long, visible_alias = "email")]
    pub account: String,
    /// Where the password comes from: --stdin or --from-env VAR; otherwise
    /// it is asked for without echo. It is sent hashed, as the app does, and
    /// not stored.
    #[command(flatten)]
    pub password: pk_cli_secrets::SecretSourceArgs,
}

#[derive(Args, Debug)]
pub struct PreviewArgs {
    #[command(flatten)]
    pub source: SourceArgs,
    /// Output file: .png (a contact sheet for animations) or .gif. Default: a temp file.
    #[arg(short, long)]
    pub output: Option<PathBuf>,
    /// Pixels per panel pixel.
    #[arg(long, default_value_t = 8)]
    pub scale: u32,
    /// Draw a labelled 8-pixel coordinate grid.
    #[arg(long)]
    pub grid: bool,
    /// Draw round LED dots like the panel.
    #[arg(long)]
    pub led: bool,
    /// Show it as `publish` uploads it: without the panel-drawn text.
    #[arg(long)]
    pub as_published: bool,
    /// Draw the panel's clock and date as at this time: `HH:MM` today, or
    /// `YYYY-MM-DDTHH:MM`. Default: now. Not with --as-published, which
    /// leaves the panel's text out.
    #[arg(long, value_name = "TIME", conflicts_with = "as_published")]
    pub at: Option<String>,
}

/// `--at`: a time today, or a date and time, in the local time zone.
fn preview_time(s: &str) -> Result<jiff::Zoned, CliError> {
    preview_time_from(s, &jiff::Zoned::now())
}

/// `--at` read against `now`. A wall time the clocks skip (a daylight-saving
/// gap) moves forward by the gap, as the panel's clock shows it.
fn preview_time_from(s: &str, now: &jiff::Zoned) -> Result<jiff::Zoned, CliError> {
    let bad = || CliError::Usage(format!("--at takes HH:MM or YYYY-MM-DDTHH:MM, not `{s}`"));
    let at = if s.contains('T') {
        s.parse::<jiff::civil::DateTime>().map_err(|_| bad())?
    } else {
        now.date()
            .to_datetime(s.parse::<jiff::civil::Time>().map_err(|_| bad())?)
    };
    at.to_zoned(now.time_zone().clone())
        .map_err(|e| CliError::Usage(format!("--at {s} is out of range here: {e}")))
}

#[derive(Subcommand, Debug)]
pub enum TuneCmd {
    /// Every tune: its id, kind, title, tempo and loop length.
    #[command(visible_alias = "ls")]
    List {
        /// Only tunes of this kind.
        #[arg(long, value_enum)]
        kind: Option<TuneKind>,
    },
    /// Render a tune to a WAV file (16-bit stereo), as the site plays it.
    Render {
        /// The tune's id: a design's name (`hearth`), `radio-…`, `bonus-…`, or a playlist's `soundtrack-…`.
        id: String,
        /// The WAV to write. Default: a temp file.
        #[arg(short, long)]
        output: Option<PathBuf>,
        /// Times through the loop after the intro.
        #[arg(long, default_value_t = 1, value_parser = clap::value_parser!(u32).range(1..=20))]
        loops: u32,
        /// Stop after this many seconds instead, ending the notes there.
        #[arg(long, conflicts_with = "loops")]
        seconds: Option<f64>,
        /// The site's volume slider, 0-1: mixed as the site plays it at this setting (the site starts at 0.35).
        #[arg(long, default_value_t = 0.35)]
        volume: f64,
        /// Samples a second.
        #[arg(long, default_value_t = 48000, value_parser = clap::value_parser!(u32).range(8000..=96000))]
        sample_rate: u32,
        /// Read the tune from this file of tunes (site/tunes.json's shape) instead of the built-in ones.
        #[arg(long, value_name = "PATH")]
        tune_file: Option<PathBuf>,
        /// Where every drum hit starts reading the noise, in seconds (chip.js picks at random); for comparing renders.
        #[arg(long, hide = true)]
        noise_offset: Option<f64>,
        /// The audio clock's time at the song's start, as the page's would be; for comparing renders.
        #[arg(long, hide = true, default_value_t = 0.0)]
        start_at: f64,
    },
    /// Arrange each playlist's soundtrack from its designs' tunes, as designs/arrangements.json says, and write site/soundtracks.json. Run in a checkout of the repository, then set the soundtracks' gains with site/dev/check-tunes.cjs (`make soundtracks` does both).
    Arrange {
        /// The repository checkout.
        #[arg(long, value_name = "DIR", default_value = ".")]
        repo: PathBuf,
        /// Write nothing; fail when site/soundtracks.json is not what the arrangements make.
        #[arg(long)]
        check: bool,
    },
}

#[derive(Subcommand, Debug)]
pub enum SceneCmd {
    /// List the built-in templates.
    #[command(visible_alias = "ls")]
    Templates,
    /// Print a template as scene JSON to edit.
    Template {
        name: String,
        /// key=value template parameters (repeatable).
        #[arg(long = "set", value_name = "KEY=VALUE")]
        set: Vec<String>,
    },
    /// Check a scene file and report what it renders to.
    Validate { scene: String },
    /// The JSON Schema of pixoo-scene/v1.
    Schema,
    /// The designer's cheat sheet: layers, effects, placeholders, palettes.
    Guide,
}

#[derive(Args, Debug)]
pub struct NotifyArgs {
    pub text: String,
    #[arg(long)]
    pub title: Option<String>,
    #[arg(long)]
    pub color: Option<String>,
    /// Seconds on screen (1-300, default 8).
    #[arg(long)]
    pub duration: Option<u64>,
    /// Beep the buzzer.
    #[arg(long)]
    pub sound: bool,
    /// Leave the notification up instead of restoring the previous picture.
    #[arg(long)]
    pub no_restore: bool,
}

#[derive(Subcommand, Debug)]
pub enum OverlayCmd {
    /// Draw text with the panel's own font, over whatever is showing.
    Text {
        text: String,
        #[arg(long, default_value_t = 0)]
        x: u32,
        #[arg(long, default_value_t = 48)]
        y: u32,
        #[arg(long, default_value_t = 64)]
        width: u32,
        /// Device font id.
        #[arg(long, default_value_t = 2)]
        font: u32,
        #[arg(long, default_value = "white")]
        color: String,
        /// Scroll step in ms (lower is faster).
        #[arg(long, default_value_t = 60)]
        speed: u32,
        #[arg(long, value_enum, default_value = "left")]
        align: Align,
        /// Overlay slot 1-19; a new text in the same slot replaces it.
        #[arg(long, default_value_t = 1)]
        slot: u32,
    },
    /// Remove all device-drawn text.
    Clear,
}

#[derive(Subcommand, Debug)]
pub enum TimerCmd {
    /// Count down from DURATION: 90, 90s, 5m, 5m30s or 5:30, up to 59:59.
    Start { duration: String },
    /// Stop the countdown.
    Stop,
}

#[derive(Subcommand, Debug)]
pub enum AmbientCmd {
    /// Make a scene (file, JSON or @template) the ambient scene.
    Set {
        scene: String,
        #[arg(long = "set", value_name = "KEY=VALUE")]
        set: Vec<String>,
        /// Use it even when the scene check finds a problem a viewer would see (`pixoo check` lists them).
        #[arg(long)]
        override_check: bool,
    },
    /// Clear the ambient scene.
    Clear,
    /// Print the ambient scene.
    Show,
    /// Put the daemon's scene back on the panel after a clock face, the visualizer or a tool.
    Resume,
}

#[derive(Subcommand, Debug)]
pub enum FeedCmd {
    /// List configured feeds.
    #[command(visible_alias = "ls")]
    List,
    /// Add or replace a feed.
    Add(FeedAddArgs),
    /// Remove a feed.
    Remove { name: String },
    /// Run a feed once and show (or preview) what it produces.
    Test {
        name: String,
        /// Write a preview PNG here instead of sending to the panel.
        #[arg(long)]
        preview: Option<PathBuf>,
    },
}

#[derive(Args, Debug)]
pub struct FeedAddArgs {
    pub name: String,
    /// Run this shell command; its stdout (JSON or text) is the data.
    #[arg(long, conflicts_with_all = ["url", "music"])]
    pub command: Option<String>,
    /// GET this URL (JSON).
    #[arg(long, conflicts_with = "music")]
    pub url: Option<String>,
    /// Environment variable holding one "Header: value" for --url.
    #[arg(long, requires = "url")]
    pub header_env: Option<String>,
    /// JSON pointer selecting part of the --url answer, e.g. /data/0.
    #[arg(long, requires = "url")]
    pub select: Option<String>,
    /// Follow what Spotify / Apple Music plays.
    #[arg(long)]
    pub music: bool,
    #[arg(long, value_enum, requires = "music")]
    pub player: Option<MusicPlayer>,
    /// auto, art (album cover), gif (GIPHY), or ambient (keep the ambient
    /// scene and draw its music_layers while a track plays).
    #[arg(long, value_enum, requires = "music")]
    pub mode: Option<MusicMode>,
    /// Seconds between polls.
    #[arg(long)]
    pub interval: Option<u64>,
    /// Built-in template the values fill (default status).
    #[arg(long)]
    pub template: Option<String>,
    /// A scene file whose {placeholders} the values fill.
    #[arg(long)]
    pub scene: Option<PathBuf>,
}

#[derive(Subcommand, Debug)]
pub enum MusicCmd {
    /// Print the playing track.
    Now {
        #[arg(long, value_enum, default_value = "auto")]
        player: MusicPlayer,
    },
    /// Show the playing track on the panel once.
    Show {
        #[arg(long, value_enum, default_value = "auto")]
        player: MusicPlayer,
        #[arg(long, value_enum, default_value = "auto")]
        mode: ShowMode,
    },
}

/// What a tune is for.
#[derive(clap::ValueEnum, Clone, Copy, Debug, PartialEq, Eq)]
pub enum TuneKind {
    /// A design's own tune.
    Design,
    /// A radio track.
    Radio,
    /// A bonus track.
    Bonus,
    /// A playlist's soundtrack.
    Soundtrack,
}

impl TuneKind {
    fn name(self) -> &'static str {
        match self {
            Self::Design => "design",
            Self::Radio => "radio",
            Self::Bonus => "bonus",
            Self::Soundtrack => "soundtrack",
        }
    }
}

/// How the panel's clocks show the hour.
#[derive(clap::ValueEnum, Clone, Copy, Debug, PartialEq, Eq)]
pub enum HourFormat {
    #[value(name = "12")]
    H12,
    #[value(name = "24")]
    H24,
}

impl HourFormat {
    pub fn hours(self) -> u8 {
        match self {
            Self::H12 => 12,
            Self::H24 => 24,
        }
    }
}

/// How `music show` pictures a track (a feed's `ambient` mode has no
/// one-off form).
#[derive(clap::ValueEnum, Clone, Copy, Debug, PartialEq, Eq)]
pub enum ShowMode {
    /// A GIF matching the song when a GIPHY key is set, else album art.
    Auto,
    /// Pixel-art album cover with equalizer bars.
    Art,
    /// A GIF found for the song on GIPHY (needs a GIPHY API key).
    Gif,
}

impl From<ShowMode> for MusicMode {
    fn from(m: ShowMode) -> Self {
        match m {
            ShowMode::Auto => MusicMode::Auto,
            ShowMode::Art => MusicMode::Art,
            ShowMode::Gif => MusicMode::Gif,
        }
    }
}

#[derive(Subcommand, Debug)]
pub enum DaemonCmd {
    /// Run in the foreground (what the service runs).
    Run,
    /// Install and start it as a login service (launchd / systemd).
    Install,
    /// Stop and remove the service.
    Uninstall,
    /// Whether it runs, and what it is doing.
    Status,
}

#[derive(Subcommand, Debug)]
pub enum ConfigCmd {
    /// Print the config file path.
    Path,
    /// Show the configuration.
    Show,
    /// Set a key: device, api, transport, max_frames, style, webhook_port.
    Set { key: String, value: String },
    /// Remove a key.
    Unset { key: String },
}

#[derive(Subcommand, Debug)]
pub enum AuthCmd {
    /// The Divoom account signed in for `publish`, and whether a GIPHY key
    /// is available (auth-status/v1). The panel itself needs no sign-in.
    ///
    /// `divoom_account` is the signed-in account, or null; when the
    /// keychain or the stored session cannot be read it is null and
    /// `divoom_account_error` says why.
    /// `giphy_key` is `env`, `keychain`, `none`, or `unavailable` when the
    /// keychain could not be read (no keychain service, access denied); then
    /// `giphy_key_error` says why. Nothing needs the key, so that is not a failure.
    Status,
    /// Sign in to your Divoom account, as --profile <NAME>; its session is kept in the vault (the vault's key in the keychain), or, for the profile that adopted the sign-in from before profiles, in that keychain item. Refuses to change to another account while posts queued under the profile wait.
    Login(LoginArgs),
    /// Store the GIPHY API key in the keychain (from --stdin or --from-env).
    SetCredential(SetCredentialArgs),
    /// Sign out of Divoom (forgets the session here; Divoom has no sign-out
    /// call, so the token lapses on its own schedule); with --forget, also
    /// delete the stored GIPHY key, the bearer token of `pixoo mcp --http`, and
    /// the vault's key once no profile's sign-in is left in it.
    /// A server already running keeps the token it started with.
    Logout(LogoutArgs),
    /// Read the profile's keychain item (the vault's key, or the session of
    /// the profile that adopted the earlier sign-in) past every cache and say
    /// whether macOS had to ask (auth-key/v1). The first command to run
    /// after an install; `--no-dialog` says whether a scheduled job could
    /// read it without anyone at the screen.
    Key(pk_cli_auth::key::KeyArgs),
}

/// Where the GIPHY key comes from, given the keychain read (`None` when the
/// environment supplies it), and the read's error if it failed.
fn giphy_key_state(read: Option<Result<bool, String>>) -> (&'static str, Option<String>) {
    match read {
        None => ("env", None),
        Some(Ok(true)) => ("keychain", None),
        Some(Ok(false)) => ("none", None),
        Some(Err(e)) => ("unavailable", Some(e)),
    }
}

static QUIET: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);

/// Whether `src` names the file at `out`.
fn same_file(src: &str, out: &std::path::Path) -> bool {
    let (Ok(a), Ok(b)) = (std::fs::canonicalize(src), std::fs::canonicalize(out)) else {
        return false;
    };
    a == b
}

fn video_cmd(cli: &Cli, a: &VideoArgs) -> Result<(), CliError> {
    use crate::video::{self, Caption, Look, Stage};
    let out_path = a
        .output
        .clone()
        .unwrap_or_else(|| default_out_path("video", "mp4"));
    let is_mp4 = out_path
        .extension()
        .and_then(|e| e.to_str())
        .is_some_and(|e| e.eq_ignore_ascii_case("mp4"));
    if !is_mp4 {
        return Err(CliError::Usage("video writes a .mp4".into()));
    }
    if !(0.0..=1.0).contains(&a.volume) {
        return Err(CliError::Usage("--volume must be 0-1".into()));
    }
    if let Some(id) = &a.playlist {
        return playlist_video_cmd(cli, a, id, out_path);
    }
    if a.source.src.is_empty() {
        return Err(CliError::Usage(
            "give what to film (a design, picture or scene), or --playlist ID".into(),
        ));
    }
    if same_file(&a.source.src, &out_path) {
        return Err(CliError::Usage(
            "the output is the source file; choose another -o".into(),
        ));
    }
    let template = a.source.src.strip_prefix('@');
    let tune_id = match a.tune.as_deref() {
        Some("none") => None,
        Some(id) => Some(id.to_string()),
        None => template.and_then(crate::sound::tune_for_template),
    };
    let song = match (&tune_id, &a.tune_file) {
        (Some(id), Some(f)) => Some(crate::sound::song_from_file(f, id)?),
        (Some(id), None) => Some(crate::sound::song(id)?),
        (None, _) => None,
    };
    let backdrop = a.backdrop.as_deref().map(Look::parse).transpose()?;
    let catalogued = template.and_then(templates::catalogued);
    let (title, site, layout) = video_captions(a, || {
        catalogued.as_ref().map(|c| c.title.clone()).ok_or_else(|| {
            CliError::Usage(format!(
                "{} is not a design in the catalogue: give the title, --title=TEXT",
                a.source.src
            ))
        })
    })?;
    let app = App::load(cli.config.as_ref(), cli.device.clone(), cli.common.verbose)?;
    let what = what_from(&a.source, &app)?;
    // Before the rendering, so a missing ffmpeg fails at once.
    let ff = video::ffmpeg()?;
    let p = app.prepare(&what)?;
    let anim = if a.with_panel_text {
        p.preview_anim()
    } else {
        p.anim.clone()
    };
    let still = anim.frames.len() <= 1;
    let timing = video::timing(video::loop_seconds(&anim), still, song.as_ref(), a.length);
    let (audio, gain_db) = match &song {
        Some(s) => {
            let (au, db) = video::music(s, &timing, a.volume, a.gain);
            (au, Some(db))
        }
        None => (video::silence(&timing), None),
    };
    let look = backdrop.unwrap_or_else(|| Look::from_design(&anim));
    let clock = catalogued.as_ref().and_then(|c| c.clock);
    let date = catalogued.as_ref().and_then(|c| c.date);
    let title_caption = title.as_ref().map(|t| Caption {
        text: t.clone(),
        color: clock.unwrap_or([240, 236, 228]),
    });
    let site_caption = site.as_ref().map(|t| Caption {
        text: t.clone(),
        color: date.unwrap_or([196, 192, 186]),
    });
    let stage = Stage::new(layout, &look, title_caption.as_ref(), site_caption.as_ref());
    let bytes = video::encode(
        &ff,
        &out_path,
        &layout,
        timing.frames,
        video::design_frames(&stage, &anim, &timing),
        &audio,
    )?;
    let tune = song.as_ref().map(|s| {
        let (rms, peak) = crate::sound::levels(&audio);
        json!({
            "id": s.id,
            "title": s.title,
            "music_end": timing.music_end.map(round2),
            "phrase": timing.phrase,
            "seamless": timing.seamless,
            "volume": a.volume,
            "gain_db": gain_db,
            "rms_db": round2(rms),
            "peak_db": round2(peak),
        })
    });
    let v = json!({
        "schema": "pixoo-video/v1",
        "path": out_path.display().to_string(),
        "bytes": bytes,
        "width": layout.width,
        "height": layout.height,
        "fps": video::FPS,
        "seconds": round2(timing.seconds),
        "frames": timing.frames,
        "design": {
            "frames": anim.frames.len(),
            "delay_ms": anim.delay_ms,
            "loop_seconds": round2(video::loop_seconds(&anim)),
            "loops": timing.loops,
            "speed": (1000.0 / timing.stretch).round() / 1000.0,
        },
        "tune": tune,
        "title": title,
        "site": site,
        "backdrop": [color::hex(look.top), color::hex(look.bottom)],
        "encoder": ff.codec,
        "live": p.live,
        "panel_text_left_out": !a.with_panel_text && !p.device_text.is_empty(),
    });
    emit(cli.common.json, &v, |v| {
        println!("{}", v["path"].as_str().unwrap_or(""));
        if cli.common.quiet {
            return;
        }
        let d = &v["design"];
        let loops = d["loops"].as_f64().unwrap_or(0.0);
        let loops = if loops.fract() == 0.0 {
            format!("{loops:.0}")
        } else {
            format!("{loops:.2}")
        };
        let pct = ((d["speed"].as_f64().unwrap_or(1.0) - 1.0) * 100.0).round();
        let speed = match pct {
            p if p > 0.0 => format!(", played {p}% faster to end with the tune"),
            p if p < 0.0 => format!(", played {}% slower to end with the tune", -p),
            _ => String::new(),
        };
        eprintln!(
            "{}×{}, {} s: {loops} loop(s) of the design{speed}",
            v["width"], v["height"], v["seconds"]
        );
        match v["tune"].as_object() {
            Some(t) => {
                let end = match (t["seamless"].as_bool(), t["phrase"].as_str()) {
                    (Some(true), Some(p)) => {
                        format!("ends with a {p} and loops with only a 21 ms pause at the seam")
                    }
                    (_, Some(p)) => format!("stops after a {p} at {} s and fades", t["music_end"]),
                    _ => "fades at the end".to_string(),
                };
                eprintln!(
                    "tune {}: {end}; {} dB of gain, RMS {} dBFS, peak {} dBFS",
                    t["id"].as_str().unwrap_or(""),
                    t["gain_db"],
                    t["rms_db"],
                    t["peak_db"]
                );
            }
            None => eprintln!("no tune: the sound track is silent (--tune ID adds one)"),
        }
        if v["panel_text_left_out"] == true {
            eprintln!("the panel-drawn clock and date are left out; --with-panel-text burns them in as they read now");
        }
    });
    Ok(())
}

fn observe_cmd(cli: &Cli, a: &ObserveArgs) -> Result<(), CliError> {
    use crate::observe::{self, analyse::Crop, capture, CropFrom, Options, Source};
    let json_mode = cli.common.json;
    if a.list_cameras {
        let cameras = capture::cameras(&capture::ffmpeg()?)?;
        emit(
            json_mode,
            &json!({"schema": "pixoo-observe-cameras/v1", "cameras": cameras}),
            |v| {
                for c in v["cameras"].as_array().into_iter().flatten() {
                    println!("{}  {}", c["index"], c["name"].as_str().unwrap_or(""));
                }
            },
        );
        return Ok(());
    }
    if let Some(dir) = &a.from {
        if !dir.is_dir() {
            return Err(CliError::NotFound(format!(
                "{} is not a folder",
                dir.display()
            )));
        }
    }
    if a.out.as_ref().is_some_and(|o| o.is_file()) {
        return Err(CliError::Usage("--out is a file; give a folder".into()));
    }
    let app = App::load(cli.config.as_ref(), cli.device.clone(), cli.common.verbose)?;
    let settings = app.cfg.observe.clone();
    let earlier = a.from.as_deref().map(observe::earlier).unwrap_or_default();
    let (crop, crop_from) = match (&a.crop, earlier.crop, &settings.crop) {
        (Some(s), _, _) => (Crop::parse(s).map_err(CliError::Usage)?, CropFrom::Flag),
        (None, Some(c), _) => (Some(c), CropFrom::Run),
        (None, None, Some(s)) => (
            Crop::parse(s).map_err(|e| CliError::Usage(format!("config observe.crop: {e}")))?,
            CropFrom::Config,
        ),
        (None, None, None) => (None, CropFrom::Auto),
    };
    let crop_from = if crop.is_some() {
        crop_from
    } else {
        CropFrom::Auto
    };
    let (vw, vh) = capture::VIDEO_SIZE;
    if let Some(c) = crop.filter(|c| a.from.is_none() && !c.fits(vw, vh)) {
        return Err(CliError::Usage(format!(
            "the crop {} does not fit the camera's {vw}×{vh} frame",
            c.text()
        )));
    }
    let source = match &a.from {
        Some(dir) => Source::Frames(dir.clone()),
        None => Source::Camera {
            camera: capture::valid_camera(
                a.camera
                    .as_deref()
                    .or(settings.camera.as_deref())
                    .unwrap_or(observe::DEFAULT_CAMERA),
            )
            .map_err(CliError::Usage)?,
            seconds: a.seconds,
        },
    };
    let known = known_designs(&app, &a.matches)?;
    let out = match (&a.out, &a.from) {
        (Some(o), _) => o.clone(),
        (None, Some(d)) if d.join("frames").is_dir() => d.clone(),
        _ => observe::default_dir()?,
    };
    let v = observe::run(&Options {
        source,
        fps: a.fps.or(earlier.fps).unwrap_or(observe::DEFAULT_FPS),
        out,
        crop,
        crop_from,
        threshold: a.threshold,
        snapshot: a.snapshot,
        known,
        at: earlier.at,
        quiet: cli.common.quiet,
    })?;
    emit(json_mode, &v, |v| print_observe(v, cli.common.quiet));
    Ok(())
}

/// The designs `--match` names, rendered as `pixoo preview` renders them.
/// Each is named for its file (or template) unless two share a name.
fn known_designs(
    app: &App,
    srcs: &[String],
) -> Result<Vec<crate::observe::analyse::Known>, CliError> {
    let short: Vec<String> = srcs
        .iter()
        .enumerate()
        .map(|(i, s)| {
            if let Some(t) = s.strip_prefix('@') {
                t.to_string()
            } else if s.trim_start().starts_with('{') {
                format!("scene-{}", i + 1)
            } else {
                std::path::Path::new(s)
                    .file_stem()
                    .map(|n| n.to_string_lossy().to_string())
                    .unwrap_or_else(|| s.clone())
            }
        })
        .collect();
    srcs.iter()
        .zip(&short)
        .map(|(src, name)| {
            let name = if short.iter().filter(|n| *n == name).count() > 1 {
                src.clone()
            } else {
                name.clone()
            };
            let what = what_from(&SourceArgs::of(src), app)?;
            let p = app.prepare(&what)?;
            Ok(crate::observe::analyse::Known::new(
                &name,
                &p.preview_anim().frames,
            ))
        })
        .collect()
}

fn print_observe(v: &Value, quiet: bool) {
    let s = |x: &Value| x.as_str().unwrap_or("").to_string();
    let c = &v["crop"];
    let crop = format!(
        "the panel at {},{},{},{} ({}); {} shows the crop",
        c["x"],
        c["y"],
        c["w"],
        c["h"],
        s(&c["from"]),
        s(&v["crop_image"])
    );
    let named = |m: &Value| match m["design"].as_str() {
        Some("unknown") => format!(
            "unknown (nearest {}, {})",
            s(&m["nearest"]),
            m["confidence"]
        ),
        Some(d) => format!("{d} ({})", m["confidence"]),
        None => String::new(),
    };
    if v["snapshot"] == true {
        println!("{}", s(&v["picture"]));
        if !quiet {
            eprintln!("{crop}");
            if v["match"].is_object() {
                eprintln!("looks like {}", named(&v["match"]));
            }
        }
        return;
    }
    println!("{}", s(&v["timeline"]));
    println!("{}", s(&v["strip"]));
    for p in v["pictures"].as_array().into_iter().flatten() {
        let m = if p["match"].is_object() {
            format!("  {}", named(&p["match"]))
        } else {
            String::new()
        };
        println!(
            "{}  {}  {} s in {} showing(s){m}",
            s(&p["label"]),
            s(&p["path"]),
            p["seconds"],
            p["showings"]
        );
    }
    if !quiet {
        let how = match v["route"].as_str() {
            Some("terminal") => ", read through Terminal",
            _ => "",
        };
        eprintln!(
            "{} frames, {} s at {} fps{how}; {crop}",
            v["frames"], v["seconds"], v["fps"]
        );
    }
}

/// The title and site lines a video asks for, and the layout that has room
/// for them: a bare `--title` takes `default_title`.
fn video_captions(
    a: &VideoArgs,
    default_title: impl FnOnce() -> Result<String, CliError>,
) -> Result<(Option<String>, Option<String>, crate::video::Layout), CliError> {
    use crate::video::{self, Layout};
    let title = match &a.title {
        None => None,
        Some(Some(t)) if t.trim().is_empty() => {
            return Err(CliError::Usage("--title is empty".into()))
        }
        Some(Some(t)) => Some(t.trim().to_string()),
        Some(None) => Some(default_title()?),
    };
    let site = match &a.site {
        None => None,
        Some(Some(t)) if t.trim().is_empty() => {
            return Err(CliError::Usage("--site is empty".into()))
        }
        Some(t) => Some(t.as_deref().unwrap_or(video::SITE).trim().to_string()),
    };
    let layout = Layout::new(a.aspect, title.is_some() || site.is_some());
    for (text, kind, flag) in [
        (&title, video::Line::Title, "--title"),
        (&site, video::Line::Site, "--site"),
    ] {
        if let Some(t) = text.as_deref().filter(|t| !layout.fits(t, kind)) {
            return Err(CliError::Usage(format!(
                "{flag} is too long to fit the frame: `{t}`"
            )));
        }
    }
    Ok((title, site, layout))
}

/// `pixoo video --playlist ID`: a library playlist's designs in order to
/// its soundtrack, as the site's player shows them.
fn playlist_video_cmd(
    cli: &Cli,
    a: &VideoArgs,
    id: &str,
    out_path: PathBuf,
) -> Result<(), CliError> {
    use crate::video::{self, playlist, Caption, Look};
    use std::io::IsTerminal;
    let all = templates::library_playlists();
    let p = all.iter().find(|p| p.id == id).ok_or_else(|| {
        let ids: Vec<&str> = all.iter().map(|p| p.id.as_str()).collect();
        CliError::NotFound(format!(
            "no playlist `{id}` in the design library; it has {}",
            ids.join(", ")
        ))
    })?;
    let tune_id = p
        .soundtrack
        .as_deref()
        .ok_or_else(|| CliError::NotFound(format!("playlist {id} has no soundtrack")))?;
    let song = crate::sound::song(tune_id)?;
    let timeline = playlist::Timeline::new(&song, &crate::sound::tune_value(tune_id, None)?)?;
    if !timeline.sections.iter().map(|s| &s.design).eq(&p.designs) {
        return Err(CliError::Other(format!(
            "this build's {tune_id} was arranged for other designs than {id} has"
        ))
        .with_remedy(
            "its site/soundtracks.json was not remade after designs/playlists.json changed: \
             in a checkout of the repository, run `make soundtracks` and build again",
        ));
    }
    let backdrop = a.backdrop.as_deref().map(Look::parse).transpose()?;
    let (title, site, layout) = video_captions(a, || Ok(p.title.clone()))?;
    let app = App::load(cli.config.as_ref(), cli.device.clone(), cli.common.verbose)?;
    // Before the rendering, so a missing ffmpeg fails at once.
    let ff = video::ffmpeg()?;
    let mut designs = Vec::with_capacity(timeline.sections.len());
    let mut text_left_out = false;
    for s in &timeline.sections {
        let scene = scene::Scene::parse(templates::build(&s.design, &HashMap::new())?)?;
        let prepared = app.prepare(&What::Scene {
            scene,
            base_dir: app::cwd().display().to_string(),
            vars: HashMap::new(),
        })?;
        text_left_out |= !prepared.device_text.is_empty();
        let look = backdrop.unwrap_or_else(|| Look::from_design(&prepared.anim));
        designs.push(playlist::Design {
            anim: prepared.anim,
            look,
        });
    }
    let timing = playlist::timing(&song);
    let (audio, gain_db) = video::music(&song, &timing, a.volume, a.gain);
    let title_caption = title.as_ref().map(|t| Caption {
        text: t.clone(),
        color: [240, 236, 228],
    });
    let site_caption = site.as_ref().map(|t| Caption {
        text: t.clone(),
        color: [196, 192, 186],
    });
    let mut draw = playlist::frames(
        &timeline,
        &designs,
        layout,
        title_caption.as_ref(),
        site_caption.as_ref(),
    );
    let fps = video::FPS as usize;
    let show = !cli.common.quiet && std::io::stderr().is_terminal();
    let minutes = |f: usize| format!("{}:{:02}", f / fps / 60, f / fps % 60);
    let bytes = video::encode(
        &ff,
        &out_path,
        &layout,
        timing.frames,
        |i, buf| {
            draw(i, buf);
            if show && i % (fps * 5) == 0 {
                eprint!("\rrendering {} of {}", minutes(i), minutes(timing.frames));
            }
        },
        &audio,
    );
    if show {
        eprint!("\r\x1b[K");
    }
    let bytes = bytes?;
    let (rms, peak) = crate::sound::levels(&audio);
    let catalogue_title = |d: &str| templates::catalogued(d).map(|c| c.title);
    let v = json!({
        "schema": "pixoo-video/v1",
        "path": out_path.display().to_string(),
        "bytes": bytes,
        "width": layout.width,
        "height": layout.height,
        "fps": video::FPS,
        "seconds": round2(timing.seconds),
        "frames": timing.frames,
        "design": null,
        "playlist": {
            "id": p.id,
            "title": p.title,
            "intro": round2(timeline.intro),
            "loop": round2(timeline.looped),
            "designs": timeline.sections.iter().zip(&designs).map(|(s, d)| json!({
                "design": s.design,
                "title": catalogue_title(&s.design),
                "start": round2(s.start),
                "bridge": round2(s.fade),
                "end": round2(s.end),
                "backdrop": [color::hex(d.look.top), color::hex(d.look.bottom)],
            })).collect::<Vec<_>>(),
        },
        "tune": {
            "id": song.id,
            "title": song.title,
            "music_end": timing.music_end.map(round2),
            "phrase": timing.phrase,
            "seamless": false,
            "volume": a.volume,
            "gain_db": gain_db,
            "rms_db": round2(rms),
            "peak_db": round2(peak),
        },
        "title": title,
        "site": site,
        "backdrop": backdrop.map(|l| [color::hex(l.top), color::hex(l.bottom)]),
        "encoder": ff.codec,
        "live": false,
        "panel_text_left_out": text_left_out,
    });
    emit(cli.common.json, &v, |v| {
        println!("{}", v["path"].as_str().unwrap_or(""));
        if cli.common.quiet {
            return;
        }
        let pl = &v["playlist"];
        let n = pl["designs"].as_array().map_or(0, Vec::len);
        let bridge = pl["designs"][0]["end"].as_f64().unwrap_or(0.0)
            - pl["designs"][0]["bridge"].as_f64().unwrap_or(0.0);
        eprintln!(
            "{}×{}, {} s: the {n} designs of {}, each dissolving into the next over {:.1} s",
            v["width"],
            v["height"],
            v["seconds"],
            pl["title"].as_str().unwrap_or(""),
            bridge
        );
        let t = &v["tune"];
        eprintln!(
            "soundtrack {}: once through, then a {} into the first design's tune, and fades; \
             {} dB of gain, RMS {} dBFS, peak {} dBFS",
            t["id"].as_str().unwrap_or(""),
            t["phrase"].as_str().unwrap_or("bar"),
            t["gain_db"],
            t["rms_db"],
            t["peak_db"]
        );
        if v["panel_text_left_out"] == true {
            eprintln!("the panel-drawn clock and date of its faces are left out");
        }
    });
    Ok(())
}

fn tune_cmd(cli: &Cli, cmd: &TuneCmd) -> Result<(), CliError> {
    let json_mode = cli.common.json;
    match cmd {
        TuneCmd::List { kind } => {
            let mut rows = Vec::new();
            for (id, title) in crate::sound::list() {
                let k = crate::sound::kind(&id);
                if kind.is_some_and(|want| want.name() != k) {
                    continue;
                }
                let song = crate::sound::song(&id)?;
                rows.push(json!({
                    "id": id,
                    "kind": k,
                    "title": title,
                    "bpm": song.bpm,
                    "intro_seconds": round2(song.intro_seconds()),
                    "loop_seconds": round2(song.loop_seconds()),
                }));
            }
            let v = json!({"schema": "pixoo-tunes/v1", "items": rows});
            emit(json_mode, &v, |v| {
                for t in v["items"].as_array().into_iter().flatten() {
                    println!(
                        "{:<34} {:<10} {:>6.1}s  {}",
                        t["id"].as_str().unwrap_or(""),
                        t["kind"].as_str().unwrap_or(""),
                        t["loop_seconds"].as_f64().unwrap_or(0.0),
                        t["title"].as_str().unwrap_or("")
                    );
                }
            });
            Ok(())
        }
        TuneCmd::Arrange { repo, check } => {
            let (arranged, text) = crate::sound::arrange::arrange_checkout(repo)?;
            let path = repo.join("site/soundtracks.json");
            let now = std::fs::read_to_string(&path).unwrap_or_default();
            let changed = now != text;
            if !*check && changed {
                std::fs::write(&path, &text)
                    .map_err(|e| CliError::Other(format!("writing {}: {e}", path.display())))?;
            }
            let v = json!({
                "schema": "pixoo-soundtracks/v1",
                "path": path.display().to_string(),
                "changed": changed,
                "written": changed && !*check,
                "items": arranged.iter().map(crate::sound::arrange::summary).collect::<Vec<_>>(),
            });
            emit(json_mode, &v, |v| {
                for t in v["items"].as_array().into_iter().flatten() {
                    println!(
                        "{:<34} {:<3} {:>3} bpm {:>3} voices {:>6.1}s  {}",
                        t["id"].as_str().unwrap_or(""),
                        t["key"].as_str().unwrap_or(""),
                        t["bpm"],
                        t["voices"],
                        t["loop_seconds"].as_f64().unwrap_or(0.0),
                        t["title"].as_str().unwrap_or("")
                    );
                }
                let state = match (v["changed"].as_bool(), v["written"].as_bool()) {
                    (Some(false), _) => Some("up to date"),
                    (_, Some(true)) => Some("written; set the gains with site/dev/check-tunes.cjs --file site/soundtracks.json --write"),
                    _ => None,
                };
                if let (Some(state), false) = (state, cli.common.quiet) {
                    eprintln!("{}: {state}", v["path"].as_str().unwrap_or(""));
                }
            });
            // Like `pixoo check` finding an error: the document says what
            // differs, and the exit code says that it does.
            if *check && changed {
                eprintln!(
                    "{} is not what designs/arrangements.json makes: run `make soundtracks`",
                    path.display()
                );
                std::process::exit(crate::render::check::FAILED_EXIT);
            }
            Ok(())
        }
        TuneCmd::Render {
            id,
            output,
            loops,
            seconds,
            volume,
            sample_rate,
            tune_file,
            noise_offset,
            start_at,
        } => {
            if !(0.0..=1.0).contains(volume) {
                return Err(CliError::Usage("--volume must be 0-1".into()));
            }
            if let Some(s) = seconds {
                if !(*s > 0.0 && *s <= 600.0) {
                    return Err(CliError::Usage(
                        "--seconds must be above 0 and at most 600".into(),
                    ));
                }
            }
            let out = output
                .clone()
                .unwrap_or_else(|| default_out_path(&format!("tune-{id}"), "wav"));
            if !out
                .extension()
                .and_then(|e| e.to_str())
                .is_some_and(|e| e.eq_ignore_ascii_case("wav"))
            {
                return Err(CliError::Usage("tune render writes a .wav".into()));
            }
            let song = match tune_file {
                Some(f) => crate::sound::song_from_file(f, id)?,
                None => crate::sound::song(id)?,
            };
            // The notes, then a second and a half for the last ones and the
            // echo to die away, as site/dev/check-tunes.cjs renders.
            let music =
                seconds.unwrap_or(song.intro_seconds() + *loops as f64 * song.loop_seconds());
            let audio = crate::sound::chip::render(
                &song,
                &crate::sound::RenderOpts {
                    sample_rate: *sample_rate,
                    music_end: music,
                    total: music + 1.5,
                    volume: *volume,
                    fade_out: 0.0,
                    noise_offset: *noise_offset,
                    start_at: *start_at,
                },
            );
            let bytes = crate::sound::write_wav(&audio, &out)?;
            let (rms, peak) = crate::sound::levels(&audio);
            let v = json!({
                "schema": "pixoo-tune-render/v1",
                "path": out.display().to_string(),
                "id": song.id,
                "title": song.title,
                "seconds": round2(audio.left.len() as f64 / *sample_rate as f64),
                "music_seconds": round2(music),
                "sample_rate": sample_rate,
                "rms_db": round2(rms),
                "peak_db": round2(peak),
                "bytes": bytes,
            });
            emit(json_mode, &v, |v| {
                println!("{}", v["path"].as_str().unwrap_or(""));
                if !cli.common.quiet {
                    eprintln!(
                        "\u{201c}{}\u{201d}: {} s, RMS {} dBFS, peak {} dBFS",
                        v["title"].as_str().unwrap_or(""),
                        v["seconds"],
                        v["rms_db"],
                        v["peak_db"]
                    );
                }
            });
            Ok(())
        }
    }
}

fn round2(x: f64) -> f64 {
    (x * 100.0).round() / 100.0
}

/// One JSON document with --json; otherwise the human text, unless --quiet.
fn emit(json_mode: bool, v: &Value, text: impl FnOnce(&Value)) {
    if json_mode {
        output::json(v);
    } else if !QUIET.load(std::sync::atomic::Ordering::Relaxed) {
        text(v);
    }
}

fn kv_pairs(set: &[String]) -> Result<HashMap<String, String>, CliError> {
    set.iter()
        .map(|s| {
            s.split_once('=')
                .map(|(k, v)| (k.trim().to_string(), v.to_string()))
                .filter(|(k, _)| !k.is_empty())
                .ok_or_else(|| CliError::Usage(format!("--set takes key=value, not `{s}`")))
        })
        .collect()
}

/// Interpret a source argument as a scene, template or media request.
fn what_from(a: &SourceArgs, _app: &App) -> Result<What, CliError> {
    let vars = kv_pairs(&a.set)?;
    if let Some(name) = a.src.strip_prefix('@') {
        let v = templates::build(name, &vars)?;
        let s = scene::Scene::parse(v)?;
        return Ok(What::Scene {
            scene: if a.music { s.with_music() } else { s },
            base_dir: app::cwd().display().to_string(),
            vars: HashMap::new(),
        });
    }
    if app::looks_like_scene(&a.src) {
        let (s, base) = app::load_scene(&a.src)?;
        return Ok(What::Scene {
            scene: if a.music { s.with_music() } else { s },
            base_dir: base.display().to_string(),
            vars,
        });
    }
    if !vars.is_empty() {
        return Err(CliError::Usage(
            "--set applies to scenes and @templates, not pictures".into(),
        ));
    }
    if a.music {
        return Err(CliError::Usage(
            "--music applies to scenes and @templates, not pictures".into(),
        ));
    }
    if let Some(n) = a.frames {
        if n == 0 || n > crate::render::MAX_FRAMES {
            return Err(CliError::Usage("--frames must be 1-60".into()));
        }
    }
    if let Some(bg) = &a.background {
        color::parse(bg)?;
    }
    Ok(What::Media {
        src: a.src.clone(),
        pixel: a.pixel.opts()?,
        max_frames: a.frames,
        speed: a.speed,
        start: a.start,
        duration: a.duration,
        fps: a.fps,
        background: a.background.clone(),
    })
}

fn print_show(v: &Value) {
    let s = &v;
    eprintln!(
        "showing {} on {} — {} frame(s) at {} ms, {} colours",
        s["shown"].as_str().unwrap_or("?"),
        s["device"].as_str().unwrap_or("?"),
        s["frames"],
        s["delay_ms"],
        s["colors"]
    );
    if let Some(h) = s["hint"].as_str() {
        eprintln!("note: {h}");
    }
    if s["live"] == "daemon" {
        eprintln!("the daemon keeps its clock current");
    }
}

/// Whether `cmd` acts on a Divoom account, and so needs `--profile`.
/// Commands that only talk to the panel on this network, render offline or
/// run the local daemon touch no account. A command that may do both (a
/// clock face, which goes through the cloud when the panel does not answer
/// here) needs it. Spelled out per command, so a new one is decided here.
pub fn acts_on_account(cmd: &Command) -> bool {
    match cmd {
        Command::Publish(_)
        | Command::PublishDesign(_)
        | Command::Unpublish { .. }
        | Command::Face(_)
        | Command::Playlist(_)
        | Command::Custom(_)
        | Command::Avatar(_)
        | Command::Community(_) => true,
        // The GIPHY key is one for the machine, whatever the profile; every
        // other `auth` command reads or changes a profile's sign-in.
        Command::Auth(a) => !matches!(a, AuthCmd::SetCredential(_)),
        // `run` posts as the account; the others read or change only the
        // local queue file.
        Command::PublishQueue(q) => matches!(q, PublishQueueCmd::Run { .. }),
        Command::Clock { id, .. } => id.is_some(),
        Command::Api { cloud, .. } => *cloud,
        Command::Discover { .. }
        | Command::Status
        | Command::Observe(_)
        | Command::Show(_)
        | Command::Text(_)
        | Command::Preview(_)
        | Command::Check(_)
        | Command::Export(_)
        | Command::Video(_)
        | Command::Tune(_)
        | Command::Scene(_)
        | Command::Notify(_)
        | Command::Overlay(_)
        | Command::Brightness { .. }
        | Command::Screen { .. }
        | Command::Channel { .. }
        | Command::Visualizer { .. }
        | Command::Timer { .. }
        | Command::Stopwatch { .. }
        | Command::Scoreboard { .. }
        | Command::Noise { .. }
        | Command::Rotate { .. }
        | Command::Mirror { .. }
        | Command::SyncTime
        | Command::TimeFormat { .. }
        | Command::Buzz { .. }
        | Command::Reboot { .. }
        | Command::Ambient(_)
        | Command::Feed(_)
        | Command::Music(_)
        | Command::Daemon(_)
        | Command::Config(_)
        | Command::Profiles(_)
        | Command::Mcp(_)
        | Command::SelfUpdate(_)
        | Command::Completions { .. }
        | Command::Info => false,
    }
}

pub fn run(cli: &Cli) -> Result<(), CliError> {
    let json_mode = cli.common.json;
    QUIET.store(cli.common.quiet, std::sync::atomic::Ordering::Relaxed);
    // Held to the end of the command, so its profile is not removed
    // under a post in progress.
    let mut _in_use = None;
    if acts_on_account(&cli.command) {
        // First, before the panel, the network or the keychain.
        let store = crate::config::store(cli.config.as_ref());
        let (acct, held) = Account::hold(&cli.profile, &store)?;
        crate::account::set_active(&acct, &store);
        let _ = HELD.set(acct);
        _in_use = Some(held);
    } else if cli.profile.profile.is_some() {
        // Not needed here, but a hint this command prints can name it.
        if let Ok(a) = account(cli) {
            crate::account::set_active(&a, &crate::config::store(cli.config.as_ref()));
        }
    }
    let load = || App::load(cli.config.as_ref(), cli.device.clone(), cli.common.verbose);
    match &cli.command {
        Command::Discover { save } => {
            let found = discover::lookup()?;
            if *save {
                let first = found.first().ok_or_else(|| {
                    CliError::NotFound("no Pixoo reported in from this network".into())
                })?;
                let mut app = load()?;
                app.update(|cfg| {
                    cfg.device = Some(first.ip.clone());
                    Ok(())
                })?;
            }
            let v = json!({"schema": "pixoo-discover/v1", "items": found, "saved": save});
            emit(json_mode, &v, |v| {
                let items = v["items"].as_array().cloned().unwrap_or_default();
                if items.is_empty() {
                    eprintln!("no panels found — is it on the same network as this computer?");
                } else {
                    output::table(&output::table_view(
                        &items,
                        &["name", "ip", "device_id", "mac"],
                    ));
                }
                if *save && !items.is_empty() {
                    eprintln!(
                        "saved {} as the default device",
                        items[0]["ip"].as_str().unwrap_or("")
                    );
                }
            });
            Ok(())
        }
        Command::Status => {
            let app = load()?;
            let v = status(&app)?;
            emit(json_mode, &v, |v| output::kv(v, 0));
            Ok(())
        }
        Command::Show(a) => {
            let app = load()?;
            let what = what_from(&a.source, &app)?;
            let (p, report) = app.gate(&what, Purpose::Show, a.override_check, OVERRIDE)?;
            warn(&report, cli.common.quiet);
            if a.dry_run {
                let mut v = serde_json::to_value(p.anim.summary()).expect("summary");
                v["schema"] = json!("pixoo-render/v1");
                v["shown"] = json!(p.kind);
                v["live"] = json!(p.live);
                v["check"] = json!(report);
                emit(json_mode, &v, |v| output::kv(v, 0));
                return Ok(());
            }
            let res = app.show_prepared(&what, &p)?;
            let v = serde_json::to_value(&res).expect("result serializes");
            emit(json_mode, &v, |v| {
                if !cli.common.quiet {
                    print_show(v)
                }
            });
            if a.live {
                live_loop(&app, &what, cli.common.quiet)?;
            }
            Ok(())
        }
        Command::Text(a) => {
            let app = load()?;
            let what = What::Text {
                text: a.text.clone(),
                color: a.color.clone(),
                background: a.background.clone(),
                font: a.font,
                scale: a.scale,
            };
            let (p, report) = app.gate(&what, Purpose::Show, a.override_check, OVERRIDE)?;
            warn(&report, cli.common.quiet);
            let v = serde_json::to_value(app.show_prepared(&what, &p)?).expect("result");
            emit(json_mode, &v, |v| {
                if !cli.common.quiet {
                    print_show(v)
                }
            });
            Ok(())
        }
        Command::Export(a) => {
            let out_path = a
                .output
                .clone()
                .unwrap_or_else(|| default_out_path("export", "gif"));
            let is_gif = out_path
                .extension()
                .and_then(|e| e.to_str())
                .is_some_and(|e| e.eq_ignore_ascii_case("gif"));
            if !is_gif {
                return Err(CliError::Usage("export writes a .gif".into()));
            }
            if same_file(&a.source.src, &out_path) {
                return Err(CliError::Usage(
                    "the output is the source file; choose another -o".into(),
                ));
            }
            let app = load()?;
            let what = what_from(&a.source, &app)?;
            let p = app.prepare(&what)?;
            let anim = if a.with_panel_text {
                p.preview_anim()
            } else {
                p.anim.clone()
            };
            let out = crate::render::export::write_gif(&anim, &out_path)?;
            let mut v = serde_json::to_value(&out).expect("export");
            v["schema"] = json!("pixoo-export/v1");
            v["live"] = json!(p.live);
            v["panel_text_left_out"] = json!(!a.with_panel_text && !p.device_text.is_empty());
            emit(json_mode, &v, |v| {
                println!("{}", v["path"].as_str().unwrap_or(""));
                if !cli.common.quiet {
                    eprintln!(
                        "{} frame(s) at {} ms, {} colours, {} bytes",
                        v["frames"], v["delay_ms"], v["colors"], v["bytes"]
                    );
                    if v["panel_text_left_out"] == true {
                        eprintln!("the panel-drawn clock and date are left out; --with-panel-text burns them in as they read now");
                    }
                    eprintln!(
                        "to share: put it in your phone's photos, then import it in the Divoom app"
                    );
                }
            });
            Ok(())
        }
        Command::Publish(a) => publish(cli, a, load),
        Command::PublishDesign(a) => publish_design(cli, a, load),
        Command::PublishQueue(cmd) => publish_queue_cmd(cli, cmd, load),
        Command::Face(a) => face_cmd(cli, &a.cmd, a.device_id, load),
        Command::Playlist(a) => playlist_cmd(cli, a, load),
        Command::Custom(a) => custom_cmd(cli, a, load),
        Command::Avatar(cmd) => avatar_cmd(cli, cmd, load),
        Command::Community(cmd) => community_cmd(cli, cmd),
        Command::Unpublish { gallery_id, force } => {
            if *gallery_id <= 0 {
                return Err(CliError::Usage(
                    "the gallery id is a positive number".into(),
                ));
            }
            let session = need_session(cli)?;
            pk_cli_core::confirm::gate(
                &cli.common,
                *force,
                &format!("Remove drawing {gallery_id} from the Divoom gallery?"),
            )?;
            crate::gallery::delete(&session, *gallery_id)?;
            emit(
                json_mode,
                &json!({"schema": "pixoo-unpublish/v1", "gallery_id": gallery_id, "removed": true}),
                |v| println!("removed drawing {}", v["gallery_id"]),
            );
            Ok(())
        }
        Command::Preview(a) => {
            let at = a.at.as_deref().map(preview_time).transpose()?;
            let app = load()?;
            let what = what_from(&a.source, &app)?;
            if a.scale == 0 || a.scale > 32 {
                return Err(CliError::Usage("--scale must be 1-32".into()));
            }
            let (p, report) = app.checked(
                &what,
                if a.as_published {
                    Purpose::Publish
                } else {
                    Purpose::Show
                },
            )?;
            if !cli.common.quiet {
                for line in report.lines() {
                    eprintln!("{line}");
                }
            }
            let out = a
                .output
                .clone()
                .unwrap_or_else(|| default_preview_path("png"));
            let shown = if a.as_published {
                p.anim.clone()
            } else {
                p.preview_anim_at(&at.unwrap_or_else(jiff::Zoned::now))
            };
            let written = preview::write(
                &shown,
                &out,
                &PreviewOpts {
                    scale: a.scale,
                    grid: a.grid,
                    led: a.led,
                    ..Default::default()
                },
            )?;
            let mut v = serde_json::to_value(&written).expect("written");
            v["schema"] = json!("pixoo-preview/v1");
            let s = serde_json::to_value(p.anim.summary()).expect("summary");
            for (k, x) in s.as_object().expect("object") {
                v[k] = x.clone();
            }
            v["live"] = json!(p.live);
            v["check"] = json!(report);
            emit(json_mode, &v, |v| {
                println!("{}", v["path"].as_str().unwrap_or(""));
                if !cli.common.quiet {
                    eprintln!(
                        "{} frame(s) at {} ms, {} colours",
                        v["frames"], v["delay_ms"], v["colors"]
                    );
                }
            });
            Ok(())
        }
        Command::Check(a) => {
            let app = load()?;
            let what = what_from(&a.source, &app)?;
            let purpose = if a.publish {
                Purpose::Publish
            } else {
                Purpose::Show
            };
            let (_, report) = app.checked(&what, purpose)?;
            emit(json_mode, &json!(report), |_| {
                if report.checked == "media" {
                    println!("pictures, GIFs and video are not checked");
                    return;
                }
                println!(
                    "{}: {} error(s), {} warning(s)",
                    if report.passed { "passed" } else { "failed" },
                    report.errors,
                    report.warnings
                );
                for line in report.lines() {
                    println!("{line}");
                }
            });
            if !report.passed {
                std::process::exit(crate::render::check::FAILED_EXIT);
            }
            Ok(())
        }
        Command::Scene(cmd) => scene_cmd(cli, cmd),
        Command::Video(a) => video_cmd(cli, a),
        Command::Observe(a) => observe_cmd(cli, a),
        Command::Tune(cmd) => tune_cmd(cli, cmd),
        Command::Notify(a) => {
            let app = load()?;
            let n = Notification {
                text: a.text.clone(),
                title: a.title.clone(),
                color: a.color.clone(),
                duration: a.duration,
                sound: a.sound.then_some(true),
            };
            let v = notify(&app, &n, !a.no_restore)?;
            emit(json_mode, &v, |v| {
                if !cli.common.quiet {
                    eprintln!("notified via {}", v["via"].as_str().unwrap_or("?"));
                }
            });
            Ok(())
        }
        Command::Overlay(cmd) => {
            let app = load()?;
            match cmd {
                OverlayCmd::Text {
                    text,
                    x,
                    y,
                    width,
                    font,
                    color: c,
                    speed,
                    align,
                    slot,
                } => {
                    if !(1..=19).contains(slot) {
                        return Err(CliError::Usage("--slot must be 1-19".into()));
                    }
                    let c = color::parse(c)?;
                    if text.is_empty() || text.chars().count() > 512 {
                        return Err(CliError::Usage(
                            "overlay text must be 1-512 characters".into(),
                        ));
                    }
                    let dev = app.device()?;
                    dev.send_text(*slot, text, *x, *y, *width, *font, c, *speed, *align)?;
                    let v = json!({"schema": "pixoo-overlay/v1", "slot": slot, "text": text});
                    emit(json_mode, &v, |_| {});
                }
                OverlayCmd::Clear => {
                    app.device()?.clear_text()?;
                    emit(
                        json_mode,
                        &json!({"schema": "pixoo-overlay/v1", "cleared": true}),
                        |_| {},
                    );
                }
            }
            Ok(())
        }
        Command::Brightness { level } => {
            let app = load()?;
            if let Some(l) = level {
                if *l > 100 {
                    return Err(CliError::Usage("brightness is 0-100".into()));
                }
            }
            let dev = app.device()?;
            if let Some(l) = level {
                dev.set_brightness(*l)?;
            }
            let (b, _) = dev.clock_info()?;
            let v = json!({"schema": "pixoo-brightness/v1", "brightness": b});
            emit(json_mode, &v, |v| println!("{}", v["brightness"]));
            Ok(())
        }
        Command::Screen { state } => {
            let app = load()?;
            let dev = app.device()?;
            if let Some(s) = state {
                dev.screen(s == "on")?;
            }
            // The panel's answer, else the state just set; `unknown` when
            // neither says.
            let on = dev.screen_on()?.or(state.as_deref().map(|s| s == "on"));
            let word = match on {
                Some(true) => "on",
                Some(false) => "off",
                None => "unknown",
            };
            let v = json!({"schema": "pixoo-screen/v1", "screen": word});
            emit(json_mode, &v, |v| {
                println!("{}", v["screen"].as_str().unwrap_or("unknown"))
            });
            Ok(())
        }
        Command::Channel { channel } => {
            let idx = device::CHANNELS
                .iter()
                .find(|(n, _)| n.eq_ignore_ascii_case(channel))
                .map(|(_, i)| *i)
                .or_else(|| channel.parse().ok())
                .ok_or_else(|| {
                    CliError::Usage(format!(
                        "`{channel}` is not clock, cloud, visualizer, custom, or a number"
                    ))
                })?;
            let app = load()?;
            let dev = app.device()?;
            let name = device::channel_name(u64::from(idx));
            let (now, held) = daemon::with_hold(&app, Some(&name), || {
                dev.set_channel(idx)?;
                dev.index()
            })?;
            let mut v = json!({"schema": "pixoo-channel/v1", "channel": device::channel_name(now), "index": now});
            if let Some(h) = held {
                v["daemon_held"] = json!(h);
            }
            emit(json_mode, &v, |v| {
                println!("{}", v["channel"].as_str().unwrap_or(""))
            });
            Ok(())
        }
        Command::Clock { id, device_id } => {
            if device_id.is_some_and(|d| d <= 0) {
                return Err(CliError::Usage("--device-id is a positive number".into()));
            }
            let app = load()?;
            let done = match id {
                Some(face) => show_face(&app, *face, "clock", || {
                    let session = need_session(cli)?;
                    let device = face_device(cli, &app, &session, *device_id)?;
                    Ok((session, device))
                })?,
                // Without a face there is nothing the cloud could send.
                None => {
                    let dev = app.device()?;
                    let (shown, held) = daemon::with_hold(&app, Some("clock"), || {
                        dev.set_channel(0)?;
                        dev.showing(None)
                    })?;
                    FaceShown {
                        route: device::Route::Lan,
                        shown: Some(shown),
                        daemon_held: held,
                        lan_error: None,
                    }
                }
            };
            let mut v = json!({"schema": "pixoo-clock/v1"});
            done.report(&mut v, *id);
            if let (Some(id), Some(now)) = (id, done.shown.and_then(|s| s.clock_id)) {
                if now != u64::from(*id) && !cli.common.quiet {
                    eprintln!("note: the panel shows face {now}, not {id}");
                }
            }
            emit(json_mode, &v, |v| {
                let route = route_text(v);
                match (v["clock_id"].as_u64(), v["channel"].as_str()) {
                    (Some(f), Some("clock")) => println!("clock face {f}, {route}"),
                    (Some(f), Some(c)) => println!("face {f} (the {c} channel), {route}"),
                    (Some(f), None) => println!("face {f}, {route}"),
                    (None, c) => println!(
                        "the {} channel, {route}; the panel does not say which face",
                        c.unwrap_or("unknown")
                    ),
                }
                print_lan_error(v, cli.common.quiet);
            });
            Ok(())
        }
        Command::Visualizer { style } => tool_cmd(
            load()?,
            &tools::ToolRequest::Visualizer(*style),
            json_mode,
            |v| match v["state"]["style"].as_u64() {
                Some(n) => println!("visualizer style {n}"),
                None => println!("visualizer (the panel did not report its style)"),
            },
        ),
        Command::Timer { action } => {
            let req = tools::ToolRequest::Timer(match action {
                Some(TimerCmd::Start { duration }) => {
                    Some(tools::TimerAction::Start(tools::parse_duration(duration)?))
                }
                Some(TimerCmd::Stop) => Some(tools::TimerAction::Stop),
                None => None,
            });
            tool_cmd(load()?, &req, json_mode, |v| {
                let t = &v["state"];
                println!(
                    "{}:{:02} {}",
                    t["minutes"],
                    t["seconds"].as_u64().unwrap_or(0),
                    if t["running"] == true {
                        "running"
                    } else {
                        "stopped"
                    }
                )
            })
        }
        Command::Stopwatch { action } => {
            let req = tools::ToolRequest::Stopwatch(action.as_deref().map(|a| match a {
                "start" => tools::StopwatchAction::Start,
                "stop" => tools::StopwatchAction::Stop,
                _ => tools::StopwatchAction::Reset,
            }));
            tool_cmd(load()?, &req, json_mode, |v| {
                println!("{}", v["state"].as_str().unwrap_or(""))
            })
        }
        Command::Scoreboard { red, blue, reset } => {
            let req = tools::ToolRequest::Scoreboard {
                red: *red,
                blue: *blue,
                reset: *reset,
            };
            tool_cmd(load()?, &req, json_mode, |v| {
                println!("red {}, blue {}", v["state"]["red"], v["state"]["blue"])
            })
        }
        Command::Noise { state } => {
            let req = tools::ToolRequest::NoiseMeter(state.as_deref().map(|s| s == "on"));
            tool_cmd(load()?, &req, json_mode, |v| {
                println!("noise meter {}", v["state"].as_str().unwrap_or(""))
            })
        }
        Command::Rotate { degrees } => {
            let app = load()?;
            let q: u8 = degrees.parse::<u16>().map(|d| (d / 90) as u8).unwrap_or(0);
            app.device()?.set_rotation(q)?;
            emit(
                json_mode,
                &json!({"schema": "pixoo-rotate/v1", "degrees": degrees.parse::<u16>().unwrap_or(0)}),
                |_| {},
            );
            Ok(())
        }
        Command::Mirror { state } => {
            let app = load()?;
            app.device()?.set_mirror(state == "on")?;
            emit(
                json_mode,
                &json!({"schema": "pixoo-mirror/v1", "mirror": state}),
                |_| {},
            );
            Ok(())
        }
        Command::SyncTime => {
            let app = load()?;
            let t = app.device()?.sync_time()?;
            emit(
                json_mode,
                &json!({"schema": "pixoo-time/v1", "utc": t}),
                |_| {},
            );
            Ok(())
        }
        Command::TimeFormat { hours } => {
            let app = load()?;
            let dev = app.device()?;
            dev.set_hour_format(*hours == HourFormat::H24)?;
            let text = redraw_panel_text(&app, &dev);
            emit(
                json_mode,
                &json!({"schema": "pixoo-time-format/v1", "hours": hours.hours(), "panel_text": text}),
                |v| {
                    println!("{}-hour clock", v["hours"]);
                    if v["panel_text"] == "failed" {
                        eprintln!("the panel dropped its clock and date; show the scene again to bring them back");
                    }
                },
            );
            Ok(())
        }
        Command::Buzz { ms } => {
            if *ms == 0 || *ms > 10_000 {
                return Err(CliError::Usage("--ms must be 1-10000".into()));
            }
            let app = load()?;
            app.device()?.buzz(*ms, 0, *ms)?;
            emit(
                json_mode,
                &json!({"schema": "pixoo-buzz/v1", "ms": ms}),
                |_| {},
            );
            Ok(())
        }
        Command::Reboot { force } => {
            pk_cli_core::confirm::gate(&cli.common, *force, "Restart the panel?")?;
            let app = load()?;
            app.device()?.reboot()?;
            emit(
                json_mode,
                &json!({"schema": "pixoo-reboot/v1", "rebooting": true}),
                |_| eprintln!("the panel is restarting"),
            );
            Ok(())
        }
        Command::Ambient(cmd) => ambient_cmd(cli, cmd),
        Command::Feed(cmd) => feed_cmd(cli, cmd),
        Command::Music(cmd) => music_cmd(cli, cmd),
        Command::Daemon(cmd) => daemon_cmd(cli, cmd),
        Command::Api {
            command,
            data,
            cloud,
            force,
            dry_run,
        } => {
            let body: Value = match data {
                Some(d) => serde_json::from_str(d)
                    .map_err(|e| CliError::Usage(format!("--data is not JSON: {e}")))?,
                None => json!({}),
            };
            if *cloud {
                crate::gallery::check_command(command)?;
                if !body.is_object() {
                    return Err(CliError::Usage("--data is a JSON object".into()));
                }
                // Asked before the keychain is read, so a refusal raises no dialog.
                if !*dry_run && !crate::gallery::reads_only(command) {
                    pk_cli_core::confirm::gate(
                        &cli.common,
                        *force,
                        &format!(
                            "Send {command} to Divoom as the signed-in account? It may change the account or the panel."
                        ),
                    )?;
                }
                let session = need_session(cli)?;
                if *dry_run {
                    output::json(&crate::gallery::masked_request(&session, command, &body)?);
                    return Ok(());
                }
                output::json(&crate::gallery::call(&session, command, &body)?);
                return Ok(());
            }
            if !command.contains('/') {
                return Err(CliError::Usage(format!(
                    "`{command}` is not a device command (they look like Channel/GetIndex)"
                )));
            }
            let app = load()?;
            let v = app.device()?.raw(command, body)?;
            output::json(&v);
            Ok(())
        }
        Command::Config(cmd) => config_cmd(cli, cmd),
        Command::Auth(cmd) => auth_cmd(cli, cmd),
        Command::Profiles(cmd) => {
            let store = crate::config::store(cli.config.as_ref());
            let vault = crate::account::vault()?;
            let state_dir = crate::config::state_dir(&store)?;
            // Before the change: only the first profile added can be taken
            // for the sign-in kept before profiles.
            let overlooked = matches!(cmd, ProfilesCommand::Add { .. })
                && store.load::<crate::config::Config>()?.profiles.is_empty()
                && crate::account::used_before_profiles(&state_dir);
            pk_cli_config::profile::command::run(
                cmd,
                &crate::account::Host {
                    store: &store,
                    keychain: std::sync::Arc::new(crate::secrets::store()),
                    vault: &vault,
                    state_dir,
                    lock: pk_cli_auth::refresh_lock::RefreshLock::for_binary(BIN)?,
                    quiet: cli.common.quiet,
                    default_config: crate::account::other_config(cli.config.as_ref())?,
                    held: Default::default(),
                },
                &cli.common,
            )?;
            if overlooked && !cli.common.quiet {
                eprintln!(
                    "note: this computer posted to Divoom before pixoo had profiles; the new \
                     profile does not have that sign-in. `pixoo profiles adopt <NAME>`, under \
                     another name, keeps it"
                );
            }
            Ok(())
        }
        Command::Mcp(args) => {
            let tools = crate::mcp::PixooTools::new(cli.config.clone(), cli.device.clone());
            pk_cli_mcp::run(args, tools)
        }
        Command::SelfUpdate(args) => Updater {
            repo: REPO.into(),
            binary: BIN.into(),
            target: env!("BUILD_TARGET").into(),
            current: env!("CARGO_PKG_VERSION").into(),
        }
        .run_noting(
            args,
            json_mode,
            cli.common.quiet,
            &pk_cli_mcp::restart_note(BIN),
        ),
        Command::Completions { shell } => {
            clap_complete::generate(*shell, &mut Cli::command(), BIN, &mut std::io::stdout());
            Ok(())
        }
        Command::Info => {
            let info = CliInfo::new(
                BIN,
                env!("CARGO_PKG_VERSION"),
                &format!("https://github.com/{REPO}"),
                AuthInfo {
                    required: false,
                    method: "none".into(),
                    login_hint: None,
                },
                &[
                    "discover",
                    "status",
                    "observe",
                    "show",
                    "text",
                    "preview",
                    "check",
                    "export",
                    "video",
                    "tune",
                    "scene",
                    "notify",
                    "overlay",
                    "publish",
                    "publish-design",
                    "publish-queue",
                    "unpublish",
                    "face",
                    "playlist",
                    "custom",
                    "avatar",
                    "community",
                    "brightness",
                    "screen",
                    "channel",
                    "clock",
                    "visualizer",
                    "timer",
                    "stopwatch",
                    "scoreboard",
                    "noise",
                    "rotate",
                    "mirror",
                    "sync-time",
                    "time-format",
                    "buzz",
                    "reboot",
                    "ambient",
                    "feed",
                    "music",
                    "daemon",
                    "api",
                    "mcp",
                ],
            )
            .with_profiles(&[pk_cli_social::PROFILE])
            .with_build(pk_cli_core::build_info!());
            output::json(&serde_json::to_value(&info).expect("CliInfo serializes"));
            Ok(())
        }
    }
}

fn default_preview_path(ext: &str) -> PathBuf {
    default_out_path("preview", ext)
}

fn default_out_path(kind: &str, ext: &str) -> PathBuf {
    std::env::temp_dir().join(format!(
        "pixoo-{kind}-{}.{ext}",
        jiff::Zoned::now().strftime("%Y%m%d-%H%M%S")
    ))
}

/// Redraw a live scene each minute until interrupted.
fn live_loop(app: &App, what: &What, quiet: bool) -> Result<(), CliError> {
    let p = app.prepare(what)?;
    if !p.live {
        return Err(CliError::Usage(
            "--live is for scenes that show the time ({time}, {date}…)".into(),
        ));
    }
    if !quiet {
        eprintln!("redrawing every minute; Ctrl-C to stop");
    }
    let dev = app.device()?;
    loop {
        let wait = 60 - jiff::Zoned::now().second().max(0) as u64;
        std::thread::sleep(Duration::from_secs(wait.max(1)));
        let p = app.prepare(what)?;
        if let Err(e) = app.send(&dev, what, &p) {
            eprintln!("could not redraw: {}", e.message());
        }
    }
}

/// Run one of the panel's tools, holding a running daemon first when the
/// tool comes on screen. Returns its state and whether the daemon was held.
pub fn run_tool(app: &App, req: &tools::ToolRequest) -> Result<(Value, Option<bool>), CliError> {
    let dev = app.device()?;
    daemon::with_hold(app, req.shows().then(|| req.screen()), || {
        tool_state(&dev, req)
    })
}

fn tool_state(dev: &device::Device, req: &tools::ToolRequest) -> Result<Value, CliError> {
    use tools::{TimerAction, ToolRequest};
    Ok(match req {
        ToolRequest::Timer(action) => {
            match action {
                Some(TimerAction::Start(secs)) => dev.set_timer(*secs, true)?,
                Some(TimerAction::Stop) => dev.set_timer(dev.timer()?.left_secs(), false)?,
                None => {}
            }
            json!(dev.timer()?)
        }
        ToolRequest::Stopwatch(action) => {
            if let Some(a) = action {
                dev.set_stopwatch(*a)?;
            }
            json!(dev.stopwatch()?)
        }
        ToolRequest::Scoreboard { red, blue, reset } => {
            if *reset {
                dev.set_scores(0, 0)?;
            } else if red.is_some() || blue.is_some() {
                let (r, b) = dev.scores()?.with(*red, *blue);
                dev.set_scores(r, b)?;
            }
            json!(dev.scores()?)
        }
        ToolRequest::NoiseMeter(on) => {
            if let Some(on) = on {
                dev.set_noise_meter(*on)?;
            }
            json!(if dev.noise_meter()? { "on" } else { "off" })
        }
        ToolRequest::Visualizer(style) => {
            dev.set_channel(2)?;
            if let Some(s) = style {
                dev.set_visualizer_style(*s)?;
            }
            let now = dev.visualizer_style()?;
            json!({"style": now, "built_in": now.map(|n| n < u64::from(tools::BUILT_IN_VISUALIZERS))})
        }
    })
}

fn tool_cmd(
    app: App,
    req: &tools::ToolRequest,
    json_mode: bool,
    human: impl Fn(&Value),
) -> Result<(), CliError> {
    let (state, held) = run_tool(&app, req)?;
    let mut v = json!({"schema": format!("pixoo-{}/v1", req.screen()), "state": state});
    if let Some(h) = held {
        v["daemon_held"] = json!(h);
    }
    emit(json_mode, &v, human);
    Ok(())
}

pub fn status(app: &App) -> Result<Value, CliError> {
    let host = app.host()?;
    let st = crate::state::load(app);
    let mut v = json!({"schema": "pixoo-status/v1", "device": host});
    match app.device() {
        Ok(dev) => {
            v["reachable"] = json!(true);
            v["api"] = json!(dev.revision);
            v["transport"] = json!(dev.transport_name());
            let index = dev.index().ok();
            if let Some(i) = index {
                v["channel"] = json!(device::channel_name(i));
            }
            if let Ok((b, c)) = dev.clock_info() {
                v["brightness"] = json!(b);
                // The panel answers the clock channel's face on every
                // channel; off it, which face shows is not known.
                v["clock_id"] = json!(index.and_then(|i| device::face_showing(i, c, None)));
                if index != Some(0) {
                    v["clock_channel_face"] = json!(c);
                }
            }
            if let Ok(on) = dev.screen_on() {
                v["screen_on"] = json!(on);
            }
            v["tools"] = dev.tool_states();
        }
        Err(e) => {
            v["reachable"] = json!(false);
            v["error"] = json!(e.message());
        }
    }
    if let Some(shown) = &st.shown {
        v["last_shown"] = describe(shown);
        v["last_shown_at"] = json!(st.shown_at);
    }
    v["ambient"] = json!(st.ambient.as_ref().map(describe));
    v["daemon"] = match daemon::status(app) {
        Some(d) => {
            json!({"running": true, "showing": d["showing"], "feeds": d["feeds"].as_array().map(|a| a.len()).unwrap_or(0)})
        }
        None => json!({"running": false, "installed": service::installed()}),
    };
    v["feeds"] = json!(app
        .cfg
        .feeds
        .iter()
        .map(|f| f.name.clone())
        .collect::<Vec<_>>());
    Ok(v)
}

pub fn describe(w: &What) -> Value {
    match w {
        What::Media { src, .. } => {
            let s = if src.len() > 120 {
                format!("{}…", &src[..120])
            } else {
                src.clone()
            };
            json!(format!("media {s}"))
        }
        What::Scene { scene, .. } => json!(format!(
            "scene {}",
            scene.name.clone().unwrap_or_else(|| "(unnamed)".into())
        )),
        What::Text { text, .. } => json!(format!("text {text}")),
    }
}

/// Show a notification and restore what was there. Uses the daemon when it runs.
pub fn notify(app: &App, n: &Notification, restore: bool) -> Result<Value, CliError> {
    n.validate()?;
    if restore && daemon::status(app).is_some() {
        daemon::post(
            app,
            "/notify",
            &serde_json::to_value(n).expect("notification"),
        )?;
        return Ok(
            json!({"schema": "pixoo-notify/v1", "via": "daemon", "seconds": n.secs(), "restored": "by the daemon"}),
        );
    }
    let before = crate::state::load(app).shown;
    let what = n.what()?;
    let p = app.prepare(&what)?;
    let dev = app.device()?;
    if n.sound.unwrap_or(false) {
        let _ = dev.buzz(120, 80, 400);
    }
    dev.present(&p.anim, &p.device_text)?;
    // With no daemon running, the notification covers any screen a stopped
    // daemon saved a hold for.
    if daemon::absent(app) {
        daemon::drawn_without_daemon(app, None);
    }
    if !restore {
        crate::state::record_shown(app, &what);
        return Ok(
            json!({"schema": "pixoo-notify/v1", "via": "direct", "seconds": n.secs(), "restored": false}),
        );
    }
    std::thread::sleep(Duration::from_secs(n.secs()));
    let restored = match &before {
        Some(w) => match app.prepare(w).and_then(|p| app.send(&dev, w, &p)) {
            Ok(_) => json!(true),
            Err(e) => json!(format!("could not restore: {}", e.message())),
        },
        None => {
            dev.set_channel(0)?;
            json!("clock channel")
        }
    };
    Ok(
        json!({"schema": "pixoo-notify/v1", "via": "direct", "seconds": n.secs(), "restored": restored}),
    )
}

fn scene_cmd(cli: &Cli, cmd: &SceneCmd) -> Result<(), CliError> {
    let json_mode = cli.common.json;
    match cmd {
        SceneCmd::Templates => {
            let items: Vec<Value> = templates::listing()
                .iter()
                .map(|t| json!({"name": t.name, "params": t.params.join(","), "collection": t.collection, "about": t.about}))
                .collect();
            if json_mode {
                output::json(&json!({"schema": "pixoo-templates/v1", "items": items}));
            } else {
                output::table(&output::table_view(
                    &items,
                    &["name", "collection", "params", "about"],
                ));
            }
            Ok(())
        }
        SceneCmd::Template { name, set } => {
            let v = templates::build(name, &kv_pairs(set)?)?;
            println!("{}", serde_json::to_string_pretty(&v).expect("json"));
            Ok(())
        }
        SceneCmd::Validate { scene: s } => {
            let (sc, base) = app::load_scene(s)?;
            let r = scene::render(&sc, &scene::Context::new(base))?;
            let v = json!({"schema": "pixoo-scene-check/v1", "valid": true, "frames": r.frames.len(), "delay_ms": r.delay_ms, "live": r.live, "layers": sc.layers.len(), "device_text": r.device_text.len()});
            emit(json_mode, &v, |v| output::kv(v, 0));
            Ok(())
        }
        SceneCmd::Schema => {
            let schema = schemars::schema_for!(scene::Scene);
            output::json(&serde_json::to_value(schema).expect("schema"));
            Ok(())
        }
        SceneCmd::Guide => {
            if json_mode {
                output::json(
                    &json!({"schema": "pixoo-guide/v1", "guide": crate::guide::SCENE_GUIDE, "effects": effects::KINDS, "palettes": color::PALETTES, "templates": templates::names()}),
                );
            } else {
                println!("{}", crate::guide::SCENE_GUIDE);
            }
            Ok(())
        }
    }
}

fn ambient_cmd(cli: &Cli, cmd: &AmbientCmd) -> Result<(), CliError> {
    let app = App::load(cli.config.as_ref(), cli.device.clone(), cli.common.verbose)?;
    let json_mode = cli.common.json;
    match cmd {
        AmbientCmd::Set {
            scene: s,
            set,
            override_check,
        } => {
            let src = SourceArgs {
                src: s.clone(),
                pixel: PixelArgs::default(),
                frames: None,
                speed: None,
                start: None,
                duration: None,
                fps: None,
                background: None,
                set: set.clone(),
                music: false,
            };
            let what = what_from(&src, &app)?;
            if !matches!(what, What::Scene { .. }) {
                return Err(CliError::Usage(
                    "the ambient scene must be a scene (.json, inline JSON, or @template)".into(),
                ));
            }
            let (_, report) = app.gate(&what, Purpose::Show, *override_check, OVERRIDE)?;
            warn(&report, cli.common.quiet);
            let via = if daemon::hand_ambient(&app, &what).is_ok() {
                "daemon"
            } else {
                crate::state::update(&app, |st| st.ambient = Some(what.clone()))?;
                "saved"
            };
            let v = json!({"schema": "pixoo-ambient/v1", "ambient": describe(&what), "via": via});
            emit(json_mode, &v, |v| {
                if v["via"] == "saved" {
                    eprintln!("saved; the daemon is not running, so nothing changed on the panel yet — start it with `pixoo daemon install`");
                } else {
                    eprintln!("the daemon is showing it now");
                }
            });
            Ok(())
        }
        AmbientCmd::Clear => {
            // The daemon saves it itself.
            let via = if daemon::post(&app, "/ambient", &json!({"what": null})).is_ok() {
                "daemon"
            } else {
                crate::state::update(&app, |st| st.ambient = None)?;
                "saved"
            };
            emit(
                json_mode,
                &json!({"schema": "pixoo-ambient/v1", "ambient": null, "via": via}),
                |_| {},
            );
            Ok(())
        }
        AmbientCmd::Resume => {
            let via = if daemon::status(&app).is_some() {
                // `/clear` drops a picture shown through the daemon too, and
                // every daemon version has it.
                daemon::post(&app, "/clear", &json!({}))?;
                "daemon"
            } else {
                let what = crate::state::load(&app).ambient.ok_or_else(|| {
                    CliError::NotFound("no ambient scene is set".into())
                        .with_remedy("set one with `pixoo ambient set <scene>`")
                })?;
                app.show(&what)?;
                "shown"
            };
            emit(
                json_mode,
                &json!({"schema": "pixoo-ambient/v1", "resumed": true, "via": via}),
                |v| {
                    if v["via"] == "shown" {
                        eprintln!("shown once: without the daemon a live clock in it does not advance (`pixoo daemon install`)");
                    }
                },
            );
            Ok(())
        }
        AmbientCmd::Show => {
            let st = crate::state::load(&app);
            match st.ambient {
                Some(What::Scene { scene, .. }) => {
                    println!("{}", serde_json::to_string_pretty(&scene).expect("json"));
                    Ok(())
                }
                _ => Err(CliError::NotFound("no ambient scene is set".into())),
            }
        }
    }
}

fn feed_cmd(cli: &Cli, cmd: &FeedCmd) -> Result<(), CliError> {
    let mut app = App::load(cli.config.as_ref(), cli.device.clone(), cli.common.verbose)?;
    let json_mode = cli.common.json;
    match cmd {
        FeedCmd::List => {
            let items: Vec<Value> = app
                .cfg
                .feeds
                .iter()
                .map(|f| {
                    let mut v = serde_json::to_value(f).expect("feed");
                    v["interval"] = json!(feeds::default_interval(f));
                    v
                })
                .collect();
            if json_mode {
                output::json(&json!({"schema": "pixoo-feeds/v1", "items": items}));
            } else if items.is_empty() {
                eprintln!(
                    "no feeds — add one with `pixoo feed add <name> --command …|--url …|--music`"
                );
            } else {
                output::table(&output::table_view(
                    &items,
                    &["name", "kind", "interval", "template", "command", "url"],
                ));
            }
            Ok(())
        }
        FeedCmd::Add(a) => {
            let source = match (&a.command, &a.url, a.music) {
                (Some(c), None, false) => FeedSource::Command { command: c.clone() },
                (None, Some(u), false) => FeedSource::Http {
                    url: u.clone(),
                    header_env: a.header_env.clone(),
                    select: a.select.clone(),
                },
                (None, None, true) => FeedSource::Music {
                    player: a.player.unwrap_or_default(),
                    mode: a.mode.unwrap_or_default(),
                },
                _ => {
                    return Err(CliError::Usage(
                        "give exactly one of --command, --url or --music".into(),
                    ))
                }
            };
            let scene = a
                .scene
                .as_ref()
                .map(|p| {
                    let t = std::fs::read_to_string(p)
                        .map_err(|e| CliError::Usage(format!("reading {}: {e}", p.display())))?;
                    serde_json::from_str::<Value>(&t)
                        .map_err(|e| CliError::Usage(format!("{} is not JSON: {e}", p.display())))
                })
                .transpose()?;
            let feed = Feed {
                name: a.name.clone(),
                source,
                interval: a.interval,
                template: a.template.clone(),
                scene,
                enabled: true,
            };
            feeds::validate_feed(&feed)?;
            app.update(|cfg| {
                cfg.put_feed(feed.clone());
                Ok(())
            })?;
            let running = daemon::status(&app).is_some();
            let mut v =
                json!({"schema": "pixoo-feed/v1", "added": feed.name, "daemon_running": running});
            if let Some(w) = feeds::ambient_music_gap(&app, &feed) {
                v["warning"] = json!(w);
            }
            emit(json_mode, &v, |v| {
                if let Some(w) = v["warning"].as_str() {
                    eprintln!("note: {w}");
                }
                if running {
                    eprintln!("added; restart the daemon to pick it up: `pixoo daemon install`");
                } else {
                    eprintln!(
                        "added; feeds run inside the daemon — start it with `pixoo daemon install`"
                    );
                }
            });
            Ok(())
        }
        FeedCmd::Remove { name } => {
            app.update(|cfg| cfg.remove_feed(name))?;
            emit(
                json_mode,
                &json!({"schema": "pixoo-feed/v1", "removed": name}),
                |_| {},
            );
            Ok(())
        }
        FeedCmd::Test { name, preview: out } => {
            let feed = app
                .cfg
                .feeds
                .iter()
                .find(|f| &f.name == name)
                .cloned()
                .ok_or_else(|| CliError::NotFound(format!("no feed named `{name}`")))?;
            let update = match &feed.source {
                FeedSource::Music { player, mode } => {
                    let dir = app.state_dir()?;
                    let track = music::now_playing(*player, &dir)?;
                    let key = match mode {
                        MusicMode::Art | MusicMode::Ambient => None,
                        _ => crate::secrets::giphy_key(),
                    };
                    feeds::music_update(
                        *mode,
                        track,
                        &mut feeds::MusicMemo::default(),
                        key.as_deref(),
                    )?
                }
                _ => feeds::poll(&feed)?,
            };
            let (result, summary) = match update {
                None => ("nothing to show".to_string(), None),
                Some(feeds::Update::Idle) => ("idle (nothing playing)".to_string(), None),
                Some(feeds::Update::Music(on)) => (
                    if on {
                        "music playing: the ambient scene adds its music layers"
                    } else {
                        "nothing playing: the ambient scene drops its music layers"
                    }
                    .to_string(),
                    None,
                ),
                Some(feeds::Update::Notify(n)) => match out {
                    Some(path) => {
                        let p = app.prepare(&n.what()?)?;
                        preview::write(&p.preview_anim(), path, &PreviewOpts::default())?;
                        (
                            format!("notification previewed to {}", path.display()),
                            Some(n.text),
                        )
                    }
                    None => {
                        notify(&app, &n, true)?;
                        ("notification shown".to_string(), Some(n.text))
                    }
                },
                Some(feeds::Update::Show { what, summary, .. }) => match out {
                    Some(path) => {
                        let p = app.prepare(&what)?;
                        preview::write(&p.preview_anim(), path, &PreviewOpts::default())?;
                        (format!("previewed to {}", path.display()), Some(summary))
                    }
                    None => {
                        app.show(&what)?;
                        ("shown".to_string(), Some(summary))
                    }
                },
            };
            let v = serde_json::to_value(feeds::FeedTest {
                schema: "pixoo-feed-test/v1",
                feed: name.clone(),
                result,
                summary,
            })
            .expect("json");
            emit(json_mode, &v, |v| output::kv(v, 0));
            Ok(())
        }
    }
}

fn music_cmd(cli: &Cli, cmd: &MusicCmd) -> Result<(), CliError> {
    let app = App::load(cli.config.as_ref(), cli.device.clone(), cli.common.verbose)?;
    let dir = app.state_dir()?;
    match cmd {
        MusicCmd::Now { player } => {
            let t = music::now_playing(*player, &dir)?;
            let v = json!({"schema": "pixoo-now-playing/v1", "playing": t.is_some(), "track": t});
            emit(cli.common.json, &v, |v| match v["track"].as_object() {
                Some(t) => println!(
                    "{} — {} ({})",
                    t["title"].as_str().unwrap_or(""),
                    t["artist"].as_str().unwrap_or(""),
                    t["player"].as_str().unwrap_or("")
                ),
                None => println!("nothing playing"),
            });
            Ok(())
        }
        MusicCmd::Show { player, mode } => {
            let mode = &MusicMode::from(*mode);
            let track = music::now_playing(*player, &dir)?
                .ok_or_else(|| CliError::NotFound("nothing is playing".into()))?;
            let key = if *mode == MusicMode::Art {
                None
            } else {
                crate::secrets::giphy_key()
            };
            match feeds::music_update(
                *mode,
                Some(track),
                &mut feeds::MusicMemo::default(),
                key.as_deref(),
            )? {
                Some(feeds::Update::Show { what, summary, .. }) => {
                    let mut v = serde_json::to_value(app.show(&what)?).expect("json");
                    v["track"] = json!(summary);
                    emit(cli.common.json, &v, print_show);
                    Ok(())
                }
                _ => Err(CliError::NotFound("nothing is playing".into())),
            }
        }
    }
}

fn daemon_cmd(cli: &Cli, cmd: &DaemonCmd) -> Result<(), CliError> {
    let app = App::load(cli.config.as_ref(), cli.device.clone(), cli.common.verbose)?;
    let config = cli.config.as_ref().map(|p| p.display().to_string());
    match cmd {
        DaemonCmd::Run => daemon::run(app),
        DaemonCmd::Install => {
            app.host()?;
            let r = service::install(config.as_deref())?;
            let v = serde_json::to_value(&r).expect("json");
            emit(cli.common.json, &v, |v| {
                eprintln!(
                    "installed and started ({}); log: {}",
                    v["manager"].as_str().unwrap_or(""),
                    v["log"].as_str().unwrap_or("")
                )
            });
            Ok(())
        }
        DaemonCmd::Uninstall => {
            let r = service::uninstall()?;
            emit(
                cli.common.json,
                &serde_json::to_value(&r).expect("json"),
                |_| eprintln!("stopped and removed"),
            );
            Ok(())
        }
        DaemonCmd::Status => {
            let v = match daemon::status(&app) {
                Some(mut s) => {
                    s["running"] = json!(true);
                    s
                }
                None => {
                    json!({"schema": "pixoo-daemon-status/v1", "running": false, "installed": service::installed()})
                }
            };
            emit(cli.common.json, &v, |v| output::kv(v, 0));
            Ok(())
        }
    }
}

fn config_cmd(cli: &Cli, cmd: &ConfigCmd) -> Result<(), CliError> {
    let mut app = App::load(cli.config.as_ref(), cli.device.clone(), cli.common.verbose)?;
    match cmd {
        ConfigCmd::Path => {
            println!("{}", app.store.path()?.display());
            Ok(())
        }
        ConfigCmd::Show => {
            let mut v = serde_json::to_value(&app.cfg).expect("config");
            v["schema"] = json!("pixoo-config/v1");
            emit(cli.common.json, &v, |v| output::kv(v, 0));
            Ok(())
        }
        ConfigCmd::Set { key, value } => {
            app.update(|cfg| cfg.set(key, value))?;
            emit(
                cli.common.json,
                &json!({"schema": "pixoo-config/v1", "set": key, "value": value}),
                |_| {},
            );
            Ok(())
        }
        ConfigCmd::Unset { key } => {
            if !CONFIG_KEYS.contains(&key.as_str()) {
                return Err(CliError::Usage(format!(
                    "unknown config key `{key}` — one of: {}",
                    CONFIG_KEYS.join(", ")
                )));
            }
            app.update(|cfg| cfg.unset(key))?;
            emit(
                cli.common.json,
                &json!({"schema": "pixoo-config/v1", "unset": key}),
                |_| {},
            );
            Ok(())
        }
    }
}

/// The panel drops the text it draws itself (clock, date) when the hour
/// format changes. Send it again: through the daemon, which knows what is on
/// screen, or else from the last scene shown. `daemon`, `resent`, `none`
/// (nothing to send) or `failed`.
pub(crate) fn redraw_panel_text(app: &App, dev: &device::Device) -> &'static str {
    if daemon::status(app).is_some() {
        return match daemon::post(app, "/redraw", &json!({})) {
            Ok(_) => "daemon",
            Err(_) => "failed",
        };
    }
    match shown_panel_text(app, crate::state::load(app).shown) {
        Ok(None) => "none",
        Ok(Some(items)) => match dev.send_items(&items) {
            Ok(()) => "resent",
            Err(_) => "failed",
        },
        Err(_) => "failed",
    }
}

/// The panel-drawn text of `shown` when it is a scene that has some.
fn shown_panel_text(
    app: &App,
    shown: Option<What>,
) -> Result<Option<Vec<crate::render::scene::DeviceText>>, CliError> {
    let Some(what @ What::Scene { .. }) = shown else {
        return Ok(None);
    };
    let p = app.prepare(&what)?;
    Ok(Some(p.device_text).filter(|t| !t.is_empty()))
}

/// The account [`run`] held for this command. A rename meanwhile moves
/// nothing it keeps, so the command goes on with what it started with.
static HELD: std::sync::OnceLock<Account> = std::sync::OnceLock::new();

/// The profile `--profile` names, for a command that acts on a Divoom
/// account. Reads the config only, so a missing flag stops the command
/// (exit 2, listing the profiles) before any keychain or network work.
fn account(cli: &Cli) -> Result<Account, CliError> {
    if let Some(held) = HELD.get() {
        return Ok(held.clone());
    }
    Account::select(&cli.profile, &crate::config::store(cli.config.as_ref()))
}

/// The UTC offset in whole hours, as the Divoom app sends it ("+1", "-5").
fn divoom_time_zone() -> String {
    let hours = jiff::Zoned::now().offset().seconds() / 3600;
    format!("{hours:+}")
}

/// The flag that sends something the scene check refused.
const OVERRIDE: &str = "--override-check";

/// Print the check's warnings on stderr.
fn warn(report: &crate::render::check::Report, quiet: bool) {
    if !quiet {
        for line in report.warning_lines() {
            eprintln!("{line}");
        }
    }
}

/// A drawing rendered, checked and encoded for the gallery, and the
/// `pixoo-publish/v1` record of it.
struct Upload {
    v: Value,
    file: Vec<u8>,
    publication: crate::gallery::Publication,
    frames: usize,
    md5: String,
}

fn prepare_upload(cli: &Cli, a: &PublishArgs, app: &App) -> Result<Upload, CliError> {
    prepare_upload_as(cli, a, app, false)
}

/// [`prepare_upload`]; for a face's picture (`face_picture`), the panel
/// draws the clock and date over the drawing, so the check is the one a
/// panel showing it gets, while the frames still leave that text out.
fn prepare_upload_as(
    cli: &Cli,
    a: &PublishArgs,
    app: &App,
    face_picture: bool,
) -> Result<Upload, CliError> {
    use crate::gallery;
    let title = a.title.trim();
    if title.is_empty() {
        return Err(CliError::Usage("--title is empty".into()));
    }
    let category = gallery::category_code(&a.category)
        .ok_or_else(|| CliError::Usage(format!("unknown --category {}", a.category)))?;
    let what = what_from(&a.source, app)?;
    // Burnt-in panel text goes up with it; otherwise the gallery gets none.
    let purpose = if a.with_panel_text || face_picture {
        Purpose::Show
    } else {
        Purpose::Publish
    };
    let (p, report) = app.gate(&what, purpose, a.override_check, OVERRIDE)?;
    warn(&report, cli.common.quiet);
    let anim = if a.with_panel_text {
        p.preview_anim()
    } else {
        p.anim.clone()
    };
    let frames = crate::render::export::limit_colors(&anim, gallery::MAX_COLORS);
    let file = gallery::encode(&frames, anim.delay_ms)?;
    let md5 = gallery::frames_md5(&frames);
    let publication = gallery::Publication {
        title: title.to_string(),
        description: a.description.trim().to_string(),
        category,
        private: a.private,
        locked: a.locked,
    };
    let v = json!({
        "schema": "pixoo-publish/v1",
        "title": publication.title,
        "category": a.category.to_ascii_lowercase(),
        "visibility": if a.private { "private" } else { "public" },
        "frames": frames.len(),
        "delay_ms": anim.delay_ms,
        "bytes": file.len(),
        "panel_text_left_out": !a.with_panel_text && !p.device_text.is_empty(),
        "dry_run": a.dry_run,
        "check": report,
        // `request` only on a dry run (it would carry the session otherwise);
        // `state`, `gallery_id` and `file_id` only after a post.
        "request": null,
        "state": null,
        "gallery_id": null,
        "file_id": null,
    });
    Ok(Upload {
        v,
        file,
        publication,
        frames: frames.len(),
        md5,
    })
}

/// The Divoom session of the profile `--profile` names.
fn need_session(cli: &Cli) -> Result<crate::gallery::Session, CliError> {
    let acct = account(cli)?;
    let session = acct.need_session()?;
    // Now that the account is known, the profile's queued posts that name
    // none are its. `publish-queue run` does this itself, and fails if it
    // cannot; it is no reason to stop another command.
    let store = crate::config::store(cli.config.as_ref());
    if let Ok(dir) = crate::config::state_dir(&store) {
        let _ = crate::publishing::bind(&dir, session.user_id, |j| acct.owns_job(j));
    }
    Ok(session)
}

/// The session a dry run goes by: read only when that raises no dialog.
fn account_of_dry_run(cli: &Cli) -> Result<Option<crate::gallery::Session>, CliError> {
    Ok(account(cli)?.session_quiet())
}

/// The face share `publish --share-face` asks for, checked before anything
/// is read or sent.
fn share_plan(a: &PublishArgs) -> Result<Option<crate::publishing::Share>, CliError> {
    let Some(face) = a.share_face else {
        return Ok(None);
    };
    if face == 0 {
        return Err(CliError::Usage("a face id is a positive number".into()));
    }
    let name = a.share_name.as_deref().unwrap_or("").trim();
    let description = a.share_description.as_deref().unwrap_or("").trim();
    if name.is_empty() || description.is_empty() {
        return Err(CliError::Usage(
            "--share-face needs a --share-name and a --share-description, as the app does".into(),
        ));
    }
    for c in &a.share_set {
        crate::faces::parse_change(c)?;
    }
    Ok(Some(crate::publishing::Share {
        face,
        name: name.to_string(),
        description: description.to_string(),
        changes: a.share_set.clone(),
    }))
}

/// What a queued post was made from, for the listing.
fn source_label(src: &str) -> String {
    let t = src.trim();
    if t.starts_with('{') {
        "an inline scene".into()
    } else if t.starts_with("data:") {
        "a data URI".into()
    } else {
        t.chars().take(120).collect()
    }
}

fn now_s() -> i64 {
    jiff::Timestamp::now().as_second()
}

/// The refusal to post while the gallery's last refusal is expected to hold.
fn held_error(pace: &crate::publishing::Pace, until: i64) -> CliError {
    use crate::publishing::clock;
    CliError::Upstream(format!(
        "the gallery refused a post from this account at {} for posting too often, and says \
         neither its limit nor when that lifts; the CLI holds posts until {}",
        pace.refused_at.map(clock).unwrap_or_default(),
        clock(until)
    ))
    .because(crate::gallery::RATE_LIMITED)
    .with_remedy(format!(
        "try again after then; `pixoo {PF} publish --wait` waits it out, and `pixoo {PF} publish --queue` \
         adds the post to the queue `pixoo {PF} publish-queue run` posts"
    ))
}

/// Uploads one post as `account` and keeps the publishing record
/// (`state/publish-queue.json`) that pacing reads. While the gallery's last
/// refusal of this account for posting too often is expected to hold, it
/// does not try: it refuses, or with `wait` waits it out. With `wait`, each
/// further refusal waits twice as long as the one before, 20 minutes up to
/// 2 hours.
fn upload_paced(
    cli: &Cli,
    app: &App,
    account: i64,
    file: Vec<u8>,
    request: &Value,
    wait: bool,
) -> Result<crate::gallery::Published, CliError> {
    use crate::{gallery, publishing};
    let dir = app.state_dir()?;
    let note = |msg: String| {
        if !cli.common.quiet {
            eprintln!("{msg}");
        }
    };
    // The record as this command kept it. A refusal that could not be
    // written down is still waited out.
    let mut own = publishing::Pace::default();
    loop {
        let on_disk = publishing::read(&dir)?.pace_of(account).clone();
        let pace = if own.held_until() > on_disk.held_until() {
            own.clone()
        } else {
            on_disk
        };
        if let Some(until) = pace.held_until().filter(|u| *u > now_s()) {
            if !wait {
                return Err(held_error(&pace, until));
            }
            note(format!(
                "the gallery refused this account at {} for posting too often; waiting until {}",
                pace.refused_at.map(publishing::clock).unwrap_or_default(),
                publishing::clock(until)
            ));
            std::thread::sleep(std::time::Duration::from_secs(
                (until - now_s()).max(0) as u64
            ));
            continue;
        }
        match gallery::upload(file.clone(), request) {
            Ok(p) => {
                let t = now_s();
                // The post is up whatever happens to the record.
                if let Err(e) = publishing::update(&dir, |q| {
                    q.pace_mut(account).posted(t);
                    Ok(())
                }) {
                    note(format!(
                        "note: the publishing record was not updated: {}",
                        e.message()
                    ));
                }
                return Ok(p);
            }
            Err(e) if e.reason() == Some(gallery::RATE_LIMITED) => {
                let t = now_s();
                own = pace;
                let secs = own.refused(t);
                if let Err(w) = publishing::update(&dir, |q| {
                    q.pace_mut(account).refused(t);
                    Ok(())
                }) {
                    note(format!(
                        "note: the refusal was not recorded ({}); this command still waits it out",
                        w.message()
                    ));
                }
                if !wait {
                    return Err(e);
                }
                note(format!(
                    "the gallery says this account posts too often; trying again in {} min, at {}",
                    secs / 60,
                    publishing::clock(t.saturating_add(secs as i64))
                ));
            }
            Err(e) => return Err(e),
        }
    }
}

fn publish(
    cli: &Cli,
    a: &PublishArgs,
    load: impl Fn() -> Result<App, CliError>,
) -> Result<(), CliError> {
    use crate::{gallery, publishing};
    if a.title.trim().is_empty() {
        return Err(CliError::Usage("--title is empty".into()));
    }
    if gallery::category_code(&a.category).is_none() {
        return Err(CliError::Usage(format!(
            "unknown --category {}",
            a.category
        )));
    }
    let share = share_plan(a)?;
    let app = load()?;
    let Upload {
        mut v,
        file,
        publication,
        frames,
        md5,
    } = prepare_upload(cli, a, &app)?;
    v["share"] = match &share {
        Some(s) => json!({"face": s.face, "name": s.name, "changes": s.changes, "shared": false}),
        None => Value::Null,
    };
    v["job"] = Value::Null;
    let visibility = if a.private { "privately" } else { "publicly" };
    let and_share = share
        .as_ref()
        .map(|s| format!(", then share face {} as \"{}\"", s.face, s.name))
        .unwrap_or_default();
    if a.dry_run {
        v["request"] = gallery::upload_request(None, &publication, frames, &md5);
        emit(cli.common.json, &v, |v| {
            println!(
                "would publish \"{}\": {} frame(s), {} bytes, {}{and_share}",
                v["title"].as_str().unwrap_or(""),
                v["frames"],
                v["bytes"],
                v["visibility"].as_str().unwrap_or("")
            );
        });
        return Ok(());
    }
    if a.queue {
        let question = format!(
            "Add \"{}\" ({frames} frame(s)) to the publish queue, to post {visibility} to the \
             Divoom gallery{and_share} when `pixoo {PF} publish-queue run` reaches it?",
            publication.title
        );
        // Nothing reads the keychain for a question that cannot be asked.
        pk_cli_core::confirm::require_confirmable(a.force, cli.common.interactive(), &question)?;
        let acct = account(cli)?;
        let stores = Stores::real()?;
        // Before asking, and also with `--quiet`: nothing else says that the
        // drawing may go up twice.
        let mut waiting = Vec::new();
        if !a.again {
            let dir = app.state_dir()?;
            if let Some(w) = acct.waits_unowned(&stores, &dir, &app.cfg.profiles, &md5)? {
                eprintln!("warning: {}", w.warning);
                waiting = w.jobs;
            }
        }
        pk_cli_core::confirm::confirm(a.force, &question)?;
        let id = acct.queue(
            &stores,
            &app.state_dir()?,
            publishing::NewJob {
                source: source_label(&a.source.src),
                publication,
                frames,
                md5,
                file,
                share,
            },
            &publishing::stamp(now_s()),
        )?;
        v["job"] = json!(id);
        v["state"] = json!("queued");
        v["waiting_for_no_profile"] = json!(waiting);
        emit(cli.common.json, &v, |v| {
            println!(
                "queued as job {}; `pixoo {PF} publish-queue run` posts it",
                v["job"]
            );
        });
        return Ok(());
    }
    let session = need_session(cli)?;
    // A refusal of this account still holding stops it here, before asking.
    if !a.wait {
        let pace = publishing::read(&app.state_dir()?)?
            .pace_of(session.user_id)
            .clone();
        if let Some(until) = pace.held_until().filter(|u| *u > now_s()) {
            return Err(held_error(&pace, until));
        }
    }
    pk_cli_core::confirm::gate(
        &cli.common,
        a.force,
        &format!(
            "Publish \"{}\" ({} frame(s)) {visibility} to the Divoom gallery as {}{and_share}?",
            publication.title, frames, session.email
        ),
    )?;
    let up = Upload {
        v,
        file,
        publication,
        frames,
        md5,
    };
    let (mut v, file_id_error) = post_prepared(cli, &app, &session, up, a.wait)?;
    if let Some(s) = &share {
        let posted = format!(
            "posted \"{}\" (gallery id {})",
            v["title"].as_str().unwrap_or(""),
            v["gallery_id"]
                .as_i64()
                .map_or("unknown".into(), |g| g.to_string())
        );
        let file_id = v["file_id"].as_str().map(str::to_string);
        let file_id = match (file_id, s.needs_file_id()) {
            (Some(f), _) => f,
            (None, false) => String::new(),
            (None, true) => {
                return Err(CliError::Upstream(format!(
                    "{posted}, but its FileId could not be read{}; read it later with \
                     `pixoo {PF} api --cloud Cloud/GalleryInfo` and share face {} with `pixoo {PF} face share`",
                    file_id_error.map(|e| format!(" ({e})")).unwrap_or_default(),
                    s.face
                )))
            }
        };
        let changes = s
            .changes_for(&file_id)
            .iter()
            .map(|c| crate::faces::parse_change(c))
            .collect::<Result<Vec<_>, _>>()?;
        let shared = face_device(cli, &app, &session, None).and_then(|device| {
            share_face(
                &session,
                device,
                s.face,
                &s.name,
                &s.description,
                &changes,
                true,
            )
        });
        if let Err(e) = shared {
            return Err(CliError::Upstream(format!(
                "{posted}, but sharing face {} failed: {}. Share it with `pixoo {PF} face share {} \
                 --name … --description …`{}",
                s.face,
                e.message(),
                s.face,
                if file_id.is_empty() {
                    String::new()
                } else {
                    format!(" (its FileId is {file_id})")
                }
            )));
        }
        v["share"]["shared"] = json!(true);
    }
    emit(cli.common.json, &v, |v| {
        let id = match (v["gallery_id"].as_i64(), v["file_id"].as_str()) {
            (Some(i), Some(f)) => format!(" (gallery id {i}, FileId {f})"),
            (Some(i), None) => format!(" (gallery id {i})"),
            _ => String::new(),
        };
        match v["state"].as_str() {
            Some("in_review") => println!("uploaded; the gallery holds it for review{id}"),
            _ => println!("published{id}"),
        }
        if v["share"]["shared"] == true {
            println!(
                "shared face {} as \"{}\"; Divoom reviews it and reports the result in the app",
                v["share"]["face"],
                v["share"]["name"].as_str().unwrap_or("")
            );
        }
    });
    Ok(())
}

/// Post a prepared upload as `session`, paced as `publish` is, and read the
/// drawing's FileId, which a face's picture item and `avatar use` take.
/// The record gains `state`, `gallery_id` and `file_id`. The post is made
/// either way, so a failed FileId read is only noted and handed back.
fn post_prepared(
    cli: &Cli,
    app: &App,
    session: &crate::gallery::Session,
    up: Upload,
    wait: bool,
) -> Result<(Value, Option<String>), CliError> {
    use crate::gallery;
    let Upload {
        mut v,
        file,
        publication,
        frames,
        md5,
    } = up;
    let request = gallery::upload_request(Some(session), &publication, frames, &md5);
    let out = upload_paced(cli, app, session.user_id, file, &request, wait)?;
    v["state"] = json!(out.state);
    v["gallery_id"] = json!(out.gallery_id);
    let mut file_id_error = None;
    if let Some(g) = out.gallery_id {
        match gallery_file_id(session, g) {
            Ok(f) => v["file_id"] = json!(f),
            Err(e) => {
                if !cli.common.quiet {
                    eprintln!("posted, but its FileId could not be read: {}", e.message());
                }
                file_id_error = Some(e.message().to_string());
            }
        }
    }
    Ok((v, file_id_error))
}

/// The face DIY Digital Clock, whose picture and colours a design's face share sets.
const DESIGN_FACE: u32 = 284;

/// `error.reason` of a `publish-design` for a design with nothing it posts.
const NOTHING_TO_POST: Reason = Reason::Provider("nothing_to_post");

/// `publish`'s arguments for one of a design's posts, from the catalogue.
fn design_publish_args(
    src: String,
    title: String,
    description: String,
    category: &str,
    private: bool,
) -> PublishArgs {
    PublishArgs {
        source: SourceArgs {
            src,
            pixel: PixelArgs::default(),
            frames: None,
            speed: None,
            start: None,
            duration: None,
            fps: None,
            background: None,
            set: Vec::new(),
            music: false,
        },
        title,
        description,
        category: category.to_string(),
        private,
        locked: false,
        with_panel_text: false,
        dry_run: false,
        force: true,
        override_check: false,
        wait: false,
        queue: false,
        again: false,
        share_face: None,
        share_name: None,
        share_description: None,
        share_set: Vec::new(),
    }
}

/// The catalogue's description with its tags as the gallery takes them.
fn with_tags(description: &str, tags: &[String]) -> String {
    let tags: Vec<String> = tags.iter().map(|t| format!("#{t}")).collect();
    [description.trim().to_string(), tags.join(" ")]
        .into_iter()
        .filter(|s| !s.is_empty())
        .collect::<Vec<_>>()
        .join(" ")
}

fn publish_design(
    cli: &Cli,
    a: &PublishDesignArgs,
    load: impl Fn() -> Result<App, CliError>,
) -> Result<(), CliError> {
    use crate::published_designs::{
        self as record, ArtNext, ArtRecord, ArtState, FaceNext, Looked,
    };
    use crate::{faces, gallery, publishing};
    // Everything is checked from the catalogue before the keychain is read.
    let d = templates::design(&a.design).ok_or_else(|| {
        CliError::NotFound(format!(
            "`{}` is not a design in the catalogue built into this pixoo ({}); \
             `pixoo scene templates` lists them, and a design merged since this build needs \
             `make install`",
            a.design.trim(),
            env!("CARGO_PKG_VERSION")
        ))
    })?;
    let t = d.template.clone();
    let category = d.category.clone().ok_or_else(|| {
        CliError::Usage(format!(
            "{t} has no gallery category in the catalogue; designs/tools/export.py takes it from its meta.json"
        ))
    })?;
    let art = matches!(a.part, DesignPart::Both | DesignPart::Art);
    let face = matches!(a.part, DesignPart::Both | DesignPart::Face);
    let colours = d.clock.clone().zip(d.date.clone());
    match (&d.art, &colours) {
        (None, None) if art || face => {
            return Err(CliError::Usage(format!(
                "{t} has no art version and no clock and date colours in the catalogue, so \
                 publish-design cannot post it; `pixoo {PF} publish @{t}` posts the design itself"
            ))
            .because(NOTHING_TO_POST))
        }
        (None, Some(_)) if art => {
            return Err(CliError::Usage(format!(
                "{t} has no art version; `--part face` shares its face alone"
            )))
        }
        (_, None) if face => {
            return Err(CliError::Usage(format!(
                "{t} has no clock and date colours in the catalogue, which its face share needs; \
                 `--part art` posts its art version alone"
            )))
        }
        _ => {}
    }
    let (clock, date) = colours.unwrap_or_default();
    let share_name = format!("{} Clock", d.title);
    let share_changes = |file_id: &str| -> Vec<String> {
        vec![
            format!("ClockImg={file_id}"),
            format!("HourColor={clock}"),
            format!("MinColor={clock}"),
            format!("TextColor={clock}"),
            format!("MonAColor={date}"),
            format!("MdayColor={date}"),
        ]
    };
    if face {
        for c in share_changes("{file_id}") {
            faces::parse_change(&c)?;
        }
    }
    let app = load()?;
    let dir = app.state_dir()?;
    // Render, check and encode both before anything is sent, so a finding
    // in the face stops the art post too.
    let art_up = match (&d.art, art) {
        (Some(v), true) => Some(prepare_upload(
            cli,
            &design_publish_args(
                format!("@{}", v.template),
                v.title.clone(),
                with_tags(&v.description, &d.tags),
                &category,
                false,
            ),
            &app,
        )?),
        _ => None,
    };
    let face_up = if face {
        Some(prepare_upload_as(
            cli,
            &design_publish_args(
                format!("@{t}"),
                format!("{} Clock Face", d.title),
                with_tags(&d.description, &d.tags),
                &category,
                true,
            ),
            &app,
            true,
        )?)
    } else {
        None
    };
    // What went out before, by the account it went out as: the signed-in
    // one for a run. A dry run needs no sign-in, so it goes by the one that
    // can be read without a dialog, or, with a single profile, by the
    // record's only account.
    let session = if a.dry_run {
        None
    } else {
        Some(need_session(cli)?)
    };
    let rec = record::read(&dir)?;
    // Whether it was looked up in the record, or there was none to look in.
    let (account, before, checked) = match &session {
        Some(s) => (Some(s.email.clone()), rec.design(s.user_id, &t), true),
        None => {
            let only = app.cfg.profiles.names().count() == 1;
            match (account_of_dry_run(cli)?, rec.only_account()) {
                (Some(s), _) => (Some(s.email), rec.design(s.user_id, &t), true),
                (None, Some((id, acc))) if only => {
                    (Some(acc.account.clone()), rec.design(id, &t), true)
                }
                _ => (
                    None,
                    record::DesignRecord::default(),
                    rec.accounts.is_empty(),
                ),
            }
        }
    };
    let art_next = record::art_next(before.art.as_ref(), a.again);
    let face_next = record::face_next(before.face.as_ref(), a.again);
    let face_record = |up: &Upload| {
        json!({
            "template": t,
            "frames": up.v["frames"],
            "bytes": up.v["bytes"],
            "check": up.v["check"],
            "file_id": null,
            "already": false,
            "share": {
                "face": DESIGN_FACE,
                "name": share_name,
                "description": d.description,
                "changes": share_changes("{file_id}"),
                "shared": false,
            },
        })
    };
    let mut v = json!({
        "schema": "pixoo-publish-design/v1",
        "design": t,
        "title": d.title,
        "category": category,
        "part": match a.part { DesignPart::Both => "both", DesignPart::Art => "art", DesignPart::Face => "face" },
        "dry_run": a.dry_run,
        "account": account,
        "art": art_up.as_ref().map(|u| { let mut r = u.v.clone(); r["already"] = json!(false); r }),
        "face": face_up.as_ref().map(face_record),
        "record": serde_json::to_value(&before).unwrap_or(Value::Null),
        "record_checked": checked,
    });
    // What the record says went out already is reported as it was sent.
    if art_up.is_some() && art_next == ArtNext::Done {
        if let Some(r) = &before.art {
            v["art"]["already"] = json!(true);
            v["art"]["state"] = json!(if r.in_review {
                "in_review"
            } else {
                "published"
            });
            v["art"]["gallery_id"] = json!(r.gallery_id);
            v["art"]["file_id"] = json!(r.file_id);
        }
    }
    if face_up.is_some() {
        if let Some(r) = &before.face {
            v["face"]["file_id"] = json!(r.file_id);
            v["face"]["share"]["changes"] = json!(share_changes(&r.file_id));
            if face_next == FaceNext::Done {
                v["face"]["already"] = json!(true);
                v["face"]["share"]["shared"] = json!(true);
            }
        }
    }
    let sends_art = art_up.is_some() && art_next != ArtNext::Done;
    let sends_face = face_up.is_some() && face_next != FaceNext::Done;
    let what = match (sends_art, sends_face) {
        (true, true) => format!(
            "publish \"{}\" publicly, then store its clock face and share it on face {DESIGN_FACE} as \"{share_name}\"",
            art_up.as_ref().map(|u| u.publication.title.as_str()).unwrap_or("")
        ),
        (true, false) => format!(
            "publish \"{}\" publicly",
            art_up.as_ref().map(|u| u.publication.title.as_str()).unwrap_or("")
        ),
        (false, true) => format!("share {t}'s clock face on face {DESIGN_FACE} as \"{share_name}\""),
        (false, false) => String::new(),
    };
    let done_line = |v: &Value| {
        if let Some(g) = v["art"]["gallery_id"].as_i64() {
            let title = v["art"]["title"].as_str().unwrap_or("");
            let before = if v["art"]["already"] == true {
                " (posted before)"
            } else {
                ""
            };
            match v["art"]["state"].as_str() {
                Some("in_review") => println!("uploaded \"{title}\"; the gallery holds it for review (gallery id {g}){before}"),
                _ => println!("published \"{title}\" (gallery id {g}){before}"),
            }
        }
        if v["face"]["share"]["shared"] == true {
            let before = if v["face"]["already"] == true {
                " (shared before)"
            } else {
                ""
            };
            println!(
                "shared face {DESIGN_FACE} as \"{}\" with its picture stored as {}{before}; Divoom reviews it and reports the result in the app",
                v["face"]["share"]["name"].as_str().unwrap_or(""),
                v["face"]["file_id"].as_str().unwrap_or("")
            );
        }
    };
    if a.dry_run {
        if let Some(u) = &art_up {
            v["art"]["request"] = gallery::upload_request(None, &u.publication, u.frames, &u.md5);
        }
        if face_up.is_some() {
            v["face"]["request"] = gallery::upload_local_request(None);
        }
        let lost = face_next == FaceNext::Unknown && face_up.is_some();
        emit(cli.common.json, &v, |v| {
            if !checked {
                println!(
                    "this machine's record of what was sent was not checked: which account this \
                     profile is signed in to could not be read without asking, so {t} may \
                     already be out"
                );
            }
            if lost {
                println!(
                    "would send nothing for the face: the last share's answer was lost, so Divoom may have it \
                     (--part face --again shares it again)"
                );
            }
            if !what.is_empty() {
                println!("would {what}");
            } else if !lost {
                println!("nothing to send: this machine's record says it all went out (--again sends it anyway)");
                done_line(v);
            }
        });
        return Ok(());
    }
    let session = session.expect("a run that is not a dry run has signed in");
    if face_next == FaceNext::Unknown && face_up.is_some() {
        return Err(CliError::Upstream(format!(
            "the last share of {t}'s face lost its answer, so Divoom may have it, and no command reads a share back"
        ))
        .because(gallery::OUTCOME_UNKNOWN)
        .with_remedy(format!(
            "look for Divoom's notification about \"{share_name}\" in the app; `pixoo {PF} publish-design {t} --part face --again` shares it again"
        )));
    }
    if what.is_empty() {
        emit(cli.common.json, &v, done_line);
        return Ok(());
    }
    // A refusal of this account still holding stops it here, before asking;
    // the face's file goes to the same upload host.
    let pace = publishing::read(&dir)?.pace_of(session.user_id).clone();
    if let Some(until) = pace.held_until().filter(|u| *u > now_s()) {
        return Err(held_error(&pace, until));
    }
    pk_cli_core::confirm::gate(
        &cli.common,
        a.force,
        &format!(
            "{} to the Divoom gallery as {}?",
            capitalized(&what),
            session.email
        ),
    )?;
    let save = |change: &dyn Fn(&mut record::DesignRecord)| {
        record::update(&dir, |r| {
            change(r.entry(session.user_id, &session.email, &t));
            Ok(())
        })
    };
    // The art version.
    // Set once the art is in the gallery: before this run, or by it.
    let mut posted = if sends_art {
        None
    } else {
        before
            .art
            .as_ref()
            .filter(|r| r.state == ArtState::Posted)
            .and_then(|r| r.gallery_id)
    };
    if let (Some(up), true) = (art_up, sends_art) {
        let title = up.publication.title.clone();
        let description = up.publication.description.clone();
        let uploads = |from: i64, to: i64| {
            crate::community::queue_posts(&gallery::call(
                &session,
                "GetMyUploadListV3",
                &crate::community::uploads_request(from, to),
            )?)
        };
        // A look found `p`, so nothing is left to send of the art.
        let found = |v: &mut Value, last: &ArtRecord, p: &publishing::GalleryPost| {
            save(&|r| r.art = Some(last.clone().found(p)))?;
            let _ = publishing::update(&dir, |q| {
                q.pace_mut(session.user_id)
                    .found(p.posted.unwrap_or(last.sent_at));
                Ok(())
            });
            v["art"]["state"] = json!("published");
            v["art"]["gallery_id"] = json!(p.gallery_id);
            v["art"]["file_id"] = json!(Some(&p.file_id).filter(|f| !f.is_empty()));
            v["art"]["already"] = json!(true);
            v["art"]["found"] = json!(true);
            Ok::<_, CliError>(Some(p.gallery_id))
        };
        if let (ArtNext::Look, Some(last)) = (&art_next, &before.art) {
            let at = publishing::clock(last.sent_at);
            let refusal = || {
                CliError::Upstream(format!(
                    "the gallery refused {t}'s art at {at} as pixels it already has"
                ))
                .because(gallery::ALREADY_POSTED)
            };
            let looked = last.look(uploads).map_err(|e| match last.refused {
                true => look_failed(e, &t),
                false => e,
            })?;
            match looked {
                Looked::Found(p) => posted = found(&mut v, last, &p)?,
                Looked::Unclear(post) if last.refused => {
                    return Err(refused_and_not_found(refusal(), &t, &post.to_string()))
                }
                Looked::Unclear(post) => {
                    return Err(CliError::Upstream(format!(
                        "{post}; look in the Divoom app"
                    )))
                }
                Looked::Missing { read, cut } => {
                    if let Err(until) = record::after_missing_look(last.sent_at, now_s()) {
                        if last.refused {
                            return Err(refused_and_not_found(
                                refusal(),
                                &t,
                                &not_among(read, cut),
                            ));
                        }
                        return Err(CliError::Upstream(format!(
                            "the answer to {t}'s art upload at {at} was lost, and it is not among the account's uploads yet"
                        ))
                        .because(gallery::OUTCOME_UNKNOWN)
                        .with_remedy(format!(
                            "run it again: from {} a post still missing is taken as never made and sent again",
                            publishing::clock(until)
                        )));
                    }
                }
            }
        }
        if posted.is_none() {
            let sending = ArtRecord::sending(&title, &description, now_s());
            save(&|r| r.art = Some(sending.clone()))?;
            match post_prepared(cli, &app, &session, up, false) {
                Ok((out, _)) => {
                    let gid = out["gallery_id"].as_i64();
                    let done =
                        sending.posted(gid, out["file_id"].as_str(), out["state"] == "in_review");
                    save(&|r| r.art = Some(done.clone()))?;
                    posted = gid.or(Some(0));
                    let mut out = out;
                    out["already"] = json!(false);
                    v["art"] = out;
                }
                Err(e) => {
                    let again = format!(
                        "run `pixoo {PF} publish-design {t}` again: it looks among the account's uploads before sending the art again"
                    );
                    let after =
                        record::after_failed_upload(before.art.as_ref(), sending, e.reason());
                    let saved = save(&|r| r.art = after.keep.clone());
                    let Some(refused) = after.look_now else {
                        return Err(match e.reason() {
                            Some(gallery::OUTCOME_UNKNOWN) => e.with_remedy(again),
                            _ => e,
                        });
                    };
                    saved?;
                    match refused.look(uploads).map_err(|e| look_failed(e, &t))? {
                        Looked::Found(p) => posted = found(&mut v, &refused, &p)?,
                        Looked::Missing { read, cut } => {
                            return Err(refused_and_not_found(e, &t, &not_among(read, cut)))
                        }
                        Looked::Unclear(post) => {
                            return Err(refused_and_not_found(e, &t, &post.to_string()))
                        }
                    }
                }
            }
        }
    }
    // The clock face: its picture stored with no gallery post, then shared.
    if let (Some(up), true) = (face_up, sends_face) {
        let art_note = match posted {
            Some(g) if g > 0 && art => format!("the art is posted (gallery id {g}); "),
            _ => String::new(),
        };
        let file_id = match &face_next {
            FaceNext::Share { file_id } => file_id.clone(),
            _ => match gallery::upload_local(&session, up.file) {
                Ok(f) => {
                    let stored = f.clone();
                    save(&|r| {
                        r.face = Some(record::FaceRecord {
                            state: record::FaceState::Stored,
                            file_id: stored.clone(),
                            stored_at: now_s(),
                            shared_at: None,
                        })
                    })?;
                    f
                }
                Err(e) => {
                    if e.reason() == Some(gallery::RATE_LIMITED) {
                        let _ = publishing::update(&dir, |q| {
                            q.pace_mut(session.user_id).refused(now_s());
                            Ok(())
                        });
                    }
                    return Err(e.with_remedy(format!(
                        "{art_note}`pixoo {PF} publish-design {t}` again stores and shares the face"
                    )));
                }
            },
        };
        v["face"]["file_id"] = json!(file_id);
        v["face"]["share"]["changes"] = json!(share_changes(&file_id));
        let changes = share_changes(&file_id)
            .iter()
            .map(|c| faces::parse_change(c))
            .collect::<Result<Vec<_>, _>>()?;
        save(&|r| {
            if let Some(f) = r.face.as_mut() {
                f.state = record::FaceState::Sharing;
            }
        })?;
        let shared = face_device(cli, &app, &session, None).and_then(|device| {
            share_face(
                &session,
                device,
                DESIGN_FACE,
                &share_name,
                &d.description,
                &changes,
                true,
            )
        });
        match shared {
            Ok(_) => {
                save(&|r| {
                    if let Some(f) = r.face.as_mut() {
                        f.state = record::FaceState::Shared;
                        f.shared_at = Some(now_s());
                    }
                })?;
                v["face"]["share"]["shared"] = json!(true);
            }
            Err(e) => {
                let state = record::after_share_error(&e);
                let lost = state == record::FaceState::ShareUnknown;
                let _ = save(&|r| {
                    if let Some(f) = r.face.as_mut() {
                        f.state = state;
                    }
                });
                let next = if lost {
                    format!(
                        "look for Divoom's notification about \"{share_name}\" in the app; `pixoo {PF} publish-design {t} --part face --again` shares it again"
                    )
                } else {
                    format!(
                        "`pixoo {PF} publish-design {t}` again shares it from the stored picture"
                    )
                };
                return Err(e.with_remedy(format!(
                    "{art_note}the face's picture is stored (FileId {file_id}); {next}"
                )));
            }
        }
    }
    v["record"] = record::read(&dir)
        .ok()
        .and_then(|r| serde_json::to_value(r.design(session.user_id, &t)).ok())
        .unwrap_or(Value::Null);
    emit(cli.common.json, &v, done_line);
    Ok(())
}

/// What a look that went through and found no post says.
fn not_among(read: usize, cut: bool) -> String {
    let newest = if cut { " newest" } else { "" };
    format!(
        "no public post with its title and description is among the account's {read}{newest} \
         uploads, which were looked at"
    )
}

/// `refusal`, of `design`'s art as pixels the gallery already has, with its post
/// not found, and `why`. The next run would find no more, so this is final.
fn refused_and_not_found(refusal: CliError, design: &str, why: &str) -> CliError {
    refusal.with_note(why).with_remedy(format!(
        "look in your gallery in the app: it can be there privately, or under another title or \
         description. `pixoo {PF} publish-design {design} --part face` shares the face all the same"
    ))
}

/// `e`, of a look that could not be made for a refused upload: a network
/// failure, a rate limit, a sign-in. It keeps its own reason, exit code and
/// remedy, since a later run gets past it: `already_posted` would end a
/// scheduled post for good.
fn look_failed(e: CliError, design: &str) -> CliError {
    e.with_note(format!(
        "the gallery refused {design}'s art before, as pixels it already has, and this was the look \
         for that post; `pixoo {PF} publish-design {design} --part face` shares the face without it"
    ))
}

fn capitalized(s: &str) -> String {
    let mut c = s.chars();
    c.next()
        .map(|f| f.to_uppercase().chain(c).collect())
        .unwrap_or_default()
}

/// A running queue's side effects: the gallery, the panel's face store,
/// the clock, and progress lines on stderr.
struct LiveQueue<'a> {
    cli: &'a Cli,
    app: &'a App,
    acct: Account,
    session: crate::gallery::Session,
    device: Option<i64>,
}

impl crate::publishing::Effects for LiveQueue<'_> {
    fn owns(&self, job: &crate::publishing::Job) -> bool {
        self.acct.owns_job(job)
    }
    fn now(&self) -> i64 {
        now_s()
    }

    fn sleep(&mut self, secs: u64) {
        std::thread::sleep(std::time::Duration::from_secs(secs));
    }

    fn post(
        &mut self,
        job: &crate::publishing::Job,
        file: Vec<u8>,
    ) -> Result<crate::publishing::Posted, CliError> {
        use crate::gallery;
        let request = gallery::upload_request(
            Some(&self.session),
            &job.publication(),
            job.frames,
            &job.md5,
        );
        let out = gallery::upload(file, &request)?;
        let file_id = out
            .gallery_id
            .and_then(|g| gallery_file_id(&self.session, g).ok());
        Ok(crate::publishing::Posted {
            gallery_id: out.gallery_id,
            file_id,
            in_review: out.state == "in_review",
        })
    }

    fn file_id(&mut self, gallery_id: i64) -> Result<String, CliError> {
        gallery_file_id(&self.session, gallery_id)
    }

    fn recent_posts(&mut self) -> Result<Vec<crate::publishing::GalleryPost>, CliError> {
        let v = crate::gallery::call(
            &self.session,
            "GetMyUploadListV3",
            &crate::community::uploads_request(1, 50),
        )?;
        crate::community::queue_posts(&v)
    }

    fn share(&mut self, job: &crate::publishing::Job, file_id: &str) -> Result<(), CliError> {
        let Some(s) = &job.share else {
            return Ok(());
        };
        let changes = s
            .changes_for(file_id)
            .iter()
            .map(|c| crate::faces::parse_change(c))
            .collect::<Result<Vec<_>, _>>()?;
        let device = match self.device {
            Some(d) => d,
            None => {
                let d = face_device(self.cli, self.app, &self.session, None)?;
                self.device = Some(d);
                d
            }
        };
        share_face(
            &self.session,
            device,
            s.face,
            &s.name,
            &s.description,
            &changes,
            true,
        )
        .map(|_| ())
    }

    fn event(&mut self, e: crate::publishing::Event) {
        use crate::publishing::{clock, Event};
        if self.cli.common.quiet {
            return;
        }
        let at = clock(now_s());
        let line = match e {
            Event::Waiting {
                secs,
                until,
                refused: true,
            } => format!(
                "waiting {} min, until {}, for the gallery's refusal to lift",
                secs.div_ceil(60),
                clock(until)
            ),
            Event::Waiting { secs, until, .. } => {
                format!("next post at {} (in {} s)", clock(until), secs)
            }
            Event::Posted { id, title, posted } => format!(
                "job {id}: posted \"{title}\"{}{}",
                posted
                    .gallery_id
                    .map(|g| format!(", gallery id {g}"))
                    .unwrap_or_default(),
                if posted.in_review {
                    ", held for review"
                } else {
                    ""
                }
            ),
            Event::Shared { id, face, name } => {
                format!("job {id}: shared face {face} as \"{name}\"")
            }
            Event::RateLimited { id, secs } => format!(
                "job {id}: the gallery says this account posts too often; trying again in {} min",
                secs / 60
            ),
            Event::NotSent { id, secs, error } => {
                format!("job {id}: not sent ({error}); trying again in {secs} s")
            }
            Event::LookupRetry { id, secs, error } => {
                format!("job {id}: looking up the post's FileId failed ({error}); asking again in {secs} s")
            }
            Event::Looking {
                id,
                secs: 0,
                why: Some(why),
            } => format!("job {id}: {why}; looking for the post in the gallery"),
            Event::Looking {
                id,
                secs,
                why: Some(why),
            } => format!("job {id}: {why}; looking for the post in the gallery in {secs} s"),
            Event::Looking { id, secs, .. } => {
                format!("job {id}: not in the gallery yet; looking again in {secs} s")
            }
            Event::Found {
                id,
                title,
                gallery_id,
                posted,
            } => format!(
                "job {id}: \"{title}\" is in the gallery after all: gallery id {gallery_id}{}",
                posted
                    .map(|t| format!(", posted at {}", clock(t)))
                    .unwrap_or_default()
            ),
            Event::NotFound { id, secs } => format!(
                "job {id}: not in the gallery {} min later, so it was not posted; it goes again in its turn",
                secs / 60
            ),
            Event::Empty => "the queue is empty".into(),
        };
        eprintln!("{at} {line}");
    }
}

/// What a run leaves for other profiles, as the end of its result line.
fn left_text(left: &LeftBy) -> String {
    if left.is_empty() {
        return String::new();
    }
    let each: Vec<String> = left
        .iter()
        .map(|(p, n)| format!("{p} {}", n.total()))
        .collect();
    format!("; waiting for other profiles: {}", each.join(", "))
}

/// `waiting_other_profiles` (`removed` false): how many posts wait for each
/// profile. `waiting_removed_profiles` (`removed` true): the same by the
/// storage name of one this config no longer has, apart as another profile
/// can be called that.
fn left_json(left: &LeftBy, removed: bool) -> Value {
    json!(left
        .iter()
        .filter(|(p, _)| p.removed == removed)
        .map(|(p, n)| (p.name.as_str(), n.total()))
        .collect::<std::collections::BTreeMap<_, _>>())
}

/// The names in `profiles` of those that are `removed`, or that are not.
fn names_of(profiles: &[Shown], removed: bool) -> Vec<&str> {
    let of = profiles.iter().filter(|p| p.removed == removed);
    of.map(|p| p.name.as_str()).collect()
}

/// The config as it is after a run, which can take hours, for the names the
/// profiles have now. One that no longer reads does not cost the run its
/// result: then it is `before`, as the run read it.
fn config_now(
    store: &pk_cli_config::ConfigStore,
    before: crate::config::Config,
) -> crate::config::Config {
    store.load().unwrap_or(before)
}

/// What waits for each profile a run leaves posts of.
type LeftBy = std::collections::BTreeMap<Shown, crate::publishing::Left>;

/// What to do about the posts a run leaves for profile `other`. `old`: how
/// many of them are from before profiles.
fn left_note(other: &Shown, left: crate::publishing::Left, old: usize) -> String {
    let Shown {
        name: other,
        removed,
    } = other;
    let mut note = format!("note: {} job(s) wait for profile `{other}`", left.total());
    if old > 0 {
        note.push_str(&format!(" ({old} queued before profiles)"));
    }
    note.push_str(" and are not part of this run");
    if *removed {
        note.push_str(
            "; no profile of this config is stored as that: run it with the `--config` that has \
             it, put its storage name back (\"A lost config\" in the README), or drop one with \
             `pixoo publish-queue remove <id>`",
        );
        return note;
    }
    if left.goes > 0 {
        note.push_str(&format!(
            "; `pixoo --profile {other} publish-queue run` posts {}",
            left.goes
        ));
    }
    if left.look > 0 {
        note.push_str(&format!(
            "; {} failed or may already be posted: `pixoo publish-queue list` says which, and \
             after a look `pixoo publish-queue retry <id>` puts one back in line",
            left.look
        ));
    }
    note
}

fn publish_queue_cmd(
    cli: &Cli,
    cmd: &PublishQueueCmd,
    load: impl Fn() -> Result<App, CliError>,
) -> Result<(), CliError> {
    use crate::publishing::{self, JobState};
    let json_mode = cli.common.json;
    // The queue names a profile by its storage name; what is shown is the
    // name this config has for it now.
    let named = |profiles: &Profiles, j: &publishing::Job| {
        j.profile
            .as_deref()
            .map(|p| crate::account::shown(profiles, p))
    };
    let job_json = |profiles: &Profiles, j: &publishing::Job| {
        json!({
            "id": j.id,
            "profile": named(profiles, j).map(|p| p.name),
            "profile_removed": named(profiles, j).is_some_and(|p| p.removed),
            "user_id": j.user_id,
            "state": j.state.as_str(),
            "title": j.title,
            "visibility": if j.private { "private" } else { "public" },
            "source": j.source,
            "frames": j.frames,
            "added_at": j.added_at,
            "tries": j.tries,
            "gallery_id": j.gallery_id,
            "file_id": j.file_id,
            "in_review": j.in_review,
            "share": j.share.as_ref().map(|s| json!({"face": s.face, "name": s.name, "changes": s.changes})),
            "error": j.error,
            "done_at": j.done_at,
        })
    };
    match cmd {
        PublishQueueCmd::List { all } => {
            let app = load()?;
            let q = publishing::read(&app.state_dir()?)?;
            let now = now_s();
            // Each account has its own pace. The single fields give the
            // latest post and the longest hold, and when the first of the
            // queued posts can go.
            let paces = || q.paces.values().chain([&q.unnamed_pace]);
            let refused = paces()
                .filter(|p| p.refused_at.is_some())
                .max_by_key(|p| p.held_until());
            let holds = |p: &publishing::Pace| p.held_until().filter(|u| *u > now);
            let held = refused.and_then(holds);
            let next = q
                .jobs
                .iter()
                .filter(|j| j.state == JobState::Queued)
                .map(|j| q.pace_of_job(j).next_post(publishing::GAP_S).max(now))
                .min();
            // A hold by the profiles whose posts wait on it.
            let held_by: Vec<(Vec<Shown>, i64, i64)> = paces()
                .filter_map(|p| {
                    let until = holds(p)?;
                    let mut names: Vec<Shown> = q
                        .jobs
                        .iter()
                        .filter(|j| j.waits() && std::ptr::eq(q.pace_of_job(j), p))
                        .filter_map(|j| named(&app.cfg.profiles, j))
                        .collect();
                    names.sort_unstable();
                    names.dedup();
                    Some((names, p.refused_at?, until))
                })
                .collect();
            let jobs: Vec<Value> = q
                .jobs
                .iter()
                .filter(|j| *all || j.state != JobState::Done)
                .map(|j| job_json(&app.cfg.profiles, j))
                .collect();
            let v = json!({
                "schema": publishing::SCHEMA,
                "jobs": jobs,
                "last_post": paces().filter_map(|p| p.last_post).max().map(publishing::stamp),
                "refused_at": refused.and_then(|p| p.refused_at).map(publishing::stamp),
                "held_until": held.map(publishing::stamp),
                "holds": held_by.iter().map(|(profiles, at, until)| json!({
                    "profiles": names_of(profiles, false),
                    "removed_profiles": names_of(profiles, true),
                    "refused_at": publishing::stamp(*at),
                    "held_until": publishing::stamp(*until),
                })).collect::<Vec<_>>(),
                "next_post": next.map(publishing::stamp),
                "done": q.count(JobState::Done, |_| true),
            });
            emit(json_mode, &v, |v| {
                let rows: Vec<Value> = v["jobs"]
                    .as_array()
                    .into_iter()
                    .flatten()
                    .map(|j| {
                        let mut what = j["title"].as_str().unwrap_or("").to_string();
                        if let Some(f) = j["share"]["face"].as_u64() {
                            what.push_str(&format!(" (then share face {f})"));
                        }
                        let whose = match j["profile"].as_str() {
                            Some(name) => Shown {
                                name: name.into(),
                                removed: j["profile_removed"] == true,
                            }
                            .to_string(),
                            None => "(none)".into(),
                        };
                        let note = match (j["gallery_id"].as_i64(), j["error"].as_str()) {
                            (_, Some(e)) => e.to_string(),
                            (Some(g), None) => format!("gallery id {g}"),
                            _ => String::new(),
                        };
                        json!({"id": j["id"], "profile": whose, "state": j["state"], "visibility": j["visibility"], "title": what, "note": note})
                    })
                    .collect();
                if rows.is_empty() {
                    println!("the publish queue is empty");
                } else {
                    pk_cli_core::output::table(&rows);
                }
                for (profiles, at, until) in &held_by {
                    let whose = if profiles.is_empty() {
                        "that account's posts".to_string()
                    } else {
                        let profiles: Vec<_> = profiles.iter().map(Shown::to_string).collect();
                        format!("the posts of {}", profiles.join(", "))
                    };
                    println!(
                        "the gallery refused a post at {}; the queue holds {whose} until {}",
                        publishing::clock(*at),
                        publishing::clock(*until)
                    );
                }
                if let Some(n) = next.filter(|n| *n > now) {
                    println!("next post at {}", publishing::clock(n));
                }
                let unowned = q
                    .jobs
                    .iter()
                    .filter(|j| j.profile.is_none() && j.waits())
                    .count();
                if unowned > 0 {
                    println!(
                        "{unowned} with no profile, queued before profiles: they post as the \
                         profile that adopts the earlier sign-in (`pixoo profiles adopt <NAME>`)"
                    );
                }
                let done = v["done"].as_u64().unwrap_or(0);
                if done > 0 && !*all {
                    println!("{done} done (--all lists them; `prune` clears them)");
                }
            });
        }
        PublishQueueCmd::Run { gap, linger, force } => {
            let gap = publishing::parse_duration(gap)?;
            let linger = publishing::parse_duration(linger)?;
            let app = load()?;
            let dir = app.state_dir()?;
            let q = publishing::read(&dir)?;
            let acct = account(cli)?;
            let mine = |j: &publishing::Job| acct.owns_job(j);
            let waiting = q.count(JobState::Queued, mine) + q.count(JobState::Posted, mine);
            let unowned = q
                .jobs
                .iter()
                .filter(|j| j.profile.is_none() && j.waits())
                .count();
            // Not behind --quiet or --force: no run would ever post them.
            let cfg: crate::config::Config = crate::config::store(cli.config.as_ref()).load()?;
            crate::account::refuse_ownerless_jobs(unowned, &cfg.profiles)?;
            let adopter = match cfg.profiles.legacy_owner() {
                Some(name) => Some(cfg.profiles.stored(name)?.storage().to_string()),
                None => None,
            };
            let adopter = adopter.as_deref();
            let left = q.left_for_others(mine, adopter);
            let names = |left: BTreeMap<String, publishing::Left>| -> LeftBy {
                left.into_iter()
                    .map(|(p, n)| (crate::account::shown(&cfg.profiles, &p), n))
                    .collect()
            };
            if !cli.common.quiet {
                for (other, n) in &left {
                    let old = if adopter == Some(other) { unowned } else { 0 };
                    let whose = crate::account::shown(&cfg.profiles, other);
                    eprintln!("{}", left_note(&whose, *n, old));
                }
            }
            let left = names(left);
            // One run at a time: two would each pace themselves and post
            // twice as often between them.
            let lock_path = dir.join("publish-queue.run.lock");
            let run_lock = std::fs::OpenOptions::new()
                .create(true)
                .truncate(false)
                .write(true)
                .open(&lock_path)
                .map_err(|e| CliError::Other(format!("opening {}: {e}", lock_path.display())))?;
            let locked = run_lock.try_lock();
            if locked.is_ok() {
                // A post a run was cut off in is a person's to look up, also
                // when nothing else is left to post.
                publishing::mark_cut_off(&dir)?;
            }
            if waiting == 0 && linger == 0 {
                let q = publishing::read(&dir)?;
                let v = json!({
                    "schema": publishing::SCHEMA,
                    "posted": 0,
                    "shared": 0,
                    "rate_limited": 0,
                    "queued": 0,
                    "needs_a_look": q.count(JobState::Failed, mine) + q.count(JobState::Unknown, mine),
                    "waiting_other_profiles": left_json(&left, false),
                    "waiting_removed_profiles": left_json(&left, true),
                });
                emit(json_mode, &v, |_| {
                    println!("nothing to post{}", left_text(&left))
                });
                return Ok(());
            }
            match locked {
                Ok(()) => {}
                Err(std::fs::TryLockError::WouldBlock) => {
                    return Err(CliError::Usage(
                        "another `publish-queue run` is posting this queue".into(),
                    ))
                }
                Err(std::fs::TryLockError::Error(e)) => {
                    return Err(CliError::Other(format!(
                        "locking {}: {e}",
                        lock_path.display()
                    )))
                }
            }
            let session = need_session(cli)?;
            publishing::bind(&dir, session.user_id, mine)?;
            publishing::refuse_other_accounts(&publishing::read(&dir)?, session.user_id, mine)?;
            pk_cli_core::confirm::gate(
                &cli.common,
                *force,
                &format!(
                    "Post the {waiting} waiting job(s) in the publish queue to the Divoom gallery as {}{}?",
                    session.email,
                    if linger > 0 {
                        ", and any added in the next while"
                    } else {
                        ""
                    }
                ),
            )?;
            let account = session.user_id;
            let mut fx = LiveQueue {
                cli,
                app: &app,
                acct: acct.clone(),
                session,
                device: None,
            };
            let s = publishing::run(&dir, account, gap, linger, &mut fx)?;
            let cfg = config_now(&crate::config::store(cli.config.as_ref()), cfg);
            let left = publishing::read(&dir)?
                .left_for_others(mine, adopter)
                .into_iter()
                .map(|(p, n)| (crate::account::shown(&cfg.profiles, &p), n))
                .collect();
            let v = json!({
                "schema": publishing::SCHEMA,
                "posted": s.posted,
                "shared": s.shared,
                "rate_limited": s.rate_limited,
                "queued": s.queued,
                "needs_a_look": s.needs_a_look,
                "waiting_other_profiles": left_json(&left, false),
                "waiting_removed_profiles": left_json(&left, true),
            });
            emit(json_mode, &v, |v| {
                println!(
                    "posted {}, shared {}; {} still queued, {} need a look{}",
                    v["posted"],
                    v["shared"],
                    v["queued"],
                    v["needs_a_look"],
                    left_text(&left)
                );
            });
        }
        PublishQueueCmd::Retry { id, gallery_id } => {
            let app = load()?;
            let state = publishing::retry(&app.state_dir()?, *id, *gallery_id)?;
            let v = json!({"schema": publishing::SCHEMA, "id": id, "state": state.as_str()});
            emit(json_mode, &v, |v| match v["state"].as_str() {
                Some("done") => println!(
                    "job {} is recorded as posted; nothing is left to do",
                    v["id"]
                ),
                Some("posted") => println!(
                    "job {} is back in line; its face share goes on the next run",
                    v["id"]
                ),
                _ => println!(
                    "job {} is back in line; it posts again on the next run",
                    v["id"]
                ),
            });
        }
        PublishQueueCmd::Remove { id } => {
            let app = load()?;
            let j = publishing::remove(&app.state_dir()?, *id)?;
            let v =
                json!({"schema": publishing::SCHEMA, "removed": job_json(&app.cfg.profiles, &j)});
            emit(json_mode, &v, |v| {
                let r = &v["removed"];
                println!(
                    "removed job {} (\"{}\"){}",
                    r["id"],
                    r["title"].as_str().unwrap_or(""),
                    match r["gallery_id"].as_i64() {
                        Some(g) => format!("; its post stays in the gallery (gallery id {g})"),
                        None => String::new(),
                    }
                );
            });
        }
        PublishQueueCmd::Prune => {
            let app = load()?;
            let n = publishing::prune(&app.state_dir()?)?;
            let v = json!({"schema": publishing::SCHEMA, "pruned": n});
            emit(json_mode, &v, |v| {
                println!("cleared {} done job(s)", v["pruned"])
            });
        }
    }
    Ok(())
}

/// The account's profile picture now: `GetSomeoneInfoV2` on itself.
fn current_avatar(session: &crate::gallery::Session) -> Result<Option<String>, CliError> {
    let me = crate::gallery::call(
        session,
        "GetSomeoneInfoV2",
        &json!({"SomeOneUserId": session.user_id, "Language": "en"}),
    )?;
    Ok(me["HeadId"]
        .as_str()
        .filter(|f| !f.is_empty())
        .map(str::to_string))
}

/// A gallery post's FileId, from `Cloud/GalleryInfo`.
fn gallery_file_id(session: &crate::gallery::Session, gallery_id: i64) -> Result<String, CliError> {
    let info = crate::gallery::call(
        session,
        "Cloud/GalleryInfo",
        &json!({"GalleryId": gallery_id}),
    )?;
    crate::gallery::file_id(&info)
}

fn print_avatar(v: &Value) {
    match v["action"].as_str() {
        Some("show") => println!("{}", v["file_id"].as_str().unwrap_or("no profile picture")),
        Some("set") if v["dry_run"] == true => println!(
            "would post \"{}\" privately ({} frame(s), {} bytes) and make it your profile picture",
            v["title"].as_str().unwrap_or(""),
            v["frames"],
            v["bytes"]
        ),
        _ => {
            match v["gallery_id"].as_i64() {
                Some(g) => println!("profile picture set (gallery post {g})"),
                None => println!("profile picture set"),
            }
            if let Some(prev) = v["previous_file_id"].as_str() {
                println!("to put the old one back: pixoo {PF} avatar use {prev}");
            }
        }
    }
}

/// The profile picture: read it, post and set a new one, or use an existing
/// drawing, as the app does with a gallery pick (`HeadModel.b`).
fn avatar_cmd(
    cli: &Cli,
    cmd: &AvatarCmd,
    load: impl Fn() -> Result<App, CliError>,
) -> Result<(), CliError> {
    use crate::gallery;
    let json_mode = cli.common.json;
    match cmd {
        AvatarCmd::Show => {
            let session = need_session(cli)?;
            let v = json!({"schema": "pixoo-avatar/v1", "action": "show", "file_id": current_avatar(&session)?});
            emit(json_mode, &v, print_avatar);
        }
        AvatarCmd::Use {
            file_id,
            gallery_id,
            force,
        } => {
            if let Some(f) = file_id {
                if f.trim().is_empty() || f.chars().any(char::is_whitespace) {
                    return Err(CliError::Usage(format!("`{f}` is not a FileId")));
                }
            }
            if gallery_id.is_some_and(|g| g <= 0) {
                return Err(CliError::Usage(
                    "the gallery id is a positive number".into(),
                ));
            }
            let what = match (file_id, gallery_id) {
                (Some(f), _) => format!("drawing {f}"),
                (None, Some(g)) => format!("the drawing of gallery post {g}"),
                (None, None) => unreachable!("clap requires one"),
            };
            // Asked before the keychain is read, so a refusal raises no dialog.
            pk_cli_core::confirm::gate(
                &cli.common,
                *force,
                &format!("Make {what} your Divoom profile picture?"),
            )?;
            let session = need_session(cli)?;
            let previous = current_avatar(&session)?;
            let file = match (file_id, gallery_id) {
                (Some(f), _) => f.trim().to_string(),
                (None, Some(g)) => gallery_file_id(&session, *g)?,
                (None, None) => unreachable!("clap requires one"),
            };
            gallery::call(&session, "User/SetUserHeadV3", &json!({"FileId": file}))?;
            let v = json!({
                "schema": "pixoo-avatar/v1",
                "action": "use",
                "file_id": file,
                "gallery_id": gallery_id,
                "previous_file_id": previous,
            });
            emit(json_mode, &v, print_avatar);
        }
        AvatarCmd::Set(a) => {
            if a.title.trim().is_empty() {
                return Err(CliError::Usage("--title is empty".into()));
            }
            let pa = PublishArgs {
                source: a.source.clone(),
                title: a.title.clone(),
                description: String::new(),
                category: "default".into(),
                private: true,
                locked: true,
                with_panel_text: false,
                dry_run: a.dry_run,
                force: a.force,
                override_check: a.override_check,
                wait: false,
                queue: false,
                again: false,
                share_face: None,
                share_name: None,
                share_description: None,
                share_set: Vec::new(),
            };
            let app = load()?;
            let up = prepare_upload(cli, &pa, &app)?;
            let mut v = json!({
                "schema": "pixoo-avatar/v1",
                "action": "set",
                "title": up.publication.title,
                "frames": up.frames,
                "bytes": up.file.len(),
                "dry_run": a.dry_run,
                "check": up.v["check"],
                "file_id": null,
                "gallery_id": null,
                "previous_file_id": null,
            });
            if a.dry_run {
                emit(json_mode, &v, print_avatar);
                return Ok(());
            }
            pk_cli_core::confirm::gate(
                &cli.common,
                a.force,
                &format!(
                    "Post \"{}\" privately to the Divoom gallery and make it your profile picture?",
                    up.publication.title
                ),
            )?;
            let session = need_session(cli)?;
            // Read first, so the way back is known whatever fails later.
            let previous = current_avatar(&session)?;
            let request =
                gallery::upload_request(Some(&session), &up.publication, up.frames, &up.md5);
            let out = upload_paced(cli, &app, session.user_id, up.file, &request, false)?;
            let gallery_id = out.gallery_id.ok_or_else(|| {
                CliError::Upstream("the gallery answered no id for the upload".into())
                    .with_remedy(format!("look for the post in your gallery in the app, then `pixoo {PF} avatar use --gallery-id <id>`"))
            })?;
            // The gallery refuses the same pixels twice, so a failure from
            // here on is finished with the post, not by posting again.
            let finish = format!(
                "the drawing is posted privately as gallery post {gallery_id}; finish with `pixoo {PF} avatar use --gallery-id {gallery_id}`"
            );
            let file = gallery_file_id(&session, gallery_id)
                .and_then(|file| {
                    gallery::call(&session, "User/SetUserHeadV3", &json!({"FileId": file}))
                        .map(|_| file)
                })
                .map_err(|e| e.with_remedy(finish))?;
            v["file_id"] = json!(file);
            v["gallery_id"] = json!(gallery_id);
            v["previous_file_id"] = json!(previous);
            emit(json_mode, &v, print_avatar);
        }
    }
    Ok(())
}

/// Ends a command whose document is already printed: the error goes to
/// stderr only, so stdout holds exactly one document.
fn exit_after_document(e: &CliError) -> ! {
    eprintln!("error: {e}");
    std::process::exit(e.exit_code())
}

/// A social/v1 list for people: `text` prints the items; each warning goes
/// to stderr, `--quiet` or not, since it says the list may be short.
fn emit_list<T: serde::Serialize>(
    json_mode: bool,
    page: &pk_cli_social::Paged<T>,
    text: impl FnOnce(&Value),
) {
    let v = serde_json::to_value(page).unwrap_or(Value::Null);
    if !json_mode {
        for w in &page.warnings {
            eprintln!("warning: {}", w.message);
        }
    }
    emit(json_mode, &v, text);
}

/// A count in the text output: the number, or `-` when the platform does
/// not report it (`null` in JSON).
fn shown(count: &Value) -> String {
    count
        .as_u64()
        .map_or_else(|| "-".to_string(), |n| n.to_string())
}

/// The community commands: reads of the account's posts and messages, and
/// replies to comments.
fn community_cmd(cli: &Cli, cmd: &CommunityCmd) -> Result<(), CliError> {
    use crate::community::{self as cm, num};
    use crate::gallery;
    let json_mode = cli.common.json;
    // Arguments are checked, and a reply asked about, before the keychain is read.
    match cmd {
        CommunityCmd::Comments {
            cmd: None,
            gallery_id: Some(gallery_id),
        } if *gallery_id <= 0 => {
            return Err(CliError::Usage("a gallery id is a positive number".into()));
        }
        CommunityCmd::Comments {
            cmd: Some(CommentsCmd::List { post_id }),
            ..
        } => {
            crate::social::gallery_id(post_id, "post")?;
        }
        CommunityCmd::Posts {
            cmd: Some(PostsCmd::Get { id }),
            ..
        } => {
            crate::social::gallery_id(id, "post")?;
        }
        CommunityCmd::Posts {
            cmd: Some(PostsCmd::List(range)),
            ..
        } => range.validate()?,
        CommunityCmd::Follow {
            user_id,
            undo,
            force,
            dry_run,
        } => {
            if *user_id <= 0 {
                return Err(CliError::Usage("a user id is a positive number".into()));
            }
            if !*dry_run {
                let prompt = if *undo {
                    format!("Unfollow Divoom user {user_id} as your account?")
                } else {
                    format!("Follow Divoom user {user_id} as your account, in public?")
                };
                pk_cli_core::confirm::gate(&cli.common, *force, &prompt)?;
            }
        }
        CommunityCmd::Bio {
            cmd:
                Some(BioCmd::Set {
                    text,
                    allow_digits,
                    force,
                    dry_run,
                }),
        } => {
            let bio = cm::check_bio(text, *allow_digits)?;
            if !*dry_run {
                let prompt = if bio.is_empty() {
                    "Clear your Divoom profile's bio?".to_string()
                } else {
                    format!(
                        "Set your Divoom profile's bio, in public, to \"{}\"?",
                        cm::one_line(bio, 120)
                    )
                };
                pk_cli_core::confirm::gate(&cli.common, *force, &prompt)?;
            }
        }
        CommunityCmd::Comments {
            cmd: Some(CommentsCmd::Reply(a)),
            ..
        } => {
            let (gallery_id, comment_id, text) = a.target()?;
            let reply = cm::check_reply(text)?;
            if !a.dry_run {
                pk_cli_core::confirm::gate(
                    &cli.common,
                    a.force,
                    &format!(
                        "Reply to comment {comment_id} on gallery post {gallery_id}, as your Divoom account: \"{}\"?",
                        cm::one_line(reply, 120)
                    ),
                )?;
            }
        }
        CommunityCmd::Reply {
            gallery_id,
            comment_id,
            text,
            force,
            dry_run,
            ..
        } => {
            if *gallery_id <= 0 || *comment_id <= 0 {
                return Err(CliError::Usage(
                    "gallery and comment ids are positive numbers".into(),
                ));
            }
            let reply = cm::check_reply(text)?;
            if !*dry_run {
                pk_cli_core::confirm::gate(
                    &cli.common,
                    *force,
                    &format!(
                        "Reply to comment {comment_id} on gallery post {gallery_id}, as your Divoom account: \"{}\"?",
                        cm::one_line(reply, 120)
                    ),
                )?;
            }
        }
        CommunityCmd::Like {
            gallery_id,
            comment_id,
            undo,
            force,
            dry_run,
        } => {
            if *gallery_id <= 0 || *comment_id <= 0 {
                return Err(CliError::Usage(
                    "gallery and comment ids are positive numbers".into(),
                ));
            }
            if !*dry_run {
                let verb = if *undo { "Unlike" } else { "Like" };
                pk_cli_core::confirm::gate(
                    &cli.common,
                    *force,
                    &format!(
                        "{verb} comment {comment_id} on gallery post {gallery_id}, as your Divoom account?"
                    ),
                )?;
            }
        }
        _ => {}
    }
    let session = need_session(cli)?;
    let me = session.user_id;
    let call = |command: &str, fields: Value| gallery::call(&session, command, &fields);
    let upload_pages =
        |enough: Option<usize>| cm::upload_pages(|req| call("GetMyUploadListV3", req), enough);
    // Every post, and whether the list was cut short.
    let all_posts = || -> Result<(Vec<cm::Post>, bool), CliError> {
        let (pages, cut) = upload_pages(None)?;
        let mut out = Vec::new();
        for v in &pages {
            out.extend(cm::posts(v)?);
        }
        Ok((out, cut))
    };
    // The same posts as the social/v1 profile reads them.
    let social_posts =
        |enough: Option<usize>| -> Result<(Vec<pk_cli_social::Post>, bool), CliError> {
            let (pages, cut) = upload_pages(enough)?;
            let mut out = Vec::new();
            for v in &pages {
                out.extend(crate::social::posts(v)?);
            }
            Ok((out, cut))
        };
    let thread = |gallery_id: i64| -> Result<(Vec<cm::Comment>, bool), CliError> {
        let v = call("Comment/GetCommentListV3", cm::thread_request(gallery_id))?;
        let cut = num(&v["CurListNum"]).is_some_and(|n| n >= cm::THREAD_PAGE);
        Ok((cm::thread(&v, me)?, cut))
    };
    let social_thread = |gallery_id: i64| -> Result<(Vec<pk_cli_social::Comment>, bool), CliError> {
        let v = call("Comment/GetCommentListV3", cm::thread_request(gallery_id))?;
        let cut = num(&v["CurListNum"]).is_some_and(|n| n >= cm::THREAD_PAGE);
        Ok((crate::social::thread(&v, me, gallery_id)?, cut))
    };
    // A reply, once it is safe to send: the thread is read first, even for a
    // dry run, so the dry run says what would happen. `look` is the command
    // that shows the thread, for when the send's answer is lost.
    let send_reply = |gallery_id: i64,
                      comment_id: i64,
                      reply: &str,
                      like: bool,
                      dry_run: bool,
                      look: &str|
     -> Result<cm::ReplySent, CliError> {
        let (comments, _) = thread(gallery_id)?;
        cm::send_reply(
            &comments,
            gallery_id,
            comment_id,
            reply,
            like,
            dry_run,
            |command, body| match command {
                // Sent once: a retry after a lost answer could post it twice.
                "ReportCommentV2" => gallery::call_once(&session, command, body, look),
                _ => call(command, body.clone()),
            },
        )
    };
    let quiet = cli.common.quiet;
    let note = |what: &str| {
        if !quiet {
            eprintln!("note: {what}");
        }
    };
    match cmd {
        CommunityCmd::Posts {
            cmd: None,
            sort,
            public,
        } => {
            let (mut posts, cut) = all_posts()?;
            if cut {
                note("only the first 1000 posts are listed");
            }
            let me_info = call("GetSomeoneInfoV2", cm::profile_request(me))?;
            cm::arrange(&mut posts, *sort, *public);
            let v = cm::posts_doc(&posts, &me_info, cut);
            emit(json_mode, &v, |v| {
                println!(
                    "{} followers, {} likes in all",
                    v["follower_count"], v["like_count"]
                );
                for p in v["posts"].as_array().into_iter().flatten() {
                    println!(
                        "{:>9}  {:>4} likes  {:>3} comments  {:>5} views  {}{}",
                        p["gallery_id"],
                        p["likes"],
                        p["comments"],
                        p["views"],
                        cm::one_line(p["title"].as_str().unwrap_or(""), 60),
                        if p["private"] == true {
                            " (private)"
                        } else {
                            ""
                        }
                    );
                }
                let t = &v["totals"];
                println!(
                    "totals: {} posts, {} views, {} likes, {} comments",
                    t["posts"], t["views"], t["likes"], t["comments"]
                );
            });
        }
        CommunityCmd::Posts {
            cmd: Some(PostsCmd::List(range)),
            ..
        } => {
            let (posts, cut) = social_posts(crate::social::posts_needed(range))?;
            let page = crate::social::post_page(posts, cut, range);
            emit_list(json_mode, &page, |v| {
                for p in v["items"].as_array().into_iter().flatten() {
                    println!(
                        "{:>9}  {:>4} likes  {:>3} comments  {:>5} views  {}{}",
                        p["id"].as_str().unwrap_or(""),
                        shown(&p["likes"]),
                        shown(&p["comments"]),
                        shown(&p["views"]),
                        cm::one_line(p["title"].as_str().unwrap_or(""), 60),
                        if p["visibility"] == "private" {
                            " (private)"
                        } else {
                            ""
                        }
                    );
                }
            });
        }
        CommunityCmd::Posts {
            cmd: Some(PostsCmd::Get { id }),
            ..
        } => {
            let gallery_id = crate::social::gallery_id(id, "post")?;
            let not_yours = || {
                CliError::NotFound(format!(
                    "post {gallery_id} is not one of your gallery posts"
                ))
                .with_remedy(format!("`pixoo {PF} community posts list` lists them"))
            };
            // One read of the post. Divoom answers "Failed" for a post it
            // does not have, and for one made seconds before, so a failed
            // read falls back to the upload list.
            let post = match call("Cloud/GalleryInfo", json!({"GalleryId": gallery_id})) {
                Ok(v) => crate::social::gallery_post(&v, me, gallery_id)?.ok_or_else(not_yours)?,
                Err(e) if e.is_auth() => return Err(e),
                Err(_) => {
                    let (posts, cut) = social_posts(None)?;
                    let gallery = gallery_id.to_string();
                    posts.into_iter().find(|p| p.id == gallery).ok_or_else(|| {
                        if cut {
                            CliError::NotFound(format!(
                                "post {gallery_id} could not be read, and is not among your first 1000 gallery posts"
                            ))
                        } else {
                            not_yours()
                        }
                    })?
                }
            };
            let doc = pk_cli_social::Document::new(pk_cli_social::schema::POST, post);
            emit(
                json_mode,
                &serde_json::to_value(&doc).unwrap_or(Value::Null),
                |v| {
                    println!(
                        "{}  {} likes  {} comments  {} views  {} shares  {}",
                        v["id"].as_str().unwrap_or(""),
                        shown(&v["likes"]),
                        shown(&v["comments"]),
                        shown(&v["views"]),
                        shown(&v["shares"]),
                        cm::one_line(v["title"].as_str().unwrap_or(""), 60)
                    );
                },
            );
        }
        CommunityCmd::Accounts(AccountsCmd::List) => {
            use pk_cli_social::Paged;
            let info = call(
                "GetSomeoneInfoV2",
                json!({"SomeOneUserId": me, "Language": "en"}),
            )?;
            let (pages, cut) = upload_pages(None)?;
            let mut posts = 0u64;
            for v in &pages {
                posts += cm::list(v, "FileList", "GetMyUploadListV3")?.len() as u64;
            }
            let account = crate::social::account(me, &info, (!cut).then_some(posts));
            let mut page = Paged::new("account", vec![account]);
            if cut {
                page.warn(
                    "short-read",
                    "the account has more than 1000 posts, so `posts` is not counted",
                );
            }
            emit_list(json_mode, &page, |v| {
                for a in v["items"].as_array().into_iter().flatten() {
                    println!(
                        "{}  {} followers, {} following, {} posts",
                        cm::one_line(a["name"].as_str().unwrap_or(""), 30),
                        shown(&a["followers"]),
                        shown(&a["following"]),
                        shown(&a["posts"])
                    );
                }
            });
        }
        CommunityCmd::Comments {
            cmd: Some(CommentsCmd::List { post_id }),
            ..
        } => {
            use pk_cli_social::Paged;
            let gallery_id = crate::social::gallery_id(post_id, "post")?;
            let (items, cut) = social_thread(gallery_id)?;
            let mut page = Paged::new("comment", items);
            if cut {
                page.warn(
                    "short-read",
                    format!("only the first {} comments are listed", cm::THREAD_PAGE),
                );
            }
            emit_list(json_mode, &page, |v| {
                // Names and comments are other people's words: one line
                // each, never part of a command.
                let line = |c: &Value, indent: &str| {
                    let state = match (c["yours"] == true, c["answered"].as_bool()) {
                        (true, _) => "  (yours)",
                        (false, Some(true)) => "  (answered)",
                        (false, Some(false)) => "  (waiting)",
                        (false, None) => "",
                    };
                    println!(
                        "{:>9}  {indent}{}: {}{state}",
                        c["comment_id"].as_str().unwrap_or(""),
                        cm::one_line(c["author"].as_str().unwrap_or(""), 30),
                        cm::one_line(c["text"].as_str().unwrap_or(""), 120),
                    );
                };
                for c in v["items"].as_array().into_iter().flatten() {
                    line(c, "");
                    for r in c["replies"].as_array().into_iter().flatten() {
                        line(r, "  ");
                    }
                }
            });
        }
        CommunityCmd::Comments {
            cmd: Some(CommentsCmd::Unanswered),
            ..
        } => {
            let (posts, posts_cut) = social_posts(None)?;
            let (doc, error) = crate::social::unanswered_report(&posts, posts_cut, social_thread)?;
            if posts_cut {
                note("only the first 1000 posts are checked");
            }
            for g in &doc.cut_posts {
                note(&format!(
                    "post {g} has more than {} comments; only the first {} are checked",
                    cm::THREAD_PAGE,
                    cm::THREAD_PAGE
                ));
            }
            let v = serde_json::to_value(&doc).unwrap_or(Value::Null);
            emit(json_mode, &v, |v| {
                let rows = v["unanswered"].as_array().cloned().unwrap_or_default();
                if rows.is_empty() {
                    println!(
                        "nothing waits for an answer ({} posts with comments checked)",
                        v["posts_checked"]
                    );
                }
                for r in rows {
                    println!(
                        "post {} comment {}  {} on {}: {}",
                        r["post_id"].as_str().unwrap_or(""),
                        r["comment_id"].as_str().unwrap_or(""),
                        cm::one_line(r["author"].as_str().unwrap_or(""), 30),
                        cm::one_line(r["post"].as_str().unwrap_or(""), 40),
                        cm::one_line(r["text"].as_str().unwrap_or(""), 80)
                    );
                }
            });
            if let Some(e) = error {
                for f in &doc.failed_posts {
                    eprintln!("post {} could not be read: {}", f.post_id, f.error);
                }
                exit_after_document(&e);
            }
        }
        CommunityCmd::Comments {
            cmd: Some(CommentsCmd::Reply(a)),
            ..
        } => {
            let (gallery_id, comment_id, text) = a.target()?;
            let reply = cm::check_reply(text)?;
            let sent = send_reply(
                gallery_id,
                comment_id,
                reply,
                a.like,
                a.dry_run,
                &format!("Look with `pixoo {PF} community comments list {gallery_id}`"),
            )?;
            let mut doc = pk_cli_social::CommentReply::new(
                crate::social::PLATFORM,
                gallery_id.to_string(),
                comment_id.to_string(),
                reply,
                a.dry_run,
            );
            doc.reply_id = sent.reply_id.map(|i| i.to_string());
            doc.liked = a.like.then_some(a.dry_run || sent.liked);
            if let Some(e) = &sent.like_error {
                doc.extra.insert("like_error".into(), json!(e.message()));
            }
            emit(
                json_mode,
                &serde_json::to_value(&doc).unwrap_or(Value::Null),
                |v| {
                    if v["dry_run"] == true {
                        println!(
                            "would reply to comment {} on post {}{}: {}",
                            v["comment_id"].as_str().unwrap_or(""),
                            v["post_id"].as_str().unwrap_or(""),
                            if v["liked"] == true {
                                ", and like it"
                            } else {
                                ""
                            },
                            cm::one_line(v["text"].as_str().unwrap_or(""), 120)
                        );
                    } else {
                        println!(
                            "replied to comment {} on post {} (comment {}){}",
                            v["comment_id"].as_str().unwrap_or(""),
                            v["post_id"].as_str().unwrap_or(""),
                            v["reply_id"].as_str().unwrap_or(""),
                            if v["liked"] == true {
                                ", and liked it"
                            } else {
                                ""
                            }
                        );
                    }
                },
            );
            // The reply is posted; only the like failed. Retrying the
            // command would be refused as the same reply.
            if let Some(e) = sent.like_error {
                eprintln!(
                    "the reply is posted (comment {}); only liking the comment failed",
                    doc.reply_id.as_deref().unwrap_or("")
                );
                exit_after_document(&e);
            }
        }
        CommunityCmd::Comments {
            cmd: None,
            gallery_id: None,
        } => {
            return Err(CliError::Usage(
                "give a post's gallery id, or `list`, `unanswered` or `reply`".into(),
            ));
        }
        CommunityCmd::Inbox => {
            let (v, error) = cm::inbox(call)?;
            let listed = |key: &str| v[key].as_array().map_or(0, Vec::len) as i64;
            for (key, _) in cm::INBOX_LISTS {
                let what = key.replace('_', " ");
                if v["failed"]
                    .as_array()
                    .into_iter()
                    .flatten()
                    .any(|f| f["list"] == key)
                {
                    continue;
                }
                let unread_n = v["unread"][key].as_i64().unwrap_or(0);
                if listed(key) >= cm::INBOX_PAGE {
                    note(&format!(
                        "only the latest {} {what} are listed",
                        cm::INBOX_PAGE
                    ));
                } else if unread_n > listed(key) {
                    note(&format!(
                        "{unread_n} {what} were unread but {} came back",
                        listed(key)
                    ));
                }
            }
            emit(json_mode, &v, |v| {
                let u = &v["unread"];
                println!(
                    "unread: {} comments, {} likes, {} new followers",
                    u["comments"], u["likes"], u["new_followers"]
                );
                for (key, verb) in [
                    ("comments", "commented on"),
                    ("likes", "liked"),
                    ("new_followers", "followed you"),
                ] {
                    for a in v[key].as_array().into_iter().flatten().take(10) {
                        let when = a["date"].as_str().unwrap_or("").get(..10).unwrap_or("");
                        let name = cm::one_line(a["name"].as_str().unwrap_or(""), 30);
                        match key {
                            "new_followers" => println!("{when}  {name} {verb}"),
                            _ => println!(
                                "{when}  {name} {verb} {}{}",
                                a["gallery"]
                                    .as_str()
                                    .map(|g| cm::one_line(g, 40))
                                    .unwrap_or_else(|| format!("post {}", a["gallery_id"])),
                                a["text"]
                                    .as_str()
                                    .map(|t| format!(": {}", cm::one_line(t, 80)))
                                    .unwrap_or_default()
                            ),
                        }
                    }
                }
            });
            if let Some(e) = error {
                for f in v["failed"].as_array().into_iter().flatten() {
                    eprintln!(
                        "the {} list could not be read: {}",
                        f["list"].as_str().unwrap_or(""),
                        f["error"].as_str().unwrap_or("")
                    );
                }
                exit_after_document(&e);
            }
        }
        CommunityCmd::Followers => {
            let (out, cut) = cm::user_pages(|req| call("GetFansListV2", req), cm::followers)?;
            if cut {
                note("only the first 1000 followers are listed");
            }
            emit(json_mode, &cm::followers_doc(&out, cut), |v| {
                for f in v["followers"].as_array().into_iter().flatten() {
                    println!(
                        "{:>10}  {}{}",
                        f["user_id"],
                        cm::one_line(f["name"].as_str().unwrap_or(""), 30),
                        if f["followed_back"] == true {
                            " (you follow them)"
                        } else {
                            ""
                        }
                    );
                }
            });
        }
        CommunityCmd::Following => {
            let (mut following, cut) =
                cm::user_pages(|req| call("GetFollowListV2", req), cm::following)?;
            let (fans, fans_cut) = cm::user_pages(|req| call("GetFansListV2", req), cm::followers)?;
            cm::mark_follows_you(&mut following, &fans, fans_cut);
            if cut {
                note("only the first 1000 accounts you follow are listed");
            }
            if following.iter().any(|f| f.follows_you.is_none()) {
                note("only your first 1000 followers were read, so whether some of these follow you back is not known");
            }
            emit(json_mode, &cm::following_doc(&following, cut), |v| {
                for f in v["following"].as_array().into_iter().flatten() {
                    println!(
                        "{:>10}  {}{}",
                        f["user_id"],
                        cm::one_line(f["name"].as_str().unwrap_or(""), 30),
                        match f["follows_you"].as_bool() {
                            Some(true) => " (follows you)",
                            Some(false) => "",
                            None => " (whether they follow you is not known)",
                        }
                    );
                }
            });
        }
        CommunityCmd::Follow {
            user_id,
            undo,
            dry_run,
            ..
        } => {
            if *user_id == me {
                return Err(CliError::Usage(
                    "that is the account you are signed in as".into(),
                ));
            }
            let follow = !*undo;
            let (v, error) = cm::follow(*user_id, follow, *dry_run, call)?;
            emit(json_mode, &v, |v| {
                let who = match v["name"].as_str() {
                    Some(n) => format!("{} (user {})", cm::one_line(n, 30), v["user_id"]),
                    None => format!("user {}", v["user_id"]),
                };
                let verb = if follow { "follow" } else { "unfollow" };
                let state = if follow { "follow" } else { "do not follow" };
                let back = if v["follows_you"] == true {
                    "; they follow you"
                } else {
                    ""
                };
                let already = v["was_following"].as_bool() == Some(follow);
                if v["dry_run"] == true {
                    if already {
                        println!("you already {state} {who}; nothing would be sent{back}");
                    } else {
                        println!("would {verb} {who}{back}");
                    }
                } else if v["sent"] == false {
                    println!("you already {state} {who}; nothing sent{back}");
                } else {
                    match v["confirmed"].as_bool() {
                        Some(true) => {
                            println!("{verb}ed {who}; Divoom's profile of them shows it{back}")
                        }
                        Some(false) => println!(
                            "sent the {verb} for {who}, but Divoom's profile of them does not show it"
                        ),
                        None => println!(
                            "{verb}ed {who}: Divoom answered that it is done, but it could not be confirmed ({})",
                            v["confirm_error"]
                                .as_str()
                                .unwrap_or("their profile does not say")
                        ),
                    }
                }
            });
            if let Some(e) = error {
                exit_after_document(&e);
            }
        }
        CommunityCmd::Messages { limit } => {
            let mut threads = cm::threads(&call("Message/GetConversationList", json!({}))?)?;
            let total = threads.len();
            threads.truncate(*limit as usize);
            let unnamed = cm::name_threads(&mut threads, |user| {
                call("GetSomeoneInfoV2", cm::profile_request(user))
            })?;
            if total > threads.len() {
                note(&format!(
                    "the newest {} of {total} threads are listed",
                    threads.len()
                ));
            }
            if !unnamed.is_empty() {
                let ids: Vec<String> = unnamed.iter().map(i64::to_string).collect();
                note(&format!(
                    "the profile of user {} could not be read, so the name is left out",
                    ids.join(", ")
                ));
            }
            emit(json_mode, &cm::messages_doc(&threads, total), |v| {
                let rows = v["threads"].as_array().cloned().unwrap_or_default();
                if rows.is_empty() {
                    println!("no message threads");
                }
                // Names and messages are other people's words: one line
                // each, never part of a command.
                for t in rows {
                    let when = t["date"]
                        .as_str()
                        .and_then(|d| d.get(..16))
                        .map(|d| format!("{} UTC", d.replace('T', " ")))
                        .unwrap_or_else(|| "(no date)".into());
                    let who = match t["name"].as_str() {
                        Some(n) => format!("{} (user {})", cm::one_line(n, 30), t["user_id"]),
                        None => format!("user {}", t["user_id"]),
                    };
                    println!(
                        "{when}  {who}: {}",
                        cm::one_line(t["last_message"].as_str().unwrap_or(""), 100)
                    );
                }
            });
        }
        CommunityCmd::Rewards { shop } => {
            use crate::rewards as rw;
            let profile = call("GetSomeoneInfoV2", cm::profile_request(me))?;
            let missions = call("EveryDayMission", json!({}))?;
            let st = rw::standing(&profile, &missions)?;
            let mut v = serde_json::to_value(&st).expect("standing");
            v["schema"] = json!("pixoo-community-rewards/v1");
            if *shop {
                v["shop"] = json!(rw::shop(
                    &call("Mall/GetListV2", rw::shop_request())?,
                    st.points
                )?);
            }
            emit(json_mode, &v, |v| {
                println!(
                    "level {} ({}), {} points; {} experience to level {}",
                    v["level"],
                    v["tier"].as_str().unwrap_or(""),
                    v["points"],
                    v["experience_to_next_level"],
                    v["level"].as_i64().map_or(0, |l| l + 1)
                );
                println!("today's missions:");
                for m in v["missions"].as_array().into_iter().flatten() {
                    let times = match m["per_day"].as_u64() {
                        Some(1) | None => String::new(),
                        Some(n) => format!(", up to {n} a day"),
                    };
                    println!(
                        "  [{}] {} (+{} exp{times})",
                        if m["done"] == true { "x" } else { " " },
                        m["name"].as_str().unwrap_or(""),
                        m["experience"]
                    );
                }
                if let Some(items) = v["shop"].as_array() {
                    println!("points shop:");
                    for i in items {
                        println!(
                            "  {:>8}  {}{}",
                            i["points"],
                            i["name"].as_str().unwrap_or(""),
                            if i["affordable"] == true {
                                "  (you have the points)"
                            } else {
                                ""
                            }
                        );
                    }
                }
            });
        }
        CommunityCmd::Contest => {
            use crate::rewards as rw;
            let key = rw::contest_key(&call("Cloud/GetMatchInfo", json!({}))?);
            let counts = match &key {
                Some(k) => Some(rw::entries(&call("Tag/GetTagInfo", rw::tag_request(k))?)?),
                None => None,
            };
            let news = rw::announcements(&call("Forum/GetList", rw::forum_request())?)?;
            let v = json!({
                "schema": "pixoo-community-contest/v1",
                "key": key,
                "entry_title_prefix": key.as_deref().map(rw::entry_title_prefix),
                "entries": counts.map(|c| c.0),
                "artists": counts.map(|c| c.1),
                "announcements": news,
            });
            emit(json_mode, &v, |v| {
                match v["key"].as_str() {
                    Some(k) => {
                        println!(
                            "contest {k}: {} entries by {} artists",
                            v["entries"], v["artists"]
                        );
                        println!(
                            "an entry is drawn in the Divoom app and titled \"{}<name>\"",
                            v["entry_title_prefix"].as_str().unwrap_or("")
                        );
                    }
                    None => println!("no contest is running"),
                }
                println!("announcements, newest first:");
                for a in v["announcements"].as_array().into_iter().flatten() {
                    println!(
                        "  {}  {}{}",
                        a["date"]
                            .as_str()
                            .map_or("          ", |d| &d[..10.min(d.len())]),
                        a["title"].as_str().unwrap_or(""),
                        if a["pinned"] == true { " (pinned)" } else { "" }
                    );
                    println!("              {}", a["url"].as_str().unwrap_or(""));
                }
            });
        }
        CommunityCmd::Bio { cmd: None } => {
            let info = call("GetSomeoneInfoV2", cm::profile_request(me))?;
            let v = json!({
                "schema": "pixoo-community-bio/v1",
                "action": "show",
                "bio": cm::bio_of(&info),
            });
            emit(json_mode, &v, |v| match v["bio"].as_str().unwrap_or("") {
                "" => println!("(no bio)"),
                b => println!("{}", cm::one_line(b, cm::MAX_BIO)),
            });
        }
        CommunityCmd::Bio {
            cmd:
                Some(BioCmd::Set {
                    text,
                    allow_digits,
                    dry_run,
                    ..
                }),
        } => {
            let bio = cm::check_bio(text, *allow_digits)?;
            let v = cm::set_bio(me, bio, *dry_run, call)?;
            emit(json_mode, &v, |v| {
                let quoted = |key: &str| match v[key].as_str() {
                    Some("") => "no bio".to_string(),
                    Some(b) => format!("\"{}\"", cm::one_line(b, 200)),
                    None => "-".to_string(),
                };
                if v["dry_run"] == true {
                    if v["status"] == "shown" {
                        println!("your bio already says that; nothing would be sent");
                    } else {
                        println!(
                            "would change your bio from {} to {}",
                            quoted("previous"),
                            quoted("text")
                        );
                    }
                    return;
                }
                match v["status"].as_str() {
                    Some("shown") if v["sent"] == false => {
                        println!("your bio already says that; nothing sent")
                    }
                    Some("shown") => println!("bio changed; Divoom shows {}", quoted("bio")),
                    Some("in_review") => println!(
                        "sent; Divoom holds the new bio for review before showing it, and shows {} until then",
                        quoted("bio")
                    ),
                    Some("unchanged") => println!(
                        "sent, and Divoom answered that it is done, but it still shows the old bio, {}; the new one may be waiting for review",
                        quoted("bio")
                    ),
                    Some("different") => println!(
                        "sent; Divoom shows {}, which is not the text sent",
                        quoted("bio")
                    ),
                    _ => println!(
                        "sent; the bio could not be read back to see what Divoom shows: {}",
                        v["read_error"].as_str().unwrap_or("")
                    ),
                }
            });
        }
        CommunityCmd::Comments {
            cmd: None,
            gallery_id: Some(gallery_id),
        } => {
            let (comments, cut) = thread(*gallery_id)?;
            if cut {
                note("only the first 100 comments are listed");
            }
            emit(
                json_mode,
                &json!({"schema": "pixoo-community-comments/v1", "gallery_id": gallery_id, "comments": comments, "truncated": cut}),
                |v| {
                    let liked = |c: &Value| {
                        if c["you_liked"] == true {
                            "  (liked)"
                        } else {
                            ""
                        }
                    };
                    for c in v["comments"].as_array().into_iter().flatten() {
                        println!(
                            "{:>9}  {}: {}{}",
                            c["comment_id"],
                            cm::one_line(c["name"].as_str().unwrap_or(""), 30),
                            cm::one_line(c["text"].as_str().unwrap_or(""), 120),
                            liked(c)
                        );
                        for r in c["replies"].as_array().into_iter().flatten() {
                            println!(
                                "{:>9}    {}: {}{}",
                                r["comment_id"],
                                cm::one_line(r["name"].as_str().unwrap_or(""), 30),
                                cm::one_line(r["text"].as_str().unwrap_or(""), 120),
                                liked(r)
                            );
                        }
                    }
                },
            );
        }
        CommunityCmd::Unanswered => {
            let (posts, posts_cut) = all_posts()?;
            let (v, error) = cm::unanswered_report(&posts, posts_cut, thread)?;
            if posts_cut {
                note("only the first 1000 posts are checked");
            }
            for g in v["cut_posts"].as_array().into_iter().flatten() {
                note(&format!(
                    "post {g} has more than {} comments; only the first {} are checked",
                    cm::THREAD_PAGE,
                    cm::THREAD_PAGE
                ));
            }
            emit(json_mode, &v, |v| {
                let rows = v["unanswered"].as_array().cloned().unwrap_or_default();
                if rows.is_empty() {
                    println!(
                        "nothing waits for an answer ({} posts with comments checked)",
                        v["posts_checked"]
                    );
                }
                // Names and comments are other people's words: one line
                // each, after the command, never part of it.
                for r in rows {
                    println!(
                        "post {} comment {}  {} on {}: {}",
                        r["gallery_id"],
                        r["comment_id"],
                        cm::one_line(r["name"].as_str().unwrap_or(""), 30),
                        cm::one_line(r["post"].as_str().unwrap_or(""), 40),
                        cm::one_line(r["text"].as_str().unwrap_or(""), 80)
                    );
                }
            });
            if let Some(e) = error {
                for f in v["failed_posts"].as_array().into_iter().flatten() {
                    eprintln!(
                        "post {} could not be read: {}",
                        f["gallery_id"],
                        f["error"].as_str().unwrap_or("")
                    );
                }
                exit_after_document(&e);
            }
        }
        CommunityCmd::Like {
            gallery_id,
            comment_id,
            undo,
            dry_run,
            ..
        } => {
            let like = !*undo;
            let (v, error) = cm::like(
                *gallery_id,
                *comment_id,
                like,
                *dry_run,
                || Ok(thread(*gallery_id)?.0),
                call,
            )?;
            emit(json_mode, &v, |v| {
                let what = format!(
                    "comment {} on post {} ({}: {})",
                    v["comment_id"],
                    v["gallery_id"],
                    cm::one_line(v["name"].as_str().unwrap_or(""), 30),
                    cm::one_line(v["text"].as_str().unwrap_or(""), 80)
                );
                let verb = if like { "like" } else { "unlike" };
                let already = v["was_liked"].as_bool() == Some(like);
                let state = if like { "already like" } else { "do not like" };
                if already && v["dry_run"] == true {
                    println!("you {state} {what}; nothing would be sent");
                } else if already {
                    println!("you {state} {what}; nothing sent");
                } else if v["dry_run"] == true {
                    println!("would {verb} {what}");
                } else {
                    match v["confirmed"].as_bool() {
                        Some(true) => println!("{verb}d {what}"),
                        Some(false) => {
                            println!("sent the {verb} for {what}, but Divoom does not show it")
                        }
                        None => println!(
                            "{verb}d {what}: Divoom answered that it is done, but it could not be confirmed ({})",
                            v["confirm_error"].as_str().unwrap_or("no reason given")
                        ),
                    }
                }
            });
            if let Some(e) = error {
                exit_after_document(&e);
            }
        }
        CommunityCmd::Reply {
            gallery_id,
            comment_id,
            text,
            like,
            dry_run,
            ..
        } => {
            let reply = cm::check_reply(text)?;
            let sent = send_reply(
                *gallery_id,
                *comment_id,
                reply,
                *like,
                *dry_run,
                &format!("Look with `pixoo {PF} community comments {gallery_id}`"),
            )?;
            let v = json!({
                "schema": "pixoo-community-reply/v1",
                "gallery_id": gallery_id,
                "comment_id": comment_id,
                "thread": sent.root,
                "to_user_id": sent.to,
                "text": reply,
                "dry_run": dry_run,
                "reply_id": sent.reply_id,
                "liked": sent.liked,
                "like_error": sent.like_error.as_ref().map(|e| e.message()),
            });
            let like_error = sent.like_error;
            emit(json_mode, &v, |v| {
                if v["dry_run"] == true {
                    println!(
                        "would reply to comment {} on post {}: {}",
                        v["comment_id"],
                        v["gallery_id"],
                        cm::one_line(v["text"].as_str().unwrap_or(""), 120)
                    );
                } else {
                    println!(
                        "replied to comment {} on post {} (comment {}){}",
                        v["comment_id"],
                        v["gallery_id"],
                        v["reply_id"],
                        if v["liked"] == true {
                            ", and liked it"
                        } else {
                            ""
                        }
                    );
                }
            });
            // The reply is posted; only the like failed. Retrying the
            // command would be refused as the same reply.
            if let Some(e) = like_error {
                eprintln!(
                    "the reply is posted (comment {}); only liking the comment failed",
                    v["reply_id"]
                );
                exit_after_document(&e);
            }
        }
    }
    Ok(())
}

/// The panel a face command is about: --device-id, the configured one if
/// the account lists it, or the account's only panel.
fn face_device(
    cli: &Cli,
    app: &App,
    session: &crate::gallery::Session,
    device_id: Option<i64>,
) -> Result<i64, CliError> {
    use crate::faces;
    if let Some(d) = device_id {
        return Ok(d);
    }
    let host = app.host().ok();
    let picked = faces::device_id(session, host.as_deref())?;
    if let (faces::Pick::Only, Some(host)) = (picked.how, &host) {
        if !cli.common.quiet {
            eprintln!(
                "note: Divoom lists no panel at {host}; using the account's only panel ({})",
                picked.id
            );
        }
    }
    Ok(picked.id)
}

/// What [`show_face`] did.
struct FaceShown {
    route: device::Route,
    /// Over this network: the panel's channel and face after.
    shown: Option<device::Showing>,
    daemon_held: Option<bool>,
    /// Through the cloud: why not over this network.
    lan_error: Option<String>,
}

impl FaceShown {
    /// Adds `route`, `clock_id`, `channel`, `daemon_held` and `lan_error`
    /// to `v`. Through the cloud the panel is not read back: `clock_id` is
    /// the face sent and `channel` is null.
    fn report(&self, v: &mut Value, sent: Option<u32>) {
        v["route"] = json!(self.route);
        v["clock_id"] = match self.shown {
            Some(s) => json!(s.clock_id),
            None => json!(sent),
        };
        v["channel"] = json!(self.shown.map(|s| device::channel_name(s.index)));
        if let Some(h) = self.daemon_held {
            v["daemon_held"] = json!(h);
        }
        if let Some(e) = &self.lan_error {
            v["lan_error"] = json!(e);
        }
    }
}

/// Shows face `face` (a clock face or a custom page) on the panel, with a
/// running daemon held off it as `screen`: over this network, or, when
/// the panel cannot be reached there, through Divoom's cloud
/// (`Channel/SetClockSelectId` with the panel's `DeviceId`), as the Divoom
/// app sends it. `cloud` gives the session and `DeviceId`; it is called
/// only for the cloud, so the keychain is read only then.
fn show_face(
    app: &App,
    face: u32,
    screen: &str,
    cloud: impl FnOnce() -> Result<(crate::gallery::Session, i64), CliError>,
) -> Result<FaceShown, CliError> {
    let (mut done, held) = daemon::with_hold(app, Some(screen), || {
        let routed = device::lan_or_cloud(
            || {
                let dev = app.device()?;
                dev.set_channel(0)?;
                dev.set_clock(face)?;
                Ok(dev)
            },
            || {
                let (session, device) = cloud()?;
                crate::gallery::call(
                    &session,
                    "Channel/SetClockSelectId",
                    &crate::faces::select_body(device, face),
                )
                .map(|_| ())
            },
        )?;
        Ok(match routed {
            device::Routed::Lan(dev) => FaceShown {
                route: device::Route::Lan,
                shown: Some(dev.showing(Some(face))?),
                daemon_held: None,
                lan_error: None,
            },
            device::Routed::Cloud(why) => FaceShown {
                route: device::Route::Cloud,
                shown: None,
                daemon_held: None,
                lan_error: Some(why.message().to_string()),
            },
        })
    })?;
    done.daemon_held = held;
    Ok(done)
}

fn route_text(v: &Value) -> &'static str {
    match v["route"].as_str() {
        Some("cloud") => "through Divoom's cloud",
        Some("lan") => "over the local network",
        _ => "route unknown",
    }
}

fn print_lan_error(v: &Value, quiet: bool) {
    let Some(e) = v["lan_error"].as_str().filter(|_| !quiet) else {
        return;
    };
    if v["route"] == "cloud" {
        eprintln!("note: the panel does not answer on this network ({e})");
    } else {
        eprintln!("note: the panel could not be checked on this network: {e}");
    }
}

/// Changes made to face `id`'s settings `form`, with each changed font's
/// name looked up, as the app sends it.
fn apply_face_changes(
    session: &crate::gallery::Session,
    id: u32,
    form: &mut Value,
    changes: &[crate::faces::Change],
) -> Result<Vec<crate::faces::Changed>, CliError> {
    use crate::{faces, gallery};
    let changed = faces::apply(form, changes)?;
    for c in changed
        .iter()
        .filter(|c| faces::kind(c.item_type) == Some("font"))
    {
        let search = gallery::call(
            session,
            "Channel/ItemSearch",
            &faces::font_search(id, &c.item),
        )?;
        let name = faces::font_name(&search, &c.after).ok_or_else(|| {
            CliError::Usage(format!(
                "{} offers no font {} on face {id}",
                c.item, c.after
            ))
        })?;
        for part in ["ItemList", "ItemList2"] {
            for item in form[part].as_array_mut().into_iter().flatten() {
                if item["ItemId"] == c.item.as_str() {
                    item["ItemValueName"] = json!(name);
                }
            }
        }
    }
    Ok(changed)
}

/// Shares face `id` with Divoom's face store as the app's "Share config"
/// does: the panel's settings of it, with `changes` made to the shared copy
/// only. Sends it when `send`; returns the body and what changed.
fn share_face(
    session: &crate::gallery::Session,
    device: i64,
    id: u32,
    name: &str,
    description: &str,
    changes: &[crate::faces::Change],
    send: bool,
) -> Result<(Value, Vec<crate::faces::Changed>), CliError> {
    use crate::{faces, gallery};
    let mut form = gallery::call(
        session,
        "Channel/GetClockConfig",
        &json!({"ClockId": id, "Language": "en", "DeviceId": device}),
    )?;
    let changed = apply_face_changes(session, id, &mut form, changes)?;
    let body = faces::share_body(device, id, name, description, &form)?;
    if send {
        // Sent once: a share is published as it lands, and no command
        // reads one back, so a lost answer is reported as such.
        gallery::call_once(
            session,
            "Channel/UploadClockConfig",
            &body,
            "Look for Divoom's notification about the share in the app",
        )?;
    }
    Ok((body, changed))
}

fn face_cmd(
    cli: &Cli,
    cmd: &FaceCmd,
    device_id: Option<i64>,
    load: impl Fn() -> Result<App, CliError>,
) -> Result<(), CliError> {
    use crate::{faces, gallery};
    let json_mode = cli.common.json;
    if device_id.is_some_and(|d| d <= 0) {
        return Err(CliError::Usage("--device-id is a positive number".into()));
    }
    // Arguments are checked, and writes asked about, before the keychain is read.
    let id = match cmd {
        FaceCmd::Settings { id }
        | FaceCmd::Set { id, .. }
        | FaceCmd::Add { id, .. }
        | FaceCmd::Remove { id, .. }
        | FaceCmd::Share { id, .. } => Some(*id),
        FaceCmd::List { category } => {
            if *category < 0 {
                return Err(CliError::Usage("a category id is 0 or more".into()));
            }
            None
        }
        _ => None,
    };
    if id == Some(0) {
        return Err(CliError::Usage("a face id is a positive number".into()));
    }
    let id = id.unwrap_or(0);
    let changes = match cmd {
        FaceCmd::Set { changes, .. } | FaceCmd::Share { changes, .. } => changes
            .iter()
            .map(|c| faces::parse_change(c))
            .collect::<Result<Vec<_>, _>>()?,
        _ => Vec::new(),
    };
    if let FaceCmd::Share {
        name, description, ..
    } = cmd
    {
        if name.trim().is_empty() || description.trim().is_empty() {
            return Err(CliError::Usage(
                "a shared face needs a --name and a --description, as in the app".into(),
            ));
        }
    }
    let ask = match cmd {
        FaceCmd::Set {
            force,
            dry_run: false,
            ..
        } => Some((
            *force,
            format!(
                "Change {} of face {id} on your panel?",
                changes
                    .iter()
                    .map(|c| c.item.as_str())
                    .collect::<Vec<_>>()
                    .join(", ")
            ),
        )),
        FaceCmd::Add { force, .. } => Some((*force, format!("Add face {id} to My Faces?"))),
        FaceCmd::Remove { force, .. } => Some((*force, format!("Remove face {id} from My Faces?"))),
        FaceCmd::Share {
            name,
            force,
            dry_run: false,
            ..
        } => Some((*force, faces::share_question(id, name, &changes))),
        _ => None,
    };
    if let Some((force, question)) = ask {
        pk_cli_core::confirm::gate(&cli.common, force, &question)?;
    }
    // A broken config stops here, before a write could go to another panel.
    let app = load()?;
    let session = need_session(cli)?;
    let device = face_device(cli, &app, &session, device_id)?;
    let call = |command: &str, fields: Value| -> Result<Value, CliError> {
        let mut f = fields;
        f["DeviceId"] = json!(device);
        gallery::call(&session, command, &f)
    };
    // Pages of 100, at most 10; `truncated` says the last one was still full.
    let face_list = |command: &str, fields: Value| -> Result<(Vec<Value>, bool), CliError> {
        const PAGE: i64 = 100;
        const PAGES: i64 = 10;
        let mut out = Vec::new();
        for page in 0..PAGES {
            let mut f = fields.clone();
            f["StartNum"] = json!(page * PAGE + 1);
            f["EndNum"] = json!((page + 1) * PAGE);
            let v = call(command, f)?;
            if v.get("ClockList").is_none() {
                return Err(CliError::Upstream(format!(
                    "Divoom's {command} answered no ClockList"
                )));
            }
            let got = v["ClockList"].as_array().cloned().unwrap_or_default();
            let n = got.len() as i64;
            out.extend(got.into_iter().map(|c| {
                json!({
                    "id": c["ClockId"],
                    "name": c["ClockName"],
                    "type": c["ClockType"],
                    "in_my_faces": c["AddFlag"].as_i64().map(|f| f == 1),
                })
            }));
            if n < PAGE {
                return Ok((out, false));
            }
        }
        Ok((out, true))
    };
    let quiet = cli.common.quiet;
    let note_truncated = |truncated: bool| {
        if truncated && !quiet {
            eprintln!("note: only the first 1000 are listed");
        }
    };
    let apply_face_changes = |form: &mut Value| apply_face_changes(&session, id, form, &changes);
    let print_faces = |v: &Value| {
        for f in v["faces"].as_array().into_iter().flatten() {
            println!("{:>6}  {}", f["id"], f["name"].as_str().unwrap_or(""));
        }
    };
    match cmd {
        FaceCmd::Categories => {
            let v = call("Channel/StoreClockGetClassify", json!({"Language": "en"}))?;
            let cats: Vec<Value> = v["ClassifyList"]
                .as_array()
                .into_iter()
                .flatten()
                .map(|c| json!({"id": c["ClassifyId"], "name": c["ClassifyName"]}))
                .collect();
            emit(
                json_mode,
                &json!({"schema": "pixoo-face-categories/v1", "categories": cats}),
                |v| {
                    for c in v["categories"].as_array().into_iter().flatten() {
                        println!("{:>4}  {}", c["id"], c["name"].as_str().unwrap_or(""));
                    }
                },
            );
        }
        FaceCmd::List { category } => {
            let (faces, truncated) = face_list(
                "Channel/StoreClockGetList",
                json!({"ClassifyId": category, "Flag": 0, "Language": "en"}),
            )?;
            note_truncated(truncated);
            emit(
                json_mode,
                &json!({"schema": "pixoo-faces/v1", "list": "store", "category": category, "faces": faces, "truncated": truncated}),
                print_faces,
            );
        }
        FaceCmd::Mine => {
            let (faces, truncated) = face_list(
                "Channel/MyClockGetList",
                json!({"Flag": 0, "Language": "en"}),
            )?;
            note_truncated(truncated);
            emit(
                json_mode,
                &json!({"schema": "pixoo-faces/v1", "list": "mine", "category": null, "faces": faces, "truncated": truncated}),
                print_faces,
            );
        }
        FaceCmd::Settings { .. } => {
            let form = call(
                "Channel/GetClockConfig",
                json!({"ClockId": id, "Language": "en"}),
            )?;
            emit(
                json_mode,
                &json!({"schema": "pixoo-face-settings/v1", "clock_id": id, "items": faces::rows(&form)}),
                |v| {
                    for r in v["items"].as_array().into_iter().flatten() {
                        let kind = r["kind"]
                            .as_str()
                            .map(str::to_string)
                            .unwrap_or_else(|| format!("type {}", r["type"]));
                        let value = match &r["value"] {
                            Value::String(s) => s.clone(),
                            other => other.to_string(),
                        };
                        let name = r["name"]
                            .as_str()
                            .filter(|n| *n != value)
                            .map(|n| format!(" ({n})"))
                            .unwrap_or_default();
                        println!(
                            "{:<24} {:<9} {value}{name}",
                            r["item"].as_str().unwrap_or(""),
                            kind
                        );
                    }
                },
            );
        }
        FaceCmd::Set { dry_run, .. } => {
            let mut form = call(
                "Channel/GetClockConfig",
                json!({"ClockId": id, "Language": "en"}),
            )?;
            let changed = apply_face_changes(&mut form)?;
            if !*dry_run {
                gallery::call(
                    &session,
                    "Channel/SetClockConfig",
                    &faces::set_body(device, id, &form),
                )?;
            }
            emit(
                json_mode,
                &json!({"schema": "pixoo-face-set/v1", "clock_id": id, "dry_run": dry_run, "changed": changed}),
                |v| {
                    let verb = if *dry_run { "would change" } else { "changed" };
                    for c in v["changed"].as_array().into_iter().flatten() {
                        println!(
                            "{verb} {}: {} -> {}",
                            c["item"].as_str().unwrap_or(""),
                            c["before"].as_str().unwrap_or(""),
                            c["after"].as_str().unwrap_or("")
                        );
                    }
                },
            );
        }
        FaceCmd::Add { .. } | FaceCmd::Remove { .. } => {
            let (command, verb) = if matches!(cmd, FaceCmd::Add { .. }) {
                ("Channel/MyClockAdd", "added")
            } else {
                ("Channel/MyClockRemove", "removed")
            };
            call(command, json!({"ClockId": id}))?;
            emit(
                json_mode,
                &json!({"schema": "pixoo-face-mine/v1", "clock_id": id, "change": verb}),
                |v| {
                    let place = if verb == "added" { "to" } else { "from" };
                    println!("{verb} face {} {place} My Faces", v["clock_id"]);
                },
            );
        }
        FaceCmd::Share {
            name,
            description,
            dry_run,
            ..
        } => {
            let (body, changed) =
                share_face(&session, device, id, name, description, &changes, !*dry_run)?;
            emit(
                json_mode,
                &json!({
                    "schema": "pixoo-face-share/v1",
                    "clock_id": id,
                    "name": body["Name"],
                    "description": body["Explain"],
                    "items": body["ItemList"].as_array().map(Vec::len),
                    "changed": changed,
                    "dry_run": dry_run,
                }),
                |v| {
                    if *dry_run {
                        println!(
                            "would share face {} as \"{}\" ({} items)",
                            v["clock_id"],
                            v["name"].as_str().unwrap_or(""),
                            v["items"]
                        );
                    } else {
                        println!(
                            "shared face {} as \"{}\"; Divoom reviews it and reports the result in the app",
                            v["clock_id"],
                            v["name"].as_str().unwrap_or("")
                        );
                    }
                    for c in v["changed"].as_array().into_iter().flatten() {
                        println!(
                            "  {} in the shared copy: {} -> {}",
                            c["item"].as_str().unwrap_or(""),
                            c["before"].as_str().unwrap_or(""),
                            c["after"].as_str().unwrap_or("")
                        );
                    }
                },
            );
        }
    }
    Ok(())
}

// --- Playlists and custom pages ---------------------------------------------

/// The account's playlists, every page of them, and whether 1000 cut them short.
fn my_playlists(
    session: &crate::gallery::Session,
) -> Result<(Vec<crate::playlists::Playlist>, bool), CliError> {
    use crate::{gallery, playlists as pl};
    let (entries, cut) = pl::read_all(
        |s, e| gallery::call(session, "Playlist/GetMyList", &pl::list_request(s, e)),
        "PlayList",
        "Playlist/GetMyList",
    )?;
    Ok((pl::playlists(&entries)?, cut))
}

/// A playlist's posts, and whether 1000 cut them short.
fn playlist_items(
    session: &crate::gallery::Session,
    play_id: i64,
) -> Result<(Vec<crate::playlists::Item>, bool), CliError> {
    use crate::{gallery, playlists as pl};
    let (entries, cut) = pl::read_all(
        |s, e| {
            gallery::call(
                session,
                "Playlist/GetMyImageList",
                &pl::items_request(play_id, session.user_id, s, e),
            )
        },
        "FileList",
        "Playlist/GetMyImageList",
    )?;
    Ok((pl::items(&entries, session.user_id)?, cut))
}

/// The account's posts, for titles: every page, at most 1000.
fn my_posts(session: &crate::gallery::Session) -> Result<Vec<crate::community::Post>, CliError> {
    use crate::{community, gallery};
    let (pages, cut) =
        community::upload_pages(|f| gallery::call(session, "GetMyUploadListV3", &f), None)?;
    if cut && !QUIET.load(std::sync::atomic::Ordering::Relaxed) {
        eprintln!("note: only your latest 1000 posts are searched for titles");
    }
    let mut posts = Vec::new();
    for p in &pages {
        posts.extend(community::posts(p)?);
    }
    Ok(posts)
}

/// A post's picture for a cover or a page: a gallery post's FileId and
/// title from `Cloud/GalleryInfo`, or a FileId as given.
fn picture(
    session: &crate::gallery::Session,
    source: &crate::playlists::Source,
) -> Result<crate::custom::Picture, CliError> {
    use crate::{gallery, playlists::Source};
    match source {
        Source::Gallery(g) => {
            let info = gallery::call(session, "Cloud/GalleryInfo", &json!({"GalleryId": g}))
                .map_err(|e| {
                    if e.exit_code() == 5 {
                        CliError::Upstream(format!(
                            "gallery post {g} could not be read: {}",
                            e.message()
                        ))
                    } else {
                        e
                    }
                })?;
            Ok(crate::custom::Picture {
                gallery_id: Some(*g),
                file_id: gallery::file_id(&info)?,
                title: info["FileName"].as_str().unwrap_or("").to_string(),
            })
        }
        Source::File(f) => Ok(crate::custom::Picture {
            gallery_id: None,
            file_id: f.clone(),
            title: String::new(),
        }),
    }
}

/// Pictures for these sources, each post read once however often it appears.
fn pictures(
    session: &crate::gallery::Session,
    sources: &[crate::playlists::Source],
) -> Result<Vec<crate::custom::Picture>, CliError> {
    let mut seen: HashMap<String, crate::custom::Picture> = HashMap::new();
    sources
        .iter()
        .map(|s| {
            let key = format!("{s:?}");
            if let Some(p) = seen.get(&key) {
                return Ok(p.clone());
            }
            let p = picture(session, s)?;
            seen.insert(key, p.clone());
            Ok(p)
        })
        .collect()
}

fn playlist_line(p: &Value) -> String {
    format!(
        "{:>8}  {:>4}  {:<6}  {}",
        p["play_id"],
        shown(&p["count"]),
        if p["hidden"] == true {
            "hidden"
        } else {
            "shown"
        },
        crate::community::one_line(p["name"].as_str().unwrap_or(""), 60)
    )
}

fn print_playlist_plan(v: &Value) {
    for p in v["playlists"].as_array().into_iter().flatten() {
        let id = p["play_id"]
            .as_i64()
            .map_or_else(|| "new".to_string(), |i| i.to_string());
        println!(
            "{} \"{}\" ({id})",
            p["status"].as_str().unwrap_or(""),
            p["name"].as_str().unwrap_or("")
        );
        for s in p["steps"].as_array().into_iter().flatten() {
            let what = match s["action"].as_str().unwrap_or("") {
                "describe" => format!(
                    "describe: \"{}\"",
                    crate::community::one_line(s["description"].as_str().unwrap_or(""), 60)
                ),
                "add" | "remove" | "cover" => {
                    format!("{} {}", s["action"].as_str().unwrap_or(""), s["gallery_id"])
                }
                other => other.to_string(),
            };
            println!("  {what}");
        }
    }
    let verb = if v["dry_run"] == true {
        "would make"
    } else {
        "made"
    };
    let n = if v["dry_run"] == true {
        &v["changes"]
    } else {
        &v["applied"]
    };
    println!("{verb} {n} change(s)");
}

/// `playlist`: the account's playlists, read and changed through Divoom's
/// cloud, and `play`, which starts one on the panel.
fn playlist_cmd(
    cli: &Cli,
    a: &PlaylistArgs,
    load: impl Fn() -> Result<App, CliError>,
) -> Result<(), CliError> {
    use crate::{gallery, playlists as pl};
    let json_mode = cli.common.json;
    if a.device_id.is_some_and(|d| d <= 0) {
        return Err(CliError::Usage("--device-id is a positive number".into()));
    }
    // Arguments are checked, and writes asked about, before the keychain is read.
    let gate = |w: &WriteArgs, question: String| -> Result<(), CliError> {
        if w.dry_run {
            return Ok(());
        }
        pk_cli_core::confirm::gate(&cli.common, w.force, &question)
    };
    let change = |action: &str, play_id: Value, w: &WriteArgs| json!({"schema": "pixoo-playlist-change/v1", "action": action, "play_id": play_id, "dry_run": w.dry_run});
    let would = |w: &WriteArgs, done: &str, will: &str| -> String {
        if w.dry_run {
            format!("would {will}")
        } else {
            done.to_string()
        }
    };
    match &a.cmd {
        PlaylistCmd::List => {
            let session = need_session(cli)?;
            let (lists, cut) = my_playlists(&session)?;
            emit(
                json_mode,
                &json!({"schema": "pixoo-playlist-list/v1", "playlists": lists, "truncated": cut}),
                |v| {
                    for p in v["playlists"].as_array().into_iter().flatten() {
                        println!("{}", playlist_line(p));
                    }
                    if v["truncated"] == true {
                        eprintln!("note: only the first 1000 are listed");
                    }
                },
            );
        }
        PlaylistCmd::Show { play_id } => {
            let id = pl::check_id(*play_id, "a playlist id")?;
            let session = need_session(cli)?;
            let (lists, _) = my_playlists(&session)?;
            let p = pl::find(&lists, id)?.clone();
            let (items, cut) = playlist_items(&session, id)?;
            let mut v = serde_json::to_value(&p).expect("playlist");
            v["schema"] = json!("pixoo-playlist/v1");
            v["items"] = json!(items);
            v["truncated"] = json!(cut);
            emit(json_mode, &v, |v| {
                println!("{}", playlist_line(v));
                for i in v["items"].as_array().into_iter().flatten() {
                    let by = if i["own"] == true {
                        String::new()
                    } else {
                        format!(
                            "  (by {})",
                            crate::community::one_line(i["author"].as_str().unwrap_or(""), 30)
                        )
                    };
                    println!(
                        "  {:>9}  {}{by}",
                        i["gallery_id"],
                        crate::community::one_line(i["title"].as_str().unwrap_or(""), 60)
                    );
                }
                if v["truncated"] == true {
                    eprintln!("note: only the first 1000 are listed");
                }
            });
        }
        PlaylistCmd::Create {
            name,
            hidden,
            description,
            write,
        } => {
            let name = pl::check_name(name)?;
            let description = description
                .as_deref()
                .map(pl::check_description)
                .transpose()?
                .unwrap_or("");
            let seen = if *hidden {
                "hidden from others"
            } else {
                "which others see on your profile"
            };
            gate(write, format!("Make the playlist \"{name}\", {seen}?"))?;
            let session = need_session(cli)?;
            let mut play_id = None;
            if !write.dry_run {
                let id = pl::new_id(&gallery::call(
                    &session,
                    "Playlist/NewList",
                    &pl::new_body(name),
                )?)?;
                play_id = Some(id);
                let rest = || -> Result<(), CliError> {
                    if *hidden {
                        gallery::call(&session, "Playlist/Hide", &pl::hide_body(id, true))?;
                    }
                    if !description.is_empty() {
                        gallery::call(
                            &session,
                            "Playlist/SetDescribe",
                            &pl::describe_body(id, description),
                        )?;
                    }
                    Ok(())
                };
                rest().inspect_err(|_| {
                    eprintln!("note: playlist {id} was made; `pixoo {PF} playlist hide` and `describe` finish it")
                })?;
            }
            let mut v = change("create", json!(play_id), write);
            v["name"] = json!(name);
            v["hidden"] = json!(hidden);
            v["description"] = json!(description);
            emit(json_mode, &v, |v| {
                let id = v["play_id"]
                    .as_i64()
                    .map(|i| format!(" ({i})"))
                    .unwrap_or_default();
                println!("{} \"{name}\"{id}, {seen}", would(write, "made", "make"));
            });
        }
        PlaylistCmd::Add {
            play_id,
            gallery_ids,
            write,
        } => {
            let id = pl::check_id(*play_id, "a playlist id")?;
            for g in gallery_ids {
                pl::check_id(*g, "a gallery id")?;
            }
            let (ids, twice) = pl::dedupe(gallery_ids);
            if !twice.is_empty() {
                return Err(CliError::Usage(format!(
                    "{} is given twice; a playlist holds a post once",
                    twice[0]
                )));
            }
            gate(
                write,
                format!("Add {} post(s) to playlist {id}?", ids.len()),
            )?;
            let session = need_session(cli)?;
            let (lists, _) = my_playlists(&session)?;
            let p = pl::find(&lists, id)?.clone();
            let (items, _) = playlist_items(&session, id)?;
            let mut added = Vec::new();
            let mut already = Vec::new();
            for g in &ids {
                let new = !items.iter().any(|i| i.gallery_id == *g)
                    && (write.dry_run
                        || pl::added(&gallery::call(
                            &session,
                            "Playlist/AddImageToList",
                            &pl::add_body(id, *g),
                        )?)?);
                if new {
                    added.push(*g);
                } else {
                    already.push(*g);
                }
            }
            // As the app does: a playlist without a cover takes the first
            // post added.
            let cover = match (p.cover_file_id.is_none(), added.first()) {
                (true, Some(first)) => Some(*first),
                _ => None,
            };
            if let (Some(g), false) = (cover, write.dry_run) {
                let f = gallery_file_id(&session, g)?;
                gallery::call(&session, "Playlist/SetCover", &pl::cover_body(id, &f))?;
            }
            let mut v = change("add", json!(id), write);
            v["name"] = json!(p.name);
            v["added"] = json!(added);
            v["already"] = json!(already);
            v["cover_from"] = json!(cover);
            emit(json_mode, &v, |v| {
                println!(
                    "{} {} post(s) to \"{}\"",
                    would(write, "added", "add"),
                    added.len(),
                    v["name"].as_str().unwrap_or("")
                );
                if !already.is_empty() {
                    println!(
                        "already in it: {}",
                        already
                            .iter()
                            .map(i64::to_string)
                            .collect::<Vec<_>>()
                            .join(", ")
                    );
                }
                if let Some(g) = cover {
                    println!("{} {g}'s picture its cover", would(write, "made", "make"));
                }
            });
        }
        PlaylistCmd::Remove {
            play_id,
            gallery_ids,
            write,
        } => {
            let id = pl::check_id(*play_id, "a playlist id")?;
            for g in gallery_ids {
                pl::check_id(*g, "a gallery id")?;
            }
            let (ids, _) = pl::dedupe(gallery_ids);
            gate(
                write,
                format!("Take {} post(s) out of playlist {id}?", ids.len()),
            )?;
            let session = need_session(cli)?;
            let (lists, _) = my_playlists(&session)?;
            let p = pl::find(&lists, id)?.clone();
            let (items, _) = playlist_items(&session, id)?;
            let (removed, absent): (Vec<i64>, Vec<i64>) = ids
                .iter()
                .partition(|g| items.iter().any(|i| i.gallery_id == **g));
            if !write.dry_run {
                for g in &removed {
                    gallery::call(&session, "Playlist/RemoveImage", &pl::remove_body(id, *g))?;
                }
            }
            let mut v = change("remove", json!(id), write);
            v["name"] = json!(p.name);
            v["removed"] = json!(removed);
            v["absent"] = json!(absent);
            emit(json_mode, &v, |v| {
                println!(
                    "{} {} post(s) from \"{}\"",
                    would(write, "removed", "remove"),
                    removed.len(),
                    v["name"].as_str().unwrap_or("")
                );
                if !absent.is_empty() {
                    println!(
                        "not in it: {}",
                        absent
                            .iter()
                            .map(i64::to_string)
                            .collect::<Vec<_>>()
                            .join(", ")
                    );
                }
            });
        }
        PlaylistCmd::Rename {
            play_id,
            name,
            write,
        } => {
            let id = pl::check_id(*play_id, "a playlist id")?;
            let name = pl::check_name(name)?;
            gate(write, format!("Rename playlist {id} to \"{name}\"?"))?;
            let session = need_session(cli)?;
            let (lists, _) = my_playlists(&session)?;
            let before = pl::find(&lists, id)?.name.clone();
            if !write.dry_run {
                gallery::call(&session, "Playlist/Rename", &pl::rename_body(id, name))?;
            }
            let mut v = change("rename", json!(id), write);
            v["name_before"] = json!(before);
            v["name"] = json!(name);
            emit(json_mode, &v, |_| {
                println!(
                    "{} \"{before}\" to \"{name}\"",
                    would(write, "renamed", "rename")
                )
            });
        }
        PlaylistCmd::Describe {
            play_id,
            text,
            write,
        } => {
            let id = pl::check_id(*play_id, "a playlist id")?;
            let text = pl::check_description(text)?;
            gate(write, format!("Change playlist {id}'s description?"))?;
            let session = need_session(cli)?;
            let (lists, _) = my_playlists(&session)?;
            let before = pl::find(&lists, id)?.description.clone();
            if !write.dry_run {
                gallery::call(
                    &session,
                    "Playlist/SetDescribe",
                    &pl::describe_body(id, text),
                )?;
            }
            let mut v = change("describe", json!(id), write);
            v["description_before"] = json!(before);
            v["description"] = json!(text);
            emit(json_mode, &v, |_| {
                println!(
                    "{} the description of playlist {id}",
                    would(write, "changed", "change")
                )
            });
        }
        PlaylistCmd::Cover {
            play_id,
            item,
            write,
        } => {
            let id = pl::check_id(*play_id, "a playlist id")?;
            let source = pl::parse_source(item)?;
            gate(write, format!("Change playlist {id}'s cover?"))?;
            let session = need_session(cli)?;
            let (lists, _) = my_playlists(&session)?;
            pl::find(&lists, id)?;
            let pic = picture(&session, &source)?;
            if !write.dry_run {
                gallery::call(
                    &session,
                    "Playlist/SetCover",
                    &pl::cover_body(id, &pic.file_id),
                )?;
            }
            let mut v = change("cover", json!(id), write);
            v["gallery_id"] = json!(pic.gallery_id);
            v["cover_file_id"] = json!(pic.file_id);
            emit(json_mode, &v, |v| {
                println!(
                    "{} the cover of playlist {id}: {}",
                    would(write, "changed", "change"),
                    v["cover_file_id"].as_str().unwrap_or("")
                )
            });
        }
        PlaylistCmd::Hide { play_id, write } | PlaylistCmd::Unhide { play_id, write } => {
            let hide = matches!(a.cmd, PlaylistCmd::Hide { .. });
            let id = pl::check_id(*play_id, "a playlist id")?;
            gate(
                write,
                if hide {
                    format!("Hide playlist {id} from others?")
                } else {
                    format!("Show playlist {id} to others on your profile?")
                },
            )?;
            let session = need_session(cli)?;
            let (lists, _) = my_playlists(&session)?;
            let p = pl::find(&lists, id)?.clone();
            let changed = p.hidden != hide;
            if changed && !write.dry_run {
                gallery::call(&session, "Playlist/Hide", &pl::hide_body(id, hide))?;
            }
            let mut v = change(if hide { "hide" } else { "unhide" }, json!(id), write);
            v["name"] = json!(p.name);
            v["hidden"] = json!(hide);
            v["changed"] = json!(changed);
            emit(json_mode, &v, |_| {
                let state = if hide { "hidden" } else { "shown" };
                if changed {
                    println!(
                        "\"{}\" {} {state}",
                        p.name,
                        if write.dry_run { "would be" } else { "is now" }
                    );
                } else {
                    println!("\"{}\" was already {state}", p.name);
                }
            });
        }
        PlaylistCmd::Delete { play_id, write } => {
            let id = pl::check_id(*play_id, "a playlist id")?;
            gate(
                write,
                format!(
                    "Delete playlist {id}? It cannot be undone; its posts stay in the gallery."
                ),
            )?;
            let session = need_session(cli)?;
            let (lists, _) = my_playlists(&session)?;
            let p = pl::find(&lists, id)?.clone();
            if !write.dry_run {
                gallery::call(&session, "Playlist/DeleteList", &pl::delete_body(id))?;
            }
            let mut v = change("delete", json!(id), write);
            v["name"] = json!(p.name);
            v["count"] = json!(p.count);
            emit(json_mode, &v, |_| {
                println!(
                    "{} \"{}\" ({id})",
                    would(write, "deleted", "delete"),
                    p.name
                )
            });
        }
        PlaylistCmd::Play {
            play_id,
            seconds,
            once,
            write,
        } => {
            let id = pl::check_id(*play_id, "a playlist id")?;
            let secs = if *once { 0 } else { *seconds };
            let pace = |s: u32| {
                if s == 0 {
                    "each item once through".to_string()
                } else {
                    format!("each item {s} s")
                }
            };
            gate(
                write,
                format!(
                    "Play playlist {id} on your panel, shuffled, {}, until a face or channel is chosen?",
                    pace(secs)
                ),
            )?;
            let app = load()?;
            let session = need_session(cli)?;
            let device = face_device(cli, &app, &session, a.device_id)?;
            let call = |command: &str, mut f: Value| {
                f["DeviceId"] = json!(device);
                gallery::call(&session, command, &f)
            };
            // Anyone's playlist plays; only the account's own have a name here.
            let name = my_playlists(&session)
                .ok()
                .and_then(|(l, _)| l.into_iter().find(|p| p.play_id == id))
                .map(|p| p.name);
            let before = pl::play_timing(&call(
                "Channel/GetSubscribeGalleryTime",
                pl::timing_request(),
            )?)?;
            let timing = pl::PlayTiming {
                seconds: secs,
                ..before
            };
            let mut held = None;
            if !write.dry_run {
                if timing != before {
                    call("Channel/SetSubscribeGalleryTime", pl::timing_body(&timing))?;
                }
                let played = daemon::with_hold(&app, Some("playlist"), || {
                    call("Playlist/SendDevice", pl::play_body(id, device))
                });
                match played {
                    Ok((_, h)) => held = h,
                    Err(e) => {
                        // The time was set for this play; it did not happen.
                        if timing != before {
                            match call(
                                "Channel/SetSubscribeGalleryTime",
                                pl::timing_body(&before),
                            ) {
                                Ok(_) => eprintln!(
                                    "note: the panel's time per item is back at {} s",
                                    before.seconds
                                ),
                                Err(r) => eprintln!(
                                    "warning: the panel's time per item is now {} s, not {} s as before ({})",
                                    timing.seconds,
                                    before.seconds,
                                    r.message()
                                ),
                            }
                        }
                        return Err(e);
                    }
                }
            }
            let mut v = json!({
                "schema": "pixoo-playlist-play/v1",
                "play_id": id,
                "name": name,
                "dry_run": write.dry_run,
                "order": "shuffled",
                "timing_before": before,
                "timing": timing,
            });
            if let Some(h) = held {
                v["daemon_held"] = json!(h);
            }
            emit(json_mode, &v, |v| {
                let name = v["name"]
                    .as_str()
                    .map(|n| format!("\"{n}\" ({id})"))
                    .unwrap_or_else(|| format!("playlist {id}"));
                println!(
                    "{} {name}, shuffled, {}, until a face or channel is chosen",
                    would(write, "playing", "play"),
                    pace(timing.seconds)
                );
                if timing != before {
                    println!(
                        "{} the panel's time per item from {} to {} s; it stays so (`pixoo {PF} playlist time`)",
                        would(write, "changed", "change"),
                        before.seconds,
                        timing.seconds
                    );
                }
            });
        }
        PlaylistCmd::Time {
            seconds,
            once,
            show_time,
            write,
        } => {
            let setting = *once || seconds.is_some() || show_time.is_some();
            if setting {
                gate(
                    write,
                    "Change how long your panel shows each item of a playlist (and of its cloud channel)?"
                        .into(),
                )?;
            }
            let app = load()?;
            let session = need_session(cli)?;
            let device = face_device(cli, &app, &session, a.device_id)?;
            let call = |command: &str, mut f: Value| {
                f["DeviceId"] = json!(device);
                gallery::call(&session, command, &f)
            };
            let before = pl::play_timing(&call(
                "Channel/GetSubscribeGalleryTime",
                pl::timing_request(),
            )?)?;
            let after = pl::PlayTiming {
                seconds: if *once {
                    0
                } else {
                    seconds.unwrap_or(before.seconds)
                },
                show_time: show_time.as_deref().map_or(before.show_time, |s| s == "on"),
            };
            let mut panel = Value::Null;
            if setting && !write.dry_run && after != before {
                let (done, watched) = page_write(&app, || {
                    call("Channel/SetSubscribeGalleryTime", pl::timing_body(&after))
                });
                panel = watched;
                done?;
            }
            let v = json!({
                "schema": "pixoo-playlist-time/v1",
                "dry_run": setting && write.dry_run,
                "changed": setting && after != before,
                "timing_before": before,
                "timing": if setting { after } else { before },
                "panel": panel,
            });
            emit(json_mode, &v, |v| {
                let t = &v["timing"];
                let each = match t["seconds"].as_u64() {
                    Some(0) => "each item plays once through".to_string(),
                    Some(s) => format!("each item shows {s} s"),
                    None => "unknown".into(),
                };
                let verb = if v["dry_run"] == true {
                    "would be"
                } else {
                    "is"
                };
                println!(
                    "playlist time {verb}: {each}, time overlay {}",
                    if t["show_time"] == true { "on" } else { "off" }
                );
                if let Some(s) = t["seconds"].as_u64().filter(|s| *s != 0) {
                    if !crate::custom::app_offers(s as u32) {
                        eprintln!("note: the app offers 3, 5, 10, 15, 30 and 60 seconds");
                    }
                }
                if v["panel"].is_object() {
                    print_panel(v);
                }
            });
        }
        PlaylistCmd::Sync {
            file, prune, force, ..
        } => {
            let text = std::fs::read_to_string(file)
                .map_err(|e| CliError::Usage(format!("cannot read {}: {e}", file.display())))?;
            let spec = pl::parse_file(&text)?;
            let session = need_session(cli)?;
            let posts = if spec.playlists.iter().any(|p| pl::has_titles(&p.items)) {
                my_posts(&session)?
            } else {
                Vec::new()
            };
            let mut wanted = Vec::new();
            for (i, p) in spec.playlists.iter().enumerate() {
                let at = format!("playlists[{i}] \"{}\"", p.name);
                let ids = pl::resolve(&p.items, &posts, &at)?;
                let (_, twice) = pl::dedupe(&ids);
                if let Some(g) = twice.first() {
                    return Err(CliError::Usage(format!(
                        "{at}: post {g} is listed twice (by id and by title)"
                    )));
                }
                wanted.push((p.clone(), ids));
            }
            let (lists, cut) = my_playlists(&session)?;
            if cut {
                return Err(CliError::Upstream(
                    "the account has more than 1000 playlists; sync cannot see them all".into(),
                ));
            }
            let named: std::collections::HashSet<&str> =
                spec.playlists.iter().map(|p| p.name.as_str()).collect();
            let mut current = Vec::new();
            for l in &lists {
                let items = if named.contains(l.name.trim()) {
                    let (items, cut) = playlist_items(&session, l.play_id)?;
                    if cut {
                        return Err(CliError::Upstream(format!(
                            "playlist \"{}\" has more than 1000 posts; sync cannot see them all",
                            l.name
                        )));
                    }
                    items
                        .into_iter()
                        .map(|i| (i.gallery_id, i.file_id))
                        .collect()
                } else {
                    Vec::new()
                };
                current.push(pl::Current {
                    list: l.clone(),
                    items,
                });
            }
            let mut plan = pl::plan(&wanted, &current, *prune)?;
            let mut v = json!({
                "schema": "pixoo-playlist-sync/v1",
                "file": file.display().to_string(),
                "dry_run": !force,
                "prune": prune,
                "changes": pl::changes(&plan),
                "applied": 0,
                "playlists": plan,
            });
            if !*force {
                emit(json_mode, &v, print_playlist_plan);
                return Ok(());
            }
            if !json_mode && !cli.common.quiet {
                let mut preview = v.clone();
                preview["dry_run"] = json!(true);
                print_playlist_plan(&preview);
                println!("making the changes…");
            }
            let mut applied = 0;
            let outcome = (|| -> Result<(), CliError> {
                for p in plan.iter_mut() {
                    for step in p.steps.clone() {
                        let id = p.play_id.unwrap_or(0);
                        match &step {
                            pl::Step::Create { name } => {
                                p.play_id = Some(pl::new_id(&gallery::call(
                                    &session,
                                    "Playlist/NewList",
                                    &pl::new_body(name),
                                )?)?);
                            }
                            pl::Step::Hide | pl::Step::Unhide => {
                                let hide = step == pl::Step::Hide;
                                gallery::call(&session, "Playlist/Hide", &pl::hide_body(id, hide))?;
                            }
                            pl::Step::Describe { description } => {
                                gallery::call(
                                    &session,
                                    "Playlist/SetDescribe",
                                    &pl::describe_body(id, description),
                                )?;
                            }
                            pl::Step::Remove { gallery_id } => {
                                gallery::call(
                                    &session,
                                    "Playlist/RemoveImage",
                                    &pl::remove_body(id, *gallery_id),
                                )?;
                            }
                            pl::Step::Add { gallery_id } => {
                                // AddFlag 0 (already there) is the state wanted.
                                gallery::call(
                                    &session,
                                    "Playlist/AddImageToList",
                                    &pl::add_body(id, *gallery_id),
                                )?;
                            }
                            pl::Step::Cover { gallery_id } => {
                                let f = gallery_file_id(&session, *gallery_id)?;
                                gallery::call(
                                    &session,
                                    "Playlist/SetCover",
                                    &pl::cover_body(id, &f),
                                )?;
                            }
                            pl::Step::Delete => {
                                gallery::call(
                                    &session,
                                    "Playlist/DeleteList",
                                    &pl::delete_body(id),
                                )?;
                            }
                        }
                        applied += 1;
                    }
                }
                Ok(())
            })();
            v["applied"] = json!(applied);
            v["playlists"] = json!(plan);
            if let Err(e) = outcome {
                v["error"] = json!(e.message());
                emit(json_mode, &v, print_playlist_plan);
                exit_after_document(&e);
            }
            emit(json_mode, &v, |v| {
                println!("made {} change(s)", v["applied"]);
            });
        }
    }
    Ok(())
}

/// What the panel showed before a write to a custom page, which can move it.
struct PanelWas {
    dev: device::Device,
    index: u64,
    face: Option<u64>,
}

/// The panel's channel and face now, when it answers on this network.
fn panel_was(app: &App) -> Option<PanelWas> {
    let dev = app.device().ok()?;
    let index = dev.index().ok()?;
    let face = dev.clock_info().ok().and_then(|(_, f)| f);
    Some(PanelWas { dev, index, face })
}

/// Changing a custom page through the cloud makes the panel show that page,
/// within a second or two of each change and sometimes after the next one
/// (2026-12-10). This watches the panel after the last change and puts back
/// the channel and face it showed, each time it moves, until it has stayed
/// put for 4 seconds (at most 15).
fn keep_panel(was: Option<PanelWas>) -> Value {
    const CALM: Duration = Duration::from_secs(4);
    const AT_MOST: Duration = Duration::from_secs(15);
    let Some(was) = was else {
        return json!({"watched": false, "why": "the panel did not answer on this network, so what it shows was not checked"});
    };
    let start = std::time::Instant::now();
    let mut calm_since = std::time::Instant::now();
    let mut moved = 0;
    let mut error = None;
    while start.elapsed() < AT_MOST && calm_since.elapsed() < CALM {
        std::thread::sleep(Duration::from_millis(500));
        match was.dev.index() {
            Ok(i) if i != was.index => {
                moved += 1;
                let put_back = if was.index == 0 {
                    was.dev.set_channel(0).and_then(|_| match was.face {
                        Some(f) => u32::try_from(f)
                            .map_err(|_| CliError::Other(format!("face {f} is out of range")))
                            .and_then(|f| was.dev.set_clock(f)),
                        None => Ok(()),
                    })
                } else {
                    u32::try_from(was.index)
                        .map_err(|_| {
                            CliError::Other(format!("channel {} is out of range", was.index))
                        })
                        .and_then(|i| was.dev.set_channel(i))
                };
                if let Err(e) = put_back {
                    error = Some(e.message().to_string());
                    break;
                }
                calm_since = std::time::Instant::now();
            }
            Ok(_) => {}
            Err(e) => {
                error = Some(e.message().to_string());
                break;
            }
        }
    }
    json!({
        "watched": true,
        "channel": device::channel_name(was.index),
        "clock_id": device::face_showing(was.index, was.face, None),
        "moved": moved > 0,
        "put_back": moved > 0 && error.is_none(),
        // On the custom channel already, a move to another page does not
        // change the channel, so it is not seen.
        "unchecked": (was.index == 3).then_some("the panel was on the custom channel, where a change of page cannot be seen"),
        "error": error,
    })
}

/// The daemon hold a custom page's change takes.
const PAGE_HOLD: &str = "custom-page";

/// Runs `write`, cloud changes that can move the panel to a custom page,
/// with a running daemon held off the panel meanwhile, so it neither draws
/// over the change nor races the watch. Then puts back what the panel
/// showed (`keep_panel`), and hands the daemon back what it had: the
/// panel's own screen it was holding off, or its drawing, which it draws
/// again. Answers `write`'s result and what happened to the panel.
fn page_write<T>(
    app: &App,
    write: impl FnOnce() -> Result<T, CliError>,
) -> (Result<T, CliError>, Value) {
    let was = panel_was(app);
    let daemon_had = daemon::status(app).and_then(|d| d["showing"].as_str().map(str::to_string));
    let held = daemon_had
        .as_ref()
        .and_then(|_| daemon::hold(app, PAGE_HOLD));
    let out = write();
    let mut panel = keep_panel(was);
    if held.is_some() {
        let screen = daemon_had.as_deref().and_then(|s| s.strip_prefix("panel:"));
        let back = match screen {
            Some(screen) => daemon::post(app, "/hold", &json!({"screen": screen})),
            None => daemon::post(app, "/resume", &json!({"screen": PAGE_HOLD})),
        };
        panel["daemon"] = match (back, screen) {
            (Ok(_), Some(screen)) => json!(format!("holding off the panel's {screen} again")),
            (Ok(_), None) => json!("drawing again"),
            (Err(e), _) => json!(format!(
                "still held ({}); `pixoo ambient resume` hands the panel back",
                e.message()
            )),
        };
        // The daemon draws its picture again, so a page change it hid is undone.
        if screen.is_none() {
            panel["unchecked"] = Value::Null;
        }
    }
    (out, panel)
}

fn print_panel(v: &Value) {
    let p = &v["panel"];
    if p["watched"] == false {
        eprintln!("note: {}", p["why"].as_str().unwrap_or(""));
    } else if let Some(e) = p["error"].as_str() {
        eprintln!("warning: the panel moved to the page and could not be put back: {e}");
    } else if p["put_back"] == true {
        let face = p["clock_id"]
            .as_u64()
            .map(|f| format!(" face {f}"))
            .unwrap_or_default();
        println!(
            "the panel showed the page and was put back on the {} channel{face}",
            p["channel"].as_str().unwrap_or("")
        );
    }
    if let Some(u) = p["unchecked"].as_str() {
        eprintln!("note: {u}; it may now show the page changed");
    }
    if v["storage_full"] == true {
        eprintln!(
            "warning: the panel says its storage is full; items past what it holds may not play"
        );
    }
}

/// The panel's storage, as the app checks it after changing a page
/// (`Device/GetStorageStatus`, `Full`); None when it does not say.
fn storage_full(session: &crate::gallery::Session, device: i64) -> Option<bool> {
    crate::gallery::call(
        session,
        "Device/GetStorageStatus",
        &json!({"DeviceId": device}),
    )
    .ok()
    .and_then(|v| crate::community::num(&v["Full"]))
    .map(|f| f == 1)
}

/// The account's custom page `page`: from My Faces, or else from the face
/// store's first category, where the app finds Custom 1 to 3. With `page`
/// None, every page.
fn custom_pages(
    session: &crate::gallery::Session,
    device: i64,
    page: Option<u32>,
) -> Result<Vec<crate::custom::Page>, CliError> {
    use crate::{custom, gallery, playlists as pl};
    let call = |command: &str, mut f: Value| {
        f["DeviceId"] = json!(device);
        gallery::call(session, command, &f)
    };
    let (mine, _) = pl::read_all(
        |s, e| {
            call(
                "Channel/MyClockGetList",
                json!({"Flag": 0, "StartNum": s, "EndNum": e, "Language": "en"}),
            )
        },
        "ClockList",
        "Channel/MyClockGetList",
    )?;
    let found = custom::pages(&mine, &[]);
    if let Some(p) = page {
        if found.iter().any(|f| f.page == p) {
            return Ok(found);
        }
    }
    let cats = call("Channel/StoreClockGetClassify", json!({"Language": "en"}))?;
    let store = match cats["ClassifyList"][0]["ClassifyId"].as_i64() {
        Some(c) => call(
            "Channel/StoreClockGetList",
            json!({"ClassifyId": c, "Flag": 0, "StartNum": 1, "EndNum": 100, "Language": "en"}),
        )?["ClockList"]
            .as_array()
            .cloned()
            .unwrap_or_default(),
        None => Vec::new(),
    };
    Ok(custom::pages(&mine, &store))
}

fn timing_text(t: &Value) -> String {
    let each = match t["seconds"].as_u64() {
        Some(0) => "each item plays once".to_string(),
        Some(s) => format!("{s} s per item"),
        None => "time unknown".to_string(),
    };
    format!(
        "{each}, sound {}, time overlay {}",
        if t["sound"] == true { "on" } else { "off" },
        if t["show_time"] == true { "on" } else { "off" }
    )
}

fn print_custom_plan(v: &Value) {
    for p in v["pages"].as_array().into_iter().flatten() {
        println!(
            "{} page {} \"{}\" (face {})",
            p["status"].as_str().unwrap_or(""),
            p["page"],
            p["name"].as_str().unwrap_or(""),
            p["face_id"]
        );
        let appends: Vec<String> = p["steps"]
            .as_array()
            .into_iter()
            .flatten()
            .filter(|s| s["action"] == "append")
            .map(|s| s["gallery_id"].to_string())
            .collect();
        for s in p["steps"].as_array().into_iter().flatten() {
            match s["action"].as_str() {
                Some("clear") => println!(
                    "  empty it, then add {}: {}",
                    appends.len(),
                    appends.join(" ")
                ),
                Some("time") => println!(
                    "  time: {}, sound {}, time overlay {}",
                    match s["seconds"].as_u64() {
                        Some(0) => "each plays once".to_string(),
                        Some(n) => format!("{n} s per item"),
                        None => "?".into(),
                    },
                    if s["sound"] == true { "on" } else { "off" },
                    if s["show_time"] == true { "on" } else { "off" }
                ),
                _ => {}
            }
        }
        for n in p["notes"].as_array().into_iter().flatten() {
            println!("  note: {}", n.as_str().unwrap_or(""));
        }
    }
    if v["dry_run"] == true {
        println!("would make {} change(s)", v["changes"]);
    }
}

/// `custom`: the account's custom pages, read and changed through Divoom's
/// cloud, and `play`, which shows one on the panel.
fn custom_cmd(
    cli: &Cli,
    a: &CustomArgs,
    load: impl Fn() -> Result<App, CliError>,
) -> Result<(), CliError> {
    use crate::{custom, gallery, playlists as pl};
    let json_mode = cli.common.json;
    if a.device_id.is_some_and(|d| d <= 0) {
        return Err(CliError::Usage("--device-id is a positive number".into()));
    }
    let gate = |w: &WriteArgs, question: String| -> Result<(), CliError> {
        if w.dry_run {
            return Ok(());
        }
        pk_cli_core::confirm::gate(&cli.common, w.force, &question)
    };
    // The account, its panel and, for a page, that page.
    let open = |page: Option<u32>| -> Result<(App, crate::gallery::Session, i64, Vec<custom::Page>), CliError> {
        let app = load()?;
        let session = need_session(cli)?;
        let device = face_device(cli, &app, &session, a.device_id)?;
        let pages = custom_pages(&session, device, page)?;
        Ok((app, session, device, pages))
    };
    let send = |session: &crate::gallery::Session, device: i64, command: &str, mut f: Value| {
        f["DeviceId"] = json!(device);
        gallery::call(session, command, &f)
    };
    let would = |w: &WriteArgs, done: &str, will: &str| -> String {
        if w.dry_run {
            format!("would {will}")
        } else {
            done.to_string()
        }
    };
    match &a.cmd {
        CustomCmd::Pages => {
            let (_, _, _, pages) = open(None)?;
            emit(
                json_mode,
                &json!({"schema": "pixoo-custom-pages/v1", "pages": pages}),
                |v| {
                    for p in v["pages"].as_array().into_iter().flatten() {
                        println!(
                            "{:>3}  face {:<6}  {}{}",
                            p["page"],
                            p["face_id"],
                            p["name"].as_str().unwrap_or(""),
                            if p["in_my_faces"] == true {
                                ""
                            } else {
                                "  (not in My Faces)"
                            }
                        );
                    }
                },
            );
        }
        CustomCmd::Show { page } => {
            custom::page_index(*page)?;
            let (_, session, device, pages) = open(Some(*page))?;
            let p = custom::find(&pages, *page)?.clone();
            let slots = custom::slots(&send(
                &session,
                device,
                "Channel/GetCustomList",
                custom::list_request(&p),
            )?)?;
            let timing = custom::timing(&send(
                &session,
                device,
                "Channel/GetCustomGalleryTime",
                custom::time_request(&p),
            )?)?;
            let posts = if slots.is_empty() {
                Vec::new()
            } else {
                my_posts(&session)?
            };
            let items: Vec<Value> = slots
                .iter()
                .zip(custom::titled(&slots, &posts))
                .map(|(s, post)| {
                    json!({
                        "custom_id": s.custom_id,
                        "file_id": s.file_id,
                        "gallery_id": post.map(|p| p.gallery_id),
                        "title": post.map(|p| p.title.clone()),
                    })
                })
                .collect();
            let mut v = serde_json::to_value(&p).expect("page");
            v["schema"] = json!("pixoo-custom/v1");
            v["timing"] = json!(timing);
            v["items"] = json!(items);
            v["note"] = json!(custom::blind_read(&p, slots.len(), timing.seconds));
            emit(json_mode, &v, |v| {
                println!(
                    "page {} \"{}\" (face {}): {}",
                    v["page"],
                    v["name"].as_str().unwrap_or(""),
                    v["face_id"],
                    timing_text(&v["timing"])
                );
                let items = v["items"].as_array().cloned().unwrap_or_default();
                if items.is_empty() {
                    println!("  no items");
                }
                if let Some(n) = v["note"].as_str() {
                    eprintln!("note: {n}");
                }
                for (n, i) in items.iter().enumerate() {
                    let what = match (i["gallery_id"].as_i64(), i["title"].as_str()) {
                        (Some(g), Some(t)) => {
                            format!("{g:>9}  {}", crate::community::one_line(t, 60))
                        }
                        _ => format!("{:>9}  {}", "-", i["file_id"].as_str().unwrap_or("")),
                    };
                    println!("  {:>3}. {what}", n + 1);
                }
            });
        }
        CustomCmd::Set {
            page, items, write, ..
        }
        | CustomCmd::Add { page, items, write } => {
            let (replace, pingpong) = match &a.cmd {
                CustomCmd::Set { pingpong, .. } => (true, *pingpong),
                _ => (false, false),
            };
            custom::page_index(*page)?;
            let mut sources = items
                .iter()
                .map(|i| pl::parse_source(i))
                .collect::<Result<Vec<_>, _>>()?;
            if pingpong {
                sources = custom::pingpong(&sources);
            }
            gate(
                write,
                if replace {
                    format!(
                        "Replace the items on custom page {page} with these {}? The panel shows the page while it changes.",
                        sources.len()
                    )
                } else {
                    format!(
                        "Add {} item(s) to custom page {page}? The panel shows the page while it changes.",
                        sources.len()
                    )
                },
            )?;
            let (app, session, device, pages) = open(Some(*page))?;
            let p = custom::find(&pages, *page)?.clone();
            let pics = pictures(&session, &sources)?;
            let mut ids = Vec::new();
            let mut panel = Value::Null;
            let mut storage = None;
            if !write.dry_run {
                let (filled, watched) = page_write(&app, || -> Result<(), CliError> {
                    if replace {
                        send(
                            &session,
                            device,
                            "Channel/CleanCustom",
                            custom::clean_body(&p),
                        )?;
                    }
                    for pic in &pics {
                        ids.push(custom::custom_id(&send(
                            &session,
                            device,
                            "Channel/SetCustom",
                            custom::set_body(&p, 0, pic),
                        )?)?);
                    }
                    Ok(())
                });
                panel = watched;
                if let Err(e) = filled {
                    eprintln!(
                        "note: {} of {} item(s) went on page {page} before this",
                        ids.len(),
                        pics.len()
                    );
                    return Err(e);
                }
                storage = storage_full(&session, device);
            }
            let listed: Vec<Value> = pics
                .iter()
                .enumerate()
                .map(|(n, pic)| {
                    let mut v = serde_json::to_value(pic).expect("picture");
                    v["custom_id"] = json!(ids.get(n));
                    v
                })
                .collect();
            let v = json!({
                "schema": "pixoo-custom-change/v1",
                "action": if replace { "set" } else { "add" },
                "page": p.page,
                "face_id": p.face_id,
                "name": p.name,
                "dry_run": write.dry_run,
                "pingpong": pingpong,
                "items": listed,
                "panel": panel,
                "storage_full": storage,
            });
            emit(json_mode, &v, |v| {
                println!(
                    "{} page {} \"{}\" {} {} item(s)",
                    if replace {
                        would(write, "filled", "fill")
                    } else {
                        would(write, "added to", "add to")
                    },
                    v["page"],
                    v["name"].as_str().unwrap_or(""),
                    if replace { "with" } else { "" },
                    pics.len()
                );
                print_panel(v);
            });
        }
        CustomCmd::Clear { page, write } => {
            custom::page_index(*page)?;
            gate(write, format!("Empty custom page {page}?"))?;
            let (app, session, device, pages) = open(Some(*page))?;
            let p = custom::find(&pages, *page)?.clone();
            let mut panel = Value::Null;
            if !write.dry_run {
                let (done, watched) = page_write(&app, || {
                    send(
                        &session,
                        device,
                        "Channel/CleanCustom",
                        custom::clean_body(&p),
                    )
                });
                panel = watched;
                done?;
            }
            let v = json!({
                "schema": "pixoo-custom-change/v1",
                "action": "clear",
                "page": p.page,
                "face_id": p.face_id,
                "name": p.name,
                "dry_run": write.dry_run,
                "panel": panel,
            });
            emit(json_mode, &v, |v| {
                println!(
                    "{} page {} \"{}\"",
                    would(write, "emptied", "empty"),
                    v["page"],
                    v["name"].as_str().unwrap_or("")
                );
                print_panel(v);
            });
        }
        CustomCmd::Time {
            page,
            seconds,
            once,
            sound,
            show_time,
            write,
        } => {
            custom::page_index(*page)?;
            let secs = if *once { 0 } else { seconds.unwrap_or(0) };
            if !*once && seconds.is_none() {
                return Err(CliError::Usage("give --seconds N or --once".into()));
            }
            gate(write, format!("Change how custom page {page} plays?"))?;
            let (app, session, device, pages) = open(Some(*page))?;
            let p = custom::find(&pages, *page)?.clone();
            let before = custom::timing(&send(
                &session,
                device,
                "Channel/GetCustomGalleryTime",
                custom::time_request(&p),
            )?)?;
            if custom::blind_time(&p, &before) && (sound.is_none() || show_time.is_none()) {
                return Err(CliError::Usage(
                    "page 1's settings read back all zero, as Divoom has answered while they were set, \
                     so they are not kept from that read: give --sound and --show-time"
                        .into(),
                ));
            }
            let after = custom::Timing {
                seconds: secs,
                sound: sound.as_deref().map_or(before.sound, |s| s == "on"),
                show_time: show_time.as_deref().map_or(before.show_time, |s| s == "on"),
            };
            let mut panel = Value::Null;
            if !write.dry_run {
                let (done, watched) = page_write(&app, || {
                    send(
                        &session,
                        device,
                        "Channel/SetCustomGalleryTime",
                        custom::time_body(&p, &after),
                    )
                });
                panel = watched;
                done?;
            }
            let v = json!({
                "schema": "pixoo-custom-change/v1",
                "action": "time",
                "page": p.page,
                "face_id": p.face_id,
                "name": p.name,
                "dry_run": write.dry_run,
                "timing_before": before,
                "timing": after,
                "panel": panel,
            });
            emit(json_mode, &v, |v| {
                println!(
                    "page {} \"{}\": {} {}",
                    v["page"],
                    v["name"].as_str().unwrap_or(""),
                    if write.dry_run { "would play" } else { "plays" },
                    timing_text(&v["timing"])
                );
                if secs != 0 && !custom::app_offers(secs) {
                    eprintln!("note: the app offers 3, 5, 10, 15, 30 and 60 seconds; it may show {secs} as one of those");
                }
                print_panel(v);
            });
        }
        CustomCmd::Play { page, write } => {
            custom::page_index(*page)?;
            gate(write, format!("Show custom page {page} on your panel?"))?;
            let (app, session, device, pages) = open(Some(*page))?;
            let p = custom::find(&pages, *page)?.clone();
            let face = u32::try_from(p.face_id).map_err(|_| {
                CliError::Upstream(format!("face id {} is out of range", p.face_id))
            })?;
            let mut v = json!({
                "schema": "pixoo-custom-play/v1",
                "page": p.page,
                "face_id": p.face_id,
                "name": p.name,
                "dry_run": write.dry_run,
            });
            if write.dry_run {
                // The route the send would take: the panel is asked over
                // this network for its channel, which changes nothing. A
                // check that fails otherwise leaves the route null, and
                // the dry run still previews.
                let (route, why) = device::would_route(app.device().and_then(|d| d.index()));
                v["route"] = json!(route);
                if let Some(e) = why {
                    v["lan_error"] = json!(e.message());
                }
            } else {
                // As `pixoo --profile <NAME> clock <face id>` does, which showed a page on
                // 2026-12-10.
                show_face(&app, face, "custom", || Ok((session, device)))?
                    .report(&mut v, Some(face));
            }
            emit(json_mode, &v, |v| {
                println!(
                    "{} page {} \"{}\" (face {}), {}",
                    would(write, "showing", "show"),
                    v["page"],
                    v["name"].as_str().unwrap_or(""),
                    v["face_id"],
                    route_text(v)
                );
                if let Some(c) = v["channel"].as_str().filter(|c| *c != "custom") {
                    eprintln!("note: the panel reports the {c} channel");
                }
                print_lan_error(v, cli.common.quiet);
            });
        }
        CustomCmd::Sync { file, force, .. } => {
            let text = std::fs::read_to_string(file)
                .map_err(|e| CliError::Usage(format!("cannot read {}: {e}", file.display())))?;
            let spec = pl::parse_file(&text)?;
            let (app, session, device, pages) = open(None)?;
            let posts = if spec.custom_pages.iter().any(|p| pl::has_titles(&p.items)) {
                my_posts(&session)?
            } else {
                Vec::new()
            };
            let mut plans = Vec::new();
            let mut work = Vec::new();
            for (i, s) in spec.custom_pages.iter().enumerate() {
                let at = format!("custom_pages[{i}] (page {})", s.page);
                let p = custom::find(&pages, s.page)
                    .map_err(|e| CliError::NotFound(format!("{at}: {}", e.message())))?
                    .clone();
                let mut ids = pl::resolve(&s.items, &posts, &at)?;
                if s.pingpong {
                    ids = custom::pingpong(&ids);
                }
                let sources: Vec<pl::Source> =
                    ids.iter().map(|g| pl::Source::Gallery(*g)).collect();
                let pics = pictures(&session, &sources)?;
                let have = custom::slots(&send(
                    &session,
                    device,
                    "Channel/GetCustomList",
                    custom::list_request(&p),
                )?)?;
                let now = custom::timing(&send(
                    &session,
                    device,
                    "Channel/GetCustomGalleryTime",
                    custom::time_request(&p),
                )?)?;
                let want: Vec<(i64, String)> = ids
                    .iter()
                    .zip(&pics)
                    .map(|(g, pic)| (*g, pic.file_id.clone()))
                    .collect();
                let asks = custom::PageWant {
                    seconds: s.seconds,
                    sound: s.sound,
                    show_time: s.show_time,
                    name: s.name.clone(),
                };
                plans.push(custom::plan_page(&p, &have, &now, &want, &asks));
                work.push((p, pics));
            }
            let changes: usize = plans.iter().map(|p| p.steps.len()).sum();
            let mut v = json!({
                "schema": "pixoo-custom-sync/v1",
                "file": file.display().to_string(),
                "dry_run": !force,
                "changes": changes,
                "applied": 0,
                "pages": plans,
            });
            if !*force {
                emit(json_mode, &v, print_custom_plan);
                return Ok(());
            }
            if !json_mode && !cli.common.quiet {
                let mut preview = v.clone();
                preview["dry_run"] = json!(true);
                print_custom_plan(&preview);
                println!("making the changes…");
            }
            let mut applied = 0;
            let apply = || -> Result<(), CliError> {
                for (plan, (p, pics)) in plans.iter().zip(&work) {
                    let mut next = 0;
                    for step in &plan.steps {
                        match step {
                            custom::PageStep::Clear => {
                                send(
                                    &session,
                                    device,
                                    "Channel/CleanCustom",
                                    custom::clean_body(p),
                                )?;
                            }
                            custom::PageStep::Append { .. } => {
                                custom::custom_id(&send(
                                    &session,
                                    device,
                                    "Channel/SetCustom",
                                    custom::set_body(p, 0, &pics[next]),
                                )?)?;
                                next += 1;
                            }
                            custom::PageStep::Time {
                                seconds,
                                sound,
                                show_time,
                            } => {
                                let t = custom::Timing {
                                    seconds: *seconds,
                                    sound: *sound,
                                    show_time: *show_time,
                                };
                                send(
                                    &session,
                                    device,
                                    "Channel/SetCustomGalleryTime",
                                    custom::time_body(p, &t),
                                )?;
                            }
                        }
                        applied += 1;
                    }
                }
                Ok(())
            };
            let outcome = if changes > 0 {
                let (outcome, watched) = page_write(&app, apply);
                v["panel"] = watched;
                outcome
            } else {
                Ok(())
            };
            v["applied"] = json!(applied);
            if changes > 0 {
                v["storage_full"] = json!(storage_full(&session, device));
            }
            if let Err(e) = outcome {
                v["error"] = json!(e.message());
                emit(json_mode, &v, print_custom_plan);
                exit_after_document(&e);
            }
            emit(json_mode, &v, |v| {
                println!("made {} change(s)", v["applied"]);
                if v["panel"].is_object() {
                    print_panel(v);
                }
            });
        }
    }
    Ok(())
}

fn auth_cmd(cli: &Cli, cmd: &AuthCmd) -> Result<(), CliError> {
    let store = crate::secrets::store();
    // Every `auth` command but `set-credential` (the machine's GIPHY key)
    // names its profile, before the keychain is read.
    let acct = || account(cli);
    match cmd {
        AuthCmd::Key(args) => {
            // The adopted session's own keychain item, or the vault's key
            // for a profile signed in since.
            let acct = acct()?;
            let check = match acct.keychain_item() {
                Some(item) => {
                    let keys: std::sync::Arc<dyn pk_cli_auth::vault::KeyStore> =
                        std::sync::Arc::new(store);
                    pk_cli_auth::key::check_item(&keys, item, args, |_| Ok(()))?
                }
                None => crate::account::vault()?.check_key(args)?,
            };
            let code = check.emit(cli.common.json);
            if code != 0 {
                // The report is the one document; an error would be another.
                std::process::exit(code);
            }
            Ok(())
        }
        AuthCmd::Status => {
            let from_env =
                std::env::var(crate::secrets::GIPHY_ENV).is_ok_and(|v| !v.trim().is_empty());
            let read = (!from_env).then(|| {
                store
                    .get(crate::secrets::GIPHY_ACCOUNT)
                    .map(|v| v.is_some())
                    .map_err(|e| e.message().to_string())
            });
            let mut s = AuthStatus::not_required();
            s.credential_in_keychain = read.as_ref().and_then(|r| r.as_ref().ok().copied());
            let acct = acct()?;
            let (account, account_error) = match acct.session() {
                Ok(s) => (s.map(|s| s.email), None),
                Err(e) => (None, Some(e.message().to_string())),
            };
            let mut v = s.to_json();
            v["profile"] = json!(acct.called().as_str());
            v["divoom_account"] = json!(account);
            if let Some(e) = account_error {
                v["divoom_account_error"] = json!(e);
            }
            let (state, error) = giphy_key_state(read);
            v["giphy_key"] = json!(state);
            if let Some(e) = error {
                v["giphy_key_error"] = json!(e);
            }
            emit(cli.common.json, &v, |v| {
                println!("the panel needs no sign-in");
                println!(
                    "Divoom account (profile {}): {}",
                    v["profile"].as_str().unwrap_or(""),
                    v["divoom_account"].as_str().unwrap_or(
                        if v["divoom_account_error"].is_string() {
                            "unreadable"
                        } else {
                            "not signed in"
                        }
                    )
                );
                if let Some(e) = v["divoom_account_error"].as_str() {
                    eprintln!("the Divoom session could not be read: {e}");
                }
                println!(
                    "GIPHY key (music GIFs): {}",
                    v["giphy_key"].as_str().unwrap_or("none")
                );
                if let Some(e) = v["giphy_key_error"].as_str() {
                    eprintln!("the keychain could not be read: {e}");
                }
            });
            Ok(())
        }
        AuthCmd::Login(a) => {
            let account = a.account.trim();
            if account.is_empty() {
                return Err(CliError::Usage("--account is empty".into()));
            }
            let password = a.password.read(Some("Divoom password"))?;
            if password.expose().is_empty() {
                return Err(CliError::Usage("the password is empty".into()));
            }
            let session = crate::gallery::login(account, &password, &divoom_time_zone())?;
            let acct = acct()?;
            let config = crate::config::store(cli.config.as_ref());
            let default = crate::account::other_config(cli.config.as_ref())?;
            let claimed = acct.sign_in(&Stores::real()?, &config, default.as_ref(), &session)?;
            // Not behind --quiet: posts may now go up as another account than
            // the one they were queued for, and nothing else says so there.
            if claimed > 0 {
                eprintln!(
                    "warning: {claimed} post(s) queued under profile {} did not say which Divoom \
                     account they are for; they now go up as the one just signed in \
                     (`pixoo publish-queue list` shows them, `pixoo publish-queue remove <id>` \
                     drops one)",
                    acct.called()
                );
            }
            let mut v = pk_cli_auth::AuthLogin::stored(true).to_json();
            v["queued_posts_claimed"] = json!(claimed);
            v["profile"] = json!(acct.called().as_str());
            v["divoom_account"] = json!(session.email);
            emit(cli.common.json, &v, |v| {
                eprintln!(
                    "profile {} signed in to Divoom as {}",
                    v["profile"].as_str().unwrap_or(""),
                    v["divoom_account"].as_str().unwrap_or("")
                )
            });
            Ok(())
        }
        AuthCmd::SetCredential(a) => {
            let secret = a.source.read(None)?;
            if secret.expose().trim().is_empty() {
                return Err(CliError::Usage("the key is empty".into()));
            }
            if !a.overwrite && store.get(crate::secrets::GIPHY_ACCOUNT)?.is_some() {
                return Err(CliError::Usage(
                    "a GIPHY key is already stored; pass --overwrite to replace it".into(),
                ));
            }
            store.set(crate::secrets::GIPHY_ACCOUNT, &secret)?;
            emit(
                cli.common.json,
                &pk_cli_auth::AuthLogin::stored(false).to_json(),
                |_| eprintln!("GIPHY key stored in the keychain"),
            );
            Ok(())
        }
        AuthCmd::Logout(a) => {
            // Every deletion runs; failures are reported after the rest.
            let acct = acct()?;
            crate::account::refuse_shared_sign_in(
                crate::account::other_config(cli.config.as_ref())?.as_ref(),
                "auth logout",
                &acct,
                &store,
                &crate::account::vault()?,
            )?;
            // The profile's queued posts stay this account's, whoever signs
            // in next.
            let dir = crate::config::state_dir(&crate::config::store(cli.config.as_ref()))?;
            let mine = |j: &crate::publishing::Job| acct.owns_job(j);
            if let Some(s) = acct.session_quiet() {
                let bound = crate::publishing::bind(&dir, s.user_id, mine);
                // A queue that cannot be read keeps nobody signed in. The
                // next sign-in says which posts it claims.
                if let Err(e) = bound.map_err(|e| e.message().to_string()) {
                    if !cli.common.quiet {
                        eprintln!("warning: the publish queue was not updated: {e}");
                    }
                }
            }
            let session = acct.delete_session();
            let giphy = if a.forget {
                store.delete(crate::secrets::GIPHY_ACCOUNT)
            } else {
                Ok(false)
            };
            // Nothing records whether `mcp --new-token` ran, so --forget always tries.
            let token = a
                .forget
                .then(|| store.delete(pk_cli_mcp::HTTP_TOKEN_ACCOUNT));
            // The vault's key goes only with its last entry, whoever's that
            // is: one no profile names still needs the key.
            let vault = a
                .forget
                .then(|| crate::account::vault().and_then(|v| Ok((v.clear_if_empty()?, v))));
            let (failure, token_answer) =
                logout_outcome(&session, &giphy, token.as_ref(), vault.as_ref());
            let note = || {
                if let Some(removed) = token_answer.filter(|_| !cli.common.quiet) {
                    eprintln!("{}", pk_cli_mcp::forget_note(BIN, removed));
                }
            };
            if let Some(failure) = failure {
                note();
                return Err(CliError::Keychain(failure));
            }
            let (signed_out, removed) = (session?, giphy?);
            let token_removed = token.map(|t| t.unwrap_or(false));
            let vault = vault.and_then(Result::ok);
            emit(
                cli.common.json,
                &json!({
                    "schema": "auth-logout/v1",
                    "signed_out": signed_out,
                    "credential_removed": removed,
                    "mcp_token_removed": token_removed,
                    "vault_empty": vault.as_ref().map(|(empty, _)| empty),
                }),
                |_| {
                    eprintln!(
                        "{}",
                        if signed_out {
                            "signed out of Divoom"
                        } else {
                            "not signed in to Divoom"
                        }
                    );
                    if a.forget {
                        eprintln!(
                            "GIPHY key {}",
                            if removed { "deleted" } else { "was not stored" }
                        );
                        if let Some((false, v)) = &vault {
                            eprintln!(
                                "the vault's key stays: sign-ins are still stored in {}",
                                v.dir().display()
                            );
                        }
                    } else {
                        eprintln!(
                            "`--forget` also deletes the stored GIPHY key, the token of \
                             `pixoo mcp --http`, and the vault's key once no sign-in is left in it"
                        );
                    }
                },
            );
            note();
            Ok(())
        }
    }
}

/// What `auth logout` reports, given each deletion's result (`token` is
/// `None` without `--forget`): the failures, if any, as one message, and
/// whether the token's delete answered and found an item. The forget note is
/// owed whenever it answered, even when another step failed, since a rerun
/// finds no item and could not say so again.
fn logout_outcome(
    session: &Result<bool, CliError>,
    giphy: &Result<bool, CliError>,
    token: Option<&Result<bool, CliError>>,
    vault: Option<&Result<(bool, pk_cli_auth::vault::Vault), CliError>>,
) -> (Option<String>, Option<bool>) {
    let failed: Vec<String> = [
        ("the Divoom session", session.as_ref().err()),
        ("the GIPHY key", giphy.as_ref().err()),
        (
            "the connector token of `pixoo mcp --http`",
            token.and_then(|t| t.as_ref().err()),
        ),
        ("the vault's key", vault.and_then(|v| v.as_ref().err())),
    ]
    .into_iter()
    .filter_map(|(what, e)| e.map(|e| format!("{what} ({})", e.message())))
    .collect();
    let failure = (!failed.is_empty()).then(|| {
        format!(
            "could not remove {}, if stored; the rest was removed",
            failed.join("; ")
        )
    });
    (failure, token.and_then(|t| t.as_ref().ok().copied()))
}

#[cfg(test)]
mod tests {
    use super::*;

    /// What `pixoo --profile <NAME> community ARGS…` parses to.
    fn community(args: &[&str]) -> Result<CommunityCmd, clap::Error> {
        let cli = Cli::try_parse_from(["pixoo", "community"].iter().chain(args))?;
        match cli.command {
            Command::Community(c) => Ok(c),
            other => panic!("{other:?}"),
        }
    }

    /// A refused art upload whose post is not found keeps the exit code and
    /// reason the scheduler reads, and says how far the look went.
    #[test]
    fn a_refused_art_upload_that_is_not_found_is_still_already_posted() {
        let refused = || {
            CliError::Upstream("the gallery has these pixels".into())
                .because(crate::gallery::ALREADY_POSTED)
        };
        let missing =
            |read, cut| refused_and_not_found(refused(), "rice-terraces", &not_among(read, cut));
        let e = missing(1000, true);
        assert_eq!(e.exit_code(), 5);
        assert_eq!(e.reason(), Some(crate::gallery::ALREADY_POSTED));
        assert!(e.message().contains("1000 newest uploads"), "{e}");
        let remedy = e.remedy().unwrap();
        assert!(remedy.contains("rice-terraces --part face") && remedy.contains("privately"));
        assert!(e.message().contains("no public post"), "{e}");
        let e = missing(12, false);
        assert!(e.message().contains("account's 12 uploads"), "{e}");
        // A post that cannot be told would stop every run, so it is final too.
        let unclear = crate::published_designs::Unclear { gallery_id: 7 }.to_string();
        let e = refused_and_not_found(refused(), "rice-terraces", &unclear);
        assert_eq!(e.reason(), Some(crate::gallery::ALREADY_POSTED));
        assert!(e.message().contains("post 7"), "{e}");
        assert!(e.remedy().unwrap().contains("--part face"));
    }

    /// A look that could not be made is the error it is, so that a scheduler tries
    /// again, and it says what it was for.
    #[test]
    fn a_look_that_could_not_be_made_keeps_its_own_reason() {
        let errors = [
            CliError::Upstream("offline".into()),
            CliError::Upstream("too often".into())
                .because(crate::gallery::RATE_LIMITED)
                .with_remedy("wait"),
            CliError::Auth("expired".into()).with_remedy("sign in"),
        ];
        for e in errors {
            let said = look_failed(e.clone(), "rice-terraces");
            assert_eq!(
                (said.exit_code(), said.reason(), said.remedy()),
                (e.exit_code(), e.reason(), e.remedy())
            );
            assert!(said.message().starts_with(e.message()));
            assert!(
                said.message().contains("rice-terraces --part face"),
                "{said}"
            );
        }
    }

    /// A run that has posted reports it, whatever the config has become.
    #[test]
    fn a_finished_run_names_profiles_by_the_config_it_can_read() {
        let path = std::env::temp_dir()
            .join(format!("pixoo-config-now-{}", std::process::id()))
            .join("config.json");
        let store = crate::config::store(Some(&path));
        let with = |name: &str| {
            let mut cfg = crate::config::Config::default();
            cfg.profiles
                .add(pk_cli_config::profile::ProfileName::parse(name).unwrap());
            cfg
        };
        let names = |before| -> Vec<String> {
            let cfg = config_now(&store, before);
            cfg.profiles.names().map(|n| n.to_string()).collect()
        };
        std::fs::create_dir_all(path.parent().unwrap()).unwrap();
        std::fs::write(&path, serde_json::to_string(&with("family")).unwrap()).unwrap();
        assert_eq!(names(with("home")), ["family"]);
        std::fs::write(&path, "{nope").unwrap();
        assert_eq!(names(with("home")), ["home"]);
        std::fs::remove_dir_all(path.parent().unwrap()).unwrap();
    }

    #[test]
    fn the_older_community_commands_parse_as_before() {
        // pixoo-studio's watcher and scripts run these spellings.
        assert!(matches!(
            community(&["comments", "900001"]).unwrap(),
            CommunityCmd::Comments {
                cmd: None,
                gallery_id: Some(900001)
            }
        ));
        assert!(matches!(
            community(&["posts"]).unwrap(),
            CommunityCmd::Posts {
                cmd: None,
                sort: crate::community::PostOrder::Newest,
                public: false
            }
        ));
        assert!(matches!(
            community(&["unanswered"]).unwrap(),
            CommunityCmd::Unanswered
        ));
        assert!(matches!(
            community(&["reply", "7", "5", "Thanks!", "--like"]).unwrap(),
            CommunityCmd::Reply {
                gallery_id: 7,
                comment_id: 5,
                like: true,
                ..
            }
        ));
        assert!(matches!(
            community(&["like", "7", "5"]).unwrap(),
            CommunityCmd::Like {
                gallery_id: 7,
                comment_id: 5,
                undo: false,
                force: false,
                dry_run: false
            }
        ));
        assert!(matches!(
            community(&["like", "7", "5", "--undo"]).unwrap(),
            CommunityCmd::Like { undo: true, .. }
        ));
        assert!(community(&["comments"]).is_err(), "no id and no subcommand");
    }

    #[test]
    fn the_social_profile_commands_parse_to_their_subcommands() {
        assert!(matches!(
            community(&["comments", "list", "900001"]).unwrap(),
            CommunityCmd::Comments { cmd: Some(CommentsCmd::List { post_id }), gallery_id: None } if post_id == "900001"
        ));
        assert!(matches!(
            community(&["comments", "ls", "900001"]).unwrap(),
            CommunityCmd::Comments {
                cmd: Some(CommentsCmd::List { .. }),
                ..
            }
        ));
        assert!(matches!(
            community(&["comments", "unanswered"]).unwrap(),
            CommunityCmd::Comments {
                cmd: Some(CommentsCmd::Unanswered),
                ..
            }
        ));
        assert!(matches!(
            community(&["posts", "list", "--limit", "5"]).unwrap(),
            CommunityCmd::Posts { cmd: Some(PostsCmd::List(r)), .. } if r.limit == Some(5)
        ));
        assert!(matches!(
            community(&["posts", "get", "900001"]).unwrap(),
            CommunityCmd::Posts { cmd: Some(PostsCmd::Get { id }), .. } if id == "900001"
        ));
        assert!(matches!(
            community(&["accounts", "list"]).unwrap(),
            CommunityCmd::Accounts(AccountsCmd::List)
        ));
        // A subcommand and a gallery id together are refused.
        assert!(community(&["comments", "900001", "list", "900001"]).is_err());
    }

    #[test]
    fn the_follow_messages_bio_and_posts_options_parse() {
        use crate::community::PostOrder;
        assert!(matches!(
            community(&["posts", "--sort", "views", "--public"]).unwrap(),
            CommunityCmd::Posts {
                cmd: None,
                sort: PostOrder::Views,
                public: true
            }
        ));
        for (word, order) in [
            ("newest", PostOrder::Newest),
            ("likes", PostOrder::Likes),
            ("comments", PostOrder::Comments),
        ] {
            assert!(matches!(
                community(&["posts", "--sort", word]).unwrap(),
                CommunityCmd::Posts { sort, .. } if sort == order
            ));
        }
        assert!(community(&["posts", "--sort", "shares"]).is_err());
        // The options belong to `posts` itself, not its social/v1 subcommands.
        assert!(community(&["posts", "--public", "list"]).is_err());
        assert!(community(&["posts", "list", "--sort", "views"]).is_err());
        assert!(matches!(
            community(&["follow", "100000015"]).unwrap(),
            CommunityCmd::Follow {
                user_id: 100000015,
                undo: false,
                force: false,
                dry_run: false
            }
        ));
        assert!(matches!(
            community(&["follow", "100000015", "--undo", "--dry-run"]).unwrap(),
            CommunityCmd::Follow {
                undo: true,
                dry_run: true,
                ..
            }
        ));
        assert!(matches!(
            community(&["following"]).unwrap(),
            CommunityCmd::Following
        ));
        assert!(matches!(
            community(&["messages"]).unwrap(),
            CommunityCmd::Messages { limit: 20 }
        ));
        assert!(community(&["messages", "--limit", "0"]).is_err());
        assert!(matches!(
            community(&["bio"]).unwrap(),
            CommunityCmd::Bio { cmd: None }
        ));
        assert!(matches!(
            community(&["rewards"]).unwrap(),
            CommunityCmd::Rewards { shop: false }
        ));
        assert!(matches!(
            community(&["rewards", "--shop"]).unwrap(),
            CommunityCmd::Rewards { shop: true }
        ));
        assert!(matches!(
            community(&["contest"]).unwrap(),
            CommunityCmd::Contest
        ));
        assert!(community(&["contest", "--shop"]).is_err());
        assert!(matches!(
            community(&["bio", "set", "Pixel art clocks", "--allow-digits"]).unwrap(),
            CommunityCmd::Bio {
                cmd: Some(BioCmd::Set {
                    allow_digits: true,
                    ..
                })
            }
        ));
    }

    #[test]
    fn a_comment_reply_takes_either_form() {
        let target = |args: &[&str]| match community(args).unwrap() {
            CommunityCmd::Comments {
                cmd: Some(CommentsCmd::Reply(a)),
                ..
            } => a.target().map(|(g, c, t)| (g, c, t.to_string())),
            other => panic!("{other:?}"),
        };
        let want = (7, 5, "Thanks!".to_string());
        assert_eq!(
            target(&["comments", "reply", "7", "5", "Thanks!"]).unwrap(),
            want
        );
        assert_eq!(
            target(&["comments", "reply", "5", "Thanks!", "--post", "7"]).unwrap(),
            want
        );
        for args in [
            &["comments", "reply", "7", "5", "Thanks!", "--post", "7"][..],
            &["comments", "reply", "5", "Thanks!"],
            &["comments", "reply", "0", "5", "Thanks!"],
            &["comments", "reply", "7", "x", "Thanks!"],
            &["comments", "reply", "5", "Thanks!", "--post", "0"],
        ] {
            assert_eq!(target(args).unwrap_err().exit_code(), 2, "{args:?}");
        }
        // One word, or four, is clap's to refuse.
        assert!(community(&["comments", "reply", "7"]).is_err());
        assert!(community(&["comments", "reply", "7", "5", "a", "b"]).is_err());
    }

    #[test]
    fn a_missing_count_reads_as_a_dash() {
        assert_eq!(shown(&serde_json::json!(12)), "12");
        assert_eq!(shown(&serde_json::json!(0)), "0");
        assert_eq!(shown(&Value::Null), "-");
    }

    #[test]
    fn preview_at_reads_a_time_today_or_a_date_and_time() {
        let tz = jiff::tz::TimeZone::get("America/New_York").unwrap();
        let now = jiff::civil::date(2026, 12, 9)
            .at(15, 0, 0, 0)
            .to_zoned(tz.clone())
            .unwrap();
        let at = |s: &str| preview_time_from(s, &now).map(|z| z.datetime().to_string());
        assert_eq!(at("10:08").unwrap(), "2026-12-09T10:08:00");
        assert_eq!(at("2026-07-04T21:30").unwrap(), "2026-07-04T21:30:00");
        // 02:30 on the day the clocks go forward does not exist: it is 03:30.
        assert_eq!(at("2026-03-08T02:30").unwrap(), "2026-03-08T03:30:00");
        for bad in ["99:99", "10h08", "", "2026-13-01T10:00", "tomorrow"] {
            match preview_time_from(bad, &now) {
                Err(CliError::Usage(m)) => assert!(m.contains("HH:MM"), "{bad}: {m}"),
                other => panic!("{bad}: {other:?}"),
            }
        }
    }

    /// The run is named only for the posts it would take.
    #[test]
    fn the_note_on_another_profiles_posts_goes_by_their_state() {
        use crate::publishing::Left;
        let home = |removed| Shown {
            name: "home".into(),
            removed,
        };
        let run = "`pixoo --profile home publish-queue run` posts 2";
        let retry = "publish-queue retry <id>";
        let n = left_note(&home(false), Left { goes: 2, look: 0 }, 0);
        assert!(n.contains("note: 2 job(s)") && n.contains(run), "{n}");
        assert!(!n.contains(retry) && !n.contains("before profiles"), "{n}");
        let n = left_note(&home(false), Left { goes: 0, look: 3 }, 1);
        assert!(n.contains("3 failed or may") && n.contains(retry), "{n}");
        assert!(n.contains("publish-queue list"), "{n}");
        assert!(n.contains("(1 queued before profiles)"), "{n}");
        assert!(!n.contains("publish-queue run"), "{n}");
        let n = left_note(&home(true), Left { goes: 2, look: 1 }, 0);
        assert!(
            n.contains("note: 3 job(s)") && n.contains("--config"),
            "{n}"
        );
        assert!(n.contains("publish-queue remove <id>"), "{n}");
        // Nothing here can post them, so no command is named that would not.
        assert!(!n.contains(run) && !n.contains("profiles add"), "{n}");
    }

    #[test]
    fn logout_reports_every_failure_and_owes_the_note_when_the_token_answered() {
        let ok = |b: bool| -> Result<bool, CliError> { Ok(b) };
        let bad = || -> Result<bool, CliError> { Err(CliError::Keychain("denied".into())) };
        // Without --forget nothing is owed.
        assert_eq!(
            logout_outcome(&ok(true), &ok(false), None, None),
            (None, None)
        );
        // --forget, all answered.
        assert_eq!(
            logout_outcome(&ok(false), &ok(true), Some(&ok(true)), None),
            (None, Some(true))
        );
        // The session failed, the token answered: the note is still owed.
        let (failure, note) = logout_outcome(&bad(), &ok(false), Some(&ok(false)), None);
        let failure = failure.unwrap();
        assert!(failure.contains("the Divoom session (denied)"), "{failure}");
        assert!(
            !failure.contains("GIPHY") && !failure.contains("connector"),
            "{failure}"
        );
        assert_eq!(note, Some(false));
        // The token failed: no note, and the error says so.
        let (failure, note) = logout_outcome(&ok(true), &ok(true), Some(&bad()), None);
        assert!(failure.unwrap().contains("the connector token"));
        assert_eq!(note, None);
        // Several failures are all named.
        let vault = Err(CliError::Keychain("denied".into()));
        let (failure, _) = logout_outcome(&bad(), &bad(), Some(&ok(true)), Some(&vault));
        let failure = failure.unwrap();
        assert!(
            failure.contains("Divoom session")
                && failure.contains("GIPHY key")
                && failure.contains("the vault's key"),
            "{failure}"
        );
    }

    #[test]
    fn the_text_sent_again_comes_from_the_last_scene_shown() {
        let dir = std::env::temp_dir().join(format!("pixoo-resend-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let cfg = dir.join("config.json");
        std::fs::write(&cfg, "{}").unwrap();
        let app = App::load(Some(&cfg), None, false).unwrap();
        let scene = |json: &str| What::Scene {
            scene: crate::render::scene::Scene::parse(serde_json::from_str(json).unwrap()).unwrap(),
            base_dir: dir.display().to_string(),
            vars: Default::default(),
        };

        assert!(shown_panel_text(&app, None).unwrap().is_none());
        let card = What::Text {
            text: "hi".into(),
            color: None,
            background: None,
            font: None,
            scale: None,
        };
        assert!(shown_panel_text(&app, Some(card)).unwrap().is_none());
        assert!(shown_panel_text(&app, Some(scene(r#"{"layers": []}"#)))
            .unwrap()
            .is_none());
        let clock = scene(r#"{"layers": [], "device_text": [{"kind": "clock", "x": 0, "y": 6}]}"#);
        assert_eq!(
            shown_panel_text(&app, Some(clock)).unwrap().unwrap().len(),
            1
        );
        let broken = scene(r#"{"layers": [{"type": "image", "src": "missing.png"}]}"#);
        assert!(shown_panel_text(&app, Some(broken)).is_err());
        std::fs::remove_dir_all(&dir).unwrap();
    }

    #[test]
    fn giphy_key_state_covers_every_source() {
        assert_eq!(giphy_key_state(None), ("env", None));
        assert_eq!(giphy_key_state(Some(Ok(true))), ("keychain", None));
        assert_eq!(giphy_key_state(Some(Ok(false))), ("none", None));
        assert_eq!(
            giphy_key_state(Some(Err("no service".into()))),
            ("unavailable", Some("no service".into()))
        );
    }
}
