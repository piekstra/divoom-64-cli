//! A design as a short video for Instagram Reels, TikTok and YouTube Shorts:
//! the 64×64 panel enlarged with square pixels on a backdrop drawn from the
//! design, playing whole loops of its animation with its tune, encoded by
//! ffmpeg as H.264 and AAC in MP4.
//!
//! The frame and the length follow the content plan's research
//! (piekstra/pixoo-studio, plan/platforms.md, "Video length" and "Video
//! frame"): 1080×1920 with the panel at 10× in the area every platform's
//! buttons and captions leave clear, about 15 seconds, never under 12 or
//! over 20, ending where a phrase of the tune ends.

pub mod playlist;

use std::io::{Read, Write};
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

use pk_cli_core::CliError;

use crate::render::canvas::Canvas;
use crate::render::color::{self, Rgb};
use crate::render::font::{self, Align, Font, TextStyle};
use crate::render::{Animation, SIZE};
use crate::sound::chip::{self, RenderOpts};
use crate::sound::{Audio, Song};

pub const FPS: u32 = 30;
pub const SAMPLE_RATE: u32 = 48_000;
/// Audio frames per video frame.
const SAMPLES_PER_FRAME: usize = (SAMPLE_RATE / FPS) as usize;
/// The design library's address, for `--site`.
pub const SITE: &str = "piekstra.github.io/divoom-64-cli";
/// The length the content plan settled on, in seconds.
pub const TARGET_SECONDS: f64 = 15.0;
/// How far the animation may run faster or slower than designed so that
/// its loops end where a phrase of the tune ends.
pub const MAX_STRETCH: f64 = 0.08;
/// Seconds rendered past the music's end for its notes and echo to ring.
const TAIL: f64 = 4.0;
/// Seconds a video whose music cannot end with its loops fades out over.
const FADE: f64 = 0.5;
/// The quietest the music's end leaves before the video ends, then.
const RING: f64 = 0.75;
/// Seconds a seamless loop's music fades in and out over at the seam.
/// MP4s for Instagram carry no edit list, so every player plays the AAC
/// encoder's 21 ms of priming silence before the music: on a loop the
/// music stops for that long at the seam, and a fade this short keeps the
/// stop from clicking.
const SEAM_FADE: f64 = 0.005;
/// `--gain auto`: the music's RMS level, held under the peak ceiling.
pub const AUTO_RMS_DB: f64 = -16.0;
pub const PEAK_CEILING_DB: f64 = -1.0;

// ---------------------------------------------------------------------------
// The frame
// ---------------------------------------------------------------------------

#[derive(Debug, Clone, Copy, PartialEq, Eq, clap::ValueEnum)]
pub enum Aspect {
    /// 1080×1920, for Reels, TikTok and Shorts.
    #[value(name = "9:16")]
    Portrait,
    /// 1080×1080.
    #[value(name = "1:1")]
    Square,
}

/// Where everything sits in the frame, in pixels. Every edge is on an even
/// pixel, so H.264's 2×2 colour blocks never straddle one.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Layout {
    pub width: u32,
    pub height: u32,
    /// Video pixels per panel pixel.
    pub scale: u32,
    /// The panel's top-left corner.
    pub panel: (u32, u32),
    /// The dark frame around the panel, as wide as this.
    pub bezel: u32,
    /// Rows the title and the site address are centred in.
    pub title_band: (u32, u32),
    pub site_band: (u32, u32),
    /// The widest a line of text may be, centred on the panel.
    pub text_width: u32,
}

impl Layout {
    pub fn new(aspect: Aspect, with_text: bool) -> Self {
        match aspect {
            // The strictest clear area of the three platforms is x 120 to
            // 888 and y 288 to 1,248; the panel at 10× sits at x 220 to 860
            // and y 448 to 1,088, and the text keeps inside it too.
            Aspect::Portrait => Self {
                width: 1080,
                height: 1920,
                scale: 10,
                panel: (220, 448),
                bezel: 20,
                title_band: (288, 428),
                site_band: (1108, 1248),
                text_width: 2 * (888 - 540),
            },
            Aspect::Square if with_text => Self {
                width: 1080,
                height: 1080,
                scale: 12,
                panel: (156, 156),
                bezel: 20,
                title_band: (16, 136),
                site_band: (944, 1064),
                text_width: 960,
            },
            Aspect::Square => Self {
                width: 1080,
                height: 1080,
                scale: 14,
                panel: (92, 92),
                bezel: 20,
                title_band: (0, 72),
                site_band: (1008, 1080),
                text_width: 960,
            },
        }
    }

    pub fn panel_side(&self) -> u32 {
        SIZE as u32 * self.scale
    }

    fn band(&self, kind: Line) -> (u32, u32) {
        match kind {
            Line::Title => self.title_band,
            Line::Site => self.site_band,
        }
    }

    /// The scale `text` is drawn at as `kind`, and the text as wrapped: a
    /// title at 6× on up to two lines, else smaller; the site on one line.
    fn fit(&self, text: &str, kind: Line) -> (u32, String) {
        match kind {
            Line::Title => fit(text, self.text_width, 6, 2),
            Line::Site => fit(text, self.text_width, 4, 1),
        }
    }

    /// Whether `text` fits as `kind`: a title on two lines at most, the
    /// site on one, inside the band.
    pub fn fits(&self, text: &str, kind: Line) -> bool {
        let (scale, wrapped) = self.fit(text, kind);
        let (w, h) = font::measure(&wrapped, Font::Small, scale);
        let band = self.band(kind);
        let lines = match kind {
            Line::Title => 2,
            Line::Site => 1,
        };
        wrapped.lines().count() <= lines && w <= self.text_width && h <= band.1 - band.0
    }
}

