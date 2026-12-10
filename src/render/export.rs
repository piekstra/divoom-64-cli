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
    encode_in_place(path, &flat, &frames, anim.delay_ms, 1, false)?;
    let bytes = std::fs::metadata(path).map_err(|e| io_err(path, e))?.len();
    Ok(Exported {
        path: path.display().to_string(),
        frames: frames.len(),
        delay_ms: anim.delay_ms,
        colors: palette.len(),
        bytes,
    })
}

/// A GIF of `anim` enlarged `scale` times, for looking at: one palette for
/// the whole animation, as `write_gif` makes it, and each frame after the
/// first stored as only the rectangle that changed. Returns the side length.
pub fn write_scaled_gif(anim: &Animation, path: &Path, scale: u32) -> Result<u32, CliError> {
    if anim.frames.is_empty() {
        return Err(CliError::Usage("nothing to write: no frames".into()));
    }
    let side = SIZE as u32 * scale;
    if side > u16::MAX as u32 {
        return Err(CliError::Usage(format!("a {side}-pixel GIF is too large")));
    }
    let (palette, frames) = palettize(anim, 256);
    let flat: Vec<u8> = palette.iter().flatten().copied().collect();
    encode_in_place(path, &flat, &frames, anim.delay_ms, scale as usize, true)?;
    Ok(side)
}

/// `encode` beside `path` and rename over it only when complete, so a
/// failure never leaves a truncated GIF where a good one was.
fn encode_in_place(
    path: &Path,
    flat: &[u8],
    frames: &[Vec<u8>],
    delay_ms: u32,
    scale: usize,
    crop: bool,
) -> Result<(), CliError> {
    if let Some(dir) = path.parent().filter(|d| !d.as_os_str().is_empty()) {
        std::fs::create_dir_all(dir)
            .map_err(|e| CliError::Other(format!("creating {}: {e}", dir.display())))?;
    }
    let tmp = path.with_extension("gif.part");
    let result = encode(&tmp, flat, frames, delay_ms, scale, crop)
        .and_then(|()| std::fs::rename(&tmp, path).map_err(|e| io_err(path, e)));
    if result.is_err() {
        let _ = std::fs::remove_file(&tmp);
    }
    result
}

/// The smallest box (x0, y0, x1, y1), ends exclusive, holding every pixel
/// that differs between two frames; None when they are the same.
fn changed_box(a: &[u8], b: &[u8]) -> Option<(usize, usize, usize, usize)> {
    let (mut x0, mut y0, mut x1, mut y1) = (SIZE, SIZE, 0, 0);
    for y in 0..SIZE {
        for x in 0..SIZE {
            if a[y * SIZE + x] != b[y * SIZE + x] {
                x0 = x0.min(x);
                y0 = y0.min(y);
                x1 = x1.max(x + 1);
                y1 = y1.max(y + 1);
            }
        }
    }
    (x1 > 0).then_some((x0, y0, x1, y1))
}

/// How old another run's staging file must be before a run takes it
/// for abandoned: far longer than any encode takes.
const STALE_PART: std::time::Duration = std::time::Duration::from_secs(3600);

/// The staging file for writing `path` in this process: beside it, so the
/// rename stays on one filesystem, and named for the process, so two runs
/// writing one file do not share it (`hearth.4242.mp4.part`). Removes what
/// an interrupted run left for the same file over an hour ago.
pub fn staging_path(path: &Path) -> std::path::PathBuf {
    let ext = path.extension().and_then(|e| e.to_str()).unwrap_or("out");
    remove_stale_parts(path, ext, STALE_PART);
    path.with_extension(format!("{}.{ext}.part", std::process::id()))
}

/// Remove `<stem>.<anything>.<ext>.part` files beside `path` last changed
/// more than `age` ago.
fn remove_stale_parts(path: &Path, ext: &str, age: std::time::Duration) {
    let (Some(dir), Some(stem)) = (path.parent(), path.file_stem().and_then(|s| s.to_str())) else {
        return;
    };
    let dir = if dir.as_os_str().is_empty() {
        Path::new(".")
    } else {
        dir
    };
    let Ok(entries) = std::fs::read_dir(dir) else {
        return;
    };
    let (head, tail) = (format!("{stem}."), format!(".{ext}.part"));
    for e in entries.flatten() {
        let name = e.file_name();
        let Some(name) = name.to_str() else { continue };
        let ours = name.len() > head.len() + tail.len()
            && name.starts_with(&head)
            && name.ends_with(&tail)
            && name[head.len()..name.len() - tail.len()]
                .bytes()
                .all(|b| b.is_ascii_digit());
        let old = e
            .metadata()
            .and_then(|m| m.modified())
            .ok()
            .and_then(|t| t.elapsed().ok())
            .is_some_and(|d| d > age);
        if ours && old {
            let _ = std::fs::remove_file(e.path());
        }
    }
}

fn io_err(path: &Path, e: std::io::Error) -> CliError {
    CliError::Other(format!("writing {}: {e}", path.display()))
}

