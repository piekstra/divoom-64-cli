//! The scene designer: a JSON description (`pixoo-scene/v1`) of layers —
//! pictures, animations, text, effects, shapes, patterns and hand-drawn
//! sprites — rendered locally into a looping animation for the panel.

use std::collections::{BTreeMap, HashMap};
use std::path::{Path, PathBuf};

use image::{RgbImage, RgbaImage};
use jiff::Zoned;
use pk_cli_core::CliError;
use serde::{Deserialize, Serialize};
use serde_json::Value;

use super::canvas::{Blend, Canvas};
use super::color::{self, Rgb};
use super::effects::{self, EffectKind, EffectParams, Region};
use super::font::{self, Align, Font, TextStyle};
use super::media::{self, LoadOpts};
use super::pixelate::{self, PixelOpts};
use super::{MAX_FRAMES, SIZE};

pub const SCHEMA: &str = "pixoo-scene/v1";

#[derive(Debug, Clone, Default, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(deny_unknown_fields)]
pub struct Scene {
    /// Always "pixoo-scene/v1".
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub schema: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub name: Option<String>,
    /// A colour ("#102030"), or {"gradient": [top, bottom]}.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub background: Option<Background>,
    /// Frames in the loop (1-60). Default: 16 when anything moves, else 1. Each costs ~1.4 s to upload.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub frames: Option<u32>,
    /// Milliseconds per frame (default 100).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub speed_ms: Option<u32>,
    /// Drawn bottom to top, in order.
    #[serde(default)]
    pub layers: Vec<Layer>,
    /// Optional whole-scene colour pass, e.g. {"palette": "cozy"} or {"colors": 32}.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub finish: Option<PixelOpts>,
    /// Text the panel itself renders and keeps live (clock, date, weather)
    /// with no computer running. Uses the device's own fonts.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub device_text: Vec<DeviceText>,
    /// Layers drawn on top only while music plays on this Mac (a music feed
    /// in `ambient` mode, or `--music`), e.g. notes dancing beside the clock.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub music_layers: Vec<Layer>,
}

#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(untagged)]
pub enum Background {
    Color(String),
    Gradient { gradient: [String; 2] },
}

#[derive(Debug, Clone, Default, Serialize, Deserialize, schemars::JsonSchema)]
pub struct Common {
    #[serde(default)]
    pub x: i32,
    #[serde(default)]
    pub y: i32,
    /// Width; defaults to the rest of the panel.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub w: Option<u32>,
    /// Height; defaults to the rest of the panel.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub h: Option<u32>,
    /// 0..1 (default 1).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub opacity: Option<f32>,
    /// normal (default), add, multiply, screen.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub blend: Option<Blend>,
}

impl Common {
    fn size(&self) -> (u32, u32) {
        let w = self
            .w
            .unwrap_or_else(|| (SIZE as i32 - self.x).max(1) as u32);
        let h = self
            .h
            .unwrap_or_else(|| (SIZE as i32 - self.y).max(1) as u32);
        (w, h)
    }
    fn opacity(&self) -> f32 {
        self.opacity.unwrap_or(1.0).clamp(0.0, 1.0)
    }
    fn blend(&self) -> Blend {
        self.blend.unwrap_or_default()
    }
}

#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(tag = "type", rename_all = "snake_case")]
pub enum Layer {
    /// A picture, GIF or video clip (path, URL or data URI), pixelated into its box.
    Image {
        src: String,
        #[serde(flatten)]
        at: Common,
        #[serde(flatten)]
        pixel: PixelOpts,
        /// Playback rate of an animated source (default 1).
        #[serde(default, skip_serializing_if = "Option::is_none")]
        rate: Option<f32>,
        /// Video: seconds to skip at the start.
        #[serde(default, skip_serializing_if = "Option::is_none")]
        start: Option<f32>,
    },
    /// Text in the built-in fonts. Supports {time} {date} … placeholders.
    Text {
        text: String,
        #[serde(flatten)]
        at: Common,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        font: Option<Font>,
        /// Integer pixel scale (default 1).
        #[serde(default, skip_serializing_if = "Option::is_none")]
        scale: Option<u32>,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        color: Option<String>,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        outline: Option<String>,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        shadow: Option<String>,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        align: Option<Align>,
        /// Scroll right-to-left across the box over the loop.
        #[serde(default, skip_serializing_if = "Option::is_none")]
        scroll: Option<bool>,
        /// Wrap words to the box width.
        #[serde(default, skip_serializing_if = "Option::is_none")]
        wrap: Option<bool>,
    },
    /// An animated effect inside its box.
    Effect {
        effect: EffectKind,
        #[serde(flatten)]
        at: Common,
        #[serde(flatten)]
        params: EffectParams,
    },
    Rect {
        #[serde(flatten)]
        at: Common,
        color: String,
        /// Outline only when false (default true).
        #[serde(default, skip_serializing_if = "Option::is_none")]
        fill: Option<bool>,
    },
    Line {
        from: [i32; 2],
        to: [i32; 2],
        color: String,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        opacity: Option<f32>,
    },
    Circle {
        /// Centre x.
        x: i32,
        /// Centre y.
        y: i32,
        r: u32,
        color: String,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        fill: Option<bool>,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        opacity: Option<f32>,
    },
    /// A repeating texture in its box: bricks, planks, stripes, checker, dots.
    Pattern {
        pattern: PatternKind,
        #[serde(flatten)]
        at: Common,
        /// [main, accent] colours.
        colors: [String; 2],
        /// Cell size in pixels (default by pattern).
        #[serde(default, skip_serializing_if = "Option::is_none")]
        cell: Option<u32>,
    },
    /// Hand-drawn pixels: one string per row, one character per pixel,
    /// coloured by `legend`; '.' and ' ' are transparent.
    Sprite {
        x: i32,
        y: i32,
        rows: Vec<String>,
        legend: BTreeMap<String, String>,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        scale: Option<u32>,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        opacity: Option<f32>,
        /// Other drawings shown in turn, one per frame after `rows` (a walk cycle).
        #[serde(default, skip_serializing_if = "Vec::is_empty")]
        poses: Vec<Vec<String>>,
        /// Where the sprite ends up by the end of the loop, moving evenly from x,y.
        #[serde(default, skip_serializing_if = "Option::is_none")]
        to: Option<[i32; 2]>,
    },
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(rename_all = "snake_case")]
pub enum PatternKind {
    Bricks,
    Planks,
    Stripes,
    Checker,
    Dots,
}