/// A line of text in the frame.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Line {
    /// Over the panel.
    Title,
    /// Under it.
    Site,
}

/// The colours around the panel.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Look {
    /// The backdrop runs from `top` to `bottom`.
    pub top: Rgb,
    pub bottom: Rgb,
    /// The panel's light spilling onto the backdrop around it.
    pub glow: Option<Rgb>,
}

const BEZEL: Rgb = [11, 11, 14];
const RIM: Rgb = [30, 30, 36];
const GLOW_ALPHA: f32 = 0.3;
const GLOW_REACH: f32 = 180.0;

/// The mean colour, in Oklab, of the given rows of every frame.
fn mean_lab(anim: &Animation, rows: std::ops::Range<u32>) -> [f32; 3] {
    let mut sum = [0f32; 3];
    let mut n = 0f32;
    for f in &anim.frames {
        for y in rows.clone() {
            for x in 0..f.width() {
                let lab = color::to_oklab(f.get_pixel(x, y).0);
                for i in 0..3 {
                    sum[i] += lab[i];
                }
                n += 1.0;
            }
        }
    }
    sum.map(|s| s / n.max(1.0))
}

/// `lab` at lightness `l`, its hue kept and its chroma scaled by
/// `chroma`, then held to `l / 4`: a dark shade with more colour than that
/// leaves sRGB and turns muddy.
fn at_lightness(lab: [f32; 3], l: f32, chroma: f32) -> Rgb {
    let c = (lab[1].hypot(lab[2]) * chroma).min(l / 4.0);
    let h = lab[2].atan2(lab[1]);
    color::from_oklab([l, c * h.cos(), c * h.sin()])
}

impl Look {
    /// A backdrop drawn from the design: its sky's colour above, its
    /// ground's below, both dark so the panel stands out, and its overall
    /// colour as the glow.
    pub fn from_design(anim: &Animation) -> Self {
        let side = SIZE as u32;
        let band = side / 8;
        Self {
            top: at_lightness(mean_lab(anim, 0..band), 0.22, 0.6),
            bottom: at_lightness(mean_lab(anim, side - band..side), 0.14, 0.6),
            glow: Some(at_lightness(mean_lab(anim, 0..side), 0.6, 1.5)),
        }
    }

    /// `--backdrop`: one colour, or `top,bottom`.
    pub fn parse(s: &str) -> Result<Self, CliError> {
        let parts: Vec<&str> = s.split(',').map(str::trim).collect();
        let (top, bottom) = match parts.as_slice() {
            [one] => (color::parse(one)?, color::parse(one)?),
            [a, b] => (color::parse(a)?, color::parse(b)?),
            _ => {
                return Err(CliError::Usage(format!(
                    "--backdrop takes a colour or two (top,bottom), not `{s}`"
                )))
            }
        };
        Ok(Self {
            top,
            bottom,
            glow: None,
        })
    }
}

/// A line of text over or under the panel.
#[derive(Debug, Clone)]
pub struct Caption {
    pub text: String,
    pub color: Rgb,
}

/// The lit pixels of `text` in the small font at scale 1, as rows.
fn text_mask(text: &str) -> (u32, u32, Vec<bool>) {
    let (w, h) = font::measure(text, Font::Small, 1);
    let mut c = Canvas::new(w.max(1), h.max(1), [0, 0, 0]);
    let style = TextStyle {
        font: Font::Small,
        scale: 1,
        color: [255, 255, 255],
        alpha: 1.0,
        outline: None,
        shadow: None,
        align: Align::Center,
        blend: crate::render::canvas::Blend::Normal,
    };
    font::draw(&mut c, text, 0, 0, Some(w), &style);
    let mask = (0..h.max(1))
        .flat_map(|y| (0..w.max(1)).map(move |x| (x, y)))
        .map(|(x, y)| c.get(x, y)[0] > 127)
        .collect();
    (w.max(1), h.max(1), mask)
}

/// The largest even scale, at most `max`, that fits `text` in `width`
/// wrapped onto at most `lines` lines; the text as wrapped.
fn fit(text: &str, width: u32, max: u32, lines: usize) -> (u32, String) {
    let mut scale = max;
    loop {
        let wrapped = crate::render::wrap(text, Font::Small, 1, width / scale);
        let fits = wrapped.len() <= lines
            && wrapped
                .iter()
                .all(|l| font::measure(l, Font::Small, scale).0 <= width);
        if fits || scale <= 2 {
            return (scale, wrapped.join("\n"));
        }
        scale -= 2;
    }
}

/// An RGB frame, 3 bytes a pixel.
struct Frame {
    w: u32,
    h: u32,
    px: Vec<u8>,
}

impl Frame {
    fn set(&mut self, x: u32, y: u32, c: Rgb) {
        if x < self.w && y < self.h {
            let i = ((y * self.w + x) * 3) as usize;
            self.px[i..i + 3].copy_from_slice(&c);
        }
    }

