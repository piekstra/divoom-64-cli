//! Writing what the panel would show to a file: an enlarged PNG (a contact
//! sheet for animations), or an animated GIF. Optional coordinate grid for
//! placing layers, and an LED look that mimics the panel's dots.

use std::fs::File;
use std::io::BufWriter;
use std::path::Path;

use image::codecs::gif::{GifEncoder, Repeat};
use image::{Delay, Frame, Rgb, RgbImage, RgbaImage};
use pk_cli_core::CliError;
use serde::Serialize;

use super::canvas::{Blend, Canvas};
use super::font::{self, Align, Font, TextStyle};
use super::Animation;

#[derive(Debug, Clone, Copy)]
pub struct PreviewOpts {
    /// Pixels per panel pixel.
    pub scale: u32,
    /// Draw a labelled 8-pixel grid.
    pub grid: bool,
    /// Round LED dots with dark gaps.
    pub led: bool,
    /// Frames in a PNG contact sheet (animations only).
    pub sheet_frames: usize,
}

impl Default for PreviewOpts {
    fn default() -> Self {
        Self {
            scale: 8,
            grid: false,
            led: false,
            sheet_frames: 8,
        }
    }
}

#[derive(Debug, Serialize)]
pub struct Written {
    pub path: String,
    pub format: &'static str,
    pub width: u32,
    pub height: u32,
    /// Frames drawn into the file (a sheet holds a sample).
    pub frames_shown: usize,
}

const MARGIN: u32 = 18;

fn enlarge(f: &RgbImage, o: &PreviewOpts) -> RgbImage {
    let s = o.scale.max(1);
    let m = if o.grid { MARGIN } else { 0 };
    let (w, h) = (f.width() * s + m, f.height() * s + m);
    let mut out = RgbImage::from_pixel(w, h, Rgb([18, 18, 22]));
    for (x, y, p) in f.enumerate_pixels() {
        for dy in 0..s {
            for dx in 0..s {
                let lit = if o.led && s >= 4 {
                    let cx = dx as f32 + 0.5 - s as f32 / 2.0;
                    let cy = dy as f32 + 0.5 - s as f32 / 2.0;
                    (cx * cx + cy * cy).sqrt() <= s as f32 * 0.42
                } else {
                    true
                };
                let c = if lit { *p } else { Rgb([8, 8, 10]) };
                out.put_pixel(m + x * s + dx, m + y * s + dy, c);
            }
        }
    }
    if o.grid {
        draw_grid(&mut out, f.width(), f.height(), s);
    }
    out
}

fn draw_grid(img: &mut RgbImage, w: u32, h: u32, s: u32) {
    let line = Rgb([0, 170, 190]);
    for gx in (0..=w).step_by(8) {
        let x = MARGIN + (gx * s).min(w * s - 1);
        for y in MARGIN..img.height() {
            if y % 2 == 0 {
                img.put_pixel(x, y, line);
            }
        }
    }
    for gy in (0..=h).step_by(8) {
        let y = MARGIN + (gy * s).min(h * s - 1);
        for x in MARGIN..img.width() {
            if x % 2 == 0 {
                img.put_pixel(x, y, line);
            }
        }
    }
    // Labels: draw into a canvas the size of the image, then copy lit pixels.
    let mut c = Canvas::new(img.width(), img.height(), [0, 0, 0]);
    let st = TextStyle {
        font: Font::Tiny,
        scale: 2,
        color: [200, 230, 235],
        alpha: 1.0,
        outline: None,
        shadow: None,
        align: Align::Left,
        blend: Blend::Normal,
    };
    for g in (0..w).step_by(8) {
        font::draw(
            &mut c,
            &g.to_string(),
            (MARGIN + g * s + 2) as i32,
            3,
            None,
            &st,
        );
    }
    for g in (0..h).step_by(8) {
        font::draw(
            &mut c,
            &g.to_string(),
            1,
            (MARGIN + g * s + 2) as i32,
            None,
            &st,
        );
    }
    for y in 0..img.height() {
        for x in 0..img.width() {
            let p = c.get(x, y);
            if p != [0, 0, 0] {
                img.put_pixel(x, y, Rgb(p));
            }
        }
    }
}

