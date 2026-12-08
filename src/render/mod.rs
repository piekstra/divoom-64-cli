//! Everything that turns a request into 64×64 frames, entirely offline.

pub mod canvas;
pub mod check;
pub mod color;
pub mod effects;
pub mod export;
pub mod font;
pub mod media;
pub mod pixelate;
pub mod preview;
pub mod scene;
pub mod templates;

use image::{RgbImage, RgbaImage};
use pk_cli_core::CliError;
use serde::Serialize;

/// The panel is 64×64.
pub const SIZE: usize = 64;
/// The most frames the panel accepts in one animation.
pub const MAX_FRAMES: usize = 60;
/// The default frame budget. A full 64×64 frame takes ~1.4 s to upload,
/// so 20 frames is ~30 s.
pub const DEFAULT_FRAMES: usize = 20;

/// Measured upload time per frame at each width the panel accepts. It
/// upscales 32- and 16-wide frames to fill the screen.
fn secs_per_frame(width: u32) -> f32 {
    match width {
        16 => 0.05,
        32 => 0.7,
        _ => 1.45,
    }
}

/// A finished animation (or a single picture) ready for the panel.
#[derive(Clone)]
pub struct Animation {
    pub frames: Vec<RgbImage>,
    pub delay_ms: u32,
}

#[derive(Debug, Clone, Serialize)]
pub struct Summary {
    pub frames: usize,
    pub delay_ms: u32,
    pub loop_ms: u64,
    pub colors: usize,
    /// Width the frames go to the panel at: 64, or 32/16 when every frame is
    /// made of uniform 2×2 or 4×4 blocks (lossless, and much faster).
    pub upload_width: u32,
    /// Estimated upload time.
    pub upload_secs: f64,
}

impl Animation {
    pub fn summary(&self) -> Summary {
        let mut seen = std::collections::HashSet::new();
        for f in &self.frames {
            for p in f.pixels() {
                seen.insert(p.0);
            }
        }
        let upload_width = SIZE as u32 / self.block_factor();
        Summary {
            frames: self.frames.len(),
            delay_ms: self.delay_ms,
            loop_ms: self.frames.len() as u64 * self.delay_ms as u64,
            colors: seen.len(),
            upload_width,
            upload_secs: (self.upload_secs() as f64 * 10.0).round() / 10.0,
        }
    }

    pub fn upload_secs(&self) -> f32 {
        self.frames.len() as f32 * secs_per_frame(SIZE as u32 / self.block_factor())
    }

    /// The largest of 4, 2, 1 such that every frame is uniform square blocks
    /// of that size.
    pub fn block_factor(&self) -> u32 {
        [4u32, 2]
            .into_iter()
            .find(|&k| {
                self.frames.iter().all(|f| {
                    f.width() == SIZE as u32
                        && f.height() == SIZE as u32
                        && f.enumerate_pixels()
                            .all(|(x, y, p)| *p == *f.get_pixel(x - x % k, y - y % k))
                })
            })
            .unwrap_or(1)
    }

    /// Frames as the panel takes them: `(width, RGB bytes per frame)`.
    pub fn wire_frames(&self) -> (u32, Vec<Vec<u8>>) {
        let k = self.block_factor();
        let w = SIZE as u32 / k;
        let frames = self
            .frames
            .iter()
            .map(|f| {
                let mut out = Vec::with_capacity((w * w * 3) as usize);
                for y in 0..w {
                    for x in 0..w {
                        out.extend_from_slice(&f.get_pixel(x * k, y * k).0);
                    }
                }
                out
            })
            .collect();
        (w, frames)
    }
}

pub struct MediaRequest<'a> {
    pub src: &'a str,
    pub pixel: &'a pixelate::PixelOpts,
    pub max_frames: usize,
    /// Playback speed multiplier.
    pub speed: f32,
    pub start: Option<f32>,
    pub duration: Option<f32>,
    pub fps: Option<f32>,
    /// Fill colour behind transparent pixels.
    pub background: color::Rgb,
}

