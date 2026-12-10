//! Loading pictures, animations and video from a path, URL, data URI or
//! stdin, into RGBA frames with per-frame delays.

use std::io::{Cursor, Read};
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

use image::{codecs, imageops, AnimationDecoder, ImageDecoder, RgbaImage};
use pk_cli_core::CliError;
use serde::Serialize;

/// Frames are shrunk to at most this on their long side as they are
/// decoded: ample for a 64-pixel panel, and it bounds memory for long GIFs.
const WORK_SIDE: u32 = 256;
/// Stop decoding an animation after this many frames.
const DECODE_LIMIT: usize = 900;
/// Refuse downloads larger than this.
const MAX_DOWNLOAD: u64 = 80 * 1024 * 1024;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum MediaKind {
    Image,
    Gif,
    Apng,
    Webp,
    Video,
}

pub struct Media {
    pub kind: MediaKind,
    pub frames: Vec<RgbaImage>,
    /// Display time of each frame, in milliseconds.
    pub delays: Vec<u32>,
    pub source_size: (u32, u32),
}

#[derive(Debug, Clone, Default)]
pub struct LoadOpts {
    /// Video: seconds into the clip to start.
    pub start: Option<f32>,
    /// Video: seconds of clip to take.
    pub duration: Option<f32>,
    /// Video: frames per second to sample.
    pub fps: Option<f32>,
    /// The frame budget the result will be retimed to (sets video sampling).
    pub max_frames: usize,
}

/// Raw bytes of a source, and a file path when it already is one (ffmpeg
/// reads paths directly).
struct Raw {
    bytes: Vec<u8>,
    path: Option<PathBuf>,
}

pub fn is_url(s: &str) -> bool {
    s.starts_with("http://") || s.starts_with("https://")
}

pub(crate) fn expand(p: &str) -> PathBuf {
    if let Some(rest) = p.strip_prefix("~/") {
        if let Some(home) = std::env::var_os("HOME") {
            return Path::new(&home).join(rest);
        }
    }
    PathBuf::from(p)
}

fn read_source(src: &str) -> Result<Raw, CliError> {
    if src == "-" {
        let mut bytes = Vec::new();
        std::io::stdin()
            .read_to_end(&mut bytes)
            .map_err(|e| CliError::Other(format!("reading stdin: {e}")))?;
        return Ok(Raw { bytes, path: None });
    }
    if let Some(rest) = src.strip_prefix("data:") {
        let (_, b64) = rest.split_once(";base64,").ok_or_else(|| {
            CliError::Usage("a data URI must be base64 (data:<type>;base64,…)".into())
        })?;
        use base64::Engine;
        let bytes = base64::engine::general_purpose::STANDARD
            .decode(b64.trim())
            .map_err(|e| CliError::Usage(format!("data URI is not valid base64: {e}")))?;
        return Ok(Raw { bytes, path: None });
    }
    if is_url(src) {
        if is_video_site(src) {
            return yt_dlp(src);
        }
        return Ok(Raw {
            bytes: download(src)?,
            path: None,
        });
    }
    let path = expand(src);
    let io = |e: std::io::Error| match e.kind() {
        std::io::ErrorKind::NotFound => {
            CliError::NotFound(format!("no such file: {}", path.display()))
        }
        _ => CliError::Other(format!("reading {}: {e}", path.display())),
    };
    let len = std::fs::metadata(&path).map_err(io)?.len();
    if len > MAX_DOWNLOAD {
        // Too big to be a picture worth decoding in memory: hand the path
        // to ffmpeg, which streams it.
        return Ok(Raw {
            bytes: Vec::new(),
            path: Some(path),
        });
    }
    let bytes = std::fs::read(&path).map_err(io)?;
    Ok(Raw {
        bytes,
        path: Some(path),
    })
}