/// Text the device draws and updates on its own.
#[derive(Debug, Clone, Serialize, Deserialize, schemars::JsonSchema)]
pub struct DeviceText {
    pub kind: DeviceTextKind,
    #[serde(default)]
    pub x: u32,
    #[serde(default)]
    pub y: u32,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub w: Option<u32>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub h: Option<u32>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub color: Option<String>,
    /// Device font id (default 2).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub font: Option<u32>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub align: Option<Align>,
    /// For kind "text": the words.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub text: Option<String>,
}

/// What the panel draws for each kind (checked on a Pixoo 64 with current
/// firmware; the panel uses its own 12/24-hour, language and unit settings).
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(rename_all = "snake_case")]
pub enum DeviceTextKind {
    /// 11:05
    Clock,
    /// 11:05:42
    ClockSeconds,
    /// 2026
    Year,
    /// 07 (day of month)
    Day,
    /// 12 (month number)
    Month,
    /// DEC
    MonthName,
    /// DEC-7
    MonthDay,
    /// 7-DEC-2026
    Date,
    /// MON
    Weekday,
    /// MONDAY
    WeekdayLong,
    /// Current temperature, e.g. 25C.
    Temperature,
    /// Today's high.
    High,
    /// Today's low.
    Low,
    /// Weather in words, e.g. Cloudy.
    Weather,
    /// Fixed words.
    Text,
}

impl DeviceTextKind {
    /// The panel's item-list `type` code.
    pub fn code(self) -> u32 {
        match self {
            Self::Clock => 5,
            Self::ClockSeconds => 6,
            Self::Year => 7,
            Self::Day => 8,
            Self::Month => 9,
            Self::MonthDay => 11,
            Self::Date => 12,
            Self::Weekday => 14,
            Self::WeekdayLong => 15,
            Self::MonthName => 16,
            Self::Temperature => 17,
            Self::High => 18,
            Self::Low => 19,
            Self::Weather => 20,
            Self::Text => 22,
        }
    }

    /// Roughly what the panel will draw, for previews.
    pub fn sample(self, now: &Zoned, text: Option<&str>) -> String {
        match self {
            Self::Clock => now.strftime("%H:%M").to_string(),
            Self::ClockSeconds => now.strftime("%H:%M:%S").to_string(),
            Self::Year => now.strftime("%Y").to_string(),
            Self::Day => now.strftime("%d").to_string(),
            Self::Month => now.strftime("%m").to_string(),
            Self::MonthName => now.strftime("%b").to_string().to_uppercase(),
            Self::MonthDay => now.strftime("%b-%-d").to_string().to_uppercase(),
            Self::Date => now.strftime("%-d-%b-%Y").to_string().to_uppercase(),
            Self::Weekday => now.strftime("%a").to_string().to_uppercase(),
            Self::WeekdayLong => now.strftime("%A").to_string().to_uppercase(),
            Self::Temperature => "21C".into(),
            Self::High => "24C".into(),
            Self::Low => "15C".into(),
            Self::Weather => "Sunny".into(),
            Self::Text => text.unwrap_or("").to_string(),
        }
    }
}

/// Device font ids that draw, and roughly how large. Other ids draw nothing.
pub const DEVICE_FONTS: &[(u32, &str)] = &[
    (2, "small, 5 px wide digits (default)"),
    (4, "small, thin"),
    (18, "small, compact"),
    (22, "large bold, ~11 px tall: clocks"),
    (32, "tall thin, ~10 px"),
    (52, "medium thin, ~9 px"),
];

/// The box height a device font needs: the panel draws nothing, or clips
/// the glyphs, in a shorter box.
pub fn device_font_height(font: u32) -> u32 {
    match font {
        22 => 14,
        32 => 12,
        52 => 11,
        _ => 9,
    }
}

/// Where the panel draws one piece of its own text, as previews and the
/// scene check approximate it.
pub struct Footprint {
    /// The pixels it lights, row-major, 64 by 64 (clipped to the panel).
    pub mask: Vec<bool>,
    /// Columns and rows it spans, not clipped: `left..right`, `top..bottom`.
    pub left: i32,
    pub right: i32,
    pub top: i32,
    pub bottom: i32,
    /// The words drawn.
    pub sample: String,
}

impl DeviceText {
    /// Where this text lands on the panel, roughly: the nearest local font,
    /// stretched to the height the panel draws.
    pub fn footprint(&self, now: &Zoned) -> Footprint {
        let s = self.kind.sample(now, self.text.as_deref());
        // The nearest local font, its glyph height, and the height the panel
        // draws, measured row by row in photographs of the panel: font 22 is
        // about 5 px wide and 11 tall, font 18 is 3 by 5. Both start at the
        // box top.
        let (font, src_h, out_h) = match self.font {
            Some(22) => (Font::Small, 7, 11),
            Some(18) => (Font::Tiny, 5, 5),
            _ => (Font::Small, 7, 7),
        };
        // A scene keeps x and y within 0-63 (`Scene::validate`).
        let (x, y) = (self.x.min(63), self.y.min(63));
        let w = self.w.unwrap_or(64 - x).min(SIZE as u32);
        let align = self.align.unwrap_or_default();
        let style = TextStyle {
            font,
            scale: 1,
            color: [255, 255, 255],
            alpha: 1.0,
            outline: None,
            shadow: None,
            align,
            blend: Blend::Normal,
        };
        // Lay the line out at its natural size, then stretch it to the
        // panel's height.
        let mut lines = Canvas::new(SIZE as u32, src_h, [0, 0, 0]);
        font::draw(&mut lines, &s, x as i32, 0, Some(w), &style);
        let lines = lines.to_rgb();
        let mut mask = vec![false; SIZE * SIZE];
        for ty in 0..out_h {
            let row = y + ty;
            if row >= SIZE as u32 {
                break;
            }
            let sy = ty * src_h / out_h;
            for col in 0..SIZE as u32 {
                if lines.get_pixel(col, sy)[0] > 127 {
                    mask[(row * SIZE as u32 + col) as usize] = true;
                }
            }
        }
        let (lx, lw) = font::lines_x(&s, font, 1, x as i32, Some(w), align)[0];
        Footprint {
            mask,
            left: lx,
            right: lx + lw,
            top: y as i32,
            bottom: (y + out_h) as i32,
            sample: s,
        }
    }
}

/// Draw panel-drawn text approximately onto rendered frames, for previews.
pub fn overlay_device_text(frames: &mut [RgbImage], items: &[DeviceText], now: &Zoned) {
    for item in items {
        let color = item
            .color
            .as_deref()
            .and_then(|c| color::parse(c).ok())
            .unwrap_or([255, 255, 255]);
        let fp = item.footprint(now);
        for f in frames.iter_mut() {
            for (i, lit) in fp.mask.iter().enumerate() {
                if *lit {
                    f.put_pixel((i % SIZE) as u32, (i / SIZE) as u32, image::Rgb(color));
                }
            }
        }
    }
}