/// Load a picture/GIF/video and turn it into panel frames.
pub fn media_to_animation(
    req: &MediaRequest,
) -> Result<(Animation, media::MediaKind, (u32, u32)), CliError> {
    let opts = req.pixel.resolve()?;
    if req.max_frames == 0 || req.max_frames > MAX_FRAMES {
        return Err(CliError::Usage(format!(
            "max frames must be 1-{MAX_FRAMES}"
        )));
    }
    let m = media::load(
        req.src,
        &media::LoadOpts {
            start: req.start,
            duration: req.duration,
            fps: req.fps,
            max_frames: req.max_frames,
        },
    )?;
    let (picks, delay) = media::retime(&m.delays, req.max_frames, req.speed);
    // Pixelate each distinct source frame once.
    let mut uniq = picks.clone();
    uniq.sort_unstable();
    uniq.dedup();
    let src: Vec<RgbaImage> = uniq.iter().map(|i| m.frames[*i].clone()).collect();
    let pix = pixelate::pixelate_frames(&src, SIZE as u32, SIZE as u32, &opts);
    let flatten = |img: &RgbaImage| {
        let mut c = canvas::Canvas::new(SIZE as u32, SIZE as u32, req.background);
        c.draw_image(img, 0, 0, 1.0, canvas::Blend::Normal);
        c.to_rgb()
    };
    let flat: Vec<RgbImage> = pix.iter().map(flatten).collect();
    let frames = picks
        .iter()
        .map(|p| flat[uniq.binary_search(p).expect("pick is in uniq")].clone())
        .collect();
    Ok((
        Animation {
            frames,
            delay_ms: delay,
        },
        m.kind,
        m.source_size,
    ))
}

/// A one-off text card: centred, wrapped words, optional scroll.
pub fn text_card(
    text: &str,
    fg: color::Rgb,
    bg: color::Rgb,
    font_: font::Font,
    scale: u32,
) -> Animation {
    let lines = wrap(text, font_, scale, SIZE as u32 - 2);
    let block = lines.join("\n");
    let (_, h) = font::measure(&block, font_, scale);
    let mut c = canvas::Canvas::new(SIZE as u32, SIZE as u32, bg);
    let y = (SIZE as i32 - h as i32) / 2;
    let style = font::TextStyle {
        font: font_,
        scale,
        color: fg,
        alpha: 1.0,
        outline: None,
        shadow: None,
        align: font::Align::Center,
        blend: canvas::Blend::Normal,
    };
    font::draw(&mut c, &block, 0, y.max(0), Some(SIZE as u32), &style);
    Animation {
        frames: vec![c.to_rgb()],
        delay_ms: 1000,
    }
}

/// Greedy word wrap to `width` pixels.
pub fn wrap(text: &str, f: font::Font, scale: u32, width: u32) -> Vec<String> {
    let mut lines = Vec::new();
    for para in text.split('\n') {
        let mut line = String::new();
        for word in para.split_whitespace() {
            let candidate = if line.is_empty() {
                word.to_string()
            } else {
                format!("{line} {word}")
            };
            if font::measure(&candidate, f, scale).0 <= width || line.is_empty() {
                line = candidate;
            } else {
                lines.push(std::mem::take(&mut line));
                line = word.to_string();
            }
        }
        lines.push(line);
    }
    lines
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn wrap_breaks_long_text() {
        let lines = wrap(
            "the quick brown fox jumps over the lazy dog",
            font::Font::Small,
            1,
            62,
        );
        assert!(lines.len() >= 3);
        for l in &lines {
            assert!(font::measure(l, font::Font::Small, 1).0 <= 62 || !l.contains(' '));
        }
    }

    #[test]
    fn blocky_frames_upload_smaller() {
        let mut f = RgbImage::new(64, 64);
        for (x, y, p) in f.enumerate_pixels_mut() {
            *p = image::Rgb([(x / 4 * 16) as u8, (y / 4 * 16) as u8, 0]);
        }
        let a = Animation {
            frames: vec![f.clone()],
            delay_ms: 100,
        };
        assert_eq!(a.block_factor(), 4);
        let (w, data) = a.wire_frames();
        assert_eq!((w, data[0].len()), (16, 16 * 16 * 3));
        assert_eq!(&data[0][3..6], &f.get_pixel(4, 0).0);
        f.put_pixel(1, 0, image::Rgb([9, 9, 9]));
        let a = Animation {
            frames: vec![a.frames[0].clone(), f],
            delay_ms: 100,
        };
        assert_eq!(a.block_factor(), 1);
        assert_eq!(a.wire_frames().1[0].len(), 64 * 64 * 3);
    }

    #[test]
    fn text_card_is_one_frame() {
        let a = text_card("Hi", [255, 255, 255], [0, 0, 0], font::Font::Small, 2);
        assert_eq!(a.frames.len(), 1);
        assert!(a.frames[0].pixels().any(|p| p.0 == [255, 255, 255]));
    }
}