/// Writes 64x64 index frames enlarged `scale` times. With `crop`, each frame
/// after the first is only the rectangle that changed, kept over the one
/// before; without it every frame is whole, the shape the Divoom app imports.
fn encode(
    path: &Path,
    flat: &[u8],
    frames: &[Vec<u8>],
    delay_ms: u32,
    scale: usize,
    crop: bool,
) -> Result<(), CliError> {
    let enc_err = |e: gif::EncodingError| CliError::Other(format!("encoding GIF: {e}"));
    {
        let file = File::create(path).map_err(|e| io_err(path, e))?;
        let side = (SIZE * scale) as u16;
        let mut enc = gif::Encoder::new(BufWriter::new(file), side, side, flat).map_err(enc_err)?;
        enc.set_repeat(gif::Repeat::Infinite).map_err(enc_err)?;
        // GIF delays are in hundredths of a second.
        let delay = (delay_ms.div_ceil(10)).clamp(2, u16::MAX as u32) as u16;
        let mut before: Option<&Vec<u8>> = None;
        for f in frames {
            let (x0, y0, x1, y1) = match before {
                // An unchanged frame still needs a pixel to carry its delay.
                Some(b) if crop => changed_box(b, f).unwrap_or((0, 0, 1, 1)),
                _ => (0, 0, SIZE, SIZE),
            };
            let buffer: std::borrow::Cow<[u8]> =
                if scale == 1 && (x0, y0, x1, y1) == (0, 0, SIZE, SIZE) {
                    std::borrow::Cow::Borrowed(f)
                } else {
                    let mut b = Vec::with_capacity((x1 - x0) * (y1 - y0) * scale * scale);
                    for y in y0 * scale..y1 * scale {
                        for x in x0 * scale..x1 * scale {
                            b.push(f[(y / scale) * SIZE + x / scale]);
                        }
                    }
                    std::borrow::Cow::Owned(b)
                };
            let frame = gif::Frame {
                left: (x0 * scale) as u16,
                top: (y0 * scale) as u16,
                width: ((x1 - x0) * scale) as u16,
                height: ((y1 - y0) * scale) as u16,
                delay,
                dispose: gif::DisposalMethod::Keep,
                buffer,
                ..Default::default()
            };
            enc.write_frame(&frame).map_err(enc_err)?;
            before = Some(f);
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
    #[test]
    fn only_another_runs_old_staging_file_is_removed() {
        let dir = std::env::temp_dir().join(format!("pixoo-parts-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let touch = |name: &str, hours: u64| {
            let f = std::fs::File::create(dir.join(name)).unwrap();
            let t = std::time::SystemTime::now() - std::time::Duration::from_secs(hours * 3600);
            f.set_modified(t).unwrap();
        };
        touch("out.111.mp4.part", 2);
        touch("out.222.mp4.part", 0);
        touch("out.mp4.part", 2);
        touch("other.333.mp4.part", 2);
        touch("out.444.wav.part", 2);
        let part = staging_path(&dir.join("out.mp4"));
        assert_eq!(
            part.file_name().unwrap().to_str().unwrap(),
            format!("out.{}.mp4.part", std::process::id())
        );
        let left: std::collections::BTreeSet<String> = std::fs::read_dir(&dir)
            .unwrap()
            .map(|e| e.unwrap().file_name().into_string().unwrap())
            .collect();
        let want = [
            "out.222.mp4.part",
            "out.mp4.part",
            "other.333.mp4.part",
            "out.444.wav.part",
        ];
        assert_eq!(left, want.iter().map(|s| s.to_string()).collect());
        let _ = std::fs::remove_dir_all(&dir);
    }

    use super::*;
    use image::{Rgb as Px, RgbImage};

    #[test]
    fn a_scaled_gif_that_cannot_be_put_in_place_leaves_no_part_file() {
        let anim = Animation {
            frames: vec![RgbImage::from_pixel(64, 64, Px([1, 2, 3]))],
            delay_ms: 100,
        };
        // A directory where the GIF should go: the encode succeeds, the
        // rename over it fails, and nothing is left beside it.
        let dir = std::env::temp_dir().join(format!("pixoo-scaled-dir-{}.gif", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        assert!(write_scaled_gif(&anim, &dir, 2).is_err());
        assert!(dir.is_dir());
        assert!(!dir.with_extension("gif.part").exists());
        std::fs::remove_dir(&dir).unwrap();
    }

    #[test]
    fn a_scaled_gif_stores_only_what_changed_and_plays_back_whole() {
        let red = RgbImage::from_pixel(64, 64, Px([200, 30, 30]));
        let mut dot = red.clone();
        dot.put_pixel(10, 20, Px([20, 40, 220]));
        let anim = Animation {
            frames: vec![red, dot.clone(), dot],
            delay_ms: 150,
        };
        let path = std::env::temp_dir().join(format!("pixoo-scaled-{}.gif", std::process::id()));
        assert_eq!(write_scaled_gif(&anim, &path, 2).unwrap(), 128);
        // Stored: the whole first frame, then the 2x2 that changed, then a
        // single pixel (2x2 here) that carries the unchanged frame's delay.
        let mut opts = gif::DecodeOptions::new();
        opts.set_color_output(gif::ColorOutput::Indexed);
        let mut d = opts.read_info(File::open(&path).unwrap()).unwrap();
        let mut rects = Vec::new();
        while let Some(f) = d.read_next_frame().unwrap() {
            rects.push((f.left, f.top, f.width, f.height, f.delay));
        }
        assert_eq!(
            rects,
            vec![(0, 0, 128, 128, 15), (20, 40, 2, 2, 15), (0, 0, 2, 2, 15)]
        );
        // Played back, every frame is the whole picture, enlarged.
        use image::AnimationDecoder;
        let played: Vec<_> = image::codecs::gif::GifDecoder::new(std::io::BufReader::new(
            File::open(&path).unwrap(),
        ))
        .unwrap()
        .into_frames()
        .collect_frames()
        .unwrap();
        assert_eq!(played.len(), 3);
        let px = |i: usize, x: u32, y: u32| played[i].buffer().get_pixel(x, y).0;
        assert_eq!(px(0, 21, 41), [200, 30, 30, 255]);
        assert_eq!(px(1, 21, 41), [20, 40, 220, 255]);
        assert_eq!(px(2, 20, 40), [20, 40, 220, 255]);
        assert_eq!(px(2, 0, 0), [200, 30, 30, 255]);
        std::fs::remove_file(path).unwrap();
    }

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