    /// `text` with each font pixel a `scale`-wide square, centred on `cx`,
    /// and a shadow one font pixel down and right.
    fn text(&mut self, text: &str, scale: u32, cx: u32, top: u32, c: Rgb, shadow: Rgb) {
        let (w, h, mask) = text_mask(text);
        let left = cx.saturating_sub(w * scale / 2) & !1;
        for (offset, colour) in [(scale, shadow), (0, c)] {
            for y in 0..h {
                for x in 0..w {
                    if !mask[(y * w + x) as usize] {
                        continue;
                    }
                    for dy in 0..scale {
                        for dx in 0..scale {
                            let px = left + x * scale + dx + offset;
                            let py = top + y * scale + dy + offset;
                            self.set(px, py, colour);
                        }
                    }
                }
            }
        }
    }
}

/// Distance from (x, y) to a rectangle with rounded corners; 0 inside.
fn rounded_rect_distance(x: f32, y: f32, r: (f32, f32, f32, f32), radius: f32) -> f32 {
    let (x0, y0, x1, y1) = r;
    let dx = (x0 + radius - x).max(x - (x1 - radius)).max(0.0);
    let dy = (y0 + radius - y).max(y - (y1 - radius)).max(0.0);
    ((dx * dx + dy * dy).sqrt() - radius).max(0.0)
}

/// 4×4 ordered dither thresholds, so the dark gradient does not band.
const BAYER: [[f32; 4]; 4] = [
    [0.0, 8.0, 2.0, 10.0],
    [12.0, 4.0, 14.0, 6.0],
    [3.0, 11.0, 1.0, 9.0],
    [15.0, 7.0, 13.0, 5.0],
];

/// Everything in the frame but the panel's pixels, which change.
pub struct Stage {
    pub layout: Layout,
    base: Frame,
}

impl Stage {
    pub fn new(
        layout: Layout,
        look: &Look,
        title: Option<&Caption>,
        site: Option<&Caption>,
    ) -> Self {
        let (w, h) = (layout.width, layout.height);
        let side = layout.panel_side() as f32;
        let (px, py) = (layout.panel.0 as f32, layout.panel.1 as f32);
        let b = layout.bezel as f32;
        let outer = (px - b, py - b, px + side + b, py + side + b);
        let radius = b * 0.8;
        let mut base = Frame {
            w,
            h,
            px: vec![0; (w * h * 3) as usize],
        };
        let top = look.top.map(|c| c as f32);
        let bottom = look.bottom.map(|c| c as f32);
        let glow = look.glow.map(|g| g.map(|c| c as f32));
        for y in 0..h {
            let t = y as f32 / (h - 1) as f32;
            for x in 0..w {
                let (fx, fy) = (x as f32 + 0.5, y as f32 + 0.5);
                let d = rounded_rect_distance(fx, fy, outer, radius);
                let colour: Rgb = if d <= 0.0 {
                    let rim = rounded_rect_distance(
                        fx,
                        fy,
                        (outer.0 + 2.0, outer.1 + 2.0, outer.2 - 2.0, outer.3 - 2.0),
                        radius - 2.0,
                    );
                    if rim > 0.0 {
                        RIM
                    } else {
                        BEZEL
                    }
                } else {
                    let mut c = [0f32; 3];
                    for i in 0..3 {
                        c[i] = top[i] + (bottom[i] - top[i]) * t;
                    }
                    if let Some(g) = glow {
                        let a = GLOW_ALPHA * (-d / GLOW_REACH).exp();
                        for i in 0..3 {
                            c[i] += (g[i] - c[i]) * a;
                        }
                    }
                    let dither = BAYER[(y % 4) as usize][(x % 4) as usize] / 16.0;
                    c.map(|v| (v + dither).floor().clamp(0.0, 255.0) as u8)
                };
                let i = ((y * w + x) * 3) as usize;
                base.px[i..i + 3].copy_from_slice(&colour);
            }
        }
        let shadow = [0, 0, 0];
        let cx = layout.panel.0 + layout.panel_side() / 2;
        for (caption, kind) in [(title, Line::Title), (site, Line::Site)] {
            let Some(c) = caption else { continue };
            let (scale, text) = layout.fit(&c.text, kind);
            let band = layout.band(kind);
            let (_, th) = font::measure(&text, Font::Small, scale);
            let top = (band.0 + (band.1 - band.0).saturating_sub(th) / 2) & !1;
            base.text(&text, scale, cx, top, c.color, shadow);
        }
        Self { layout, base }
    }

    /// The whole frame with `panel` in it, into `out`.
    fn compose(&self, panel: &image::RgbImage, out: &mut Vec<u8>) {
        out.clear();
        out.extend_from_slice(&self.base.px);
        let s = self.layout.scale as usize;
        let (px, py) = (self.layout.panel.0 as usize, self.layout.panel.1 as usize);
        let w = self.layout.width as usize;
        let mut row = vec![0u8; SIZE * s * 3];
        for y in 0..SIZE {
            for x in 0..SIZE {
                let c = panel.get_pixel(x as u32, y as u32).0;
                for k in 0..s {
                    let i = (x * s + k) * 3;
                    row[i..i + 3].copy_from_slice(&c);
                }
            }
            for k in 0..s {
                let start = ((py + y * s + k) * w + px) * 3;
                out[start..start + row.len()].copy_from_slice(&row);
            }
        }
    }
}

// ---------------------------------------------------------------------------
// The length
// ---------------------------------------------------------------------------

/// The lengths a video aiming at `target` seconds may have: 12 to 20 for
/// the plan's 15.
pub fn window(target: f64) -> (f64, f64) {
    (target * 0.8, target * 4.0 / 3.0)
}