pub struct Context {
    pub now: Zoned,
    /// Extra {name} values (from a feed or the music watcher).
    pub vars: HashMap<String, String>,
    /// Relative image paths resolve against this.
    pub base_dir: PathBuf,
}

impl Context {
    pub fn new(base_dir: impl Into<PathBuf>) -> Self {
        Self {
            now: Zoned::now(),
            vars: HashMap::new(),
            base_dir: base_dir.into(),
        }
    }
}

pub struct Rendered {
    pub frames: Vec<RgbImage>,
    pub delay_ms: u32,
    /// The scene shows the time and must be re-rendered every minute to stay right.
    pub live: bool,
    pub device_text: Vec<DeviceText>,
}

const TIME_KEYS: &[&str] = &[
    "time",
    "time12",
    "ampm",
    "hh",
    "mm",
    "h12",
    "date",
    "date_iso",
    "weekday",
    "weekday_long",
    "day",
    "month",
    "month_long",
    "month_num",
    "year",
];

fn time_vars(now: &Zoned) -> HashMap<&'static str, String> {
    let mut m = HashMap::new();
    let h12 = match now.hour() % 12 {
        0 => 12,
        h => h,
    };
    m.insert("time", format!("{:02}:{:02}", now.hour(), now.minute()));
    m.insert("time12", format!("{}:{:02}", h12, now.minute()));
    m.insert(
        "ampm",
        if now.hour() < 12 { "AM" } else { "PM" }.to_string(),
    );
    m.insert("hh", format!("{:02}", now.hour()));
    m.insert("h12", h12.to_string());
    m.insert("mm", format!("{:02}", now.minute()));
    m.insert("date", now.strftime("%b %-d").to_string());
    m.insert("date_iso", now.strftime("%Y-%m-%d").to_string());
    m.insert("weekday", now.strftime("%a").to_string());
    m.insert("weekday_long", now.strftime("%A").to_string());
    m.insert("day", now.day().to_string());
    m.insert("month", now.strftime("%b").to_string());
    m.insert("month_long", now.strftime("%B").to_string());
    m.insert("month_num", now.month().to_string());
    m.insert("year", now.year().to_string());
    m
}

/// Replace {name} placeholders: time values, then `vars`. Unknown names stay as written.
pub fn substitute(text: &str, ctx: &Context) -> String {
    let tv = time_vars(&ctx.now);
    let mut out = String::with_capacity(text.len());
    let mut rest = text;
    while let Some(open) = rest.find('{') {
        out.push_str(&rest[..open]);
        let after = &rest[open + 1..];
        match after.find('}') {
            Some(close) => {
                let key = &after[..close];
                if let Some(v) = tv.get(key) {
                    out.push_str(v);
                } else if let Some(v) = ctx.vars.get(key) {
                    out.push_str(v);
                } else if !key.is_empty()
                    && key
                        .chars()
                        .all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == '_')
                {
                    // A placeholder with no value (a feed that sent no `detail`)
                    // shows nothing rather than its own name.
                } else {
                    out.push('{');
                    out.push_str(key);
                    out.push('}');
                }
                rest = &after[close + 1..];
            }
            None => {
                out.push_str(&rest[open..]);
                rest = "";
            }
        }
    }
    out.push_str(rest);
    out
}

fn mentions_time(text: &str) -> bool {
    TIME_KEYS.iter().any(|k| text.contains(&format!("{{{k}}}")))
}

impl Scene {
    /// From a scene object, or a string holding one (as models often send it).
    pub fn parse(v: Value) -> Result<Self, CliError> {
        let v = match v {
            Value::String(s) => serde_json::from_str(&s)
                .map_err(|e| CliError::Usage(format!("scene is a string but not JSON: {e}")))?,
            v => v,
        };
        let scene: Scene = serde_json::from_value(v)
            .map_err(|e| CliError::Usage(format!("not a valid {SCHEMA} scene: {e}")))?;
        scene.validate()?;
        Ok(scene)
    }

    pub fn from_file(path: &Path) -> Result<Self, CliError> {
        let text = std::fs::read_to_string(path).map_err(|e| match e.kind() {
            std::io::ErrorKind::NotFound => {
                CliError::NotFound(format!("no such file: {}", path.display()))
            }
            _ => CliError::Other(format!("reading {}: {e}", path.display())),
        })?;
        let v: Value = serde_json::from_str(&text)
            .map_err(|e| CliError::Usage(format!("{} is not JSON: {e}", path.display())))?;
        Self::parse(v)
    }

    /// The scene as it looks while music plays: `music_layers` drawn on top.
    pub fn with_music(&self) -> Scene {
        let mut s = self.clone();
        s.layers.append(&mut s.music_layers);
        s
    }

    pub fn validate(&self) -> Result<(), CliError> {
        if let Some(s) = &self.schema {
            if s != SCHEMA {
                return Err(CliError::Usage(format!(
                    "scene schema is `{s}`; this version reads {SCHEMA}"
                )));
            }
        }
        if let Some(n) = self.frames {
            if n == 0 || n as usize > MAX_FRAMES {
                return Err(CliError::Usage(format!("frames must be 1-{MAX_FRAMES}")));
            }
        }
        if let Some(ms) = self.speed_ms {
            if !(20..=10_000).contains(&ms) {
                return Err(CliError::Usage("speed_ms must be 20-10000".into()));
            }
        }
        match &self.background {
            Some(Background::Color(c)) => {
                color::parse(c)?;
            }
            Some(Background::Gradient { gradient }) => {
                color::parse(&gradient[0])?;
                color::parse(&gradient[1])?;
            }
            None => {}
        }
        if let Some(f) = &self.finish {
            f.resolve()?;
        }
        for (i, l) in self.layers.iter().enumerate() {
            l.validate()
                .map_err(|e| CliError::Usage(format!("layer {i}: {}", e.message())))?;
        }
        for (i, l) in self.music_layers.iter().enumerate() {
            l.validate()
                .map_err(|e| CliError::Usage(format!("music layer {i}: {}", e.message())))?;
        }
        for d in &self.device_text {
            if let Some(c) = &d.color {
                color::parse(c)?;
            }
            if d.kind == DeviceTextKind::Text && d.text.as_deref().unwrap_or("").is_empty() {
                return Err(CliError::Usage(
                    "device_text of kind text needs `text`".into(),
                ));
            }
            if let Some(f) = d.font {
                if !DEVICE_FONTS.iter().any(|(id, _)| *id == f) {
                    return Err(CliError::Usage(format!(
                        "device_text font {f} draws nothing on the panel — use one of: {}",
                        DEVICE_FONTS
                            .iter()
                            .map(|(id, what)| format!("{id} ({what})"))
                            .collect::<Vec<_>>()
                            .join(", ")
                    )));
                }
            }
            if d.x > 63 || d.y > 63 {
                return Err(CliError::Usage("device_text x and y are 0-63".into()));
            }
        }
        Ok(())
    }

