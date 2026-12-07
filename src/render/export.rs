//! A 64×64 GIF89a for sharing: one global palette of at most 256 colours,
//! no per-frame colour tables, looping forever. The Divoom app imports this
//! shape from a phone's photo library.

use std::collections::HashMap;
use std::fs::File;
use std::io::BufWriter;
use std::path::Path;

use image::RgbaImage;
use pk_cli_core::CliError;
use serde::Serialize;

use super::color::Rgb;
use super::pixelate::{build_palette, quantize, Dither};
use super::{Animation, SIZE};

#[derive(Debug, Serialize)]
pub struct Exported {
    pub path: String,
    pub frames: usize,
    pub delay_ms: u32,
    pub colors: usize,
    pub bytes: u64,
}

/// The animation's frames mapped onto one palette of at most `max` colours
/// (256 or fewer).
fn palettize(anim: &Animation, max: usize) -> (Vec<Rgb>, Vec<Vec<u8>>) {
    let mut seen: Vec<Rgb> = Vec::new();
    let mut index: HashMap<Rgb, u8> = HashMap::new();
    let mut fits = true;
    'outer: for f in &anim.frames {
        for p in f.pixels() {
            if let std::collections::hash_map::Entry::Vacant(e) = index.entry(p.0) {
                if seen.len() == max {
                    fits = false;
                    break 'outer;
                }
                e.insert(seen.len() as u8);
                seen.push(p.0);
            }
        }
    }
    let frames: Vec<RgbaImage> = anim
        .frames
        .iter()
        .map(|f| image::DynamicImage::ImageRgb8(f.clone()).to_rgba8())
        .collect();
    let (palette, frames) = if fits {
        (seen, frames)
    } else {
        let refs: Vec<&RgbaImage> = frames.iter().collect();
        let palette = build_palette(&refs, max);
        let mapped = frames
            .into_iter()
            .map(|mut f| {
                quantize(&mut f, &palette, Dither::None);
                f
            })
            .collect();
        index = palette
            .iter()
            .enumerate()
            .map(|(i, c)| (*c, i as u8))
            .collect();
        (palette, mapped)
    };
    let indexed = frames
        .iter()
        .map(|f| f.pixels().map(|p| index[&[p[0], p[1], p[2]]]).collect())
        .collect();
    (palette, indexed)
}

/// The animation's frames with at most `max` colours between them, mapped
/// to the nearest without dithering when there are more.
pub fn limit_colors(anim: &Animation, max: usize) -> Vec<image::RgbImage> {
    let (palette, indexed) = palettize(anim, max);
    indexed
        .iter()
        .map(|ix| {
            let side = SIZE as u32;
            image::RgbImage::from_fn(side, side, |x, y| {
                image::Rgb(palette[ix[y as usize * SIZE + x as usize] as usize])
            })
        })
        .collect()
}

pub fn write_gif(anim: &Animation, path: &Path) -> Result<Exported, CliError> {
    if anim.frames.is_empty() {
        return Err(CliError::Usage("nothing to export: no frames".into()));
    }
    let (palette, frames) = palettize(anim, 256);
    let flat: Vec<u8> = palette.iter().flatten().copied().collect();
    if let Some(dir) = path.parent().filter(|d| !d.as_os_str().is_empty()) {
        std::fs::create_dir_all(dir)
            .map_err(|e| CliError::Other(format!("creating {}: {e}", dir.display())))?;
    }
    // Encode beside the target and rename over it only when complete, so a
    // failure never leaves a truncated GIF where a good one was.
    let tmp = path.with_extension("gif.part");
    let result = encode(&tmp, &flat, &frames, anim.delay_ms)
        .and_then(|()| std::fs::rename(&tmp, path).map_err(|e| io_err(path, e)));
    if result.is_err() {
        let _ = std::fs::remove_file(&tmp);
    }
    result?;
    let bytes = std::fs::metadata(path).map_err(|e| io_err(path, e))?.len();
    Ok(Exported {
        path: path.display().to_string(),
        frames: frames.len(),
        delay_ms: anim.delay_ms,
        colors: palette.len(),
        bytes,
    })
}

