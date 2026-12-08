//! The scene check: defects a person would see on the panel, found before
//! anything is sent. `show`, `text`, `ambient set`, `publish` and MCP's
//! `pixoo_show` refuse what has an error unless the check is overridden;
//! `pixoo check` and the previews report the same findings.
//!
//! It works on what the renderer draws, layer by layer (`scene::trace`),
//! and on the renderer's own text layout and panel-text footprint, so it
//! judges the picture that is sent.

use image::RgbImage;
use pk_cli_core::{CliError, Reason};
use serde::Serialize;

use super::font::{self, Font};
use super::scene::{self, Context, Layer, Pass, Scene, Trace};
use super::SIZE;

pub const SCHEMA: &str = "pixoo-check/v1";

/// The `error.reason` of a send the check refused (exit 6).
pub const REFUSED: Reason = Reason::Provider("check_failed");

/// `pixoo check`'s exit status when its report has an error. The report is
/// the command's one JSON document, so this is a status and not an error
/// document; it is the family's 1, as `ppr check` exits 1 when it blocks.
/// 2 stays for arguments or a scene that cannot be read.
pub const FAILED_EXIT: i32 = 1;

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

/// What a finding is about. Its name in JSON is the variant in snake_case.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Check {
    Floating,
    TextOffPanel,
    TextOverflowsBox,
    TextCovered,
    LowContrast,
    PanelTextOffPanel,
    PanelTextOverlap,
    PanelTextLowContrast,
    SpriteOffPanel,
    NothingDrawn,
    IdenticalFrames,
    CardTooLong,
    PanelTextLeftOut,
}

#[derive(Debug, Clone, Serialize)]
pub struct Finding {
    pub check: Check,
    pub severity: Severity,
    pub message: String,
    /// The layer it is about (an index into `layers`, then `music_layers`).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub layer: Option<usize>,
}

impl Finding {
    fn error(check: Check, layer: Option<usize>, message: String) -> Self {
        Finding {
            check,
            severity: Severity::Error,
            message,
            layer,
        }
    }

    fn warning(check: Check, layer: Option<usize>, message: String) -> Self {
        Finding {
            severity: Severity::Warning,
            ..Finding::error(check, layer, message)
        }
    }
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

