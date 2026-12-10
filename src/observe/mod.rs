//! `pixoo observe`: watch the panel through the camera and report what it
//! showed over time: the frames, a contact strip, a picture of each
//! distinct look, and a timeline of segments, each named after the nearest
//! known design when some are given.

pub mod analyse;
pub mod capture;
mod strip;

use std::path::{Path, PathBuf};

use image::RgbImage;
use pk_cli_core::CliError;
use serde_json::{json, Value};

use analyse::{Crop, Known};

/// Seconds dropped from the start of a watch while the camera's exposure
/// settles.
const WARMUP: f64 = 1.0;
/// A snapshot reads this long, at `SNAPSHOT_FPS`, and keeps the last frame,
/// the exposure settled by then.
const SNAPSHOT_SECONDS: f64 = 2.0;
const SNAPSHOT_FPS: f64 = 2.0;
/// The most frames on the contact strip; a longer watch shows some, evenly
/// spread.
const STRIP_MAX: usize = 120;
/// Frames of a picture compared with the known designs.
const MATCH_SAMPLE: usize = 12;
/// Frames looked at to find the panel.
const LIGHT_SAMPLE: usize = 40;

pub const DEFAULT_SECONDS: f64 = 30.0;
pub const DEFAULT_FPS: f64 = 2.0;
pub const DEFAULT_CAMERA: &str = "0";

/// Where the crop came from.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum CropFrom {
    /// `--crop`.
    Flag,
    /// Config `observe.crop`.
    Config,
    /// The earlier run whose frames `--from` reads.
    Run,
    /// Found in the frames.
    Auto,
}

impl CropFrom {
    fn name(self) -> &'static str {
        match self {
            CropFrom::Flag => "flag",
            CropFrom::Config => "config",
            CropFrom::Run => "run",
            CropFrom::Auto => "auto",
        }
    }
}

/// Frames come from the camera, or from a folder of them.
pub enum Source {
    Camera { camera: String, seconds: f64 },
    Frames(PathBuf),
}

pub struct Options {
    pub source: Source,
    pub fps: f64,
    pub out: PathBuf,
    /// `None`: find the panel.
    pub crop: Option<Crop>,
    pub crop_from: CropFrom,
    pub threshold: Option<f32>,
    pub snapshot: bool,
    pub known: Vec<Known>,
    /// When the frames were taken, for frames from an earlier run.
    pub at: Option<String>,
    pub quiet: bool,
}

/// What an earlier run recorded about its frames (its `observe.json`).
#[derive(Default)]
pub struct Earlier {
    pub fps: Option<f64>,
    pub crop: Option<Crop>,
    pub at: Option<String>,
}

pub fn earlier(dir: &Path) -> Earlier {
    let Some(v) = std::fs::read_to_string(dir.join("observe.json"))
        .ok()
        .and_then(|s| serde_json::from_str::<Value>(&s).ok())
    else {
        return Earlier::default();
    };
    let c = &v["crop"];
    let n = |k: &str| c[k].as_u64().and_then(|x| u32::try_from(x).ok());
    let crop = match (n("x"), n("y"), n("w"), n("h")) {
        (Some(x), Some(y), Some(w), Some(h)) => Some(Crop { x, y, w, h }),
        _ => None,
    };
    Earlier {
        fps: v["fps"].as_f64().filter(|f| *f > 0.0),
        crop,
        at: v["at"].as_str().map(str::to_string),
    }
}

/// Runs in the default folder are kept this many days; older ones are
/// removed when a new one is named.
pub const KEEP_DAYS: i64 = 7;

/// A new folder under `$XDG_CACHE_HOME` (else `~/.cache`)
/// `/pixoo/observe/`, named for now. Runs there older than `KEEP_DAYS` are
/// removed first: the frames show the room the camera looks at.
pub fn default_dir() -> Result<PathBuf, CliError> {
    let base = std::env::var_os("XDG_CACHE_HOME")
        .filter(|v| !v.is_empty())
        .map(PathBuf::from)
        .or_else(|| std::env::var_os("HOME").map(|h| PathBuf::from(h).join(".cache")))
        .ok_or_else(|| {
            CliError::Usage("no home folder to keep the frames in; pass --out".into())
        })?;
    let root = base.join("pixoo").join("observe");
    let now = jiff::Zoned::now();
    if let Ok(cutoff) = now.checked_sub(jiff::Span::new().days(KEEP_DAYS)) {
        prune(&root, &cutoff.strftime(STAMP).to_string());
    }
    let stamp = now.strftime(STAMP).to_string();
    let mut dir = root.join(&stamp);
    let mut k = 2;
    while dir.exists() {
        dir = root.join(format!("{stamp}-{k}"));
        k += 1;
    }
    Ok(dir)
}