fn io_err(path: &Path, e: std::io::Error) -> CliError {
    CliError::Other(format!("writing {}: {e}", path.display()))
}

fn encode(path: &Path, flat: &[u8], frames: &[Vec<u8>], delay_ms: u32) -> Result<(), CliError> {
    let enc_err = |e: gif::EncodingError| CliError::Other(format!("encoding GIF: {e}"));
    {
        let file = File::create(path).map_err(|e| io_err(path, e))?;
        let side = SIZE as u16;
        let mut enc = gif::Encoder::new(BufWriter::new(file), side, side, flat).map_err(enc_err)?;
        enc.set_repeat(gif::Repeat::Infinite).map_err(enc_err)?;
        // GIF delays are in hundredths of a second.
        let delay = (delay_ms.div_ceil(10)).clamp(2, u16::MAX as u32) as u16;
        for f in frames {
            let frame = gif::Frame {
                width: side,
                height: side,
                delay,
                buffer: std::borrow::Cow::Borrowed(f),
                ..Default::default()
            };
            enc.write_frame(&frame).map_err(enc_err)?;
        }
        enc.into_inner()
            .map_err(enc_err)?
            .into_inner()
            .map_err(|e| io_err(path, e.into_error()))?
            .sync_all()
            .map_err(|e| io_err(path, e))?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use image::{Rgb as Px, RgbImage};

    #[test]
    fn limit_colors_caps_the_whole_animation_and_keeps_small_ones() {
        let rich: Vec<RgbImage> = (0..2u32)
            .map(|i| {
                RgbImage::from_fn(64, 64, |x, y| {
                    Px([(x * 4) as u8, (y * 4) as u8, (i * 9) as u8])
                })
            })
            .collect();
        let anim = Animation {
            frames: rich,
            delay_ms: 100,
        };
        let out = limit_colors(&anim, 255);
        let distinct: std::collections::HashSet<[u8; 3]> =
            out.iter().flat_map(|f| f.pixels().map(|p| p.0)).collect();
        assert!(distinct.len() <= 255, "{}", distinct.len());
        assert!(out.iter().all(|f| f.dimensions() == (64, 64)));

        let few: Vec<RgbImage> = (0..2u32)
            .map(|i| RgbImage::from_fn(64, 64, |x, _| Px([(x % 8) as u8, i as u8, 0])))
            .collect();
        let anim = Animation {
            frames: few.clone(),
            delay_ms: 100,
        };
        assert_eq!(
            limit_colors(&anim, 255),
            few,
            "16 colours come back unchanged"
        );
    }

    #[test]
    fn writes_a_global_palette_gif_that_reads_back() {
        let frames: Vec<RgbImage> = (0..3)
            .map(|i| RgbImage::from_fn(64, 64, |x, y| Px([(x * 4) as u8, (y * 4) as u8, i * 80])))
            .collect();
        let anim = Animation {
            frames,
            delay_ms: 120,
        };
        let path =
            std::env::temp_dir().join(format!("pixoo-export-test-{}.gif", std::process::id()));
        let out = write_gif(&anim, &path).unwrap();
        assert_eq!(out.frames, 3);
        assert!(out.colors <= 256);
        let mut opts = gif::DecodeOptions::new();
        opts.set_color_output(gif::ColorOutput::Indexed);
        let mut dec = opts.read_info(File::open(&path).unwrap()).unwrap();
        assert_eq!((dec.width(), dec.height()), (64, 64));
        assert!(dec.global_palette().is_some());
        let mut n = 0;
        while let Some(f) = dec.read_next_frame().unwrap() {
            assert!(f.palette.is_none(), "a frame carries its own colour table");
            assert_eq!(f.delay, 12);
            n += 1;
        }
        assert_eq!(n, 3);
        std::fs::remove_file(path).unwrap();
    }
}
