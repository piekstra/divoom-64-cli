//! The scene check: defects a person would see on the panel, found before
//! anything is sent. `show`, `text`, `ambient set`, `publish` and MCP's
//! `pixoo_show` refuse what has an error unless the check is overridden;
//! `pixoo check` and the previews report the same findings.
//!
//! It works on what the renderer draws, layer by layer (`scene::trace`),
//! so every layer type is measured the same way.

use image::RgbImage;
use pk_cli_core::CliError;
use serde::Serialize;

use super::font::{self, Align, Font};
use super::scene::{self, Context, Layer, Scene, Trace};
use super::SIZE;

pub const SCHEMA: &str = "pixoo-check/v1";

/// A gap this many rows or fewer between a thing's lowest pixels and the
/// surface under them reads as a near miss: the thing floats.
const NEAR_MISS_ROWS: i32 = 4;

/// Below this contrast ratio (WCAG's measure, 1 to 21) text is hard to
/// read on the panel.
const MIN_CONTRAST: f64 = 2.0;

/// A layer that paints more than this share of the panel is a backdrop:
/// nothing stands on it.
const BACKDROP_SHARE: f64 = 0.5;

const N: i32 = SIZE as i32;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Purpose {
    /// Shown on the panel (`show`, `text`, `ambient set`, `pixoo_show`).
    Show,
    /// Posted to the Divoom gallery, which gets no panel-drawn text.
    Publish,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Severity {
    /// Stops `show`, `publish` and the rest unless the check is overridden.
    Error,
    /// Reported only.
    Warning,
}

#[derive(Debug, Clone, Serialize)]
pub struct Finding {
    /// floating, text_off_panel, text_overflows_box, text_covered,
    /// low_contrast, panel_text_off_panel, panel_text_overlap,
    /// panel_text_low_contrast, sprite_off_panel, nothing_drawn,
    /// identical_frames, card_too_long or panel_text_left_out.
    pub check: &'static str,
    pub severity: Severity,
    pub message: String,
    /// The layer it is about (an index into `layers`, then `music_layers`).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub layer: Option<usize>,
}

#[derive(Debug, Clone, Serialize)]
pub struct Report {
    pub schema: &'static str,
    /// What was checked: scene, text or media. Pictures are not checked.
    pub checked: &'static str,
    /// No errors.
    pub passed: bool,
    pub errors: usize,
    pub warnings: usize,
    pub findings: Vec<Finding>,
}

impl Report {
    fn new(checked: &'static str, mut findings: Vec<Finding>) -> Self {
        findings.sort_by_key(|f| f.severity != Severity::Error);
        let errors = findings
            .iter()
            .filter(|f| f.severity == Severity::Error)
            .count();
        Report {
            schema: SCHEMA,
            checked,
            passed: errors == 0,
            errors,
            warnings: findings.len() - errors,
            findings,
        }
    }

    /// Nothing to check: a picture, GIF or video.
    pub fn media() -> Self {
        Report::new("media", Vec::new())
    }

    /// Refuse when there is an error, unless `override_check`.
    pub fn gate(&self, override_check: bool, flag: &str) -> Result<(), CliError> {
        if self.passed || override_check {
            return Ok(());
        }
        let lines: Vec<String> = self
            .findings
            .iter()
            .filter(|f| f.severity == Severity::Error)
            .map(|f| format!("- {}", f.message))
            .collect();
        // The override goes in the message: an MCP error carries no remedy.
        Err(CliError::Usage(format!(
            "the check found {} problem(s) a viewer would see:\n{}\nfix them, or send it anyway \
             with {flag}",
            self.errors,
            lines.join("\n")
        ))
        .with_remedy("`pixoo preview` shows the frames; `pixoo check` lists the problems"))
    }

    /// Every finding, one line each: "error: …" or "warning: …".
    pub fn lines(&self) -> Vec<String> {
        self.findings
            .iter()
            .map(|f| {
                let level = match f.severity {
                    Severity::Error => "error",
                    Severity::Warning => "warning",
                };
                format!("{level}: {}", f.message)
            })
            .collect()
    }

    /// The warnings, one line each, for stderr.
    pub fn warning_lines(&self) -> Vec<String> {
        self.findings
            .iter()
            .filter(|f| f.severity == Severity::Warning)
            .map(|f| format!("check: {}", f.message))
            .collect()
    }
}

/// Check a scene as it will be drawn, and again with its `music_layers`.
pub fn scene(s: &Scene, ctx: &Context, purpose: Purpose) -> Result<Report, CliError> {
    let mut findings = run(s, ctx, None)?;
    if !s.music_layers.is_empty() {
        findings.extend(run(&s.with_music(), ctx, Some(s.layers.len()))?);
    }
    if purpose == Purpose::Publish && !s.device_text.is_empty() {
        let kinds: Vec<String> = s.device_text.iter().map(kind_name).collect();
        findings.push(Finding {
            check: "panel_text_left_out",
            severity: Severity::Warning,
            message: format!(
                "the gallery upload leaves out the panel-drawn text ({}); the space it takes \
                 on the panel shows what is under it (`pixoo preview --as-published`)",
                kinds.join(", ")
            ),
            layer: None,
        });
    }
    Ok(Report::new("scene", findings))
}

/// Check words on a plain card (`pixoo text`): they must fit the panel.
pub fn card(text: &str, f: Font, scale: u32) -> Report {
    let scale = scale.max(1);
    let lines = super::wrap(text, f, scale, SIZE as u32 - 2);
    let mut findings = Vec::new();
    for line in &lines {
        let (w, _) = font::measure(line, f, scale);
        if w > SIZE as u32 {
            findings.push(Finding {
                check: "card_too_long",
                severity: Severity::Error,
                message: format!(
                    "\"{line}\" is {w} px wide and the panel 64: it is cut off; \
                     use a smaller scale or a shorter word"
                ),
                layer: None,
            });
        }
    }
    let (_, h) = font::measure(&lines.join("\n"), f, scale);
    if h > SIZE as u32 {
        findings.push(Finding {
            check: "card_too_long",
            severity: Severity::Error,
            message: format!(
                "the words take {} lines, {h} rows, and the panel has 64: the start and end \
                 are cut off; shorten them or use a smaller scale",
                lines.len()
            ),
            layer: None,
        });
    }
    Report::new("text", findings)
}

/// The checks over one version of the scene. With `music_from`, only
/// findings that involve a music layer (index at or past it) are kept,
/// the rest having been reported for the scene without music.
fn run(s: &Scene, ctx: &Context, music_from: Option<usize>) -> Result<Vec<Finding>, CliError> {
    let tr = scene::trace(s, ctx)?;
    let names = Names {
        layers: &s.layers,
        music_from,
    };
    let mut out = Vec::new();
    nothing_drawn(&tr, &mut out);
    identical_frames(s, &tr, &mut out);
    floating(s, &tr, &names, &mut out);
    text_fit(s, ctx, &names, &mut out);
    text_covered(s, &tr, &names, &mut out);
    text_contrast(s, &tr, &names, &mut out);
    panel_text(s, ctx, &tr, &names, &mut out);
    sprite_off_panel(s, &names, &mut out);
    Ok(match music_from {
        None => out,
        Some(m) => out
            .into_iter()
            .filter(|f| f.layer.is_some_and(|l| l >= m))
            .map(|mut f| {
                f.message.push_str(" (while music plays)");
                f
            })
            .collect(),
    })
}

/// How a layer is named in a message.
struct Names<'a> {
    layers: &'a [Layer],
    music_from: Option<usize>,
}