    fn animated(&self) -> bool {
        self.layers.iter().any(|l| match l {
            Layer::Effect { .. } => true,
            Layer::Text { scroll, .. } => scroll.unwrap_or(false),
            Layer::Sprite { poses, to, .. } => !poses.is_empty() || to.is_some(),
            Layer::Image { src, .. } => {
                let s = src.to_ascii_lowercase();
                [
                    ".gif", ".webp", ".png", ".mp4", ".mov", ".webm", ".mkv", ".m4v",
                ]
                .iter()
                .any(|e| s.ends_with(e) && *e != ".png")
                    || media::is_url(src)
            }
            _ => false,
        })
    }

    /// Whether the scene shows the time, so it must be redrawn each minute.
    pub fn is_live(&self) -> bool {
        self.layers
            .iter()
            .any(|l| matches!(l, Layer::Text { text, .. } if mentions_time(text)))
    }
}

/// A text layer's words and style as drawn.
pub struct TextBlock {
    /// Placeholders filled in, wrapped to the box when `wrap`.
    pub text: String,
    pub style: TextStyle,
    /// The width lines align in, when not scrolling.
    pub box_w: Option<u32>,
}

/// Where a still text layer's words land: `left..right`, `top..bottom`,
/// not clipped to the panel.
pub struct TextExtent {
    pub text: String,
    pub left: i32,
    pub right: i32,
    pub top: i32,
    pub bottom: i32,
    /// The size of the words, and of the box given, if any.
    pub size: (u32, u32),
    pub given: (Option<u32>, Option<u32>),
}

/// A text layer's fields, for code that has matched one.
pub struct TextLayer<'a> {
    pub text: &'a String,
    pub at: &'a Common,
    pub font: &'a Option<Font>,
    pub scale: &'a Option<u32>,
    pub color: &'a Option<String>,
    pub outline: &'a Option<String>,
    pub shadow: &'a Option<String>,
    pub align: &'a Option<Align>,
    pub scroll: &'a Option<bool>,
    pub wrap: &'a Option<bool>,
}

impl TextLayer<'_> {
    /// Its words and style as drawn.
    pub fn block(&self, ctx: &Context) -> Result<TextBlock, CliError> {
        let at = self.at;
        let f = self.font.unwrap_or_default();
        let scale = self.scale.unwrap_or(1);
        let mut s = substitute(self.text, ctx);
        if self.wrap.unwrap_or(false) {
            let (bw, _) = at.size();
            s = super::wrap(&s, f, scale.max(1), bw).join("\n");
        }
        let style = TextStyle {
            font: f,
            scale,
            color: color::parse(self.color.as_deref().unwrap_or("white"))?,
            alpha: at.opacity(),
            outline: self.outline.as_deref().map(color::parse).transpose()?,
            shadow: self.shadow.as_deref().map(color::parse).transpose()?,
            align: self.align.unwrap_or_default(),
            blend: at.blend(),
        };
        let box_w = at
            .w
            .or_else(|| (style.align != Align::Left).then(|| (SIZE as i32 - at.x).max(0) as u32));
        Ok(TextBlock {
            text: s,
            style,
            box_w,
        })
    }

    /// Where its words land, unless it scrolls.
    pub fn extent(&self, ctx: &Context) -> Result<Option<TextExtent>, CliError> {
        if self.scroll.unwrap_or(false) {
            return Ok(None);
        }
        let at = self.at;
        let b = self.block(ctx)?;
        let (tw, th) = font::measure(&b.text, b.style.font, b.style.scale.max(1));
        let lines = font::lines_x(
            &b.text,
            b.style.font,
            b.style.scale,
            at.x,
            b.box_w,
            b.style.align,
        );
        Ok(Some(TextExtent {
            left: lines.iter().map(|l| l.0).min().unwrap_or(at.x),
            right: lines.iter().map(|l| l.0 + l.1).max().unwrap_or(at.x),
            top: at.y,
            bottom: at.y + th as i32,
            text: b.text,
            size: (tw, th),
            given: (at.w, at.h),
        }))
    }
}

impl Layer {
    /// A text layer's fields; `None` for any other layer.
    pub fn as_text(&self) -> Option<TextLayer<'_>> {
        match self {
            Layer::Text {
                text,
                at,
                font,
                scale,
                color,
                outline,
                shadow,
                align,
                scroll,
                wrap,
            } => Some(TextLayer {
                text,
                at,
                font,
                scale,
                color,
                outline,
                shadow,
                align,
                scroll,
                wrap,
            }),
            _ => None,
        }
    }

    fn validate(&self) -> Result<(), CliError> {
        let opacity_ok = |o: Option<f32>| match o {
            Some(v) if !(0.0..=1.0).contains(&v) => {
                Err(CliError::Usage("opacity must be 0..1".into()))
            }
            _ => Ok(()),
        };
        match self {
            Layer::Image {
                src,
                at,
                pixel,
                rate,
                ..
            } => {
                if src.trim().is_empty() {
                    return Err(CliError::Usage("image src is empty".into()));
                }
                opacity_ok(at.opacity)?;
                pixel.resolve()?;
                if let Some(r) = rate {
                    if !(r.is_finite() && *r > 0.0) {
                        return Err(CliError::Usage("rate must be positive".into()));
                    }
                }
            }
            Layer::Text {
                color: c,
                outline,
                shadow,
                at,
                scale,
                ..
            } => {
                for v in [c, outline, shadow].into_iter().flatten() {
                    color::parse(v)?;
                }
                opacity_ok(at.opacity)?;
                if scale.is_some_and(|s| s == 0 || s > 8) {
                    return Err(CliError::Usage("text scale must be 1-8".into()));
                }
            }
            Layer::Effect { params, at, .. } => {
                effects::validate(params)?;
                opacity_ok(at.opacity)?;
            }
            Layer::Rect { color: c, at, .. } => {
                color::parse(c)?;
                opacity_ok(at.opacity)?;
            }
            Layer::Line {
                color: c, opacity, ..
            }
            | Layer::Circle {
                color: c, opacity, ..
            } => {
                color::parse(c)?;
                opacity_ok(*opacity)?;
            }
            Layer::Pattern { colors, at, .. } => {
                color::parse(&colors[0])?;
                color::parse(&colors[1])?;
                opacity_ok(at.opacity)?;
            }
            Layer::Sprite {
                rows,
                legend,
                scale,
                opacity,
                poses,
                ..
            } => {
                opacity_ok(*opacity)?;
                if scale.is_some_and(|s| s == 0 || s > 16) {
                    return Err(CliError::Usage("sprite scale must be 1-16".into()));
                }
                for (k, v) in legend {
                    if k.chars().count() != 1 {
                        return Err(CliError::Usage(format!(
                            "legend key `{k}` must be one character"
                        )));
                    }
                    color::parse(v)?;
                }
                for row in rows.iter().chain(poses.iter().flatten()) {
                    for ch in row.chars() {
                        if ch != '.' && ch != ' ' && !legend.contains_key(&ch.to_string()) {
                            return Err(CliError::Usage(format!(
                                "sprite uses `{ch}`, which the legend does not define"
                            )));
                        }
                    }
                }
            }
        }
        Ok(())
    }
}