/// How a run's folder is named: the time it started.
const STAMP: &str = "%Y%m%d-%H%M%S";

/// Remove the run folders in `root` named for a time before `cutoff` (a
/// `STAMP`). Anything else there, a symbolic link included, is left alone.
fn prune(root: &Path, cutoff: &str) {
    let Ok(rd) = std::fs::read_dir(root) else {
        return;
    };
    for e in rd.flatten() {
        let name = e.file_name().to_string_lossy().into_owned();
        let is_dir = e.file_type().is_ok_and(|t| t.is_dir());
        if is_dir && is_stamp(&name) && name[..15] < *cutoff {
            let _ = std::fs::remove_dir_all(e.path());
        }
    }
}

/// Whether `name` is a run folder's: `YYYYmmdd-HHMMSS`, perhaps with `-N`.
fn is_stamp(name: &str) -> bool {
    let b = name.as_bytes();
    let digits = |r: &[u8]| !r.is_empty() && r.iter().all(u8::is_ascii_digit);
    b.len() >= 15
        && digits(&b[..8])
        && b[8] == b'-'
        && digits(&b[9..15])
        && (b.len() == 15 || (b[15] == b'-' && digits(&b[16..])))
}

/// Make `dir` and the folders above it that are missing, each new one
/// opened by this user alone: the frames show the room the camera looks
/// at. Folders already there keep their permissions.
pub fn private_dir(dir: &Path) -> std::io::Result<()> {
    let mut missing = Vec::new();
    let mut p = dir;
    while std::fs::symlink_metadata(p).is_err() {
        missing.push(p);
        match p.parent() {
            Some(q) if !q.as_os_str().is_empty() => p = q,
            _ => break,
        }
    }
    for d in missing.into_iter().rev() {
        let mut b = std::fs::DirBuilder::new();
        #[cfg(unix)]
        std::os::unix::fs::DirBuilderExt::mode(&mut b, 0o700);
        match b.create(d) {
            Err(e) if e.kind() != std::io::ErrorKind::AlreadyExists => return Err(e),
            _ => {}
        }
    }
    Ok(())
}

/// The frame images in `dir` (in its `frames` folder when it has one): JPEG
/// or PNG, in natural order (`frame-2` before `frame-10`).
pub fn frames_in(dir: &Path) -> Result<Vec<PathBuf>, CliError> {
    let src = if dir.join("frames").is_dir() {
        dir.join("frames")
    } else {
        dir.to_path_buf()
    };
    let rd = std::fs::read_dir(&src)
        .map_err(|e| CliError::NotFound(format!("reading {}: {e}", src.display())))?;
    let mut v: Vec<PathBuf> = rd
        .filter_map(|e| e.ok().map(|e| e.path()))
        .filter(|p| {
            p.is_file()
                && p.extension().and_then(|e| e.to_str()).is_some_and(|e| {
                    ["jpg", "jpeg", "png"].contains(&e.to_ascii_lowercase().as_str())
                })
        })
        .collect();
    v.sort_by_key(|p| natural_key(&p.file_name().unwrap_or_default().to_string_lossy()));
    if v.is_empty() {
        return Err(CliError::NotFound(format!(
            "no frames (JPEG or PNG) in {}",
            src.display()
        )));
    }
    Ok(v)
}

/// A name split into text and numbers, so numbers sort by value.
fn natural_key(name: &str) -> Vec<(String, u64)> {
    let mut out = Vec::new();
    let mut text = String::new();
    let mut num: Option<u64> = None;
    for ch in name.chars() {
        match (ch.to_digit(10), num) {
            (Some(d), Some(n)) => num = Some(n.saturating_mul(10).saturating_add(d as u64)),
            (Some(d), None) => num = Some(d as u64),
            (None, Some(n)) => {
                out.push((std::mem::take(&mut text), n));
                num = None;
                text.push(ch);
            }
            (None, None) => text.push(ch),
        }
    }
    out.push((text, num.unwrap_or(0)));
    out
}