/// How long the video runs, and where its music stops.
#[derive(Debug, Clone, PartialEq)]
pub struct Timing {
    /// Video frames, at `FPS`.
    pub frames: usize,
    pub seconds: f64,
    /// Loops of the animation; whole unless one loop is longer than the
    /// longest video.
    pub loops: f64,
    /// The animation plays this many times its designed length (within
    /// `MAX_STRETCH` of 1), so its last loop ends with the music's phrase.
    pub stretch: f64,
    /// Where the music stops, in seconds: the end of a phrase.
    pub music_end: Option<f64>,
    /// What ends there: a pattern, two bars, or a bar.
    pub phrase: Option<&'static str>,
    /// The video ends where the music's phrase does, and the music's last
    /// notes ring on over its start: played on a loop, as the platforms
    /// play it, the only break is the AAC encoder's 21 ms of priming
    /// silence at the seam, which `SEAM_FADE` fades into and out of.
    pub seamless: bool,
}

fn phrase_name(rank: u8) -> &'static str {
    match rank {
        0 => "pattern",
        1 => "two-bar phrase",
        _ => "bar",
    }
}

/// What a phrase's end costs a choice, in seconds of distance from the
/// target: a pattern's end is where the tune's own phrases end.
fn rank_cost(rank: u8) -> f64 {
    match rank {
        0 => 0.0,
        1 => 4.0,
        _ => 8.0,
    }
}

fn frames_of(seconds: f64) -> usize {
    (seconds * FPS as f64).round().max(1.0) as usize
}

/// The video's length for an animation whose loop lasts `anim_loop`
/// seconds (`still` for a single picture), with `song` if it has one:
/// whole loops that end where a phrase of the song ends, near `target`.
/// When no phrase ends within reach of a loop's end, the loops nearest the
/// target, and the music stops at a phrase with time to ring out before
/// the video fades.
pub fn timing(anim_loop: f64, still: bool, song: Option<&Song>, target: f64) -> Timing {
    let (lo, hi) = window(target);
    if let Some(song) = song {
        let mut best: Option<(f64, f64, u8, u32)> = None;
        for (b, rank) in song.boundaries(hi) {
            if b < lo {
                continue;
            }
            let loops = if still {
                1
            } else {
                (b / anim_loop).round().max(1.0) as u32
            };
            let stretch = if still {
                1.0
            } else {
                b / (loops as f64 * anim_loop)
            };
            if (stretch - 1.0).abs() > MAX_STRETCH {
                continue;
            }
            let cost = (b - target).abs() + rank_cost(rank) + (stretch - 1.0).abs() * 25.0;
            if best.is_none_or(|(c, ..)| cost < c) {
                best = Some((cost, b, rank, loops));
            }
        }
        if let Some((_, b, rank, loops)) = best {
            let frames = frames_of(b);
            let seconds = frames as f64 / FPS as f64;
            return Timing {
                frames,
                seconds,
                loops: loops as f64,
                stretch: if still {
                    1.0
                } else {
                    seconds / (loops as f64 * anim_loop)
                },
                music_end: Some(b),
                phrase: Some(phrase_name(rank)),
                seamless: true,
            };
        }
    }
    // A loop longer than the longest video plays as far as the target.
    let whole = !still && anim_loop <= hi;
    let loops = if whole {
        let mut loops = (target / anim_loop).round().max(1.0);
        while loops * anim_loop < lo {
            loops += 1.0;
        }
        while loops > 1.0 && loops * anim_loop > hi {
            loops -= 1.0;
        }
        loops
    } else {
        1.0
    };
    let frames = frames_of(if whole { loops * anim_loop } else { target });
    let seconds = frames as f64 / FPS as f64;
    // Whole loops to the frame: the animation runs at most half a video
    // frame per loop off its designed speed.
    let (loops, stretch) = if whole {
        (loops, seconds / (loops * anim_loop))
    } else if still {
        (1.0, 1.0)
    } else {
        ((seconds / anim_loop * 1000.0).round() / 1000.0, 1.0)
    };
    let (music_end, phrase) = match song {
        Some(song) => {
            let last = song.boundaries(seconds - RING).into_iter().min_by(|a, b| {
                let cost = |(t, r): (f64, u8)| (seconds - t) + rank_cost(r) * 0.25;
                cost(*a).total_cmp(&cost(*b))
            });
            match last {
                Some((t, r)) => (Some(t), Some(phrase_name(r))),
                None => (Some(seconds), None),
            }
        }
        None => (None, None),
    };
    Timing {
        frames,
        seconds,
        loops,
        stretch,
        music_end,
        phrase,
        seamless: false,
    }
}

impl Timing {
    /// The animation frame showing at video frame `i`.
    pub fn anim_frame(&self, i: usize, anim: &Animation) -> usize {
        let n = anim.frames.len();
        if n <= 1 {
            return 0;
        }
        let period = anim.delay_ms as f64 / 1000.0 * self.stretch;
        let t = i as f64 / FPS as f64;
        ((t / period + 1e-9).floor() as usize) % n
    }
}

/// The animation's loop length in seconds.
pub fn loop_seconds(anim: &Animation) -> f64 {
    anim.frames.len() as f64 * anim.delay_ms as f64 / 1000.0
}

// ---------------------------------------------------------------------------
// The sound
// ---------------------------------------------------------------------------

/// How loud the music is made after the site's own mix.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Gain {
    /// RMS to `AUTO_RMS_DB`, peaks no higher than `PEAK_CEILING_DB`.
    Auto,
    Db(f64),
}