/// Pixelated frames of one image layer and the time each is shown.
struct ImageTrack {
    frames: Vec<RgbaImage>,
    starts: Vec<u64>,
    total: u64,
}

impl ImageTrack {
    fn at(&self, ms: u64) -> &RgbaImage {
        if self.frames.len() == 1 || self.total == 0 {
            return &self.frames[0];
        }
        let t = ms % self.total;
        let i = match self.starts.binary_search(&t) {
            Ok(i) => i,
            Err(i) => i.saturating_sub(1),
        };
        &self.frames[i.min(self.frames.len() - 1)]
    }
}

fn resolve_src(src: &str, base: &Path) -> String {
    if src == "-"
        || src.starts_with("data:")
        || media::is_url(src)
        || src.starts_with('~')
        || Path::new(src).is_absolute()
    {
        src.to_string()
    } else {
        base.join(src).to_string_lossy().into_owned()
    }
}

fn pattern(
    c: &mut Canvas,
    kind: PatternKind,
    at: &Common,
    main: Rgb,
    accent: Rgb,
    cell: Option<u32>,
) {
    let (w, h) = at.size();
    let (op, bl) = (at.opacity(), at.blend());
    for yy in 0..h as i32 {
        for xx in 0..w as i32 {
            let col = match kind {
                PatternKind::Bricks => {
                    let ch = cell.unwrap_or(3) as i32;
                    let cw = ch * 2 + 1;
                    let row = yy / ch;
                    let off = if row % 2 == 0 { 0 } else { cw / 2 };
                    if yy % ch == ch - 1 || (xx + off) % cw == cw - 1 {
                        accent
                    } else {
                        main
                    }
                }
                PatternKind::Planks => {
                    let ch = cell.unwrap_or(4) as i32;
                    let row = yy / ch;
                    let seam = 13 + (row * 7) % 11;
                    if yy % ch == ch - 1 || xx % seam == (row * 5) % seam {
                        accent
                    } else {
                        main
                    }
                }
                PatternKind::Stripes => {
                    let cw = cell.unwrap_or(2) as i32;
                    if (xx / cw) % 2 == 0 {
                        main
                    } else {
                        accent
                    }
                }
                PatternKind::Checker => {
                    let cw = cell.unwrap_or(4) as i32;
                    if (xx / cw + yy / cw) % 2 == 0 {
                        main
                    } else {
                        accent
                    }
                }
                PatternKind::Dots => {
                    let cw = cell.unwrap_or(4) as i32;
                    let lit = xx % cw == cw / 2 && yy % cw == cw / 2;
                    if lit {
                        accent
                    } else {
                        main
                    }
                }
            };
            c.put(at.x + xx, at.y + yy, col, op, bl);
        }
    }
}

/// Frames in the loop and milliseconds per frame.
fn loop_of(scene: &Scene) -> (usize, u32) {
    let n = scene
        .frames
        .map(|f| f as usize)
        .unwrap_or(if scene.animated() { 16 } else { 1 })
        .clamp(1, MAX_FRAMES);
    (n, scene.speed_ms.unwrap_or(100))
}

/// A scene's pictures and effects, loaded once for every frame.
struct Loaded {
    tracks: HashMap<usize, ImageTrack>,
    prepared: HashMap<usize, effects::Prepared>,
    n: usize,
    speed: u32,
}

fn load_layers(scene: &Scene, ctx: &Context, n: usize, speed: u32) -> Result<Loaded, CliError> {
    // Load and pixelate every image layer once.
    let mut tracks: HashMap<usize, ImageTrack> = HashMap::new();
    let mut prepared: HashMap<usize, effects::Prepared> = HashMap::new();
    for (i, layer) in scene.layers.iter().enumerate() {
        match layer {
            Layer::Image {
                src,
                at,
                pixel,
                rate,
                start,
            } => {
                let (w, h) = at.size();
                let src = resolve_src(src, &ctx.base_dir);
                let m = media::load(
                    &src,
                    &LoadOpts {
                        start: *start,
                        duration: Some((n as u32 * speed) as f32 / 1000.0),
                        fps: None,
                        max_frames: n,
                    },
                )?;
                let (picks, _) = media::retime(&m.delays, n.max(1) * 2, 1.0);
                let mut uniq: Vec<usize> = picks.clone();
                uniq.dedup();
                let resolved = pixel.resolve()?;
                let src_frames: Vec<RgbaImage> =
                    uniq.iter().map(|j| m.frames[*j].clone()).collect();
                let pix = pixelate::pixelate_frames(&src_frames, w, h, &resolved);
                let rate = rate.unwrap_or(1.0) as f64;
                let mut starts = Vec::new();
                let mut acc = 0u64;
                for j in &uniq {
                    starts.push(acc);
                    let span: u64 = if m.frames.len() > 1 {
                        // Time from this pick to the next one in the source timeline.
                        m.delays[*j] as u64
                    } else {
                        1000
                    };
                    acc += (span as f64 / rate).max(1.0) as u64;
                }
                tracks.insert(
                    i,
                    ImageTrack {
                        frames: pix,
                        starts,
                        total: acc,
                    },
                );
            }
            Layer::Effect { effect, at, params } => {
                let (w, h) = at.size();
                let r = Region {
                    x: at.x,
                    y: at.y,
                    w,
                    h,
                };
                prepared.insert(i, effects::prepare(*effect, &r, params, n));
            }
            _ => {}
        }
    }

    Ok(Loaded {
        tracks,
        prepared,
        n,
        speed,
    })
}