impl Names<'_> {
    fn of(&self, i: usize) -> String {
        let (what, x, y) = match &self.layers[i] {
            Layer::Image { at, .. } => ("image", at.x, at.y),
            Layer::Text { at, .. } => ("text", at.x, at.y),
            Layer::Effect { at, .. } => ("effect", at.x, at.y),
            Layer::Rect { at, .. } => ("rect", at.x, at.y),
            Layer::Line { from, .. } => ("line", from[0], from[1]),
            Layer::Circle { x, y, .. } => ("circle", *x, *y),
            Layer::Pattern { at, .. } => ("pattern", at.x, at.y),
            Layer::Sprite { x, y, .. } => ("sprite", *x, *y),
        };
        match self.music_from {
            Some(m) if i >= m => format!("music layer {} ({what} at {x},{y})", i - m),
            _ => format!("layer {i} ({what} at {x},{y})"),
        }
    }
}

fn at(x: i32, y: i32) -> usize {
    (y * N + x) as usize
}

fn is_effect(l: &Layer) -> bool {
    matches!(l, Layer::Effect { .. })
}

fn is_backdrop(covered: &[bool]) -> bool {
    covered.iter().filter(|c| **c).count() as f64 > BACKDROP_SHARE * (N * N) as f64
}

fn nothing_drawn(tr: &Trace, out: &mut Vec<Finding>) {
    let first = tr.frames[0].get_pixel(0, 0);
    if tr.frames.iter().all(|f| f.pixels().all(|p| p == first)) {
        out.push(Finding {
            check: "nothing_drawn",
            severity: Severity::Error,
            message: format!(
                "every pixel of every frame is #{:02X}{:02X}{:02X}: nothing is drawn",
                first[0], first[1], first[2]
            ),
            layer: None,
        });
    }
}

