//! Turning an arbitrary picture into pixel art at the panel's resolution:
//! fit, colour adjust, palette reduction and dithering.

use image::{imageops, Rgba, RgbaImage};
use pk_cli_core::CliError;
use serde::{Deserialize, Serialize};

use super::color::{self, Rgb};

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
pub enum Fit {
    /// Fill the box, cropping what overflows.
    #[default]
    Cover,
    /// Fit inside the box, leaving the rest transparent (or `bg`).
    Contain,
    /// Stretch to the box, ignoring aspect ratio.
    Stretch,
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
pub enum Dither {
    #[default]
    None,
    /// 4×4 Bayer pattern: a regular, retro texture that stays still across frames.
    Ordered,
    /// Floyd–Steinberg error diffusion: smoother gradients, can shimmer in animation.
    Diffuse,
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
pub enum Style {
    /// Full colour, light sharpening: closest to the source.
    Photo,
    /// 24 colours, punchier saturation, crisp edges.
    #[default]
    Pixel,
    /// 12 colours with ordered dithering.
    Retro,
    /// 16 colours with dark outlines on strong edges.
    Cartoon,
}

/// Every knob of the pixel-art conversion. A style fills the defaults; an
/// explicit field wins.
#[derive(Debug, Clone, Default, Serialize, Deserialize, schemars::JsonSchema)]
pub struct PixelOpts {
    /// Preset: photo, pixel (default), retro, cartoon.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub style: Option<Style>,
    /// How the picture fills its box: cover (default), contain, stretch.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub fit: Option<Fit>,
    /// Crop anchor for cover, 0..1 on each axis (0.5,0.5 = centre).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub focus: Option<[f32; 2]>,
    /// Reduce to this many colours (2-256). 0 = keep full colour.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub colors: Option<u16>,
    /// Map to a named palette instead: retro16, handheld, cozy, frost, mono, neon.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub palette: Option<String>,
    /// none, ordered, diffuse.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub dither: Option<Dither>,
    /// Saturation multiplier (1 = unchanged).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub saturation: Option<f32>,
    /// Contrast multiplier (1 = unchanged).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub contrast: Option<f32>,
    /// Brightness multiplier (1 = unchanged).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub brightness: Option<f32>,
    /// Darken strong edges for a drawn look, 0..1.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub outline: Option<f32>,
}

/// The resolved values a style and explicit fields add up to.
#[derive(Debug, Clone)]
pub struct Resolved {
    pub fit: Fit,
    pub focus: [f32; 2],
    pub colors: u16,
    pub palette: Option<Vec<Rgb>>,
    pub dither: Dither,
    pub saturation: f32,
    pub contrast: f32,
    pub brightness: f32,
    pub outline: f32,
}

impl PixelOpts {
    pub fn resolve(&self) -> Result<Resolved, CliError> {
        let style = self.style.unwrap_or_default();
        let (colors, dither, sat, con, outline) = match style {
            Style::Photo => (0, Dither::None, 1.05, 1.05, 0.0),
            Style::Pixel => (24, Dither::None, 1.25, 1.1, 0.0),
            Style::Retro => (12, Dither::Ordered, 1.2, 1.1, 0.0),
            Style::Cartoon => (16, Dither::None, 1.35, 1.15, 0.7),
        };
        let palette = self.palette.as_deref().map(color::palette).transpose()?;
        let colors = self.colors.unwrap_or(colors);
        if colors == 1 || colors > 256 {
            return Err(CliError::Usage(
                "colors must be 0 (full colour) or 2-256".into(),
            ));
        }
        let focus = self.focus.unwrap_or([0.5, 0.5]);
        if !(0.0..=1.0).contains(&focus[0]) || !(0.0..=1.0).contains(&focus[1]) {
            return Err(CliError::Usage(
                "focus values must be between 0 and 1".into(),
            ));
        }
        let positive = |name: &str, v: f32| {
            if v.is_finite() && (0.0..=4.0).contains(&v) {
                Ok(v)
            } else {
                Err(CliError::Usage(format!("{name} must be between 0 and 4")))
            }
        };
        Ok(Resolved {
            fit: self.fit.unwrap_or_default(),
            focus,
            colors,
            palette,
            dither: self.dither.unwrap_or(dither),
            saturation: positive("saturation", self.saturation.unwrap_or(sat))?,
            contrast: positive("contrast", self.contrast.unwrap_or(con))?,
            brightness: positive("brightness", self.brightness.unwrap_or(1.0))?,
            outline: self.outline.unwrap_or(outline).clamp(0.0, 1.0),
        })
    }
}

/// Fit `src` into a `w`×`h` box by area-averaging, which keeps colours
/// clean at small sizes.
pub fn fit(src: &RgbaImage, w: u32, h: u32, fit: Fit, focus: [f32; 2]) -> RgbaImage {
    let (sw, sh) = src.dimensions();
    if sw == 0 || sh == 0 {
        return RgbaImage::new(w, h);
    }
    match fit {
        Fit::Stretch => shrink(src, w, h),
        Fit::Cover => {
            let scale = (w as f32 / sw as f32).max(h as f32 / sh as f32);
            let cw = ((w as f32 / scale).round() as u32).clamp(1, sw);
            let ch = ((h as f32 / scale).round() as u32).clamp(1, sh);
            let cx = ((sw - cw) as f32 * focus[0]).round() as u32;
            let cy = ((sh - ch) as f32 * focus[1]).round() as u32;
            let crop = imageops::crop_imm(src, cx, cy, cw, ch).to_image();
            shrink(&crop, w, h)
        }
        Fit::Contain => {
            let scale = (w as f32 / sw as f32).min(h as f32 / sh as f32);
            let tw = ((sw as f32 * scale).round() as u32).clamp(1, w);
            let th = ((sh as f32 * scale).round() as u32).clamp(1, h);
            let small = shrink(src, tw, th);
            let mut out = RgbaImage::new(w, h);
            imageops::overlay(
                &mut out,
                &small,
                ((w - tw) / 2) as i64,
                ((h - th) / 2) as i64,
            );
            out
        }
    }
}

fn shrink(src: &RgbaImage, w: u32, h: u32) -> RgbaImage {
    let (sw, sh) = src.dimensions();
    if sw == w && sh == h {
        return src.clone();
    }
    if sw >= w && sh >= h {
        // Box-filter (area average) for downscaling.
        imageops::thumbnail(src, w, h)
    } else {
        // Upscaling a tiny source: keep its pixels square.
        imageops::resize(src, w, h, imageops::FilterType::Nearest)
    }
}

/// Saturation / contrast / brightness, in place. Transparent pixels untouched.
pub fn adjust(img: &mut RgbaImage, r: &Resolved) {
    if (r.saturation - 1.0).abs() < 1e-3
        && (r.contrast - 1.0).abs() < 1e-3
        && (r.brightness - 1.0).abs() < 1e-3
    {
        return;
    }
    for p in img.pixels_mut() {
        if p[3] == 0 {
            continue;
        }
        let mut c = [p[0] as f32, p[1] as f32, p[2] as f32];
        let luma = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2];
        for v in c.iter_mut() {
            *v = luma + (*v - luma) * r.saturation;
            *v = (*v - 128.0) * r.contrast + 128.0;
            *v *= r.brightness;
        }
        p[0] = c[0].round().clamp(0.0, 255.0) as u8;
        p[1] = c[1].round().clamp(0.0, 255.0) as u8;
        p[2] = c[2].round().clamp(0.0, 255.0) as u8;
    }
}

/// Darken pixels on strong luminance edges (Sobel), for a drawn outline.
pub fn outline(img: &mut RgbaImage, strength: f32) {
    if strength <= 0.0 {
        return;
    }
    let (w, h) = img.dimensions();
    let luma: Vec<f32> = img
        .pixels()
        .map(|p| {
            (0.299 * p[0] as f32 + 0.587 * p[1] as f32 + 0.114 * p[2] as f32) * p[3] as f32 / 255.0
        })
        .collect();
    let at = |x: i32, y: i32| -> f32 {
        let x = x.clamp(0, w as i32 - 1) as u32;
        let y = y.clamp(0, h as i32 - 1) as u32;
        luma[(y * w + x) as usize]
    };
    let mut edges = vec![0f32; (w * h) as usize];
    for y in 0..h as i32 {
        for x in 0..w as i32 {
            let gx = at(x + 1, y - 1) + 2.0 * at(x + 1, y) + at(x + 1, y + 1)
                - at(x - 1, y - 1)
                - 2.0 * at(x - 1, y)
                - at(x - 1, y + 1);
            let gy = at(x - 1, y + 1) + 2.0 * at(x, y + 1) + at(x + 1, y + 1)
                - at(x - 1, y - 1)
                - 2.0 * at(x, y - 1)
                - at(x + 1, y - 1);
            edges[(y as u32 * w + x as u32) as usize] = (gx * gx + gy * gy).sqrt();
        }
    }
    let threshold = 220.0 - 120.0 * strength;
    for (i, p) in img.pixels_mut().enumerate() {
        if p[3] > 0 && edges[i] > threshold {
            let k = 1.0 - 0.75 * strength;
            p[0] = (p[0] as f32 * k) as u8;
            p[1] = (p[1] as f32 * k) as u8;
            p[2] = (p[2] as f32 * k) as u8;
        }
    }
}

/// A deterministic xorshift generator: the same input always renders the same output.
pub struct Rng(u64);

impl Rng {
    pub fn new(seed: u64) -> Self {
        Self(seed.wrapping_mul(0x9E37_79B9_7F4A_7C15) | 1)
    }
    pub fn next_u64(&mut self) -> u64 {
        let mut x = self.0;
        x ^= x << 13;
        x ^= x >> 7;
        x ^= x << 17;
        self.0 = x;
        x
    }
    /// Uniform in 0..1.
    pub fn f(&mut self) -> f32 {
        (self.next_u64() >> 40) as f32 / (1u64 << 24) as f32
    }
    pub fn below(&mut self, n: usize) -> usize {
        (self.next_u64() % n.max(1) as u64) as usize
    }
}

/// K-means in Oklab over the opaque pixels of `images`, seeded k-means++.
/// One palette for every frame keeps an animation from flickering.
pub fn build_palette(images: &[&RgbaImage], k: usize) -> Vec<Rgb> {
    let mut samples: Vec<[f32; 3]> = Vec::new();
    let total: usize = images.iter().map(|i| i.pixels().len()).sum();
    let stride = (total / 12_000).max(1);
    let mut n = 0usize;
    for img in images {
        for p in img.pixels() {
            n += 1;
            if p[3] >= 128 && n.is_multiple_of(stride) {
                samples.push(color::to_oklab([p[0], p[1], p[2]]));
            }
        }
    }
    if samples.is_empty() {
        return vec![[0, 0, 0]];
    }
    let k = k.min(samples.len()).max(1);
    let mut rng = Rng::new(samples.len() as u64 ^ k as u64);
    let mut centers: Vec<[f32; 3]> = vec![samples[rng.below(samples.len())]];
    let mut d2: Vec<f32> = samples
        .iter()
        .map(|s| color::dist2(s, &centers[0]))
        .collect();
    while centers.len() < k {
        let sum: f32 = d2.iter().sum();
        if sum <= 0.0 {
            break;
        }
        let mut target = rng.f() * sum;
        let mut pick = samples.len() - 1;
        for (i, d) in d2.iter().enumerate() {
            target -= d;
            if target <= 0.0 {
                pick = i;
                break;
            }
        }
        let c = samples[pick];
        centers.push(c);
        for (i, s) in samples.iter().enumerate() {
            d2[i] = d2[i].min(color::dist2(s, &c));
        }
    }
    let mut assign = vec![0usize; samples.len()];
    for _ in 0..14 {
        let mut moved = false;
        for (i, s) in samples.iter().enumerate() {
            let best = nearest(&centers, s);
            if best != assign[i] {
                assign[i] = best;
                moved = true;
            }
        }
        let mut sums = vec![[0f32; 4]; centers.len()];
        for (i, s) in samples.iter().enumerate() {
            let a = &mut sums[assign[i]];
            a[0] += s[0];
            a[1] += s[1];
            a[2] += s[2];
            a[3] += 1.0;
        }
        for (c, s) in centers.iter_mut().zip(&sums) {
            if s[3] > 0.0 {
                *c = [s[0] / s[3], s[1] / s[3], s[2] / s[3]];
            }
        }
        if !moved {
            break;
        }
    }
    let mut out: Vec<Rgb> = centers.into_iter().map(color::from_oklab).collect();
    out.sort_unstable();
    out.dedup();
    out
}

fn nearest(centers: &[[f32; 3]], s: &[f32; 3]) -> usize {
    let mut best = 0;
    let mut bd = f32::MAX;
    for (j, c) in centers.iter().enumerate() {
        let d = color::dist2(s, c);
        if d < bd {
            bd = d;
            best = j;
        }
    }
    best
}

const BAYER4: [[f32; 4]; 4] = [
    [0.0, 8.0, 2.0, 10.0],
    [12.0, 4.0, 14.0, 6.0],
    [3.0, 11.0, 1.0, 9.0],
    [15.0, 7.0, 13.0, 5.0],
];

/// Map every opaque pixel to `palette`, dithering as asked.
pub fn quantize(img: &mut RgbaImage, palette: &[Rgb], dither: Dither) {
    if palette.is_empty() {
        return;
    }
    let labs: Vec<[f32; 3]> = palette.iter().map(|c| color::to_oklab(*c)).collect();
    let (w, h) = img.dimensions();
    // Typical spacing between palette entries, which sets the dither amplitude.
    let spread = (48.0 / (palette.len() as f32).sqrt()).clamp(6.0, 40.0);
    match dither {
        Dither::None | Dither::Ordered => {
            for (x, y, p) in img.enumerate_pixels_mut() {
                if p[3] == 0 {
                    continue;
                }
                let mut c = [p[0] as f32, p[1] as f32, p[2] as f32];
                if dither == Dither::Ordered {
                    let t = (BAYER4[(y % 4) as usize][(x % 4) as usize] + 0.5) / 16.0 - 0.5;
                    for v in c.iter_mut() {
                        *v += t * spread;
                    }
                }
                let q = palette[nearest(&labs, &color::to_oklab(clamp3(c)))];
                *p = Rgba([q[0], q[1], q[2], p[3]]);
            }
        }
        Dither::Diffuse => {
            let mut err = vec![[0f32; 3]; (w * h) as usize];
            for y in 0..h {
                for x in 0..w {
                    let i = (y * w + x) as usize;
                    let p = *img.get_pixel(x, y);
                    if p[3] == 0 {
                        continue;
                    }
                    let c = [
                        p[0] as f32 + err[i][0],
                        p[1] as f32 + err[i][1],
                        p[2] as f32 + err[i][2],
                    ];
                    let q = palette[nearest(&labs, &color::to_oklab(clamp3(c)))];
                    img.put_pixel(x, y, Rgba([q[0], q[1], q[2], p[3]]));
                    let e = [c[0] - q[0] as f32, c[1] - q[1] as f32, c[2] - q[2] as f32];
                    let mut push = |dx: i32, dy: i32, k: f32| {
                        let nx = x as i32 + dx;
                        let ny = y as i32 + dy;
                        if nx >= 0 && nx < w as i32 && ny < h as i32 {
                            let j = (ny as u32 * w + nx as u32) as usize;
                            for c in 0..3 {
                                err[j][c] += e[c] * k * 0.85;
                            }
                        }
                    };
                    push(1, 0, 7.0 / 16.0);
                    push(-1, 1, 3.0 / 16.0);
                    push(0, 1, 5.0 / 16.0);
                    push(1, 1, 1.0 / 16.0);
                }
            }
        }
    }
}

fn clamp3(c: [f32; 3]) -> Rgb {
    [
        c[0].round().clamp(0.0, 255.0) as u8,
        c[1].round().clamp(0.0, 255.0) as u8,
        c[2].round().clamp(0.0, 255.0) as u8,
    ]
}

/// Snap alpha to fully on or off: LEDs have no partial transparency, and
/// crisp sprite edges read better.
pub fn harden_alpha(img: &mut RgbaImage) {
    for p in img.pixels_mut() {
        p[3] = if p[3] >= 128 { 255 } else { 0 };
    }
}

/// Convert a sequence of frames (one picture or an animation) into pixel art
/// of `w`×`h`, sharing one palette across frames.
pub fn pixelate_frames(frames: &[RgbaImage], w: u32, h: u32, opts: &Resolved) -> Vec<RgbaImage> {
    let mut out: Vec<RgbaImage> = frames
        .iter()
        .map(|f| {
            let mut img = fit(f, w, h, opts.fit, opts.focus);
            harden_alpha(&mut img);
            adjust(&mut img, opts);
            img
        })
        .collect();
    let palette = match (&opts.palette, opts.colors) {
        (Some(p), _) => Some(p.clone()),
        (None, 0) => None,
        (None, k) => {
            let step = (out.len() / 8).max(1);
            let sample: Vec<&RgbaImage> = out.iter().step_by(step).collect();
            Some(build_palette(&sample, k as usize))
        }
    };
    for img in out.iter_mut() {
        if let Some(p) = &palette {
            quantize(img, p, opts.dither);
        }
        outline(img, opts.outline);
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    fn gradient(w: u32, h: u32) -> RgbaImage {
        RgbaImage::from_fn(w, h, |x, y| {
            Rgba([(x * 255 / w) as u8, (y * 255 / h) as u8, 90, 255])
        })
    }

    #[test]
    fn cover_and_contain_produce_the_box_size() {
        let src = gradient(300, 120);
        for f in [Fit::Cover, Fit::Contain, Fit::Stretch] {
            let out = fit(&src, 64, 64, f, [0.5, 0.5]);
            assert_eq!(out.dimensions(), (64, 64), "{f:?}");
        }
        let contained = fit(&src, 64, 64, Fit::Contain, [0.5, 0.5]);
        assert_eq!(
            contained.get_pixel(0, 0)[3],
            0,
            "letterbox stays transparent"
        );
    }

    #[test]
    fn quantizing_limits_the_colour_count() {
        let opts = PixelOpts {
            colors: Some(8),
            ..Default::default()
        }
        .resolve()
        .unwrap();
        let out = pixelate_frames(&[gradient(200, 200)], 64, 64, &opts);
        let mut seen: Vec<[u8; 3]> = out[0].pixels().map(|p| [p[0], p[1], p[2]]).collect();
        seen.sort_unstable();
        seen.dedup();
        assert!(seen.len() <= 8, "{} colours", seen.len());
    }

    #[test]
    fn named_palette_is_used_exactly() {
        let opts = PixelOpts {
            palette: Some("handheld".into()),
            dither: Some(Dither::Ordered),
            ..Default::default()
        }
        .resolve()
        .unwrap();
        let pal = color::palette("handheld").unwrap();
        let out = pixelate_frames(&[gradient(80, 80)], 64, 64, &opts);
        assert!(out[0].pixels().all(|p| pal.contains(&[p[0], p[1], p[2]])));
    }

    #[test]
    fn bad_values_are_usage_errors() {
        assert!(PixelOpts {
            colors: Some(1),
            ..Default::default()
        }
        .resolve()
        .is_err());
        assert!(PixelOpts {
            focus: Some([2.0, 0.0]),
            ..Default::default()
        }
        .resolve()
        .is_err());
        assert!(PixelOpts {
            palette: Some("nope".into()),
            ..Default::default()
        }
        .resolve()
        .is_err());
    }
}