/// An empty frame in the scene's background.
fn blank(scene: &Scene) -> Result<Canvas, CliError> {
    let bg_color = match &scene.background {
        Some(Background::Color(s)) => color::parse(s)?,
        _ => [0, 0, 0],
    };
    let mut c = Canvas::new(SIZE as u32, SIZE as u32, bg_color);
    if let Some(Background::Gradient { gradient }) = &scene.background {
        c.vertical_gradient(color::parse(&gradient[0])?, color::parse(&gradient[1])?);
    }
    Ok(c)
}

/// A way to draw one layer of one frame onto a canvas.
type DrawLayer<'a> = &'a dyn Fn(&mut Canvas) -> Result<(), CliError>;

/// Called before each layer of each frame is drawn: the frame and layer
/// index, the frame so far, and a way to draw that layer elsewhere.
type EachLayer<'a> = dyn FnMut(usize, usize, &Canvas, DrawLayer) -> Result<(), CliError> + 'a;

/// Draw every frame, calling `each` before each layer is drawn with the
/// frame and layer index, the frame so far, and a way to draw that layer on
/// another canvas. The `finish` pass is applied to the frames returned.
fn draw_frames(
    scene: &Scene,
    ctx: &Context,
    l: &Loaded,
    each: &mut EachLayer,
) -> Result<Vec<RgbImage>, CliError> {
    let mut out = Vec::with_capacity(l.n);
    for t in 0..l.n {
        let mut c = blank(scene)?;
        for (i, layer) in scene.layers.iter().enumerate() {
            let draw = |on: &mut Canvas| {
                draw_layer(on, i, layer, t, l.n, l.speed, ctx, &l.tracks, &l.prepared)
            };
            each(t, i, &c, &draw)?;
            draw(&mut c)?;
        }
        out.push(c.to_rgb());
    }
    if let Some(finish) = &scene.finish {
        let r = finish.resolve()?;
        let rgba: Vec<RgbaImage> = out
            .iter()
            .map(|f| image::DynamicImage::ImageRgb8(f.clone()).to_rgba8())
            .collect();
        let done = pixelate::pixelate_frames(&rgba, SIZE as u32, SIZE as u32, &r);
        out = done
            .into_iter()
            .map(|f| image::DynamicImage::ImageRgba8(f).to_rgb8())
            .collect();
    }
    Ok(out)
}

/// Render `scene` into frames.
pub fn render(scene: &Scene, ctx: &Context) -> Result<Rendered, CliError> {
    scene.validate()?;
    let (n, speed) = loop_of(scene);
    let l = load_layers(scene, ctx, n, speed)?;
    let frames = draw_frames(scene, ctx, &l, &mut |_, _, _, _| Ok(()))?;
    Ok(Rendered {
        frames,
        delay_ms: speed,
        live: scene.is_live(),
        device_text: scene.device_text.clone(),
    })
}

/// One layer in one frame, drawn on its own, for the scene check.
pub struct Drawn {
    /// Pixels the layer paints solidly, row-major, 64 by 64. A pixel drawn
    /// see-through or with a blend other than normal is not counted.
    pub covered: Vec<bool>,
    /// The layer's own colours where it paints (black elsewhere).
    pub colors: RgbImage,
    /// For a text layer: the scene as drawn under it.
    pub below: Option<RgbImage>,
}

/// One scene drawn layer by layer, and the frames it makes.
pub struct Pass {
    /// `layers[frame][layer]`.
    pub layers: Vec<Vec<Drawn>>,
    /// The frames, exactly as `render` makes them.
    pub rendered: Rendered,
}

/// What the scene check reads: the scene as sent, and the scene the daemon
/// draws while music plays.
pub struct Trace {
    pub scene: Pass,
    /// For a scene with `music_layers`: that scene (those layers after the
    /// rest) and its pass, kept together so the check reads the layers the
    /// pass drew.
    pub music: Option<(Scene, Pass)>,
}

/// Render `scene` and draw each layer on its own as well, for the scene
/// check, and the same for its music version. The pictures it uses are
/// loaded once, so what is checked is what is sent. Each layer is drawn
/// alone on black and on white; the pixels that come out the same are the
/// ones it paints solidly.
pub fn trace(scene: &Scene, ctx: &Context) -> Result<Trace, CliError> {
    scene.validate()?;
    let looped = loop_of(scene);
    let music = (!scene.music_layers.is_empty()).then(|| scene.with_music());
    if let Some(m) = &music {
        m.validate()?;
    }
    // The music version has every layer of the scene at the same index, so
    // one load serves both when they loop alike.
    let shared = music.as_ref().filter(|m| loop_of(m) == looped);
    let l = load_layers(shared.unwrap_or(scene), ctx, looped.0, looped.1)?;
    let pass = pass_with(scene, ctx, &l)?;
    let music = match music {
        None => None,
        Some(m) => {
            let p = if loop_of(&m) == looped {
                pass_with(&m, ctx, &l)?
            } else {
                let (n, speed) = loop_of(&m);
                pass_with(&m, ctx, &load_layers(&m, ctx, n, speed)?)?
            };
            Some((m, p))
        }
    };
    Ok(Trace { scene: pass, music })
}

fn pass_with(scene: &Scene, ctx: &Context, l: &Loaded) -> Result<Pass, CliError> {
    let mut layers: Vec<Vec<Drawn>> = (0..l.n).map(|_| Vec::new()).collect();
    let frames = draw_frames(scene, ctx, l, &mut |t, i, so_far, draw| {
        let below = matches!(scene.layers[i], Layer::Text { .. }).then(|| so_far.to_rgb());
        let mut on_black = Canvas::new(SIZE as u32, SIZE as u32, [0, 0, 0]);
        let mut on_white = Canvas::new(SIZE as u32, SIZE as u32, [255, 255, 255]);
        draw(&mut on_black)?;
        draw(&mut on_white)?;
        let (b, w) = (on_black.to_rgb(), on_white.to_rgb());
        let covered = b.pixels().zip(w.pixels()).map(|(p, q)| p == q).collect();
        layers[t].push(Drawn {
            covered,
            colors: b,
            below,
        });
        Ok(())
    })?;
    Ok(Pass {
        layers,
        rendered: Rendered {
            frames,
            delay_ms: l.speed,
            live: scene.is_live(),
            device_text: scene.device_text.clone(),
        },
    })
}