fn load(p: &Path) -> Result<RgbImage, CliError> {
    Ok(image::open(p)
        .map_err(|e| CliError::Other(format!("reading {}: {e}", p.display())))?
        .to_rgb8())
}

/// Open `p` to write as a new file, readable by this user alone, in
/// whatever folder it is: what `observe` writes shows the room the camera
/// looks at. A file or link already at the name is removed, not followed
/// or written through, as the folder may be one others can write to.
fn private_file(p: &Path) -> std::io::Result<std::fs::File> {
    if std::fs::symlink_metadata(p).is_ok_and(|m| !m.is_dir()) {
        std::fs::remove_file(p)?;
    }
    let mut o = std::fs::OpenOptions::new();
    o.write(true).create_new(true);
    #[cfg(unix)]
    std::os::unix::fs::OpenOptionsExt::mode(&mut o, 0o600);
    o.open(p)
}

/// Make `frames` (in the output folder) a folder only this user may open,
/// even one there before: ffmpeg writes the frames with the usual
/// permissions. A link in its place is refused, not followed.
fn private_frames_dir(frames: &Path) -> Result<(), CliError> {
    let err = |e: std::io::Error| CliError::Other(format!("creating {}: {e}", frames.display()));
    private_dir(frames).map_err(err)?;
    let meta = std::fs::symlink_metadata(frames).map_err(err)?;
    if !meta.is_dir() {
        return Err(CliError::Usage(format!(
            "{} is not a folder; choose another --out",
            frames.display()
        )));
    }
    #[cfg(unix)]
    std::fs::set_permissions(frames, std::os::unix::fs::PermissionsExt::from_mode(0o700))
        .map_err(err)?;
    Ok(())
}

fn save(img: &RgbImage, p: &Path) -> Result<(), CliError> {
    let err = |e: String| CliError::Other(format!("writing {}: {e}", p.display()));
    let format = image::ImageFormat::from_path(p).map_err(|e| err(e.to_string()))?;
    let mut w = std::io::BufWriter::new(private_file(p).map_err(|e| err(e.to_string()))?);
    img.write_to(&mut w, format)
        .map_err(|e| err(e.to_string()))?;
    std::io::Write::flush(&mut w).map_err(|e| err(e.to_string()))
}

fn round2(x: f64) -> f64 {
    (x * 100.0).round() / 100.0
}

/// Take the frames (from the camera, or a folder) and report what the panel
/// showed: the `pixoo-observe/v1` document, also written to the output
/// folder as `observe.json`.
pub fn run(o: &Options) -> Result<Value, CliError> {
    let mut at = o.at.clone();
    let (files, route, camera) = match &o.source {
        Source::Camera { camera, seconds } => {
            // Before the folder is made, so a missing ffmpeg leaves nothing.
            let ffmpeg = capture::ffmpeg()?;
            let frames_dir = o.out.join("frames");
            if !capture::frame_files(&frames_dir).is_empty() {
                return Err(CliError::Usage(format!(
                    "{} already holds frames; choose a new folder with --out",
                    o.out.display()
                )));
            }
            private_frames_dir(&frames_dir)?;
            at = Some(crate::config::now_rfc3339());
            let (secs, fps) = if o.snapshot {
                (SNAPSHOT_SECONDS, SNAPSHOT_FPS)
            } else {
                (seconds + WARMUP, o.fps)
            };
            let route = capture::capture(
                &capture::Request {
                    ffmpeg,
                    camera: camera.clone(),
                    seconds: secs,
                    fps,
                    frames_dir: frames_dir.clone(),
                    work_dir: o.out.clone(),
                },
                o.quiet,
            )
            .inspect_err(|_| {
                // Nothing came: leave no empty folders behind (a Terminal
                // capture's log stays, and the folder with it).
                let _ = std::fs::remove_dir(&frames_dir);
                let _ = std::fs::remove_dir(&o.out);
            })?;
            let all = capture::frame_files(&frames_dir);
            if all.is_empty() {
                return Err(CliError::Other("the camera gave no frames".into()));
            }
            let drop = if o.snapshot {
                all.len() - 1
            } else {
                ((WARMUP * o.fps).round() as usize).min(all.len() - 1)
            };
            (
                settle(&all, drop, &frames_dir)?,
                Some(route),
                Some(camera.clone()),
            )
        }
        Source::Frames(dir) => (frames_in(dir)?, None, None),
    };
    private_dir(&o.out)
        .map_err(|e| CliError::Other(format!("creating {}: {e}", o.out.display())))?;
    let mut v = analyse_frames(o, &files)?;
    v["at"] = json!(at);
    v["source"] = json!(if camera.is_some() { "camera" } else { "frames" });
    v["camera"] = json!(camera);
    v["route"] = json!(route);
    let text = serde_json::to_string_pretty(&v)
        .map_err(|e| CliError::Other(format!("writing observe.json: {e}")))?;
    let doc = o.out.join("observe.json");
    private_file(&doc)
        .and_then(|mut f| std::io::Write::write_all(&mut f, (text + "\n").as_bytes()))
        .map_err(|e| CliError::Other(format!("writing {}: {e}", doc.display())))?;
    Ok(v)
}