fn identical_frames(s: &Scene, tr: &Trace, out: &mut Vec<Finding>) {
    let n = tr.frames.len();
    if s.frames.is_some_and(|f| f > 1) && tr.frames.iter().all(|f| *f == tr.frames[0]) {
        out.push(Finding {
            check: "identical_frames",
            severity: Severity::Warning,
            message: format!(
                "all {n} frames are the same: \"frames\": 1 shows the same and uploads {n} times faster"
            ),
            layer: None,
        });
    }
}

/// A surface something can stand on: a filled rect, a pattern, a level line.
/// Returns (first column, past the last column, top row).
fn surface(l: &Layer) -> Option<(i32, i32, i32)> {
    match l {
        Layer::Rect { at, fill, .. } if fill.unwrap_or(true) => {
            let w = at.w.unwrap_or((N - at.x).max(1) as u32) as i32;
            Some((at.x, at.x + w, at.y))
        }
        Layer::Pattern { at, .. } => {
            let w = at.w.unwrap_or((N - at.x).max(1) as u32) as i32;
            Some((at.x, at.x + w, at.y))
        }
        Layer::Line { from, to, .. } if from[1] == to[1] => {
            Some((from[0].min(to[0]), from[0].max(to[0]) + 1, from[1]))
        }
        _ => None,
    }
}

/// A sprite, picture or disc whose lowest pixels hang a few rows above a
/// surface they sit over, with nothing in between, in every frame it shows.
fn floating(s: &Scene, tr: &Trace, names: &Names, out: &mut Vec<Finding>) {
    let surfaces: Vec<(usize, (i32, i32, i32))> = s
        .layers
        .iter()
        .enumerate()
        .filter_map(|(j, l)| surface(l).map(|g| (j, g)))
        .collect();
    'layer: for (i, l) in s.layers.iter().enumerate() {
        if !matches!(
            l,
            Layer::Sprite { .. } | Layer::Image { .. } | Layer::Circle { .. }
        ) {
            continue;
        }
        let mut seen: Option<(usize, i32)> = None;
        for frame in &tr.layers {
            let d = &frame[i];
            let Some(bottom) = (0..N).rev().find(|y| (0..N).any(|x| d.covered[at(x, *y)])) else {
                continue;
            };
            let feet: Vec<i32> = (0..N).filter(|x| d.covered[at(*x, bottom)]).collect();
            if bottom + 1 >= N {
                continue 'layer;
            }
            // Something directly under a foot holds it up.
            let held = feet.iter().any(|x| {
                frame.iter().enumerate().any(|(k, dk)| {
                    k != i
                        && !is_effect(&s.layers[k])
                        && !is_backdrop(&dk.covered)
                        && dk.covered[at(*x, bottom + 1)]
                })
            });
            if held {
                continue 'layer;
            }
            let under = surfaces
                .iter()
                .filter(|(j, (x0, x1, top))| {
                    *j != i && *top > bottom && feet.iter().all(|x| x >= x0 && x < x1)
                })
                .min_by_key(|(_, (_, _, top))| *top);
            match under {
                Some((j, (_, _, top))) if (1..=NEAR_MISS_ROWS).contains(&(top - bottom - 1)) => {
                    seen.get_or_insert((*j, top - bottom - 1));
                }
                _ => continue 'layer,
            }
        }
        if let Some((j, gap)) = seen {
            out.push(Finding {
                check: "floating",
                severity: Severity::Error,
                message: format!(
                    "{} floats {gap} row(s) above {}: move it down {gap} to stand on it",
                    names.of(i),
                    names.of(j)
                ),
                layer: Some(i),
            });
        }
    }
}