#[allow(clippy::too_many_arguments)]
fn draw_layer(
    c: &mut Canvas,
    i: usize,
    layer: &Layer,
    t: usize,
    n: usize,
    speed: u32,
    ctx: &Context,
    tracks: &HashMap<usize, ImageTrack>,
    prepared: &HashMap<usize, effects::Prepared>,
) -> Result<(), CliError> {
    match layer {
        Layer::Image { at, .. } => {
            let track = &tracks[&i];
            let img = track.at(t as u64 * speed as u64);
            c.draw_image(img, at.x, at.y, at.opacity(), at.blend());
        }
        Layer::Text {
            text,
            at,
            font,
            scale,
            color,
            outline,
            shadow,
            align,
            scroll,
            wrap,
        } => {
            let layer = TextLayer {
                text,
                at,
                font,
                scale,
                color,
                outline,
                shadow,
                align,
                scroll,
                wrap,
            };
            let TextBlock {
                text: s,
                style,
                box_w,
            } = layer.block(ctx)?;
            if scroll.unwrap_or(false) {
                let (tw, _) = font::measure(&s, style.font, style.scale);
                let (bw, _) = at.size();
                let travel = (tw + bw) as f32;
                let x = at.x + bw as i32 - (travel * t as f32 / n as f32).round() as i32;
                let mut st = style;
                st.align = Align::Left;
                draw_clipped(c, &s, x, at, &st);
            } else {
                font::draw(c, &s, at.x, at.y, box_w, &style);
            }
        }
        Layer::Effect { effect, at, params } => {
            let (w, h) = at.size();
            let r = Region {
                x: at.x,
                y: at.y,
                w,
                h,
            };
            let blend = at.blend.unwrap_or(match effect {
                EffectKind::Flicker | EffectKind::Embers => Blend::Add,
                _ => Blend::Normal,
            });
            effects::draw(
                c,
                *effect,
                &r,
                params,
                &prepared[&i],
                t,
                n,
                at.opacity(),
                blend,
            );
        }
        Layer::Rect {
            at,
            color: col,
            fill,
        } => {
            let (w, h) = at.size();
            let col = color::parse(col)?;
            if fill.unwrap_or(true) {
                c.fill_rect(
                    at.x,
                    at.y,
                    w as i32,
                    h as i32,
                    col,
                    at.opacity(),
                    at.blend(),
                );
            } else {
                c.stroke_rect(
                    at.x,
                    at.y,
                    w as i32,
                    h as i32,
                    col,
                    at.opacity(),
                    at.blend(),
                );
            }
        }
        Layer::Line {
            from,
            to,
            color: col,
            opacity,
        } => {
            c.line(
                from[0],
                from[1],
                to[0],
                to[1],
                color::parse(col)?,
                opacity.unwrap_or(1.0),
                Blend::Normal,
            );
        }
        Layer::Circle {
            x,
            y,
            r,
            color: col,
            fill,
            opacity,
        } => {
            c.circle(
                *x,
                *y,
                *r as i32,
                color::parse(col)?,
                opacity.unwrap_or(1.0),
                fill.unwrap_or(true),
                Blend::Normal,
            );
        }
        Layer::Pattern {
            pattern: kind,
            at,
            colors,
            cell,
        } => {
            pattern(
                c,
                *kind,
                at,
                color::parse(&colors[0])?,
                color::parse(&colors[1])?,
                *cell,
            );
        }
        Layer::Sprite {
            x,
            y,
            rows,
            legend,
            scale,
            opacity,
            poses,
            to,
        } => {
            let s = scale.unwrap_or(1).max(1) as i32;
            let op = opacity.unwrap_or(1.0);
            let (x, y) = match to {
                Some([tx, ty]) => {
                    let f = t as f32 / n.max(1) as f32;
                    (
                        x + ((tx - x) as f32 * f).round() as i32,
                        y + ((ty - y) as f32 * f).round() as i32,
                    )
                }
                None => (*x, *y),
            };
            let rows = match t % (poses.len() + 1) {
                0 => rows,
                k => &poses[k - 1],
            };
            for (ry, row) in rows.iter().enumerate() {
                for (rx, ch) in row.chars().enumerate() {
                    if ch == '.' || ch == ' ' {
                        continue;
                    }
                    let col = color::parse(&legend[&ch.to_string()])?;
                    c.fill_rect(
                        x + rx as i32 * s,
                        y + ry as i32 * s,
                        s,
                        s,
                        col,
                        op,
                        Blend::Normal,
                    );
                }
            }
        }
    }
    Ok(())
}