/// Write `anim` to `path`; the extension picks PNG or GIF.
pub fn write(anim: &Animation, path: &Path, o: &PreviewOpts) -> Result<Written, CliError> {
    let ext = path
        .extension()
        .and_then(|e| e.to_str())
        .map(|e| e.to_ascii_lowercase())
        .unwrap_or_default();
    if let Some(dir) = path.parent().filter(|d| !d.as_os_str().is_empty()) {
        std::fs::create_dir_all(dir)
            .map_err(|e| CliError::Other(format!("creating {}: {e}", dir.display())))?;
    }
    let io = |e: std::io::Error| CliError::Other(format!("writing {}: {e}", path.display()));
    match ext.as_str() {
        "gif" if !o.grid && !o.led => {
            let side = super::export::write_scaled_gif(anim, path, o.scale)?;
            Ok(Written {
                path: path.display().to_string(),
                format: "gif",
                width: side,
                height: side,
                frames_shown: anim.frames.len(),
            })
        }
        "gif" => {
            let file = File::create(path).map_err(io)?;
            let mut enc = GifEncoder::new_with_speed(BufWriter::new(file), 10);
            enc.set_repeat(Repeat::Infinite)
                .map_err(|e| CliError::Other(e.to_string()))?;
            let mut size = (0, 0);
            for f in &anim.frames {
                let big = enlarge(f, o);
                size = big.dimensions();
                let rgba: RgbaImage = image::DynamicImage::ImageRgb8(big).to_rgba8();
                let delay = Delay::from_numer_denom_ms(anim.delay_ms, 1);
                enc.encode_frame(Frame::from_parts(rgba, 0, 0, delay))
                    .map_err(|e| CliError::Other(format!("encoding GIF: {e}")))?;
            }
            Ok(Written {
                path: path.display().to_string(),
                format: "gif",
                width: size.0,
                height: size.1,
                frames_shown: anim.frames.len(),
            })
        }
        "png" | "" => {
            let picks = sample(anim.frames.len(), o.sheet_frames.max(1));
            let tiles: Vec<RgbImage> = picks.iter().map(|i| enlarge(&anim.frames[*i], o)).collect();
            let (tw, th) = tiles[0].dimensions();
            let cols = tiles.len().min(4) as u32;
            let rows = (tiles.len() as u32).div_ceil(cols);
            let gap = if tiles.len() > 1 { 6 } else { 0 };
            let mut sheet = RgbImage::from_pixel(
                cols * tw + (cols - 1) * gap,
                rows * th + (rows - 1) * gap,
                Rgb([40, 40, 48]),
            );
            for (k, t) in tiles.iter().enumerate() {
                let (cx, cy) = (k as u32 % cols, k as u32 / cols);
                image::imageops::overlay(
                    &mut sheet,
                    t,
                    (cx * (tw + gap)) as i64,
                    (cy * (th + gap)) as i64,
                );
            }
            let out = if ext.is_empty() {
                path.with_extension("png")
            } else {
                path.to_path_buf()
            };
            sheet
                .save(&out)
                .map_err(|e| CliError::Other(format!("writing {}: {e}", out.display())))?;
            Ok(Written {
                path: out.display().to_string(),
                format: "png",
                width: sheet.width(),
                height: sheet.height(),
                frames_shown: tiles.len(),
            })
        }
        other => Err(CliError::Usage(format!(
            "preview writes .png or .gif, not .{other}"
        ))),
    }
}

/// Evenly spaced indices, always including the first frame.
fn sample(n: usize, k: usize) -> Vec<usize> {
    if n <= k {
        return (0..n).collect();
    }
    (0..k).map(|i| i * n / k).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn anim(n: usize) -> Animation {
        Animation {
            frames: (0..n)
                .map(|i| RgbImage::from_pixel(64, 64, Rgb([i as u8 * 10, 0, 0])))
                .collect(),
            delay_ms: 100,
        }
    }

    #[test]
    fn writes_png_sheet_and_gif() {
        let dir = std::env::temp_dir().join(format!("pixoo-preview-test-{}", std::process::id()));
        let png = write(
            &anim(12),
            &dir.join("a.png"),
            &PreviewOpts {
                scale: 2,
                ..Default::default()
            },
        )
        .unwrap();
        assert_eq!(png.frames_shown, 8);
        assert_eq!(png.width, 4 * 128 + 3 * 6);
        let gif = write(
            &anim(3),
            &dir.join("a.gif"),
            &PreviewOpts {
                scale: 2,
                grid: true,
                led: true,
                ..Default::default()
            },
        )
        .unwrap();
        assert_eq!(gif.frames_shown, 3);
        assert_eq!(gif.width, 128 + MARGIN);
        assert!(write(&anim(1), &dir.join("a.bmp"), &PreviewOpts::default()).is_err());
        std::fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn sample_spreads_evenly() {
        assert_eq!(sample(3, 8), vec![0, 1, 2]);
        assert_eq!(sample(16, 4), vec![0, 4, 8, 12]);
    }
}