impl std::str::FromStr for Gain {
    type Err = String;
    fn from_str(s: &str) -> Result<Self, String> {
        if s.eq_ignore_ascii_case("auto") {
            return Ok(Self::Auto);
        }
        let db: f64 = s
            .trim_end_matches("dB")
            .trim_end_matches("db")
            .trim()
            .parse()
            .map_err(|_| format!("`{s}` is not auto or a number of dB"))?;
        if !(-60.0..=30.0).contains(&db) {
            return Err("the gain is -60 to 30 dB".into());
        }
        Ok(Self::Db(db))
    }
}

/// The music for a video of this timing: the song from its start, its
/// last phrase ending at `timing.music_end`. A seamless video's tail is
/// laid over its start; any other fades out over its last half second.
/// Then made `gain` louder. Returns the audio and the gain applied in dB.
pub fn music(song: &Song, timing: &Timing, volume: f64, gain: Gain) -> (Audio, f64) {
    let len = timing.frames * SAMPLES_PER_FRAME;
    let music_end = timing.music_end.unwrap_or(timing.seconds);
    let mut audio = chip::render(
        song,
        &RenderOpts {
            sample_rate: SAMPLE_RATE,
            music_end,
            total: timing.seconds + if timing.seamless { TAIL } else { 0.0 },
            volume,
            fade_out: 0.0,
            noise_offset: None,
            start_at: 0.0,
        },
    );
    for ch in [&mut audio.left, &mut audio.right] {
        if timing.seamless {
            for i in len..ch.len() {
                let v = ch[i];
                ch[i % len] += v;
            }
        }
        ch.resize(len, 0.0);
        if timing.seamless {
            fade_seam(ch);
        }
        if !timing.seamless {
            let fade = ((FADE * SAMPLE_RATE as f64) as usize).min(len);
            for (k, v) in ch[len - fade..].iter_mut().enumerate() {
                *v *= 1.0 - (k + 1) as f32 / fade as f32;
            }
        }
    }
    let db = match gain {
        Gain::Db(db) => db,
        Gain::Auto => {
            let (rms, peak) = crate::sound::levels(&audio);
            if rms <= -100.0 {
                0.0
            } else {
                (AUTO_RMS_DB - rms).min(PEAK_CEILING_DB - peak)
            }
        }
    };
    let k = 10f64.powf(db / 20.0) as f32;
    for v in audio.left.iter_mut().chain(audio.right.iter_mut()) {
        *v = (*v * k).clamp(-1.0, 1.0);
    }
    (audio, (db * 100.0).round() / 100.0)
}

/// Fade a seamless loop's music in at its start and out at its end over
/// `SEAM_FADE`, a raised cosine each way.
fn fade_seam(ch: &mut [f32]) {
    let len = ch.len();
    let fade = ((SEAM_FADE * SAMPLE_RATE as f64) as usize).min(len / 2);
    for k in 0..fade {
        let w = (0.5 - 0.5 * (std::f64::consts::PI * k as f64 / fade as f64).cos()) as f32;
        ch[k] *= w;
        ch[len - 1 - k] *= w;
    }
}

/// Silence for a video without a tune.
pub fn silence(timing: &Timing) -> Audio {
    let len = timing.frames * SAMPLES_PER_FRAME;
    Audio {
        sample_rate: SAMPLE_RATE,
        left: vec![0.0; len],
        right: vec![0.0; len],
    }
}

// ---------------------------------------------------------------------------
// Encoding
// ---------------------------------------------------------------------------

/// The ffmpeg that encodes, and its H.264 encoder.
pub struct Ffmpeg {
    program: PathBuf,
    pub codec: &'static str,
}

fn no_ffmpeg(why: String) -> CliError {
    CliError::Other(why).with_remedy(
        "install ffmpeg with H.264 support (macOS: `brew install ffmpeg`; Debian or Ubuntu: \
         `apt install ffmpeg`), or set PIXOO_FFMPEG to one",
    )
}

/// The installed ffmpeg (`PIXOO_FFMPEG`, else `ffmpeg` on the PATH), with
/// libx264, or VideoToolbox's H.264 encoder on a Mac without it.
pub fn ffmpeg() -> Result<Ffmpeg, CliError> {
    let program = crate::render::media::ffmpeg_program();
    let out = Command::new(&program)
        .args(["-hide_banner", "-encoders"])
        .stdin(Stdio::null())
        .stderr(Stdio::null())
        .output()
        .map_err(|e| no_ffmpeg(format!("cannot run {}: {e}", program.display())))?;
    let list = String::from_utf8_lossy(&out.stdout);
    let has = |name: &str| {
        list.lines()
            .any(|l| l.split_whitespace().nth(1) == Some(name))
    };
    let codec = ["libx264", "h264_videotoolbox"]
        .into_iter()
        .find(|c| has(c))
        .ok_or_else(|| no_ffmpeg(format!("{} has no H.264 encoder", program.display())))?;
    if !has("aac") {
        return Err(no_ffmpeg(format!(
            "{} has no AAC encoder",
            program.display()
        )));
    }
    Ok(Ffmpeg { program, codec })
}

impl Ffmpeg {
    fn video_args(&self) -> &'static [&'static str] {
        match self.codec {
            // Flat colours and hard edges: x264's animation tuning, and a
            // quality high enough that the platforms' own re-encode starts
            // from clean pixels.
            "libx264" => &[
                "-c:v",
                "libx264",
                "-preset",
                "slow",
                "-tune",
                "animation",
                "-crf",
                "16",
                "-profile:v",
                "high",
            ],
            _ => &[
                "-c:v",
                "h264_videotoolbox",
                "-b:v",
                "16M",
                "-profile:v",
                "high",
            ],
        }
    }
}