/// Text (not scrolling) that runs off the panel, or past the box it was given.
fn text_fit(s: &Scene, ctx: &Context, names: &Names, out: &mut Vec<Finding>) {
    for (i, l) in s.layers.iter().enumerate() {
        let Layer::Text {
            text,
            at: a,
            font: f,
            scale,
            align,
            scroll,
            wrap,
            ..
        } = l
        else {
            continue;
        };
        if scroll.unwrap_or(false) {
            continue;
        }
        let f = f.unwrap_or_default();
        let scale = scale.unwrap_or(1).max(1);
        let align = align.unwrap_or_default();
        let mut words = scene::substitute(text, ctx);
        if wrap.unwrap_or(false) {
            let bw = a.w.unwrap_or((N - a.x).max(1) as u32);
            words = super::wrap(&words, f, scale, bw).join("\n");
        }
        let (tw, th) = font::measure(&words, f, scale);
        let box_w =
            a.w.or_else(|| (align != Align::Left).then(|| (N - a.x).max(0) as u32))
                .unwrap_or(tw) as i32;
        let data = font::data(f);
        let (mut left, mut right) = (i32::MAX, i32::MIN);
        for line in words.split('\n') {
            let lw = (data.line_width(line) * scale) as i32;
            let lx = match align {
                Align::Left => a.x,
                Align::Center => a.x + (box_w - lw) / 2,
                Align::Right => a.x + box_w - lw,
            };
            left = left.min(lx);
            right = right.max(lx + lw);
        }
        let bottom = a.y + th as i32;
        if left < 0 || right > N || a.y < 0 || bottom > N {
            out.push(Finding {
                check: "text_off_panel",
                severity: Severity::Error,
                message: format!(
                    "{} \"{}\" spans columns {left} to {} and rows {} to {}: the panel is 0 to 63, \
                     so part of it is cut off",
                    names.of(i),
                    words.replace('\n', " "),
                    right - 1,
                    a.y,
                    bottom - 1
                ),
                layer: Some(i),
            });
            continue;
        }
        if a.w.is_some_and(|w| tw > w) || a.h.is_some_and(|h| th > h) {
            out.push(Finding {
                check: "text_overflows_box",
                severity: Severity::Warning,
                message: format!(
                    "{} needs {tw} by {th} px, more than its box ({} by {})",
                    names.of(i),
                    a.w.map_or("any".into(), |w| w.to_string()),
                    a.h.map_or("any".into(), |h| h.to_string()),
                ),
                layer: Some(i),
            });
        }
    }
}

/// Text that a layer drawn after it paints over.
fn text_covered(s: &Scene, tr: &Trace, names: &Names, out: &mut Vec<Finding>) {
    for (i, l) in s.layers.iter().enumerate() {
        if !matches!(l, Layer::Text { .. }) {
            continue;
        }
        // The first later layer that covers part of it, and in how many frames.
        let mut cover: Option<(usize, usize)> = None;
        let mut shown = 0;
        for frame in &tr.layers {
            let mine = &frame[i].covered;
            if !mine.iter().any(|c| *c) {
                continue;
            }
            shown += 1;
            let over = (i + 1..s.layers.len()).find(|k| {
                !is_effect(&s.layers[*k])
                    && frame[*k].covered.iter().zip(mine).any(|(a, b)| *a && *b)
            });
            if let Some(k) = over {
                let c = cover.get_or_insert((k, 0));
                c.1 += 1;
            }
        }
        if let Some((k, frames)) = cover {
            let all = frames == shown;
            out.push(Finding {
                check: "text_covered",
                severity: if all {
                    Severity::Error
                } else {
                    Severity::Warning
                },
                message: format!(
                    "{} paints over part of {}{}",
                    names.of(k),
                    names.of(i),
                    if all {
                        String::new()
                    } else {
                        format!(" in {frames} of {shown} frames")
                    }
                ),
                layer: Some(k.max(i)),
            });
        }
    }
}

