//! Procedural animated effects. Every effect is a pure function of the frame
//! index and the loop length, built from motions that complete whole cycles
//! over the loop, so the animation repeats without a visible seam. Fire is
//! simulated and cross-faded at its seam.

use std::f32::consts::TAU;

use serde::{Deserialize, Serialize};

use super::canvas::{Blend, Canvas};
use super::color::{self, Rgb};
use super::pixelate::Rng;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, schemars::JsonSchema)]
#[serde(rename_all = "snake_case")]
pub enum EffectKind {
    /// Flames rising from the bottom of the region (a fireplace, a campfire).
    Fire,
    /// Glowing sparks drifting up out of the region.
    Embers,
    /// Snowflakes falling through the region.
    Snow,
    /// Rain streaks.
    Rain,
    /// Multicoloured confetti.
    Confetti,
    /// Twinkling stars.
    Stars,
    /// A string of blinking lights along `from`→`to` (with sag), or scattered in the region.
    Lights,
    /// A pulsing light: a rectangle, or a radial glow when `radius` is set.
    Flicker,
    /// Bouncing equalizer bars.
    Equalizer,
    /// Flowing colour plasma.
    Plasma,
    /// Falling green code columns.
    Matrix,
}

pub const KINDS: &[&str] = &[
    "fire",
    "embers",
    "snow",
    "rain",
    "confetti",
    "stars",
    "lights",
    "flicker",
    "equalizer",
    "plasma",
    "matrix",
];

/// An effect layer's parameters. Unused fields are ignored by effects that
/// do not read them.
#[derive(Debug, Clone, Default, Serialize, Deserialize, schemars::JsonSchema)]
pub struct EffectParams {
    /// Colours the effect uses (fire ramp, light bulbs, bar gradient…); each effect has defaults.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub colors: Vec<String>,
    /// How many particles / bulbs / bars (effect-specific default).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub count: Option<u32>,
    /// 0..1 strength: flame height, glow alpha, particle brightness.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub intensity: Option<f32>,
    /// Whole cycles per loop; higher is faster (default 1-2 by effect).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub speed: Option<u32>,
    /// Start point [x, y] of a light string.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub from: Option<[i32; 2]>,
    /// End point [x, y] of a light string.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub to: Option<[i32; 2]>,
    /// Pixels a light string sags at its middle.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub sag: Option<i32>,
    /// Radius for a radial flicker/glow.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub radius: Option<u32>,
    /// Random seed: change it for a different arrangement.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub seed: Option<u64>,
}

pub struct Region {
    pub x: i32,
    pub y: i32,
    pub w: u32,
    pub h: u32,
}

/// Precomputed state for effects that are simulated rather than closed-form.
pub enum Prepared {
    None,
    Fire(Vec<Vec<f32>>),
}

fn colors_or(p: &EffectParams, default: &[Rgb]) -> Vec<Rgb> {
    let parsed: Vec<Rgb> = p
        .colors
        .iter()
        .filter_map(|s| color::parse(s).ok())
        .collect();
    if parsed.is_empty() {
        default.to_vec()
    } else {
        parsed
    }
}

pub fn validate(p: &EffectParams) -> Result<(), pk_cli_core::CliError> {
    for c in &p.colors {
        color::parse(c)?;
    }
    if let Some(i) = p.intensity {
        if !(0.0..=1.0).contains(&i) {
            return Err(pk_cli_core::CliError::Usage(
                "effect intensity must be 0..1".into(),
            ));
        }
    }
    Ok(())
}

pub fn prepare(kind: EffectKind, r: &Region, p: &EffectParams, n: usize) -> Prepared {
    match kind {
        EffectKind::Fire => Prepared::Fire(fire_frames(r.w as usize, r.h as usize, n, p)),
        _ => Prepared::None,
    }
}