/// Drop the first `drop` frames (the camera settling) and number the rest
/// from frame-0001.
fn settle(all: &[PathBuf], drop: usize, dir: &Path) -> Result<Vec<PathBuf>, CliError> {
    for f in &all[..drop] {
        let _ = std::fs::remove_file(f);
    }
    let mut kept = Vec::new();
    for (i, f) in all[drop..].iter().enumerate() {
        let to = dir.join(format!("frame-{:04}.jpg", i + 1));
        if *f != to {
            std::fs::rename(f, &to)
                .map_err(|e| CliError::Other(format!("renaming {}: {e}", f.display())))?;
        }
        kept.push(to);
    }
    Ok(kept)
}

fn analyse_frames(o: &Options, files: &[PathBuf]) -> Result<Value, CliError> {
    let fps = o.fps;
    let first = load(&files[0])?;
    let (fw, fh) = first.dimensions();
    let same_size = |img: &RgbImage, p: &Path| {
        if img.dimensions() == (fw, fh) {
            Ok(())
        } else {
            Err(CliError::Usage(format!(
                "{} is {}×{}, unlike the first frame's {fw}×{fh}",
                p.display(),
                img.width(),
                img.height()
            )))
        }
    };

    let (crop, crop_from) = match o.crop {
        Some(c) if !c.fits(fw, fh) => {
            return Err(CliError::Usage(format!(
                "the crop {} does not fit the {fw}×{fh} frames",
                c.text()
            )))
        }
        Some(c) => (c, o.crop_from.name()),
        None => {
            let mut m = analyse::PanelMap::new(fw, fh);
            let all: Vec<usize> = (0..files.len()).collect();
            for i in analyse::spread(&all, LIGHT_SAMPLE) {
                if i == 0 {
                    m.add(&first);
                    continue;
                }
                let img = load(&files[i])?;
                same_size(&img, &files[i])?;
                m.add(&img);
            }
            match m.panel() {
                Some(c) => (c, "auto"),
                None => {
                    eprintln!(
                        "nothing coloured unlike the room stood out as the panel; looking at \
                         the whole frame (--crop x,y,w,h sets it)"
                    );
                    (Crop::whole(fw, fh), "whole_frame")
                }
            }
        }
    };

    let n = files.len();
    let crop_image = o.out.join("crop.png");
    let crop_json = json!({
        "x": crop.x, "y": crop.y, "w": crop.w, "h": crop.h, "from": crop_from,
    });
    let path = |p: &Path| p.display().to_string();
    let name_of = |p: &Path| {
        p.file_name()
            .map(|n| n.to_string_lossy().to_string())
            .unwrap_or_default()
    };
    let known: Vec<&str> = o.known.iter().map(|k| k.name.as_str()).collect();

    // A snapshot is the last frame alone.
    if o.snapshot {
        let last = n - 1;
        let img = if last == 0 {
            first
        } else {
            let img = load(&files[last])?;
            same_size(&img, &files[last])?;
            img
        };
        save(&strip::crop_check(&img, crop), &crop_image)?;
        let picture = o.out.join("snapshot.png");
        save(
            &image::imageops::crop_imm(&img, crop.x, crop.y, crop.w, crop.h).to_image(),
            &picture,
        )?;
        let mut v = json!({
            "schema": "pixoo-observe/v1",
            "snapshot": true,
            "dir": path(&o.out),
            "frame": path(&files[last]),
            "frame_size": [fw, fh],
            "picture": path(&picture),
            "crop": crop_json,
            "crop_image": path(&crop_image),
        });
        if !o.known.is_empty() {
            v["known"] = json!(known);
            v["match"] = json!(analyse::best_match(
                &[analyse::match_cells(&img, crop)],
                &o.known
            ));
        }
        return Ok(v);
    }

    let on_strip: Vec<usize> = analyse::spread(&(0..n).collect::<Vec<_>>(), STRIP_MAX);
    let mut grids = Vec::with_capacity(n);
    let mut match_grids = Vec::new();
    let mut tiles: Vec<RgbImage> = Vec::new();
    for (i, p) in files.iter().enumerate() {
        let owned;
        let img = if i == 0 {
            &first
        } else {
            owned = load(p)?;
            same_size(&owned, p)?;
            &owned
        };
        grids.push(analyse::cells(img, crop, analyse::GRID));
        if !o.known.is_empty() {
            match_grids.push(analyse::match_cells(img, crop));
        }
        if on_strip.binary_search(&i).is_ok() {
            tiles.push(strip::tile_of(img, crop));
        }
    }
    save(&strip::crop_check(&first, crop), &crop_image)?;
    let seen = |frames: &[usize]| -> Option<analyse::Match> {
        if o.known.is_empty() {
            return None;
        }
        let s: Vec<Vec<f32>> = analyse::spread(frames, MATCH_SAMPLE)
            .iter()
            .map(|&i| match_grids[i].clone())
            .collect();
        analyse::best_match(&s, &o.known)
    };

    let t = analyse::timeline(&grids, fps, o.threshold);
    // An earlier analysis of these frames may have found more pictures.
    for e in std::fs::read_dir(&o.out).into_iter().flatten().flatten() {
        let name = e.file_name().to_string_lossy().to_string();
        let earlier_picture = name
            .strip_prefix("picture-")
            .and_then(|r| r.strip_suffix(".png"))
            .is_some_and(|l| !l.is_empty() && l.chars().all(|c| c.is_ascii_uppercase()));
        if earlier_picture {
            let _ = std::fs::remove_file(e.path());
        }
    }
    let matches: Vec<Option<analyse::Match>> = t.pictures.iter().map(|f| seen(f)).collect();
    let display = |p: usize| match &matches[p] {
        Some(m) if m.design != "unknown" => m.design.clone(),
        Some(_) => format!("{} (unknown)", analyse::label(p)),
        None => analyse::label(p),
    };
    let secs = |frames: usize| round2(frames as f64 / fps);

    let mut pictures = Vec::new();
    for (p, frames) in t.pictures.iter().enumerate() {
        let rep = analyse::medoid(&grids, frames);
        let file = o.out.join(format!("picture-{}.png", analyse::label(p)));
        let img = load(&files[rep])?;
        save(
            &image::imageops::crop_imm(&img, crop.x, crop.y, crop.w, crop.h).to_image(),
            &file,
        )?;
        let mut e = json!({
            "label": analyse::label(p),
            "name": display(p),
            "frames": frames.len(),
            "seconds": secs(frames.len()),
            "showings": t.runs.iter().filter(|r| r.picture == p).count(),
            "path": path(&file),
            "frame": name_of(&files[rep]),
        });
        if let Some(m) = &matches[p] {
            e["match"] = json!(m);
        }
        pictures.push(e);
    }

    let segments: Vec<Value> = t
        .runs
        .iter()
        .map(|r| {
            let mut s = json!({
                "start": round2(r.first as f64 / fps),
                "seconds": secs(r.len()),
                "frames": r.len(),
                "first_frame": name_of(&files[r.first]),
                "picture": analyse::label(r.picture),
                "partial": r.first == 0 || r.last == n - 1,
            });
            if let Some(m) = &matches[r.picture] {
                s["design"] = json!(m.design);
                s["confidence"] = json!(m.confidence);
            }
            s
        })
        .collect();
    let timeline = t
        .runs
        .iter()
        .map(|r| format!("{} {:.1}s", display(r.picture), r.len() as f64 / fps))
        .collect::<Vec<_>>()
        .join(" · ");

    let mut frame_pic = vec![0usize; n];
    for r in &t.runs {
        frame_pic[r.first..=r.last].fill(r.picture);
    }
    let tiles: Vec<strip::Tile> = on_strip
        .iter()
        .zip(tiles)
        .map(|(&i, img)| strip::Tile {
            img,
            picture: frame_pic[i],
            label: format!("{:.1}s {}", i as f64 / fps, display(frame_pic[i])),
        })
        .collect();
    let bands: Vec<strip::Band> = t
        .runs
        .iter()
        .map(|r| strip::Band {
            start: r.first as f32 / n as f32,
            end: (r.last + 1) as f32 / n as f32,
            picture: r.picture,
            label: display(r.picture),
        })
        .collect();
    let strip_path = o.out.join("strip.png");
    save(&strip::strip(&tiles, &bands), &strip_path)?;

    let frames_dir = files[0].parent().unwrap_or(Path::new("."));
    let mut v = json!({
        "schema": "pixoo-observe/v1",
        "snapshot": false,
        "dir": path(&o.out),
        "fps": fps,
        "seconds": secs(n),
        "frames": n,
        "frames_dir": path(frames_dir),
        "frame_size": [fw, fh],
        "crop": crop_json,
        "crop_image": path(&crop_image),
        "strip": path(&strip_path),
        "timeline": timeline,
        "pictures": pictures,
        "segments": segments,
        "analysis": {
            "grid": analyse::GRID,
            "median_change": round2(t.median_change as f64),
            "threshold": round2(t.threshold as f64),
        },
    });
    if !o.known.is_empty() {
        v["known"] = json!(known);
    }
    Ok(v)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn frames_sort_by_their_numbers() {
        let mut v = vec!["frame-10.png", "frame-2.png", "frame-1.png", "a.png"];
        v.sort_by_key(|n| natural_key(n));
        assert_eq!(
            v,
            vec!["a.png", "frame-1.png", "frame-2.png", "frame-10.png"]
        );
    }

    #[test]
    fn settling_drops_the_first_frames_and_renumbers_the_rest() {
        let dir = std::env::temp_dir().join(format!("pixoo-settle-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let all: Vec<PathBuf> = (1..=5)
            .map(|i| {
                let p = dir.join(format!("frame-{i:04}.jpg"));
                std::fs::write(&p, format!("{i}")).unwrap();
                p
            })
            .collect();
        let kept = settle(&all, 2, &dir).unwrap();
        assert_eq!(kept.len(), 3);
        assert_eq!(std::fs::read_to_string(&kept[0]).unwrap(), "3");
        assert_eq!(std::fs::read_to_string(&kept[2]).unwrap(), "5");
        assert_eq!(capture::frame_files(&dir), kept);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn old_runs_are_removed_and_nothing_else() {
        let root = std::env::temp_dir().join(format!("pixoo-prune-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&root);
        for d in [
            "20261201-090000",
            "20261201-090000-2",
            "20261209-120000",
            "20261201-notes",
            "kept",
        ] {
            std::fs::create_dir_all(root.join(d).join("frames")).unwrap();
        }
        std::fs::write(root.join("20261101-000000"), "a file").unwrap();
        prune(&root, "20261203-000000");
        let mut left: Vec<String> = std::fs::read_dir(&root)
            .unwrap()
            .map(|e| e.unwrap().file_name().to_string_lossy().into_owned())
            .collect();
        left.sort();
        assert_eq!(
            left,
            [
                "20261101-000000",
                "20261201-notes",
                "20261209-120000",
                "kept"
            ]
        );
        assert!(is_stamp("20261210-111337") && is_stamp("20261210-111337-12"));
        assert!(!is_stamp("20261210-111337-") && !is_stamp("2026121-111337"));
        let _ = std::fs::remove_dir_all(&root);
    }

    #[cfg(unix)]
    #[test]
    fn folders_made_for_frames_are_this_users_alone() {
        use std::os::unix::fs::PermissionsExt;
        let root = std::env::temp_dir().join(format!("pixoo-private-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&root);
        std::fs::create_dir_all(&root).unwrap();
        std::fs::set_permissions(&root, std::fs::Permissions::from_mode(0o755)).unwrap();
        private_dir(&root.join("run").join("frames")).unwrap();
        let mode = |p: &Path| std::fs::metadata(p).unwrap().permissions().mode() & 0o777;
        assert_eq!(mode(&root.join("run")), 0o700);
        assert_eq!(mode(&root.join("run").join("frames")), 0o700);
        // A folder already there keeps its permissions.
        assert_eq!(mode(&root), 0o755);
        private_dir(&root.join("run")).unwrap();
        let _ = std::fs::remove_dir_all(&root);
    }

    #[cfg(unix)]
    #[test]
    fn what_observe_writes_is_this_users_alone() {
        use std::os::unix::fs::PermissionsExt;
        let root = std::env::temp_dir().join(format!("pixoo-files-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&root);
        std::fs::create_dir_all(&root).unwrap();
        let mode = |p: &Path| std::fs::metadata(p).unwrap().permissions().mode() & 0o777;
        let png = root.join("crop.png");
        save(&RgbImage::new(4, 4), &png).unwrap();
        assert_eq!(mode(&png), 0o600);
        assert_eq!(image::open(&png).unwrap().width(), 4);
        // A file there before, readable by anyone, is written over and
        // made this user's.
        let old = root.join("strip.png");
        std::fs::write(&old, "old").unwrap();
        std::fs::set_permissions(&old, std::fs::Permissions::from_mode(0o644)).unwrap();
        save(&RgbImage::new(2, 2), &old).unwrap();
        assert_eq!(mode(&old), 0o600);
        // A link planted at the name is replaced; what it points at is
        // neither written nor changed.
        let target = root.join("someone-elses.txt");
        std::fs::write(&target, "keep").unwrap();
        std::fs::set_permissions(&target, std::fs::Permissions::from_mode(0o644)).unwrap();
        let planted = root.join("picture-A.png");
        std::os::unix::fs::symlink(&target, &planted).unwrap();
        save(&RgbImage::new(2, 2), &planted).unwrap();
        assert!(!std::fs::symlink_metadata(&planted)
            .unwrap()
            .file_type()
            .is_symlink());
        assert_eq!(mode(&planted), 0o600);
        assert_eq!(std::fs::read_to_string(&target).unwrap(), "keep");
        assert_eq!(mode(&target), 0o644);
        // A frames folder there before is made private; a link is refused.
        let frames = root.join("frames");
        std::fs::create_dir(&frames).unwrap();
        std::fs::set_permissions(&frames, std::fs::Permissions::from_mode(0o755)).unwrap();
        private_frames_dir(&frames).unwrap();
        assert_eq!(mode(&frames), 0o700);
        let elsewhere = root.join("elsewhere");
        std::fs::create_dir(&elsewhere).unwrap();
        std::fs::set_permissions(&elsewhere, std::fs::Permissions::from_mode(0o755)).unwrap();
        let linked = root.join("linked");
        std::fs::create_dir(&linked).unwrap();
        std::os::unix::fs::symlink(&elsewhere, linked.join("frames")).unwrap();
        let e = private_frames_dir(&linked.join("frames")).unwrap_err();
        assert_eq!(e.exit_code(), 2, "{e}");
        assert_eq!(mode(&elsewhere), 0o755);
        let _ = std::fs::remove_dir_all(&root);
    }

    #[test]
    fn an_earlier_run_gives_its_rate_and_crop() {
        let dir = std::env::temp_dir().join(format!("pixoo-earlier-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        assert!(earlier(&dir).fps.is_none());
        std::fs::write(
            dir.join("observe.json"),
            r#"{"fps": 4, "crop": {"x": 1, "y": 2, "w": 30, "h": 40, "from": "auto"}, "at": "2026-12-10T09:00:00-05:00"}"#,
        )
        .unwrap();
        let e = earlier(&dir);
        assert_eq!(e.fps, Some(4.0));
        assert_eq!(
            e.crop,
            Some(Crop {
                x: 1,
                y: 2,
                w: 30,
                h: 40
            })
        );
        assert_eq!(e.at.as_deref(), Some("2026-12-10T09:00:00-05:00"));
        let _ = std::fs::remove_dir_all(&dir);
    }
}