fn io_err(path: &Path, e: std::io::Error) -> CliError {
    CliError::Other(format!("writing {}: {e}", path.display()))
}

/// The frames of a one-design video: each frame of `timing` composed on
/// `stage`, drawn again only when the animation moves on.
pub fn design_frames<'a>(
    stage: &'a Stage,
    anim: &'a Animation,
    timing: &'a Timing,
) -> impl FnMut(usize, &mut Vec<u8>) + 'a {
    let mut shown = usize::MAX;
    move |i, buf| {
        let f = timing.anim_frame(i, anim);
        if f != shown {
            stage.compose(&anim.frames[f], buf);
            shown = f;
        }
    }
}

/// Encode the video into `path` (MP4): `frames` frames of `layout`'s size,
/// `draw` putting frame `i` into the buffer (left as it was, the frame
/// before shows again), with `audio`. Written beside `path` and renamed
/// over it when complete. Returns its size in bytes.
pub fn encode(
    ff: &Ffmpeg,
    path: &Path,
    layout: &Layout,
    frames: usize,
    draw: impl FnMut(usize, &mut Vec<u8>),
    audio: &Audio,
) -> Result<u64, CliError> {
    if let Some(dir) = path.parent().filter(|d| !d.as_os_str().is_empty()) {
        std::fs::create_dir_all(dir)
            .map_err(|e| CliError::Other(format!("creating {}: {e}", dir.display())))?;
    }
    let part = crate::render::export::staging_path(path);
    // The raw sound only feeds ffmpeg: the system's temporary directory,
    // which it cleans, holds it.
    let sound = std::env::temp_dir().join(format!(
        "pixoo-video-{}-{}.f32",
        std::process::id(),
        std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .map_or(0, |d| d.as_nanos())
    ));
    let result = encode_to(ff, &part, &sound, layout, frames, draw, audio)
        .and_then(|()| std::fs::rename(&part, path).map_err(|e| io_err(path, e)));
    let _ = std::fs::remove_file(&sound);
    if result.is_err() {
        let _ = std::fs::remove_file(&part);
    }
    result?;
    Ok(std::fs::metadata(path).map_err(|e| io_err(path, e))?.len())
}

fn encode_to(
    ff: &Ffmpeg,
    part: &Path,
    sound: &Path,
    layout: &Layout,
    frames: usize,
    mut draw: impl FnMut(usize, &mut Vec<u8>),
    audio: &Audio,
) -> Result<(), CliError> {
    write_pcm(sound, audio).map_err(|e| io_err(sound, e))?;
    let size = format!("{}x{}", layout.width, layout.height);
    let rate = SAMPLE_RATE.to_string();
    let fps = FPS.to_string();
    let mut cmd = Command::new(&ff.program);
    cmd.args(["-hide_banner", "-loglevel", "error", "-y"])
        .args(["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", &size])
        .args(["-framerate", &fps, "-i", "pipe:0"])
        .args(["-f", "f32le", "-ar", &rate, "-ac", "2", "-i"])
        .arg(sound)
        .args(["-map", "0:v:0", "-map", "1:a:0"])
        // RGB to the BT.709 YUV every phone expects, labelled as such on
        // the frames: ffmpeg's -color_primaries and -color_trc output
        // options leave both "unknown" in the stream.
        .args([
            "-vf",
            "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p,\
             setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv",
        ])
        .args(ff.video_args())
        // No B-frames, so each frame shows when it is decoded and the
        // file needs no reordering offsets; at this quality they saved
        // nothing (597 against 644 kbps, the same PSNR).
        .args(["-bf", "0", "-g", "60", "-r", &fps])
        // Instagram and Threads ask for AAC at 128 kbps.
        .args(["-c:a", "aac", "-b:a", "128k", "-ar", &rate, "-ac", "2"])
        // Instagram and Threads also ask for no edit lists and the index
        // at the front (+faststart, which also lets a phone start playing
        // before the whole file is in). Without an edit list the AAC
        // encoder's 1,024 priming samples play before the tune, and the
        // muxer holds the first frame that much (21 ms) longer, so the
        // picture and the tune stay together.
        .args(["-use_editlist", "0", "-movflags", "+faststart", "-f", "mp4"])
        .arg(part)
        .stdin(Stdio::piped())
        .stdout(Stdio::null())
        .stderr(Stdio::piped());
    let mut child = cmd
        .spawn()
        .map_err(|e| no_ffmpeg(format!("cannot run {}: {e}", ff.program.display())))?;
    let mut stderr = child.stderr.take().expect("piped");
    let drain = std::thread::spawn(move || {
        let mut s = String::new();
        let _ = stderr.read_to_string(&mut s);
        s
    });
    let mut stdin = child.stdin.take().expect("piped");
    let mut buf = Vec::new();
    let mut wrote = Ok(());
    for i in 0..frames {
        draw(i, &mut buf);
        if let Err(e) = stdin.write_all(&buf) {
            wrote = Err(e);
            break;
        }
    }
    drop(stdin);
    let status = child
        .wait()
        .map_err(|e| CliError::Other(format!("waiting for ffmpeg: {e}")))?;
    let said = drain.join().unwrap_or_default();
    if !status.success() || wrote.is_err() {
        let why = said.trim();
        let why = if why.is_empty() {
            wrote
                .err()
                .map(|e| e.to_string())
                .unwrap_or_else(|| status.to_string())
        } else {
            why.lines().rev().take(4).collect::<Vec<_>>().join(" / ")
        };
        return Err(CliError::Other(format!("ffmpeg failed: {why}")));
    }
    Ok(())
}