pub fn download(url: &str) -> Result<Vec<u8>, CliError> {
    let client = pk_cli_http::client("pixoo", env!("CARGO_PKG_VERSION"))?;
    let resp = client
        .get(url)
        .send()
        .map_err(|e| CliError::Upstream(format!("fetching {url}: {e}")))?;
    if !resp.status().is_success() {
        return Err(CliError::Upstream(format!(
            "fetching {url}: HTTP {}",
            resp.status()
        )));
    }
    if resp.content_length().is_some_and(|n| n > MAX_DOWNLOAD) {
        return Err(CliError::Usage(format!(
            "{url} is larger than {} MB",
            MAX_DOWNLOAD / 1024 / 1024
        )));
    }
    let mut bytes = Vec::new();
    resp.take(MAX_DOWNLOAD + 1)
        .read_to_end(&mut bytes)
        .map_err(|e| CliError::Upstream(format!("reading {url}: {e}")))?;
    if bytes.len() as u64 > MAX_DOWNLOAD {
        return Err(CliError::Usage(format!(
            "{url} is larger than {} MB",
            MAX_DOWNLOAD / 1024 / 1024
        )));
    }
    Ok(bytes)
}

fn is_video_site(url: &str) -> bool {
    let host = url
        .split("//")
        .nth(1)
        .unwrap_or("")
        .split('/')
        .next()
        .unwrap_or("");
    ["youtube.com", "youtu.be", "vimeo.com", "tiktok.com"]
        .iter()
        .any(|h| host == *h || host.ends_with(&format!(".{h}")))
}

/// The ffmpeg every command runs: `PIXOO_FFMPEG`, else `ffmpeg` on the PATH.
pub fn ffmpeg_program() -> PathBuf {
    std::env::var_os("PIXOO_FFMPEG")
        .filter(|p| !p.is_empty())
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("ffmpeg"))
}

/// The ffprobe beside that ffmpeg: in the same directory when
/// `PIXOO_FFMPEG` names one, else `ffprobe` on the PATH.
fn ffprobe_program() -> PathBuf {
    let ffmpeg = ffmpeg_program();
    match ffmpeg.parent().filter(|d| !d.as_os_str().is_empty()) {
        Some(dir) => dir.join("ffprobe"),
        None => PathBuf::from("ffprobe"),
    }
}

fn tool_exists(name: &Path) -> bool {
    Command::new(name)
        .arg("-version")
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .status()
        .is_ok()
}

fn yt_dlp(url: &str) -> Result<Raw, CliError> {
    if Command::new("yt-dlp")
        .arg("--version")
        .stdout(Stdio::null())
        .status()
        .is_err()
    {
        return Err(CliError::Usage(format!(
            "{url} is a video page; install yt-dlp (`brew install yt-dlp`) to play it, or pass a direct media URL"
        )));
    }
    let dir = std::env::temp_dir().join(format!("pixoo-ytdlp-{}", std::process::id()));
    std::fs::create_dir_all(&dir).map_err(|e| CliError::Other(e.to_string()))?;
    let out = dir.join("clip.%(ext)s");
    let status = Command::new("yt-dlp")
        .args([
            "-q",
            "--no-playlist",
            "-f",
            "worst[ext=mp4][height>=144]/worst[ext=mp4]/worst",
            "-o",
        ])
        .arg(&out)
        .arg(url)
        .status()
        .map_err(|e| CliError::Other(format!("running yt-dlp: {e}")))?;
    if !status.success() {
        return Err(CliError::Upstream(format!("yt-dlp could not fetch {url}")));
    }
    let file = std::fs::read_dir(&dir)
        .map_err(|e| CliError::Other(e.to_string()))?
        .filter_map(|e| e.ok())
        .map(|e| e.path())
        .next()
        .ok_or_else(|| CliError::Upstream("yt-dlp produced no file".into()))?;
    Ok(Raw {
        bytes: Vec::new(),
        path: Some(file),
    })
}

fn sniff(b: &[u8]) -> Option<MediaKind> {
    if b.starts_with(b"GIF8") {
        Some(MediaKind::Gif)
    } else if b.starts_with(&[0x89, b'P', b'N', b'G']) {
        // An animated PNG carries an acTL chunk before its image data.
        let head = &b[..b.len().min(4096)];
        if head.windows(4).any(|w| w == b"acTL") {
            Some(MediaKind::Apng)
        } else {
            Some(MediaKind::Image)
        }
    } else if b.len() > 12 && &b[0..4] == b"RIFF" && &b[8..12] == b"WEBP" {
        Some(MediaKind::Webp)
    } else if b.starts_with(&[0xFF, 0xD8]) || b.starts_with(b"BM") {
        Some(MediaKind::Image)
    } else {
        None
    }
}