/// WCAG relative luminance.
fn luminance(c: [u8; 3]) -> f64 {
    let lin = |v: u8| {
        let v = v as f64 / 255.0;
        if v <= 0.04045 {
            v / 12.92
        } else {
            ((v + 0.055) / 1.055).powf(2.4)
        }
    };
    0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2])
}

/// WCAG contrast ratio, 1 to 21.
pub fn contrast(a: [u8; 3], b: [u8; 3]) -> f64 {
    let (la, lb) = (luminance(a), luminance(b));
    (la.max(lb) + 0.05) / (la.min(lb) + 0.05)
}

fn median(mut v: Vec<f64>) -> Option<f64> {
    if v.is_empty() {
        return None;
    }
    v.sort_by(|a, b| a.total_cmp(b));
    Some(v[v.len() / 2])
}

/// The most common colour among the given pixels of `img`.
fn main_color(img: &RgbImage, mask: &[bool]) -> Option<[u8; 3]> {
    let mut counts: std::collections::HashMap<[u8; 3], usize> = Default::default();
    for (p, m) in img.pixels().zip(mask) {
        if *m {
            *counts.entry(p.0).or_default() += 1;
        }
    }
    counts.into_iter().max_by_key(|(_, n)| *n).map(|(c, _)| c)
}

fn hex(c: [u8; 3]) -> String {
    format!("#{:02X}{:02X}{:02X}", c[0], c[1], c[2])
}

/// Text without an outline or shadow that is too close in brightness to
/// what is under it.
fn text_contrast(s: &Scene, tr: &Trace, names: &Names, out: &mut Vec<Finding>) {
    for (i, l) in s.layers.iter().enumerate() {
        let Layer::Text {
            outline, shadow, ..
        } = l
        else {
            continue;
        };
        if outline.is_some() || shadow.is_some() {
            continue;
        }
        let mut ratios = Vec::new();
        let mut pair = None;
        for frame in &tr.layers {
            let d = &frame[i];
            let (Some(below), Some(ink)) = (&d.below, main_color(&d.colors, &d.covered)) else {
                continue;
            };
            for (p, m) in below.pixels().zip(&d.covered) {
                if *m {
                    ratios.push(contrast(ink, p.0));
                    pair.get_or_insert((ink, p.0));
                }
            }
        }
        if let (Some(r), Some((ink, under))) = (median(ratios), pair) {
            if r < MIN_CONTRAST {
                out.push(Finding {
                    check: "low_contrast",
                    severity: Severity::Error,
                    message: format!(
                        "{}, {} on {}, has a contrast of {r:.1}:1, under {MIN_CONTRAST}:1: hard \
                         to read; pick a lighter or darker colour, or add an outline",
                        names.of(i),
                        hex(ink),
                        hex(under)
                    ),
                    layer: Some(i),
                });
            }
        }
    }
}

/// A panel-drawn text's kind as scenes spell it: clock, month_day.
fn kind_name(d: &scene::DeviceText) -> String {
    serde_json::to_value(d.kind)
        .ok()
        .and_then(|v| v.as_str().map(str::to_string))
        .unwrap_or_default()
}

/// Where the panel draws a piece of its own text, roughly, as a mask.
fn panel_text_mask(d: &scene::DeviceText, ctx: &Context) -> Vec<bool> {
    let mut f = vec![RgbImage::new(SIZE as u32, SIZE as u32)];
    let mut white = d.clone();
    white.color = Some("#FFFFFF".into());
    scene::overlay_device_text(&mut f, std::slice::from_ref(&white), &ctx.now);
    f[0].pixels().map(|p| p[0] > 127).collect()
}

fn grow(mask: &[bool]) -> Vec<bool> {
    let mut out = mask.to_vec();
    for y in 0..N {
        for x in 0..N {
            if !mask[at(x, y)] {
                continue;
            }
            for (dx, dy) in [(-1, 0), (1, 0), (0, -1), (0, 1)] {
                let (nx, ny) = (x + dx, y + dy);
                if (0..N).contains(&nx) && (0..N).contains(&ny) {
                    out[at(nx, ny)] = true;
                }
            }
        }
    }
    out
}