/// `audio` as ffmpeg reads it (f32le, the channels interleaved), written
/// a block at a time: a playlist's ten minutes would be 230 MB more held
/// at once.
fn write_pcm(path: &Path, audio: &Audio) -> std::io::Result<()> {
    let mut out = std::io::BufWriter::with_capacity(1 << 20, std::fs::File::create(path)?);
    for (l, r) in audio.left.iter().zip(&audio.right) {
        out.write_all(&l.to_le_bytes())?;
        out.write_all(&r.to_le_bytes())?;
    }
    out.flush()
}

#[cfg(test)]
mod tests {
    use super::*;
    use image::RgbImage;

    fn anim(frames: usize, delay_ms: u32) -> Animation {
        Animation {
            frames: (0..frames)
                .map(|i| RgbImage::from_pixel(64, 64, image::Rgb([i as u8 * 10, 40, 90])))
                .collect(),
            delay_ms,
        }
    }

    #[test]
    fn the_portrait_panel_sits_where_every_platform_leaves_clear() {
        let l = Layout::new(Aspect::Portrait, true);
        assert_eq!((l.width, l.height, l.scale), (1080, 1920, 10));
        assert_eq!(l.panel, (220, 448));
        let (x0, y0) = (l.panel.0 - l.bezel, l.panel.1 - l.bezel);
        let (x1, y1) = (
            x0 + l.panel_side() + 2 * l.bezel,
            y0 + l.panel_side() + 2 * l.bezel,
        );
        assert!(x0 >= 120 && x1 <= 888 && y0 >= 288 && y1 <= 1248);
        assert!(l.title_band.0 >= 288 && l.title_band.1 <= y0);
        assert!(l.site_band.0 >= y1 && l.site_band.1 <= 1248);
        assert!(540 + l.text_width / 2 <= 888);
    }

    #[test]
    fn every_edge_is_on_an_even_pixel() {
        for (aspect, text) in [
            (Aspect::Portrait, true),
            (Aspect::Square, true),
            (Aspect::Square, false),
        ] {
            let l = Layout::new(aspect, text);
            for v in [l.panel.0, l.panel.1, l.scale, l.bezel, l.width, l.height] {
                assert_eq!(v % 2, 0, "{aspect:?} {text}");
            }
            assert_eq!(l.panel.0 * 2 + l.panel_side(), l.width, "centred");
        }
    }

    #[test]
    fn panel_pixels_become_square_blocks_and_the_backdrop_stays_dark() {
        let l = Layout::new(Aspect::Portrait, false);
        let mut a = anim(1, 100);
        a.frames[0].put_pixel(3, 5, image::Rgb([250, 10, 10]));
        let look = Look::from_design(&a);
        let stage = Stage::new(l, &look, None, None);
        let mut out = Vec::new();
        stage.compose(&a.frames[0], &mut out);
        let at = |x: u32, y: u32| {
            let i = ((y * l.width + x) * 3) as usize;
            [out[i], out[i + 1], out[i + 2]]
        };
        for dy in 0..10 {
            for dx in 0..10 {
                assert_eq!(at(220 + 30 + dx, 448 + 50 + dy), [250, 10, 10]);
            }
        }
        assert_eq!(at(220 + 40, 448 + 50), [0, 40, 90]);
        let corner = at(10, 10);
        assert!(corner.iter().all(|c| *c < 90), "{corner:?}");
    }

    #[test]
    fn captions_fit_their_width_and_band() {
        let l = Layout::new(Aspect::Portrait, true);
        let (scale, text) = fit("Fireworks over the Porch", l.text_width, 6, 2);
        let (w, h) = font::measure(&text, Font::Small, scale);
        assert!(w <= l.text_width && h <= l.title_band.1 - l.title_band.0);
        let (scale, text) = fit(SITE, l.text_width, 4, 1);
        assert_eq!(text.lines().count(), 1);
        assert!(font::measure(&text, Font::Small, scale).0 <= l.text_width);
        for aspect in [Aspect::Portrait, Aspect::Square] {
            let l = Layout::new(aspect, true);
            assert!(l.fits("Fireworks over the Porch", Line::Title));
            assert!(l.fits(SITE, Line::Site));
            assert!(!l.fits(&"A long title ".repeat(30), Line::Title));
            assert!(!l.fits(&"x".repeat(120), Line::Site));
        }
    }

    #[test]
    fn a_tune_ends_the_video_at_a_phrase_after_whole_loops() {
        let song = crate::sound::song("hearth").unwrap();
        let a = anim(16, 140);
        let t = timing(loop_seconds(&a), false, Some(&song), TARGET_SECONDS);
        assert!(t.seamless);
        assert!((12.0..=20.0).contains(&t.seconds), "{t:?}");
        assert_eq!(t.loops.fract(), 0.0);
        assert!((t.stretch - 1.0).abs() <= MAX_STRETCH + 0.01, "{t:?}");
        let end = t.music_end.unwrap();
        assert!((end - t.seconds).abs() < 1.0 / FPS as f64);
        let ends: Vec<f64> = song.boundaries(20.0).iter().map(|b| b.0).collect();
        assert!(ends.contains(&end));
        assert_eq!(
            t.anim_frame(t.frames - 1, &a),
            15,
            "the last frame ends a loop"
        );
        assert_eq!(t.anim_frame(t.frames, &a), 0);
    }

