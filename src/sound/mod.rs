//! Sound: the site's 8-bit tunes (site/tunes.json) and its playlists'
//! soundtracks (site/soundtracks.json), rendered offline by a port of its
//! sound chip, and written as WAV.

pub mod arrange;
pub mod chip;
pub mod compressor;

use std::io::Write;
use std::path::Path;

use pk_cli_core::CliError;
use serde_json::Value;

pub use chip::{Audio, RenderOpts, Song};

/// The site's tunes and soundtracks, built in.
const TUNES: &str = include_str!("../../site/tunes.json");
const SOUNDTRACKS: &str = include_str!("../../site/soundtracks.json");

/// The designs', radio's and bonus tunes: site/tunes.json.
pub fn design_tunes() -> Vec<Value> {
    let doc: Value = serde_json::from_str(TUNES).expect("site/tunes.json is JSON");
    doc["tunes"].as_array().cloned().unwrap_or_default()
}

/// The playlists' soundtracks: site/soundtracks.json.
pub fn soundtracks() -> Vec<Value> {
    let doc: Value = serde_json::from_str(SOUNDTRACKS).expect("site/soundtracks.json is JSON");
    doc["tunes"].as_array().cloned().unwrap_or_default()
}

fn tunes() -> Vec<Value> {
    let mut all = design_tunes();
    all.extend(soundtracks());
    all
}

/// What a tune is, from its id: a playlist's `soundtrack`, a `radio` or
/// `bonus` track, or a `design`'s own.
pub fn kind(id: &str) -> &'static str {
    ["soundtrack", "radio", "bonus"]
        .into_iter()
        .find(|k| id.strip_prefix(k).is_some_and(|rest| rest.starts_with('-')))
        .unwrap_or("design")
}

fn find(tunes: Vec<Value>, id: &str, place: &str) -> Result<Song, CliError> {
    let tune = find_value(tunes, id, place)?;
    chip::parse(&tune).map_err(|e| CliError::Usage(format!("tune {id}: {}", e.join("; "))))
}

fn find_value(tunes: Vec<Value>, id: &str, place: &str) -> Result<Value, CliError> {
    tunes
        .into_iter()
        .find(|t| t["id"].as_str() == Some(id))
        .ok_or_else(|| CliError::NotFound(format!("no tune named `{id}` in {place}")))
}

fn read_tunes(path: &Path) -> Result<Vec<Value>, CliError> {
    let text = std::fs::read_to_string(path)
        .map_err(|e| CliError::Usage(format!("reading {}: {e}", path.display())))?;
    let doc: Value = serde_json::from_str(&text)
        .map_err(|e| CliError::Usage(format!("{}: not JSON: {e}", path.display())))?;
    doc["tunes"]
        .as_array()
        .cloned()
        .ok_or_else(|| CliError::Usage(format!("{}: no \"tunes\" list", path.display())))
}

/// A tune from a file of tunes in site/tunes.json's shape.
pub fn song_from_file(path: &Path, id: &str) -> Result<Song, CliError> {
    find(read_tunes(path)?, id, &path.display().to_string())
}

/// A tune's JSON as written, from `file` or else built in: for what the
/// chip does not read, such as a soundtrack's `sections`.
pub fn tune_value(id: &str, file: Option<&Path>) -> Result<Value, CliError> {
    match file {
        Some(path) => find_value(read_tunes(path)?, id, &path.display().to_string()),
        None => find_value(tunes(), id, "the built-in tunes (`pixoo tune list`)"),
    }
}

/// Every built-in tune's id and title.
pub fn list() -> Vec<(String, String)> {
    tunes()
        .iter()
        .map(|t| {
            (
                t["id"].as_str().unwrap_or("").to_string(),
                t["title"].as_str().unwrap_or("").to_string(),
            )
        })
        .collect()
}

/// A built-in tune by id, parsed.
pub fn song(id: &str) -> Result<Song, CliError> {
    find(tunes(), id, "the built-in tunes (`pixoo tune list`)")
}

/// The tune of a built-in design, by its template name: a face's own, and
/// an art version's from its face (`hearth-art` plays `hearth`).
pub fn tune_for_template(name: &str) -> Option<String> {
    let ids: Vec<String> = list().into_iter().map(|(id, _)| id).collect();
    let face = name.strip_suffix("-art").unwrap_or(name);
    [name, face]
        .into_iter()
        .find(|n| ids.iter().any(|id| id == n))
        .map(str::to_string)
}

/// 16-bit stereo PCM WAV, written beside `path` (`export::staging_path`)
/// and renamed over it.
pub fn write_wav(audio: &Audio, path: &Path) -> Result<u64, CliError> {
    let io = |e: std::io::Error| CliError::Other(format!("writing {}: {e}", path.display()));
    if let Some(dir) = path.parent().filter(|d| !d.as_os_str().is_empty()) {
        std::fs::create_dir_all(dir).map_err(io)?;
    }
    let frames = audio.left.len();
    let data = (frames * 4) as u32;
    let mut out = Vec::with_capacity(44 + frames * 4);
    out.extend_from_slice(b"RIFF");
    out.extend_from_slice(&(36 + data).to_le_bytes());
    out.extend_from_slice(b"WAVEfmt ");
    out.extend_from_slice(&16u32.to_le_bytes());
    out.extend_from_slice(&1u16.to_le_bytes());
    out.extend_from_slice(&2u16.to_le_bytes());
    out.extend_from_slice(&audio.sample_rate.to_le_bytes());
    out.extend_from_slice(&(audio.sample_rate * 4).to_le_bytes());
    out.extend_from_slice(&4u16.to_le_bytes());
    out.extend_from_slice(&16u16.to_le_bytes());
    out.extend_from_slice(b"data");
    out.extend_from_slice(&data.to_le_bytes());
    let pcm = |x: f32| ((x.clamp(-1.0, 1.0) * 32767.0).round() as i16).to_le_bytes();
    for (l, r) in audio.left.iter().zip(&audio.right) {
        out.extend_from_slice(&pcm(*l));
        out.extend_from_slice(&pcm(*r));
    }
    let tmp = crate::render::export::staging_path(path);
    let result = std::fs::File::create(&tmp)
        .and_then(|mut f| f.write_all(&out).and_then(|()| f.sync_all()))
        .and_then(|()| std::fs::rename(&tmp, path));
    if let Err(e) = result {
        let _ = std::fs::remove_file(&tmp);
        return Err(io(e));
    }
    Ok(out.len() as u64)
}

/// Loudness figures for a render: RMS and peak in dBFS.
pub fn levels(audio: &Audio) -> (f64, f64) {
    let mut sum = 0f64;
    let mut peak = 0f32;
    for (l, r) in audio.left.iter().zip(&audio.right) {
        sum += (*l as f64).powi(2) + (*r as f64).powi(2);
        peak = peak.max(l.abs()).max(r.abs());
    }
    let n = (audio.left.len() * 2).max(1) as f64;
    let db = |x: f64| if x > 0.0 { 20.0 * x.log10() } else { -120.0 };
    (db((sum / n).sqrt()), db(peak as f64))
}