/// Doom-style fire, simulated past a warm-up and cross-faded over its seam.
fn fire_frames(w: usize, h: usize, n: usize, p: &EffectParams) -> Vec<Vec<f32>> {
    let (w, h) = (w.max(1), h.max(1));
    let intensity = p.intensity.unwrap_or(0.85).clamp(0.05, 1.0);
    let mut rng = Rng::new(p.seed.unwrap_or(7));
    let decay = 1.45 / (h as f32 * intensity);
    let mut grid = vec![0f32; w * h];
    let profile: Vec<f32> = (0..w)
        .map(|x| {
            let t = (x as f32 + 0.5) / w as f32;
            (std::f32::consts::PI * t).sin().powf(0.6)
        })
        .collect();
    let step = |grid: &mut Vec<f32>, rng: &mut Rng| {
        for x in 0..w {
            grid[(h - 1) * w + x] = profile[x] * (0.8 + 0.2 * rng.f());
        }
        for y in 0..h - 1 {
            for x in 0..w {
                let below = grid[(y + 1) * w + x];
                let r = rng.f();
                let drift = (rng.below(3) as i32) - 1;
                let tx = (x as i32 + drift).clamp(0, w as i32 - 1) as usize;
                grid[y * w + tx] = (below - r * decay).max(0.0);
            }
        }
    };
    for _ in 0..(h * 3 + 20) {
        step(&mut grid, &mut rng);
    }
    let k = (n / 4).min(8);
    let mut sim = Vec::with_capacity(n + k);
    for _ in 0..(n + k) {
        step(&mut grid, &mut rng);
        sim.push(grid.clone());
    }
    let mut out: Vec<Vec<f32>> = sim[..n].to_vec();
    for i in 0..k {
        let t = (i as f32 + 1.0) / (k as f32 + 1.0);
        out[i] = sim[n + i]
            .iter()
            .zip(&sim[i])
            .map(|(a, b)| a * (1.0 - t) + b * t)
            .collect();
    }
    out
}

fn fire_color(heat: f32, ramp: &[Rgb]) -> (Rgb, f32) {
    let alpha = ((heat - 0.08) / 0.22).clamp(0.0, 1.0);
    let t = ((heat - 0.08) / 0.9).clamp(0.0, 1.0) * (ramp.len() - 1) as f32;
    let i = (t.floor() as usize).min(ramp.len() - 2);
    (color::lerp(ramp[i], ramp[i + 1], t - i as f32), alpha)
}

const FIRE_RAMP: &[Rgb] = &[
    [90, 10, 8],
    [200, 40, 10],
    [250, 110, 20],
    [255, 190, 50],
    [255, 240, 150],
];

/// A smooth periodic signal in -1..1 that completes whole cycles over `n`.
fn wave(t: usize, n: usize, phase: f32, cycles: u32) -> f32 {
    let x = t as f32 / n.max(1) as f32;
    let c = cycles.max(1) as f32;
    0.55 * (TAU * (c * x + phase)).sin()
        + 0.3 * (TAU * (3.0 * c * x + phase * 1.7)).sin()
        + 0.15 * (TAU * (5.0 * c * x + phase * 2.3)).sin()
}