/// The panel-drawn clock, date and the like: on the panel, clear of drawn
/// things and of each other, and readable on what is under them.
fn panel_text(s: &Scene, ctx: &Context, tr: &Trace, names: &Names, out: &mut Vec<Finding>) {
    let masks: Vec<Vec<bool>> = s
        .device_text
        .iter()
        .map(|d| panel_text_mask(d, ctx))
        .collect();
    let label = |k: usize| format!("the panel-drawn {}", kind_name(&s.device_text[k]));
    for (k, d) in s.device_text.iter().enumerate() {
        let sample = d.kind.sample(&ctx.now, d.text.as_deref());
        let f = if d.font == Some(18) {
            Font::Tiny
        } else {
            Font::Small
        };
        let lw = font::measure(&sample, f, 1).0 as i32;
        let box_w = d.w.unwrap_or(SIZE as u32 - d.x.min(63)) as i32;
        let lx = d.x as i32
            + match d.align.unwrap_or_default() {
                Align::Left => 0,
                Align::Center => (box_w - lw) / 2,
                Align::Right => box_w - lw,
            };
        let tall = match d.font {
            Some(22) => 11,
            Some(18) => 5,
            _ => 7,
        };
        if lx < 0 || lx + lw > N || d.y as i32 + tall > N {
            out.push(Finding {
                check: "panel_text_off_panel",
                severity: Severity::Error,
                message: format!(
                    "{} (\"{sample}\") spans columns {lx} to {} and rows {} to {}: part of it is \
                     off the panel",
                    label(k),
                    lx + lw - 1,
                    d.y,
                    d.y as i32 + tall - 1
                ),
                layer: None,
            });
        }
        let near = grow(&masks[k]);
        // Other panel text too close.
        for (j, other) in masks.iter().enumerate().skip(k + 1) {
            if other.iter().zip(&near).any(|(a, b)| *a && *b) {
                out.push(Finding {
                    check: "panel_text_overlap",
                    severity: Severity::Error,
                    message: format!(
                        "{} and {} touch or overlap: keep a row or column between them",
                        label(k),
                        label(j)
                    ),
                    layer: None,
                });
            }
        }
        // Drawn things under or against it.
        let mut hit: Option<usize> = None;
        for frame in &tr.layers {
            if let Some(i) = frame.iter().enumerate().position(|(i, dl)| {
                matches!(
                    s.layers[i],
                    Layer::Sprite { .. }
                        | Layer::Image { .. }
                        | Layer::Circle { .. }
                        | Layer::Text { .. }
                        | Layer::Line { .. }
                ) && !is_backdrop(&dl.covered)
                    && dl.covered.iter().zip(&near).any(|(a, b)| *a && *b)
            }) {
                hit = Some(i);
                break;
            }
        }
        if let Some(i) = hit {
            out.push(Finding {
                check: "panel_text_overlap",
                severity: Severity::Error,
                message: format!(
                    "{} touches or overlaps {}: keep a pixel between them",
                    label(k),
                    names.of(i)
                ),
                layer: Some(i),
            });
        }
        let ink = d
            .color
            .as_deref()
            .and_then(|c| super::color::parse(c).ok())
            .unwrap_or([255, 255, 255]);
        let mut ratios = Vec::new();
        let mut under = None;
        for frame in &tr.frames {
            for (p, m) in frame.pixels().zip(&masks[k]) {
                if *m {
                    ratios.push(contrast(ink, p.0));
                    under.get_or_insert(p.0);
                }
            }
        }
        if let (Some(r), Some(u)) = (median(ratios), under) {
            if r < MIN_CONTRAST {
                out.push(Finding {
                    check: "panel_text_low_contrast",
                    severity: Severity::Error,
                    message: format!(
                        "{}, {} on {}, has a contrast of {r:.1}:1, under {MIN_CONTRAST}:1: hard \
                         to read",
                        label(k),
                        hex(ink),
                        hex(u)
                    ),
                    layer: None,
                });
            }
        }
    }
}