fn shrink(img: RgbaImage) -> RgbaImage {
    let (w, h) = img.dimensions();
    if w <= WORK_SIDE && h <= WORK_SIDE {
        return img;
    }
    let s = WORK_SIDE as f32 / w.max(h) as f32;
    let (nw, nh) = (
        ((w as f32 * s).round() as u32).max(1),
        ((h as f32 * s).round() as u32).max(1),
    );
    imageops::thumbnail(&img, nw, nh)
}

fn decode_err(e: impl std::fmt::Display) -> CliError {
    CliError::Usage(format!("could not decode the media: {e}"))
}

/// Frames, their delays in ms, and the source size.
type Decoded = (Vec<RgbaImage>, Vec<u32>, (u32, u32));

fn collect_frames(frames: image::Frames<'_>) -> Result<Decoded, CliError> {
    let mut imgs = Vec::new();
    let mut delays = Vec::new();
    let mut size = (0, 0);
    for f in frames.take(DECODE_LIMIT) {
        let f = f.map_err(decode_err)?;
        let (num, den) = f.delay().numer_denom_ms();
        let ms = num.checked_div(den).unwrap_or(100);
        // Browsers treat near-zero GIF delays as 100 ms; so do we.
        delays.push(if ms < 20 { 100 } else { ms });
        let buf = f.into_buffer();
        size = buf.dimensions();
        imgs.push(shrink(buf));
    }
    if imgs.is_empty() {
        return Err(CliError::Usage("the animation has no frames".into()));
    }
    Ok((imgs, delays, size))
}

pub fn load(src: &str, opts: &LoadOpts) -> Result<Media, CliError> {
    let raw = read_source(src)?;
    let kind = if raw.bytes.is_empty() && raw.path.is_some() {
        None
    } else {
        sniff(&raw.bytes)
    };
    match kind {
        Some(MediaKind::Image) => {
            let img = image::load_from_memory(&raw.bytes)
                .map_err(decode_err)?
                .to_rgba8();
            let size = img.dimensions();
            Ok(Media {
                kind: MediaKind::Image,
                frames: vec![shrink(img)],
                delays: vec![1000],
                source_size: size,
            })
        }
        Some(MediaKind::Gif) => {
            let d = codecs::gif::GifDecoder::new(Cursor::new(&raw.bytes)).map_err(decode_err)?;
            let (frames, delays, size) = collect_frames(d.into_frames())?;
            Ok(Media {
                kind: MediaKind::Gif,
                frames,
                delays,
                source_size: size,
            })
        }
        Some(MediaKind::Apng) => {
            let d = codecs::png::PngDecoder::new(Cursor::new(&raw.bytes)).map_err(decode_err)?;
            let size = d.dimensions();
            let (frames, delays, _) = collect_frames(d.apng().map_err(decode_err)?.into_frames())?;
            Ok(Media {
                kind: MediaKind::Apng,
                frames,
                delays,
                source_size: size,
            })
        }
        Some(MediaKind::Webp) => {
            let d = codecs::webp::WebPDecoder::new(Cursor::new(&raw.bytes)).map_err(decode_err)?;
            if d.has_animation() {
                let (frames, delays, size) = collect_frames(d.into_frames())?;
                Ok(Media {
                    kind: MediaKind::Webp,
                    frames,
                    delays,
                    source_size: size,
                })
            } else {
                let img = image::load_from_memory(&raw.bytes)
                    .map_err(decode_err)?
                    .to_rgba8();
                let size = img.dimensions();
                Ok(Media {
                    kind: MediaKind::Image,
                    frames: vec![shrink(img)],
                    delays: vec![1000],
                    source_size: size,
                })
            }
        }
        _ => load_video(raw, opts),
    }
}