#[allow(clippy::too_many_arguments)]
pub fn draw(
    c: &mut Canvas,
    kind: EffectKind,
    r: &Region,
    p: &EffectParams,
    prepared: &Prepared,
    t: usize,
    n: usize,
    opacity: f32,
    blend: Blend,
) {
    let seed = p.seed.unwrap_or(11);
    let intensity = p.intensity.unwrap_or(1.0);
    let phase_of = |rng: &mut Rng| rng.f();
    match kind {
        EffectKind::Fire => {
            if let Prepared::Fire(frames) = prepared {
                let ramp = colors_or(p, FIRE_RAMP);
                let ramp = if ramp.len() < 2 {
                    FIRE_RAMP.to_vec()
                } else {
                    ramp
                };
                let grid = &frames[t % frames.len()];
                for y in 0..r.h as usize {
                    for x in 0..r.w as usize {
                        let (col, a) = fire_color(grid[y * r.w as usize + x], &ramp);
                        c.put(r.x + x as i32, r.y + y as i32, col, a * opacity, blend);
                    }
                }
            }
        }
        EffectKind::Embers => {
            let cols = colors_or(p, &[[255, 160, 40], [255, 90, 20], [255, 220, 120]]);
            let mut rng = Rng::new(seed);
            let count = p.count.unwrap_or(8);
            let speed = p.speed.unwrap_or(2);
            for i in 0..count {
                let phase = phase_of(&mut rng);
                let x0 = rng.f() * r.w as f32;
                let col = cols[i as usize % cols.len()];
                let prog = ((t as f32 / n as f32) * speed as f32 + phase).fract();
                let y = r.y as f32 + r.h as f32 * (1.0 - prog);
                let x = r.x as f32 + x0 + 1.5 * (TAU * (prog * 2.0 + phase)).sin();
                let a = (1.0 - prog).powf(1.3) * intensity * opacity;
                c.put(x.round() as i32, y.round() as i32, col, a, blend);
            }
        }
        EffectKind::Snow | EffectKind::Confetti | EffectKind::Rain => {
            let defaults: &[Rgb] = match kind {
                EffectKind::Snow => &[[255, 255, 255], [220, 230, 255]],
                EffectKind::Rain => &[[120, 160, 230]],
                _ => &[
                    [255, 70, 90],
                    [255, 210, 60],
                    [80, 220, 120],
                    [70, 160, 255],
                    [200, 100, 255],
                ],
            };
            let cols = colors_or(p, defaults);
            let mut rng = Rng::new(seed);
            let count = p.count.unwrap_or(match kind {
                EffectKind::Rain => 18,
                _ => 22,
            });
            for i in 0..count {
                let x0 = rng.f() * r.w as f32;
                let y0 = rng.f() * r.h as f32;
                let phase = phase_of(&mut rng);
                let laps = p.speed.unwrap_or(1) * if rng.f() < 0.5 { 1 } else { 2 };
                let laps = match kind {
                    EffectKind::Rain => laps * 3,
                    _ => laps,
                };
                let prog = t as f32 / n as f32;
                let y = (y0 + prog * laps as f32 * r.h as f32) % r.h as f32;
                let sway = match kind {
                    EffectKind::Rain => -prog * laps as f32 * r.h as f32 * 0.25,
                    _ => 1.2 * (TAU * (prog * laps as f32 + phase)).sin(),
                };
                let x = (x0 + sway).rem_euclid(r.w as f32);
                let col = cols[i as usize % cols.len()];
                let near = laps >= 2;
                let a = intensity * opacity * if near { 1.0 } else { 0.6 };
                let (px, py) = (r.x + x as i32, r.y + y as i32);
                c.put(px, py, col, a, blend);
                if kind == EffectKind::Rain {
                    c.put(px, py - 1, col, a * 0.6, blend);
                    if near {
                        c.put(px, py - 2, col, a * 0.3, blend);
                    }
                } else if near && kind == EffectKind::Snow && i % 5 == 0 {
                    c.put(px + 1, py, col, a * 0.5, blend);
                }
            }
        }
        EffectKind::Stars => {
            let cols = colors_or(p, &[[255, 255, 255], [255, 240, 200], [200, 220, 255]]);
            let mut rng = Rng::new(seed);
            let count = p.count.unwrap_or(16);
            for i in 0..count {
                let x = r.x + rng.below(r.w as usize) as i32;
                let y = r.y + rng.below(r.h as usize) as i32;
                let phase = phase_of(&mut rng);
                let b = 0.55 + 0.45 * wave(t, n, phase, p.speed.unwrap_or(1));
                c.put(
                    x,
                    y,
                    cols[i as usize % cols.len()],
                    b * intensity * opacity,
                    blend,
                );
            }
        }
        EffectKind::Lights => {
            let cols = colors_or(
                p,
                &[[255, 60, 60], [60, 220, 90], [255, 210, 60], [80, 140, 255]],
            );
            let count = p.count.unwrap_or(8).max(1);
            let mut rng = Rng::new(seed);
            let points: Vec<(i32, i32)> = match (p.from, p.to) {
                (Some(a), Some(b)) => {
                    let sag = p.sag.unwrap_or(3) as f32;
                    // Draw the wire first, then the bulbs on it.
                    let steps = ((b[0] - a[0]).abs().max((b[1] - a[1]).abs()) as usize).max(1);
                    for s in 0..=steps {
                        let u = s as f32 / steps as f32;
                        let x = a[0] as f32 + (b[0] - a[0]) as f32 * u;
                        let y = a[1] as f32 + (b[1] - a[1]) as f32 * u + sag * 4.0 * u * (1.0 - u);
                        c.put(
                            x.round() as i32,
                            y.round() as i32,
                            [30, 40, 30],
                            0.9 * opacity,
                            Blend::Normal,
                        );
                    }
                    (0..count)
                        .map(|i| {
                            let u = (i as f32 + 0.5) / count as f32;
                            let x = a[0] as f32 + (b[0] - a[0]) as f32 * u;
                            let y =
                                a[1] as f32 + (b[1] - a[1]) as f32 * u + sag * 4.0 * u * (1.0 - u);
                            (x.round() as i32, y.round() as i32 + 1)
                        })
                        .collect()
                }
                _ => (0..count)
                    .map(|_| {
                        (
                            r.x + rng.below(r.w as usize) as i32,
                            r.y + rng.below(r.h as usize) as i32,
                        )
                    })
                    .collect(),
            };
            let speed = p.speed.unwrap_or(2);
            for (i, (x, y)) in points.iter().enumerate() {
                let phase = i as f32 * 0.37;
                let on = 0.35 + 0.65 * (0.5 + 0.5 * wave(t, n, phase, speed));
                let col = cols[i % cols.len()];
                let a = on * intensity * opacity;
                c.put(*x, *y, col, a, blend);
                for (dx, dy) in [(-1, 0), (1, 0), (0, -1), (0, 1)] {
                    c.put(x + dx, y + dy, col, a * 0.28, Blend::Add);
                }
            }
        }
        EffectKind::Flicker => {
            let col = colors_or(p, &[[255, 150, 60]])[0];
            let base = p.intensity.unwrap_or(0.35);
            let k = base * (0.78 + 0.22 * wave(t, n, 0.13, p.speed.unwrap_or(3))) * opacity;
            match p.radius {
                Some(rad) => {
                    let cx = r.x as f32 + r.w as f32 / 2.0;
                    let cy = r.y as f32 + r.h as f32 / 2.0;
                    let rad = rad.max(1) as f32;
                    for y in (cy - rad).floor() as i32..=(cy + rad).ceil() as i32 {
                        for x in (cx - rad).floor() as i32..=(cx + rad).ceil() as i32 {
                            let d =
                                (((x as f32 - cx).powi(2) + (y as f32 - cy).powi(2)).sqrt()) / rad;
                            if d < 1.0 {
                                c.put(x, y, col, k * (1.0 - d).powf(1.6), blend);
                            }
                        }
                    }
                }
                None => c.fill_rect(r.x, r.y, r.w as i32, r.h as i32, col, k, blend),
            }
        }
        EffectKind::Equalizer => {
            let cols = colors_or(p, &[[40, 220, 120], [255, 220, 40], [255, 60, 60]]);
            let bars = p.count.unwrap_or(8).max(1);
            let gap = if r.w / bars >= 3 { 1 } else { 0 };
            let bw = ((r.w - gap * (bars - 1)) / bars).max(1);
            let mut rng = Rng::new(seed);
            for b in 0..bars {
                let phase = phase_of(&mut rng);
                let speed = p.speed.unwrap_or(2) + (b % 3);
                let level = 0.5 + 0.45 * wave(t, n, phase, speed);
                let bh = ((r.h as f32) * level * intensity).round().max(1.0) as i32;
                let x = r.x + (b * (bw + gap)) as i32;
                for dy in 0..bh {
                    let u = dy as f32 / r.h.max(1) as f32;
                    let ci = u * (cols.len() - 1) as f32;
                    let i = (ci.floor() as usize).min(cols.len().saturating_sub(2));
                    let col = if cols.len() == 1 {
                        cols[0]
                    } else {
                        color::lerp(cols[i], cols[i + 1], ci - i as f32)
                    };
                    let y = r.y + r.h as i32 - 1 - dy;
                    c.fill_rect(x, y, bw as i32, 1, col, opacity, blend);
                }
            }
        }
        EffectKind::Plasma => {
            let cols = colors_or(
                p,
                &[[30, 0, 80], [200, 30, 120], [255, 160, 40], [40, 200, 220]],
            );
            let cyc = p.speed.unwrap_or(1) as f32;
            let ph = TAU * cyc * t as f32 / n as f32;
            for y in 0..r.h {
                for x in 0..r.w {
                    let (fx, fy) = (x as f32 / 8.0, y as f32 / 8.0);
                    let v = (fx + ph).sin()
                        + (fy * 1.3 - ph).sin()
                        + ((fx + fy) * 0.7 + ph).sin()
                        + ((fx * fx + fy * fy).sqrt() * 1.2 - ph).sin();
                    let u = ((v / 4.0) * 0.5 + 0.5) * (cols.len() - 1) as f32;
                    let i = (u.floor() as usize).min(cols.len().saturating_sub(2));
                    let col = color::lerp(cols[i], cols[(i + 1).min(cols.len() - 1)], u - i as f32);
                    c.put(
                        r.x + x as i32,
                        r.y + y as i32,
                        col,
                        intensity * opacity,
                        blend,
                    );
                }
            }
        }
        EffectKind::Matrix => {
            let col = colors_or(p, &[[60, 255, 120]])[0];
            let mut rng = Rng::new(seed);
            let cols = p.count.unwrap_or(r.w / 2).max(1);
            for _ in 0..cols {
                let x = r.x + rng.below(r.w as usize) as i32;
                let phase = phase_of(&mut rng);
                let laps = p.speed.unwrap_or(1) * (1 + rng.below(2) as u32);
                let trail = 4 + rng.below(6) as i32;
                let span = r.h as f32 + trail as f32;
                let head = ((t as f32 / n as f32 * laps as f32 + phase).fract() * span) as i32;
                for k in 0..trail {
                    let y = head - k;
                    if y >= 0 && y < r.h as i32 {
                        let a = if k == 0 {
                            1.0
                        } else {
                            0.8 * (1.0 - k as f32 / trail as f32)
                        };
                        let cc = if k == 0 { [200, 255, 210] } else { col };
                        c.put(x, r.y + y, cc, a * intensity * opacity, blend);
                    }
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn render(kind: EffectKind, t: usize, n: usize) -> Vec<[u8; 3]> {
        let r = Region {
            x: 0,
            y: 0,
            w: 32,
            h: 32,
        };
        let p = EffectParams::default();
        let prep = prepare(kind, &r, &p, n);
        let mut c = Canvas::new(32, 32, [0, 0, 0]);
        draw(&mut c, kind, &r, &p, &prep, t, n, 1.0, Blend::Normal);
        (0..32 * 32).map(|i| c.get(i % 32, i / 32)).collect()
    }

    #[test]
    fn closed_form_effects_loop_seamlessly() {
        for kind in [
            EffectKind::Snow,
            EffectKind::Stars,
            EffectKind::Lights,
            EffectKind::Equalizer,
            EffectKind::Plasma,
            EffectKind::Embers,
        ] {
            assert_eq!(render(kind, 0, 24), render(kind, 24, 24), "{kind:?}");
        }
    }

    #[test]
    fn every_effect_draws_something() {
        for kind in [
            EffectKind::Fire,
            EffectKind::Embers,
            EffectKind::Snow,
            EffectKind::Rain,
            EffectKind::Confetti,
            EffectKind::Stars,
            EffectKind::Lights,
            EffectKind::Flicker,
            EffectKind::Equalizer,
            EffectKind::Plasma,
            EffectKind::Matrix,
        ] {
            let lit = (0..6)
                .flat_map(|t| render(kind, t, 6))
                .filter(|p| *p != [0, 0, 0])
                .count();
            assert!(lit > 0, "{kind:?} drew nothing");
        }
    }
}