/// A sprite that does not move but is partly off the panel.
fn sprite_off_panel(s: &Scene, names: &Names, out: &mut Vec<Finding>) {
    for (i, l) in s.layers.iter().enumerate() {
        let Layer::Sprite {
            x,
            y,
            rows,
            scale,
            to: None,
            ..
        } = l
        else {
            continue;
        };
        let sc = scale.unwrap_or(1).max(1) as i32;
        let w = rows.iter().map(|r| r.chars().count()).max().unwrap_or(0) as i32 * sc;
        let h = rows.len() as i32 * sc;
        if *x < 0 || *y < 0 || x + w > N || y + h > N {
            out.push(Finding {
                check: "sprite_off_panel",
                severity: Severity::Warning,
                message: format!(
                    "{} is {w} by {h} px and part of it is off the panel",
                    names.of(i)
                ),
                layer: Some(i),
            });
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn check(v: serde_json::Value) -> Report {
        let s = Scene::parse(v).unwrap();
        scene(&s, &Context::new("."), Purpose::Show).unwrap()
    }

    fn checks(r: &Report) -> Vec<(&'static str, Severity)> {
        r.findings.iter().map(|f| (f.check, f.severity)).collect()
    }

    fn pine(x: i32, y: i32) -> serde_json::Value {
        json!({"type": "sprite", "x": x, "y": y,
            "rows": ["..w..", ".ggg.", "ggggg", "..b.."],
            "legend": {"g": "#1F5A3A", "w": "#E8F0FF", "b": "#4A2A14"}})
    }

    fn ground_with(trees: Vec<serde_json::Value>) -> serde_json::Value {
        let mut layers =
            vec![json!({"type": "rect", "x": 0, "y": 54, "w": 64, "h": 10, "color": "#DCE6F5"})];
        layers.extend(trees);
        json!({"background": "#101830", "layers": layers})
    }

    #[test]
    fn a_tree_a_few_rows_above_the_ground_floats() {
        // The pine is 4 rows tall: at y 46 its trunk is on row 49, 4 above the snow.
        let r = check(ground_with(vec![pine(10, 46)]));
        assert_eq!(checks(&r), vec![("floating", Severity::Error)]);
        assert!(
            r.findings[0].message.contains("floats 4 row(s)"),
            "{}",
            r.findings[0].message
        );
        assert!(!r.passed);

        // On the ground, in it, or well clear of it (a bird), it does not.
        for y in [50, 52, 30] {
            let r = check(ground_with(vec![pine(10, y)]));
            assert!(r.passed, "y {y}: {:?}", r.findings);
        }
    }

    #[test]
    fn something_under_its_feet_holds_it_up() {
        // A crate (rows 47-53) between the pine (trunk on row 46) and the ground.
        let crate_ = json!({"type": "sprite", "x": 9, "y": 47,
            "rows": vec!["ccccccc"; 7], "legend": {"c": "#8A5A2B"}});
        let r = check(ground_with(vec![crate_, pine(10, 43)]));
        assert!(r.passed, "{:?}", r.findings);
    }

    #[test]
    fn text_off_the_panel_or_painted_over_is_an_error() {
        let r = check(json!({"layers": [
            {"type": "text", "text": "MERRY CHRISTMAS EVERYONE", "x": 2, "y": 2}
        ]}));
        assert_eq!(checks(&r), vec![("text_off_panel", Severity::Error)]);

        let r = check(json!({"layers": [
            {"type": "text", "text": "HI", "x": 2, "y": 2},
            {"type": "rect", "x": 0, "y": 0, "w": 10, "h": 10, "color": "#FF0000"}
        ]}));
        assert_eq!(checks(&r), vec![("text_covered", Severity::Error)]);
    }

    #[test]
    fn text_close_in_brightness_to_its_background_is_an_error() {
        let r = check(json!({"background": "#202020", "layers": [
            {"type": "text", "text": "HI", "x": 2, "y": 2, "color": "#303030"}
        ]}));
        assert_eq!(checks(&r), vec![("low_contrast", Severity::Error)]);
        // An outline carries it.
        let r = check(json!({"background": "#202020", "layers": [
            {"type": "text", "text": "HI", "x": 2, "y": 2, "color": "#303030", "outline": "#FFFFFF"}
        ]}));
        assert!(r.passed, "{:?}", r.findings);
        assert!(contrast([255, 255, 255], [0, 0, 0]) > 20.9);
    }

    #[test]
    fn the_panel_clock_must_be_clear_readable_and_on_the_panel() {
        let clock = |x: u32, y: u32, color: &str| json!({"kind": "clock", "x": x, "y": y, "w": 64 - x, "font": 22, "color": color});
        let r = check(
            json!({"background": "#000000", "device_text": [clock(0, 2, "#FFFFFF")],
            "layers": [{"type": "rect", "x": 0, "y": 40, "w": 64, "h": 24, "color": "#204020"}]}),
        );
        assert!(r.passed, "{:?}", r.findings);

        // A sprite right under the digits.
        let r = check(
            json!({"background": "#000000", "device_text": [clock(0, 2, "#FFFFFF")],
            "layers": [{"type": "sprite", "x": 20, "y": 6, "rows": ["xxxx"], "legend": {"x": "#FF0000"}}]}),
        );
        assert!(
            checks(&r).contains(&("panel_text_overlap", Severity::Error)),
            "{:?}",
            r.findings
        );

        // Dark grey on black.
        let r = check(json!({"background": "#000000", "device_text": [clock(0, 2, "#222222")]}));
        assert!(checks(&r).contains(&("panel_text_low_contrast", Severity::Error)));

        // Rows 58-68: off the bottom.
        let r = check(json!({"background": "#000000", "device_text": [clock(0, 58, "#FFFFFF")]}));
        assert!(checks(&r).contains(&("panel_text_off_panel", Severity::Error)));
    }

    #[test]
    fn a_blank_scene_and_a_still_loop_are_reported() {
        let r = check(json!({"background": "#000000", "layers": []}));
        assert_eq!(checks(&r), vec![("nothing_drawn", Severity::Error)]);
        let r = check(json!({"frames": 8, "layers": [pine(10, 50)]}));
        assert_eq!(checks(&r), vec![("identical_frames", Severity::Warning)]);
        assert!(r.passed);
    }

    #[test]
    fn a_publish_says_the_panel_text_is_left_out() {
        let s = Scene::parse(json!({"background": "#000000",
            "device_text": [{"kind": "clock", "x": 0, "y": 2, "font": 22}],
            "layers": [{"type": "rect", "x": 0, "y": 40, "w": 64, "h": 24, "color": "#204020"}]}))
        .unwrap();
        let r = scene(&s, &Context::new("."), Purpose::Publish).unwrap();
        assert_eq!(checks(&r), vec![("panel_text_left_out", Severity::Warning)]);
        assert!(r.passed);
    }

    #[test]
    fn a_card_too_long_for_the_panel_is_an_error() {
        assert!(card("Build passed", Font::Small, 1).passed);
        let long = card("Supercalifragilistic", Font::Small, 2);
        assert_eq!(checks(&long), vec![("card_too_long", Severity::Error)]);
        let tall = card(&"word ".repeat(80), Font::Small, 1);
        assert!(!tall.passed);
    }

    #[test]
    fn every_built_in_template_passes() {
        let mut p = std::collections::HashMap::new();
        p.insert("text".to_string(), "Build passed".to_string());
        for t in super::super::templates::TEMPLATES {
            if t.name.starts_with("now-playing") {
                continue; // needs cover art
            }
            let mine = p
                .iter()
                .filter(|(k, _)| t.params.contains(&k.as_str()))
                .map(|(k, v)| (k.clone(), v.clone()))
                .collect();
            let s = Scene::parse(super::super::templates::build(t.name, &mine).unwrap()).unwrap();
            for purpose in [Purpose::Show, Purpose::Publish] {
                let r = scene(&s, &Context::new("."), purpose).unwrap();
                assert!(r.passed, "{} ({purpose:?}): {:?}", t.name, r.findings);
            }
        }
    }

    #[test]
    fn the_gate_refuses_errors_unless_overridden() {
        let r = check(ground_with(vec![pine(10, 46)]));
        let e = r.gate(false, "--override-check").unwrap_err();
        assert_eq!(e.exit_code(), 2);
        assert!(e.message().contains("floats 4 row(s)"), "{}", e.message());
        assert!(r.gate(true, "--override-check").is_ok());
    }
}