fn load_video(raw: Raw, opts: &LoadOpts) -> Result<Media, CliError> {
    let ffmpeg = ffmpeg_program();
    if !tool_exists(&ffmpeg) {
        return Err(CliError::Usage(
            "not an image or GIF; video needs ffmpeg on PATH (`brew install ffmpeg`) or named by PIXOO_FFMPEG".into(),
        ));
    }
    let (path, _guard) = match raw.path {
        Some(p) => (p, None),
        None => {
            let p = std::env::temp_dir().join(format!("pixoo-video-{}.bin", std::process::id()));
            std::fs::write(&p, &raw.bytes).map_err(|e| CliError::Other(e.to_string()))?;
            (p.clone(), Some(TempFile(p)))
        }
    };
    let total = probe_duration(&path);
    let budget = opts.max_frames.max(1) as f32;
    let start = opts.start.unwrap_or(0.0).max(0.0);
    let remaining = total.map(|t| (t - start).max(0.1));
    let duration = opts
        .duration
        .or(remaining.map(|r| r.min(budget / 8.0)))
        .unwrap_or(4.0)
        .max(0.1);
    let fps = opts
        .fps
        .unwrap_or((budget / duration).clamp(1.0, 15.0))
        .clamp(0.5, 30.0);
    let vf =
        format!("fps={fps},scale=w={WORK_SIDE}:h={WORK_SIDE}:force_original_aspect_ratio=decrease");
    let out = Command::new(&ffmpeg)
        .args([
            "-v",
            "error",
            "-nostdin",
            "-ss",
            &format!("{start}"),
            "-t",
            &format!("{duration}"),
            "-i",
        ])
        .arg(&path)
        .args(["-an", "-vf", &vf, "-f", "image2pipe", "-c:v", "png", "-"])
        .stderr(Stdio::piped())
        .output()
        .map_err(|e| CliError::Other(format!("running ffmpeg: {e}")))?;
    if !out.status.success() {
        let msg = String::from_utf8_lossy(&out.stderr);
        return Err(CliError::Usage(format!(
            "ffmpeg could not read the media: {}",
            msg.lines().next().unwrap_or("unknown error")
        )));
    }
    let mut frames = Vec::new();
    for png in split_pngs(&out.stdout).into_iter().take(DECODE_LIMIT) {
        let img = image::load_from_memory(png).map_err(decode_err)?.to_rgba8();
        frames.push(img);
    }
    if frames.is_empty() {
        return Err(CliError::Usage(
            "ffmpeg produced no frames (is the start past the end?)".into(),
        ));
    }
    let size = frames[0].dimensions();
    let delay = (1000.0 / fps).round() as u32;
    Ok(Media {
        kind: MediaKind::Video,
        delays: vec![delay; frames.len()],
        frames,
        source_size: size,
    })
}

struct TempFile(PathBuf);
impl Drop for TempFile {
    fn drop(&mut self) {
        let _ = std::fs::remove_file(&self.0);
    }
}

fn probe_duration(path: &Path) -> Option<f32> {
    let out = Command::new(ffprobe_program())
        .args([
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "csv=p=0",
        ])
        .arg(path)
        .output()
        .ok()?;
    String::from_utf8_lossy(&out.stdout).trim().parse().ok()
}

/// Split a stream of concatenated PNG files at each IEND chunk.
fn split_pngs(mut b: &[u8]) -> Vec<&[u8]> {
    const SIG: &[u8] = &[0x89, b'P', b'N', b'G', 0x0D, 0x0A, 0x1A, 0x0A];
    let mut out = Vec::new();
    while b.len() > SIG.len() && b.starts_with(SIG) {
        let mut i = SIG.len();
        let mut end = None;
        while i + 8 <= b.len() {
            let len = u32::from_be_bytes([b[i], b[i + 1], b[i + 2], b[i + 3]]) as usize;
            let ty = &b[i + 4..i + 8];
            let next = i + 12 + len;
            if next > b.len() {
                break;
            }
            if ty == b"IEND" {
                end = Some(next);
                break;
            }
            i = next;
        }
        match end {
            Some(e) => {
                out.push(&b[..e]);
                b = &b[e..];
            }
            None => break,
        }
    }
    out
}