    #[test]
    fn without_a_tune_the_video_is_the_whole_loops_nearest_the_target() {
        let a = anim(10, 400);
        let t = timing(loop_seconds(&a), false, None, TARGET_SECONDS);
        assert_eq!(t.seconds, 16.0);
        assert_eq!(t.loops, 4.0);
        assert!(!t.seamless && t.music_end.is_none());
        // 2 × 2.24 s is 134.4 video frames: 134, and the animation a hair
        // faster, so the second loop still ends on the last frame.
        let a = anim(16, 140);
        let t = timing(loop_seconds(&a), false, None, 5.0);
        assert_eq!((t.frames, t.loops), (134, 2.0));
        assert_eq!(t.anim_frame(t.frames - 1, &a), 15);
        assert_eq!(t.anim_frame(t.frames, &a), 0);
        let still = timing(0.1, true, None, 15.0);
        assert_eq!(still.frames, 450);
    }

    #[test]
    fn a_long_target_keeps_its_own_window() {
        assert_eq!(window(15.0), (12.0, 20.0));
        let song = crate::sound::song("hearth").unwrap();
        let t = timing(2.24, false, Some(&song), 30.0);
        assert!((24.0..=40.0).contains(&t.seconds), "{t:?}");
    }

    #[test]
    fn the_music_lasts_exactly_as_long_as_the_picture() {
        let song = crate::sound::song("hearth").unwrap();
        let t = timing(2.24, false, Some(&song), TARGET_SECONDS);
        let (a, gain) = music(&song, &t, 0.35, Gain::Auto);
        assert_eq!(a.left.len(), t.frames * SAMPLES_PER_FRAME);
        let (rms, peak) = crate::sound::levels(&a);
        assert!(peak <= PEAK_CEILING_DB + 0.01, "{peak}");
        assert!(rms <= AUTO_RMS_DB + 0.01 && rms > -30.0, "{rms}");
        assert!(gain > 0.0);
        let (same, none) = music(&song, &t, 0.35, Gain::Db(0.0));
        assert_eq!(none, 0.0);
        assert!(crate::sound::levels(&same).0 < rms);
    }

    #[test]
    fn the_seam_fade_is_a_raised_cosine_at_each_end_and_nothing_between() {
        let fade = (SEAM_FADE * SAMPLE_RATE as f64) as usize;
        let mut ch = vec![1.0f32; 10_000];
        fade_seam(&mut ch);
        let n = ch.len();
        for k in 0..fade {
            let w = 0.5 - 0.5 * (std::f32::consts::PI * k as f32 / fade as f32).cos();
            assert!((ch[k] - w).abs() < 1e-6, "in at {k}: {}", ch[k]);
            assert!((ch[n - 1 - k] - w).abs() < 1e-6, "out at {k}");
        }
        assert_eq!((ch[0], ch[n - 1]), (0.0, 0.0));
        assert!((ch[fade / 2] - 0.5).abs() < 0.01);
        assert!(ch[fade..n - fade].iter().all(|&v| v == 1.0));
    }

    #[test]
    fn only_a_seamless_loops_music_is_faded_at_the_seam() {
        let song = crate::sound::song("hearth").unwrap();
        let t = timing(2.24, false, Some(&song), TARGET_SECONDS);
        assert!(t.seamless, "{t:?}");
        let fade = (SEAM_FADE * SAMPLE_RATE as f64) as usize;
        let (a, _) = music(&song, &t, 0.35, Gain::Db(0.0));
        let n = a.left.len();
        for ch in [&a.left, &a.right] {
            assert_eq!((ch[0], ch[n - 1]), (0.0, 0.0));
        }
        // Music that stops and fades out starts as the chip plays it.
        let stops = Timing {
            seamless: false,
            ..t.clone()
        };
        let (b, _) = music(&song, &stops, 0.35, Gain::Db(0.0));
        let raw = chip::render(
            &song,
            &RenderOpts {
                sample_rate: SAMPLE_RATE,
                music_end: t.music_end.unwrap(),
                total: t.seconds,
                volume: 0.35,
                fade_out: 0.0,
                noise_offset: None,
                start_at: 0.0,
            },
        );
        for (ch, raw) in [(&b.left, &raw.left), (&b.right, &raw.right)] {
            assert!(
                ch[..2 * fade] == raw[..2 * fade],
                "music that stops was faded in"
            );
        }
    }

    #[test]
    fn gain_reads_auto_or_decibels() {
        assert_eq!("auto".parse::<Gain>(), Ok(Gain::Auto));
        assert_eq!("-3".parse::<Gain>(), Ok(Gain::Db(-3.0)));
        assert_eq!("6dB".parse::<Gain>(), Ok(Gain::Db(6.0)));
        assert!("loud".parse::<Gain>().is_err());
        assert!("90".parse::<Gain>().is_err());
    }

    #[test]
    fn a_backdrop_is_one_colour_or_two() {
        let one = Look::parse("#102030").unwrap();
        assert_eq!(
            (one.top, one.bottom, one.glow),
            ([16, 32, 48], [16, 32, 48], None)
        );
        let two = Look::parse("black, #ffffff").unwrap();
        assert_eq!((two.top, two.bottom), ([0, 0, 0], [255, 255, 255]));
        assert!(Look::parse("a,b,c").is_err());
    }
}