    /// Refuse when there is an error, unless `override_check`. The refusal
    /// is a confirmation the caller has not given (exit 6), with
    /// `error.reason` [`REFUSED`].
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
        Err(CliError::ConfirmationRequired(format!(
            "the check found {} problem(s) a viewer would see:\n{}\nfix them, or send it anyway \
             with {flag}",
            self.errors,
            lines.join("\n")
        ))
        .because(REFUSED)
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

/// Check a scene from its trace (so the frames sent are the frames
/// checked), and again with its `music_layers`, which the daemon draws
/// while music plays.
pub fn traced(s: &Scene, ctx: &Context, tr: &Trace, purpose: Purpose) -> Result<Report, CliError> {
    let mut findings = run(s, ctx, &tr.scene, None)?;
    if let Some((with, pass)) = &tr.music {
        findings.extend(run(with, ctx, pass, Some(s.layers.len()))?);
    }
    if purpose == Purpose::Publish && !s.device_text.is_empty() {
        let kinds: Vec<&str> = s.device_text.iter().map(kind_name).collect();
        findings.push(Finding::warning(
            Check::PanelTextLeftOut,
            None,
            format!(
                "the gallery upload leaves out the panel-drawn text ({}); the space it takes \
                 on the panel shows what is under it (`pixoo preview --as-published`)",
                kinds.join(", ")
            ),
        ));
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
            findings.push(Finding::error(
                Check::CardTooLong,
                None,
                format!(
                    "\"{line}\" is {w} px wide and the panel 64: it is cut off; \
                     use a smaller scale or a shorter word"
                ),
            ));
        }
    }
    let (_, h) = font::measure(&lines.join("\n"), f, scale);
    if h > SIZE as u32 {
        findings.push(Finding::error(
            Check::CardTooLong,
            None,
            format!(
                "the words take {} lines, {h} rows, and the panel has 64: the start and end \
                 are cut off; shorten them or use a smaller scale",
                lines.len()
            ),
        ));
    }
    Report::new("text", findings)
}

/// The checks over one version of the scene. With `music_from`, only
/// findings that involve a music layer (index at or past it) are kept,
/// the rest having been reported for the scene without music.
fn run(
    s: &Scene,
    ctx: &Context,
    tr: &Pass,
    music_from: Option<usize>,
) -> Result<Vec<Finding>, CliError> {
    let names = Names {
        layers: &s.layers,
        music_from,
    };
    let mut out = Vec::new();
    nothing_drawn(s, tr, &mut out);
    identical_frames(s, tr, &mut out);
    floating(s, tr, &names, &mut out);
    text_fit(s, ctx, &names, &mut out)?;
    text_covered(s, tr, &names, &mut out);
    text_contrast(s, tr, &names, &mut out);
    panel_text(s, ctx, tr, &names, &mut out);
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

/// Every pixel one colour, and no panel-drawn text either.
fn nothing_drawn(s: &Scene, tr: &Pass, out: &mut Vec<Finding>) {
    if !s.device_text.is_empty() {
        return;
    }
    let frames = &tr.rendered.frames;
    let first = frames[0].get_pixel(0, 0);
    if frames.iter().all(|f| f.pixels().all(|p| p == first)) {
        out.push(Finding::error(
            Check::NothingDrawn,
            None,
            format!(
                "every pixel of every frame is {}: nothing is drawn",
                hex(first.0)
            ),
        ));
    }
}

fn identical_frames(s: &Scene, tr: &Pass, out: &mut Vec<Finding>) {
    let frames = &tr.rendered.frames;
    let n = frames.len();
    if s.frames.is_some_and(|f| f > 1) && frames.iter().all(|f| *f == frames[0]) {
        out.push(Finding::warning(
            Check::IdenticalFrames,
            None,
            format!(
                "all {n} frames are the same: \"frames\": 1 shows the same and uploads {n} times faster"
            ),
        ));
    }
}

/// A surface something can stand on: a filled rect, a pattern, a level line.
/// Returns (first column, past the last column, top row).
fn surface(l: &Layer) -> Option<(i32, i32, i32)> {
    match l {
        Layer::Rect { at, fill, .. } if fill.unwrap_or(true) => {
            let w = at.w.unwrap_or((N - at.x).max(1) as u32).min(SIZE as u32) as i32;
            Some((at.x, at.x + w, at.y))
        }
        Layer::Pattern { at, .. } => {
            let w = at.w.unwrap_or((N - at.x).max(1) as u32).min(SIZE as u32) as i32;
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
fn floating(s: &Scene, tr: &Pass, names: &Names, out: &mut Vec<Finding>) {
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
            out.push(Finding::error(
                Check::Floating,
                Some(i),
                format!(
                    "{} floats {gap} row(s) above {}: move it down {gap} to stand on it",
                    names.of(i),
                    names.of(j)
                ),
            ));
        }
    }
}

/// Text (not scrolling) that runs off the panel, or past the box it was
/// given, laid out as the renderer lays it out.
fn text_fit(
    s: &Scene,
    ctx: &Context,
    names: &Names,
    out: &mut Vec<Finding>,
) -> Result<(), CliError> {
    for (i, l) in s.layers.iter().enumerate() {
        let Some(e) = l.as_text().map(|t| t.extent(ctx)).transpose()?.flatten() else {
            continue;
        };
        if e.left < 0 || e.right > N || e.top < 0 || e.bottom > N {
            out.push(Finding::error(
                Check::TextOffPanel,
                Some(i),
                format!(
                    "{} \"{}\" spans columns {} to {} and rows {} to {}: the panel is 0 to 63, \
                     so part of it is cut off",
                    names.of(i),
                    e.text.replace('\n', " "),
                    e.left,
                    e.right - 1,
                    e.top,
                    e.bottom - 1
                ),
            ));
            continue;
        }
        let ((tw, th), (gw, gh)) = (e.size, e.given);
        if gw.is_some_and(|w| tw > w) || gh.is_some_and(|h| th > h) {
            out.push(Finding::warning(
                Check::TextOverflowsBox,
                Some(i),
                format!(
                    "{} needs {tw} by {th} px, more than its box ({} by {})",
                    names.of(i),
                    gw.map_or("any".into(), |w| w.to_string()),
                    gh.map_or("any".into(), |h| h.to_string()),
                ),
            ));
        }
    }
    Ok(())
}

/// Text that a layer drawn after it paints over.
fn text_covered(s: &Scene, tr: &Pass, names: &Names, out: &mut Vec<Finding>) {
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
            let message = format!("{} paints over part of {}", names.of(k), names.of(i));
            out.push(if frames == shown {
                Finding::error(Check::TextCovered, Some(k.max(i)), message)
            } else {
                Finding::warning(
                    Check::TextCovered,
                    Some(k.max(i)),
                    format!("{message} in {frames} of {shown} frames"),
                )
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

/// The most common colour among the given pixels of `img`; of two as
/// common, the brighter, so the answer does not depend on hashing order.
fn main_color(img: &RgbImage, mask: &[bool]) -> Option<[u8; 3]> {
    let mut counts: std::collections::BTreeMap<[u8; 3], usize> = Default::default();
    for (p, m) in img.pixels().zip(mask) {
        if *m {
            *counts.entry(p.0).or_default() += 1;
        }
    }
    counts
        .into_iter()
        .max_by_key(|(c, n)| (*n, *c))
        .map(|(c, _)| c)
}

fn hex(c: [u8; 3]) -> String {
    format!("#{:02X}{:02X}{:02X}", c[0], c[1], c[2])
}

/// Text without an outline or shadow that is too close in brightness to
/// what is under it.
fn text_contrast(s: &Scene, tr: &Pass, names: &Names, out: &mut Vec<Finding>) {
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
                out.push(Finding::error(
                    Check::LowContrast,
                    Some(i),
                    format!(
                        "{}, {} on {}, has a contrast of {r:.1}:1, under {MIN_CONTRAST}:1: hard \
                         to read; pick a lighter or darker colour, or add an outline",
                        names.of(i),
                        hex(ink),
                        hex(under)
                    ),
                ));
            }
        }
    }
}

/// A panel-drawn text's kind as scenes spell it: clock, month_day.
fn kind_name(d: &scene::DeviceText) -> &'static str {
    use scene::DeviceTextKind as K;
    match d.kind {
        K::Clock => "clock",
        K::ClockSeconds => "clock_seconds",
        K::Year => "year",
        K::Day => "day",
        K::Month => "month",
        K::MonthName => "month_name",
        K::MonthDay => "month_day",
        K::Date => "date",
        K::Weekday => "weekday",
        K::WeekdayLong => "weekday_long",
        K::Temperature => "temperature",
        K::High => "high",
        K::Low => "low",
        K::Weather => "weather",
        K::Text => "text",
    }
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

/// The panel-drawn clock, date and the like, where the previews draw them:
/// on the panel, clear of drawn things and of each other, and readable on
/// what is under them.
fn panel_text(s: &Scene, ctx: &Context, tr: &Pass, names: &Names, out: &mut Vec<Finding>) {
    let prints: Vec<scene::Footprint> = s
        .device_text
        .iter()
        .map(|d| d.footprint(&ctx.now))
        .collect();
    let label = |k: usize| format!("the panel-drawn {}", kind_name(&s.device_text[k]));
    for (k, (d, fp)) in s.device_text.iter().zip(&prints).enumerate() {
        if fp.left < 0 || fp.right > N || fp.bottom > N {
            out.push(Finding::error(
                Check::PanelTextOffPanel,
                None,
                format!(
                    "{} (\"{}\") spans columns {} to {} and rows {} to {}: part of it is off \
                     the panel",
                    label(k),
                    fp.sample,
                    fp.left,
                    fp.right - 1,
                    fp.top,
                    fp.bottom - 1
                ),
            ));
        }
        let near = grow(&fp.mask);
        for (j, other) in prints.iter().enumerate().skip(k + 1) {
            if other.mask.iter().zip(&near).any(|(a, b)| *a && *b) {
                out.push(Finding::error(
                    Check::PanelTextOverlap,
                    None,
                    format!(
                        "{} and {} touch or overlap: keep a row or column between them",
                        label(k),
                        label(j)
                    ),
                ));
            }
        }
        let hit = tr.layers.iter().find_map(|frame| {
            frame.iter().enumerate().position(|(i, dl)| {
                matches!(
                    s.layers[i],
                    Layer::Sprite { .. }
                        | Layer::Image { .. }
                        | Layer::Circle { .. }
                        | Layer::Text { .. }
                        | Layer::Line { .. }
                ) && !is_backdrop(&dl.covered)
                    && dl.covered.iter().zip(&near).any(|(a, b)| *a && *b)
            })
        });
        if let Some(i) = hit {
            out.push(Finding::error(
                Check::PanelTextOverlap,
                Some(i),
                format!(
                    "{} touches or overlaps {}: keep a pixel between them",
                    label(k),
                    names.of(i)
                ),
            ));
        }
        let ink = d
            .color
            .as_deref()
            .and_then(|c| super::color::parse(c).ok())
            .unwrap_or([255, 255, 255]);
        let mut ratios = Vec::new();
        let mut under = None;
        for frame in &tr.rendered.frames {
            for (p, m) in frame.pixels().zip(&fp.mask) {
                if *m {
                    ratios.push(contrast(ink, p.0));
                    under.get_or_insert(p.0);
                }
            }
        }
        if let (Some(r), Some(u)) = (median(ratios), under) {
            if r < MIN_CONTRAST {
                out.push(Finding::error(
                    Check::PanelTextLowContrast,
                    None,
                    format!(
                        "{}, {} on {}, has a contrast of {r:.1}:1, under {MIN_CONTRAST}:1: hard \
                         to read",
                        label(k),
                        hex(ink),
                        hex(u)
                    ),
                ));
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
            out.push(Finding::warning(
                Check::SpriteOffPanel,
                Some(i),
                format!(
                    "{} is {w} by {h} px and part of it is off the panel",
                    names.of(i)
                ),
            ));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn scene(s: &Scene, ctx: &Context, purpose: Purpose) -> Result<Report, CliError> {
        traced(s, ctx, &scene::trace(s, ctx)?, purpose)
    }

    fn check(v: serde_json::Value) -> Report {
        let s = Scene::parse(v).unwrap();
        scene(&s, &Context::new("."), Purpose::Show).unwrap()
    }

    fn checks(r: &Report) -> Vec<(Check, Severity)> {
        r.findings.iter().map(|f| (f.check, f.severity)).collect()
    }

    use Check as C;
    use Severity::{Error as E, Warning as W};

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
        assert_eq!(checks(&r), vec![(C::Floating, E)]);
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
    fn a_hop_that_lands_in_one_frame_is_not_floating() {
        // Over 2 frames a sprite moving up a row is drawn at y and y - 1.
        let hop = |y: i32| {
            let mut v = ground_with(vec![pine(10, y)]);
            v["layers"][1]["to"] = json!([10, y - 1]);
            v["frames"] = json!(2);
            check(v)
        };
        // Its trunk on the snow (row 53) in frame 0, a row above it in frame 1.
        let r = hop(50);
        assert!(r.passed, "{:?}", r.findings);
        // A row higher, it never lands.
        let r = hop(49);
        assert_eq!(checks(&r), vec![(C::Floating, E)], "{:?}", r.findings);
    }

    #[test]
    fn text_off_the_panel_past_its_box_or_painted_over_is_reported() {
        let r = check(json!({"layers": [
            {"type": "text", "text": "MERRY CHRISTMAS EVERYONE", "x": 2, "y": 2}
        ]}));
        assert_eq!(checks(&r), vec![(C::TextOffPanel, E)]);

        let r = check(json!({"layers": [
            {"type": "text", "text": "HELLO", "x": 2, "y": 2, "w": 10}
        ]}));
        assert_eq!(checks(&r), vec![(C::TextOverflowsBox, W)]);

        let r = check(json!({"layers": [
            {"type": "text", "text": "HI", "x": 2, "y": 2},
            {"type": "rect", "x": 0, "y": 0, "w": 10, "h": 10, "color": "#FF0000"}
        ]}));
        assert_eq!(checks(&r), vec![(C::TextCovered, E)]);

        // A sprite crossing the text in some frames only: a warning.
        let r = check(json!({"frames": 4, "layers": [
            {"type": "text", "text": "HI", "x": 30, "y": 2},
            {"type": "sprite", "x": 0, "y": 2, "to": [64, 2], "rows": ["xxxx", "xxxx"],
             "legend": {"x": "#FF0000"}}
        ]}));
        assert_eq!(checks(&r), vec![(C::TextCovered, W)], "{:?}", r.findings);
        assert!(r.findings[0].message.contains("of 4 frames"));
    }

    #[test]
    fn text_close_in_brightness_to_its_background_is_an_error() {
        let r = check(json!({"background": "#202020", "layers": [
            {"type": "text", "text": "HI", "x": 2, "y": 2, "color": "#303030"}
        ]}));
        assert_eq!(checks(&r), vec![(C::LowContrast, E)]);
        // An outline carries it.
        let r = check(json!({"background": "#202020", "layers": [
            {"type": "text", "text": "HI", "x": 2, "y": 2, "color": "#303030", "outline": "#FFFFFF"}
        ]}));
        assert!(r.passed, "{:?}", r.findings);
        assert!(contrast([255, 255, 255], [0, 0, 0]) > 20.9);
    }

    #[test]
    fn the_ink_colour_is_the_same_on_every_run() {
        // Two colours, two pixels each: the brighter wins, whatever the order.
        let mut img = RgbImage::new(2, 2);
        img.put_pixel(0, 0, image::Rgb([10, 10, 10]));
        img.put_pixel(1, 0, image::Rgb([200, 0, 0]));
        img.put_pixel(0, 1, image::Rgb([10, 10, 10]));
        img.put_pixel(1, 1, image::Rgb([200, 0, 0]));
        assert_eq!(main_color(&img, &[true; 4]), Some([200, 0, 0]));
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
            checks(&r).contains(&(C::PanelTextOverlap, E)),
            "{:?}",
            r.findings
        );

        // The date's top row against the clock's bottom row.
        let r = check(json!({"background": "#000000", "device_text": [
            clock(0, 2, "#FFFFFF"),
            {"kind": "month_day", "x": 0, "y": 13, "w": 64, "color": "#FFFFFF"}]}));
        assert_eq!(
            checks(&r),
            vec![(C::PanelTextOverlap, E)],
            "{:?}",
            r.findings
        );
        assert!(r.findings[0]
            .message
            .contains("clock and the panel-drawn month_day"));

        // Dark grey on black.
        let r = check(json!({"background": "#000000", "device_text": [clock(0, 2, "#222222")]}));
        assert!(checks(&r).contains(&(C::PanelTextLowContrast, E)));

        // Rows 58-68: off the bottom.
        let r = check(json!({"background": "#000000", "device_text": [clock(0, 58, "#FFFFFF")]}));
        assert!(checks(&r).contains(&(C::PanelTextOffPanel, E)));
    }

    #[test]
    fn music_layers_are_checked_as_drawn_while_music_plays() {
        let mut v = ground_with(vec![pine(10, 50)]);
        v["music_layers"] = json!([pine(30, 46)]);
        let r = check(v);
        assert_eq!(checks(&r), vec![(C::Floating, E)], "{:?}", r.findings);
        assert_eq!(r.findings[0].layer, Some(2));
        assert!(
            r.findings[0].message.starts_with("music layer 0")
                && r.findings[0].message.ends_with("(while music plays)"),
            "{}",
            r.findings[0].message
        );
    }

    #[test]
    fn a_still_sprite_partly_off_the_panel_is_a_warning() {
        let r = check(ground_with(vec![pine(61, 50)]));
        assert_eq!(checks(&r), vec![(C::SpriteOffPanel, W)], "{:?}", r.findings);
        assert!(r.passed);
    }

    #[test]
    fn a_blank_scene_and_a_still_loop_are_reported() {
        let r = check(json!({"background": "#000000", "layers": []}));
        assert_eq!(checks(&r), vec![(C::NothingDrawn, E)]);
        // The panel's own clock on black is a drawing.
        let r = check(json!({"background": "#000000",
            "device_text": [{"kind": "clock", "x": 0, "y": 20, "font": 22}]}));
        assert!(r.passed, "{:?}", r.findings);
        let r = check(json!({"frames": 8, "layers": [pine(10, 50)]}));
        assert_eq!(checks(&r), vec![(C::IdenticalFrames, W)]);
        assert!(r.passed);
    }

    #[test]
    fn a_publish_says_the_panel_text_is_left_out() {
        let s = Scene::parse(json!({"background": "#000000",
            "device_text": [{"kind": "clock", "x": 0, "y": 2, "font": 22}],
            "layers": [{"type": "rect", "x": 0, "y": 40, "w": 64, "h": 24, "color": "#204020"}]}))
        .unwrap();
        let r = scene(&s, &Context::new("."), Purpose::Publish).unwrap();
        assert_eq!(checks(&r), vec![(C::PanelTextLeftOut, W)]);
        assert!(r.findings[0].message.contains("(clock)"));
        assert!(r.passed);
    }

    #[test]
    fn a_card_too_long_for_the_panel_is_an_error() {
        assert!(card("Build passed", Font::Small, 1).passed);
        let long = card("Supercalifragilistic", Font::Small, 2);
        assert_eq!(checks(&long), vec![(C::CardTooLong, E)]);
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
        assert_eq!(e.exit_code(), 6);
        assert_eq!(e.reason(), Some(REFUSED));
        assert!(
            e.message().contains("floats 4 row(s)") && e.message().contains("--override-check"),
            "{}",
            e.message()
        );
        assert!(r.gate(true, "--override-check").is_ok());
    }

    #[test]
    fn the_check_judges_the_frames_render_makes() {
        let s = Scene::parse(json!({"finish": {"palette": "cozy"}, "frames": 3,
            "layers": [{"type": "effect", "effect": "snow", "count": 20}, pine(10, 50)]}))
        .unwrap();
        let ctx = Context::new(".");
        let tr = scene::trace(&s, &ctx).unwrap();
        assert_eq!(
            tr.scene.rendered.frames,
            scene::render(&s, &ctx).unwrap().frames
        );
    }
}