/// Resample a variable-delay sequence onto a uniform clock with at most
/// `max_frames` frames (the panel plays every frame at one speed).
/// Returns the chosen frame indices and the uniform delay.
pub fn retime(delays: &[u32], max_frames: usize, speed: f32) -> (Vec<usize>, u32) {
    let max_frames = max_frames.max(1);
    let speed = if speed.is_finite() && speed > 0.0 {
        speed
    } else {
        1.0
    };
    if delays.len() <= 1 {
        return (
            vec![0],
            (delays.first().copied().unwrap_or(1000) as f32 / speed) as u32,
        );
    }
    let total: u64 = delays.iter().map(|d| *d as u64).sum();
    let uniform = delays.iter().all(|d| *d == delays[0]);
    if uniform && delays.len() <= max_frames {
        return (
            (0..delays.len()).collect(),
            ((delays[0] as f32 / speed).round() as u32).max(20),
        );
    }
    let min_delay = (*delays.iter().min().unwrap()).max(20) as f64;
    let step = (total as f64 / max_frames as f64).max(min_delay);
    let count = ((total as f64 / step).round() as usize).clamp(1, max_frames);
    let step = total as f64 / count as f64;
    let mut starts = Vec::with_capacity(delays.len());
    let mut acc = 0u64;
    for d in delays {
        starts.push(acc);
        acc += *d as u64;
    }
    let picks = (0..count)
        .map(|i| {
            let t = (i as f64 + 0.5) * step;
            match starts.binary_search(&(t as u64)) {
                Ok(j) => j,
                Err(j) => j.saturating_sub(1),
            }
        })
        .collect();
    (picks, ((step / speed as f64).round() as u32).max(20))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn retime_keeps_short_uniform_animations() {
        let (idx, d) = retime(&[80; 10], 40, 1.0);
        assert_eq!(idx, (0..10).collect::<Vec<_>>());
        assert_eq!(d, 80);
    }

    #[test]
    fn retime_caps_long_animations() {
        let (idx, d) = retime(&[40; 200], 40, 1.0);
        assert_eq!(idx.len(), 40);
        assert_eq!(d, 200);
        assert!(idx.windows(2).all(|w| w[0] < w[1]));
    }

    #[test]
    fn retime_honours_variable_delays() {
        // One long frame then short ones: the long frame repeats.
        let (idx, _) = retime(&[1000, 100, 100, 100, 100], 20, 1.0);
        assert!(idx.iter().filter(|i| **i == 0).count() >= 5);
    }

    #[test]
    fn retime_speed_scales_the_delay() {
        assert_eq!(retime(&[100; 4], 40, 2.0).1, 50);
    }

    #[test]
    fn sniffs_formats() {
        assert_eq!(sniff(b"GIF89a...."), Some(MediaKind::Gif));
        assert_eq!(sniff(&[0xFF, 0xD8, 0xFF]), Some(MediaKind::Image));
        assert_eq!(sniff(b"\x00\x00\x00\x18ftypmp42"), None);
    }

    #[test]
    fn split_pngs_handles_a_stream() {
        let mut one = Vec::new();
        let img = RgbaImage::new(2, 2);
        img.write_to(&mut Cursor::new(&mut one), image::ImageFormat::Png)
            .unwrap();
        let mut stream = one.clone();
        stream.extend_from_slice(&one);
        assert_eq!(split_pngs(&stream).len(), 2);
    }

    #[test]
    fn decodes_a_data_uri_png() {
        let mut png = Vec::new();
        RgbaImage::from_pixel(10, 5, image::Rgba([1, 2, 3, 255]))
            .write_to(&mut Cursor::new(&mut png), image::ImageFormat::Png)
            .unwrap();
        use base64::Engine;
        let uri = format!(
            "data:image/png;base64,{}",
            base64::engine::general_purpose::STANDARD.encode(&png)
        );
        let m = load(
            &uri,
            &LoadOpts {
                max_frames: 40,
                ..Default::default()
            },
        )
        .unwrap();
        assert_eq!(m.kind, MediaKind::Image);
        assert_eq!(m.source_size, (10, 5));
    }
}