/// Draw scrolling text clipped to its layer box.
fn draw_clipped(c: &mut Canvas, s: &str, x: i32, at: &Common, st: &TextStyle) {
    let (bw, bh) = at.size();
    let (tw, th) = font::measure(s, st.font, st.scale);
    let mut scratch = Canvas::new(tw.max(1) + 2, th.max(1) + 2, [0, 0, 0]);
    let mut mask = Canvas::new(tw.max(1) + 2, th.max(1) + 2, [0, 0, 0]);
    font::draw(&mut scratch, s, 1, 1, None, st);
    let white = TextStyle {
        color: [255, 255, 255],
        alpha: 1.0,
        blend: Blend::Normal,
        outline: st.outline.map(|_| [255, 255, 255]),
        shadow: st.shadow.map(|_| [255, 255, 255]),
        ..*st
    };
    font::draw(&mut mask, s, 1, 1, None, &white);
    for sy in 0..scratch.h {
        for sx in 0..scratch.w {
            if mask.get(sx, sy)[0] == 0 {
                continue;
            }
            let dx = x - 1 + sx as i32;
            let dy = at.y - 1 + sy as i32;
            if dx >= at.x && dx < at.x + bw as i32 && dy >= at.y - 1 && dy < at.y + bh as i32 {
                c.put(dx, dy, scratch.get(sx, sy), st.alpha, Blend::Normal);
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn ctx() -> Context {
        let mut c = Context::new(".");
        c.now = jiff::civil::date(2026, 12, 24)
            .at(18, 5, 0, 0)
            .to_zoned(jiff::tz::TimeZone::UTC)
            .unwrap();
        c
    }

    #[test]
    fn placeholders_resolve_and_missing_ones_are_blank() {
        let mut c = ctx();
        c.vars.insert("artist".into(), "Band".into());
        assert_eq!(
            substitute("{time} {weekday} {date} {artist} [{nope}]", &c),
            "18:05 Thu Dec 24 Band []"
        );
        assert_eq!(
            substitute("{\"a\": 1} {Not A Key}", &c),
            "{\"a\": 1} {Not A Key}"
        );
        assert_eq!(substitute("{time12}{ampm} {", &c), "6:05PM {");
    }

    /// The pixels the preview lights for these panel-text items.
    fn panel_text_pixels(items: Value) -> Vec<(u32, u32)> {
        let items: Vec<DeviceText> = serde_json::from_value(items).unwrap();
        let mut frames = vec![RgbImage::new(64, 64)];
        overlay_device_text(&mut frames, &items, &ctx().now);
        let f = &frames[0];
        (0..64)
            .flat_map(|y| (0..64).map(move |x| (x, y)))
            .filter(|&(x, y)| f.get_pixel(x, y).0 != [0, 0, 0])
            .collect()
    }

    fn rows(px: &[(u32, u32)]) -> Vec<u32> {
        let mut r: Vec<u32> = px.iter().map(|p| p.1).collect();
        r.dedup();
        r
    }

    #[test]
    fn panel_text_previews_at_the_sizes_photographed_on_the_panel() {
        // Font 22: about 5×11, from the box top.
        let clock = panel_text_pixels(
            json!([{"kind": "clock", "x": 0, "y": 6, "w": 64, "font": 22, "align": "center"}]),
        );
        assert_eq!(rows(&clock), (6..=16).collect::<Vec<_>>());
        // Font 18: 3×5, from the box top.
        let date = panel_text_pixels(
            json!([{"kind": "month_day", "x": 0, "y": 18, "w": 64, "font": 18, "align": "center"}]),
        );
        assert_eq!(rows(&date), (18..=22).collect::<Vec<_>>());
        // Other fonts: the local 5×7 font as is.
        let other = panel_text_pixels(json!([{"kind": "clock", "x": 0, "y": 30, "font": 2}]));
        assert_eq!(rows(&other), (30..=36).collect::<Vec<_>>());
        // At the bottom edge the text is cut off.
        let low = panel_text_pixels(json!([{"kind": "clock", "x": 0, "y": 60, "font": 22}]));
        assert_eq!(rows(&low), (60..=63).collect::<Vec<_>>());
    }

    #[test]
    fn music_layers_draw_only_with_music() {
        let s = Scene::parse(json!({"layers": [], "music_layers": [
            {"type": "rect", "x": 0, "y": 0, "w": 2, "h": 2, "color": "#ff0000"}]}))
        .unwrap();
        assert_eq!(
            render(&s, &ctx()).unwrap().frames[0].get_pixel(0, 0).0,
            [0, 0, 0]
        );
        let m = s.with_music();
        assert!(m.music_layers.is_empty());
        assert_eq!(
            render(&m, &ctx()).unwrap().frames[0].get_pixel(0, 0).0,
            [255, 0, 0]
        );
        let bad = json!({"music_layers": [{"type": "rect", "x": 0, "y": 0, "w": 2, "h": 2, "color": "nope"}]});
        assert!(Scene::parse(bad).is_err());
    }

    #[test]
    fn a_sprite_moves_and_changes_pose_over_the_loop() {
        let s = Scene::parse(
            json!({"frames": 4, "layers": [{"type": "sprite", "x": 0, "y": 0, "to": [40, 0],
            "rows": ["a"], "poses": [["b"]], "legend": {"a": "#ff0000", "b": "#00ff00"}}]}),
        )
        .unwrap();
        let r = render(&s, &ctx()).unwrap();
        assert_eq!(r.frames.len(), 4);
        assert_eq!(r.frames[0].get_pixel(0, 0).0, [255, 0, 0]);
        assert_eq!(r.frames[1].get_pixel(10, 0).0, [0, 255, 0]);
        assert_eq!(r.frames[2].get_pixel(20, 0).0, [255, 0, 0]);
        let bad = json!({"layers": [{"type": "sprite", "x": 0, "y": 0, "rows": ["a"], "poses": [["z"]], "legend": {"a": "#fff"}}]});
        assert!(Scene::parse(bad).is_err());
    }

    #[test]
    fn a_static_scene_is_one_frame_and_an_effect_animates() {
        let s = Scene::parse(json!({"background": "#102030", "layers": [{"type": "rect", "x": 0, "y": 0, "w": 4, "h": 4, "color": "red"}]})).unwrap();
        let r = render(&s, &ctx()).unwrap();
        assert_eq!(r.frames.len(), 1);
        assert_eq!(r.frames[0].get_pixel(0, 0).0, [255, 40, 40]);
        assert_eq!(r.frames[0].get_pixel(10, 10).0, [16, 32, 48]);
        let s = Scene::parse(json!({"layers": [{"type": "effect", "effect": "snow"}]})).unwrap();
        assert_eq!(render(&s, &ctx()).unwrap().frames.len(), 16);
    }

    #[test]
    fn live_scenes_are_detected() {
        let s = Scene::parse(json!({"layers": [{"type": "text", "text": "{time}"}]})).unwrap();
        assert!(s.is_live());
        let s =
            Scene::parse(json!({"layers": [{"type": "text", "text": "hello {artist}"}]})).unwrap();
        assert!(!s.is_live());
    }

    #[test]
    fn invalid_scenes_name_the_problem() {
        let e = Scene::parse(json!({"layers": [{"type": "text", "text": "x", "color": "nope"}]}))
            .unwrap_err();
        assert!(e.message().contains("layer 0"), "{}", e.message());
        assert!(Scene::parse(json!({"frames": 0})).is_err());
        assert!(Scene::parse(json!({"layers": [{"type": "blob"}]})).is_err());
        assert!(Scene::parse(json!({"bogus": 1})).is_err());
        let e = Scene::parse(json!({"layers": [{"type": "sprite", "x": 0, "y": 0, "rows": ["ab"], "legend": {"a": "red"}}]})).unwrap_err();
        assert!(e.message().contains("`b`"));
    }

    #[test]
    fn sprites_and_patterns_draw() {
        let s = Scene::parse(json!({"layers": [
            {"type": "pattern", "pattern": "checker", "colors": ["#000000", "#ffffff"], "cell": 1},
            {"type": "sprite", "x": 10, "y": 10, "rows": ["r.", ".r"], "legend": {"r": "#ff0000"}, "scale": 2}
        ]}))
        .unwrap();
        let f = &render(&s, &ctx()).unwrap().frames[0];
        assert_eq!(f.get_pixel(0, 0).0, [0, 0, 0]);
        assert_eq!(f.get_pixel(1, 0).0, [255, 255, 255]);
        assert_eq!(f.get_pixel(11, 11).0, [255, 0, 0]);
        assert_eq!(f.get_pixel(13, 13).0, [255, 0, 0]);
    }
}
