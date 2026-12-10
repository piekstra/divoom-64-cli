//! site/tunes.json: every design has a tune, and every tune follows the
//! notation site/chip.js plays (site/TUNES.md). site/soundtracks.json: each
//! is a playlist's, and follows it too. The audio itself is checked by
//! site/dev/check-tunes.cjs, which needs a browser.

use serde_json::Value;
use std::collections::{BTreeMap, BTreeSet};

fn read(rel: &str) -> Value {
    let path = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join(rel);
    let text = std::fs::read_to_string(&path).unwrap_or_else(|e| panic!("{rel}: {e}"));
    serde_json::from_str(&text).unwrap_or_else(|e| panic!("{rel}: {e}"))
}

const WAVES: &[&str] = &[
    "pulse12", "pulse25", "pulse50", "square", "triangle", "saw", "sine", "noise",
];
const ENVS: &[&str] = &["pluck", "stab", "organ", "pad", "bell", "bass", "swell"];
const CHORDS: &[&str] = &[
    "maj", "min", "7", "maj7", "min7", "sus2", "sus4", "dim", "aug", "5", "oct", "add9",
];
const DRUMS: &str = "ksSoOhcCtTxb";

/// The MIDI number of a note token (`C4`, `F#3`, `~Bb5:maj`, `!E2`), or why
/// it is not one.
fn note(token: &str) -> Result<i32, String> {
    let t = token.trim_start_matches(['!', '?']).trim_start_matches('~');
    let (body, chord) = match t.split_once(':') {
        Some((b, c)) => (b, Some(c)),
        None => (t, None),
    };
    if let Some(c) = chord {
        if !CHORDS.contains(&c) {
            return Err(format!("unknown chord `{c}`"));
        }
    }
    let mut chars = body.chars();
    let letter = match chars.next() {
        Some('C') => 0,
        Some('D') => 2,
        Some('E') => 4,
        Some('F') => 5,
        Some('G') => 7,
        Some('A') => 9,
        Some('B') => 11,
        _ => return Err("not a note".into()),
    };
    let rest: String = chars.collect();
    let (shift, octave) = if let Some(o) = rest.strip_prefix('#') {
        (1, o)
    } else if let Some(o) = rest.strip_prefix('b') {
        (-1, o)
    } else {
        (0, rest.as_str())
    };
    let octave: i32 = octave.parse().map_err(|_| "not a note".to_string())?;
    if !(-1..=8).contains(&octave) {
        return Err("not a note".into());
    }
    let midi = 12 * (octave + 1) + letter + shift;
    if !(24..=108).contains(&midi) {
        return Err("out of range (C1-C8)".into());
    }
    Ok(midi)
}

/// A design's, radio or bonus tune has at most 6 voices; a soundtrack draws
/// on many tunes' voices, at most 6 of them in any one pattern.
const TUNE_VOICES: usize = 6;
const SOUNDTRACK_VOICES: usize = 96;
const PLAYING: usize = 6;

fn check_tune(t: &Value, max_voices: usize) -> Vec<String> {
    let id = t["id"].as_str().unwrap_or("?");
    let mut errs = Vec::new();
    let mut err = |m: String| errs.push(format!("{id}: {m}"));
    if t["title"].as_str().is_none_or(|s| s.trim().is_empty()) {
        err("a title is needed".into());
    }
    match t["bpm"].as_f64() {
        Some(b) if (50.0..=240.0).contains(&b) => {}
        _ => err("bpm must be 50-240".into()),
    }
    let voices = t["voices"].as_object().cloned().unwrap_or_default();
    if voices.is_empty() || voices.len() > max_voices {
        err(format!("a tune has 1-{max_voices} voices"));
    }
    let mut drums = BTreeSet::new();
    for (name, v) in &voices {
        let wave = v["wave"].as_str().unwrap_or("");
        if !WAVES.contains(&wave) {
            err(format!("voice {name}: wave `{wave}`"));
        }
        if wave == "noise" {
            drums.insert(name.clone());
        }
        match &v["env"] {
            Value::Null => {}
            Value::String(s) if ENVS.contains(&s.as_str()) => {}
            Value::Array(a)
                if a.len() == 4 && a.iter().all(|x| x.as_f64().is_some_and(|n| n >= 0.0)) => {}
            other => err(format!("voice {name}: env {other}")),
        }
        if let Some(g) = v.get("grid") {
            if ![1, 2, 4].iter().any(|n| g.as_u64() == Some(*n)) {
                err(format!("voice {name}: grid {g}"));
            }
        }
        for (key, max) in [
            ("vol", 1.0),
            ("vibrato", 1.0),
            ("echo", 0.6),
            ("swing", 0.5),
        ] {
            if let Some(x) = v.get(key) {
                if !x.as_f64().is_some_and(|n| (0.0..=max).contains(&n)) {
                    err(format!("voice {name}: {key} {x}"));
                }
            }
        }
    }
    let patterns = t["patterns"].as_object().cloned().unwrap_or_default();
    for (pname, p) in &patterns {
        let mut lens = BTreeMap::new();
        for (vname, line) in p.as_object().cloned().unwrap_or_default() {
            if !voices.contains_key(&vname) {
                err(format!("pattern {pname}: no voice named {vname}"));
                continue;
            }
            let Some(line) = line.as_str() else {
                err(format!("pattern {pname}.{vname} is not a string"));
                continue;
            };
            let tokens: Vec<&str> = line.split_whitespace().filter(|s| *s != "|").collect();
            lens.insert(vname.clone(), tokens.len());
            for tok in tokens {
                if tok == "." || tok == "-" {
                    continue;
                }
                if drums.contains(&vname) {
                    let d = tok.trim_start_matches(['!', '?']);
                    if d.chars().count() != 1 || !DRUMS.contains(d) {
                        err(format!("pattern {pname}.{vname}: `{tok}` is not a drum"));
                    }
                } else if let Err(why) = note(tok) {
                    err(format!("pattern {pname}.{vname}: `{tok}`: {why}"));
                }
            }
        }
        let distinct: BTreeSet<_> = lens.values().collect();
        if distinct.len() > 1 {
            err(format!(
                "pattern {pname}: lines of different lengths {lens:?}"
            ));
        }
        if lens.values().any(|&n| n == 0) || lens.is_empty() {
            err(format!("pattern {pname} has no steps"));
        }
        if lens.len() > PLAYING {
            err(format!(
                "pattern {pname} has lines for {} voices",
                lens.len()
            ));
        }
    }
    let names = |key: &str| -> Vec<String> {
        t[key]
            .as_array()
            .map(|a| {
                a.iter()
                    .filter_map(|x| x.as_str().map(String::from))
                    .collect()
            })
            .unwrap_or_default()
    };
    if names("order").is_empty() {
        err("order is empty".into());
    }
    for n in names("intro").into_iter().chain(names("order")) {
        if !patterns.contains_key(&n) {
            err(format!("no pattern named {n}"));
        }
    }
    errs
}

#[test]
fn every_design_has_a_tune_and_every_tune_is_well_formed() {
    let tunes = read("site/tunes.json");
    let catalogue = read("designs/catalogue.json");
    let designs: BTreeSet<String> = catalogue["designs"]
        .as_array()
        .unwrap()
        .iter()
        .map(|d| d["template"].as_str().unwrap().to_string())
        .collect();
    let list = tunes["tunes"]
        .as_array()
        .expect("tunes.json has a tunes list");
    let mut ids = BTreeSet::new();
    let mut problems = Vec::new();
    for t in list {
        let id = t["id"].as_str().unwrap_or("").to_string();
        if !ids.insert(id.clone()) {
            problems.push(format!("{id}: twice"));
        }
        let known = designs.contains(&id)
            || id
                .strip_prefix("radio-")
                .or_else(|| id.strip_prefix("bonus-"))
                .is_some_and(|r| {
                    !r.is_empty()
                        && r.chars()
                            .all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == '-')
                });
        if !known {
            problems.push(format!("{id}: not a design, nor radio-… or bonus-…"));
        }
        problems.extend(check_tune(t, TUNE_VOICES));
    }
    for d in &designs {
        if !ids.contains(d) {
            problems.push(format!("{d}: no tune"));
        }
    }
    // The radio's tracks, as site/player.js lists them.
    for id in [
        "radio-pixel-highway",
        "radio-arcade-after-dark",
        "radio-cartridge-sunrise",
        "bonus-stage",
    ] {
        if !ids.contains(id) {
            problems.push(format!("{id}: the radio lists it, but it has no tune"));
        }
    }
    assert!(problems.is_empty(), "{}", problems.join("\n"));
}

#[test]
fn every_soundtrack_is_a_playlists_and_well_formed() {
    let playlists = read("designs/playlists.json");
    let named: BTreeSet<&str> = playlists["playlists"]
        .as_array()
        .unwrap()
        .iter()
        .filter_map(|p| p["soundtrack"].as_str())
        .collect();
    let mut problems = Vec::new();
    let mut ids = BTreeSet::new();
    for t in read("site/soundtracks.json")["tunes"].as_array().unwrap() {
        let id = t["id"].as_str().unwrap_or("").to_string();
        if !id.starts_with("soundtrack-") {
            problems.push(format!("{id}: a soundtrack's id starts with soundtrack-"));
        }
        if !named.contains(id.as_str()) {
            problems.push(format!(
                "{id}: no playlist in designs/playlists.json names it"
            ));
        }
        if !ids.insert(id.clone()) {
            problems.push(format!("{id}: twice"));
        }
        // `pixoo tune arrange` leaves the gain null when the music changed.
        if !t["gain"].is_number() {
            problems.push(format!(
                "{id}: has no gain measured for its music; run `make soundtracks`"
            ));
        }
        problems.extend(check_tune(t, SOUNDTRACK_VOICES));
    }
    for n in named {
        if !ids.contains(n) {
            problems.push(format!(
                "{n}: a playlist names it, but it is not in site/soundtracks.json"
            ));
        }
    }
    assert!(problems.is_empty(), "{}", problems.join("\n"));
}

#[test]
fn the_tune_checker_reads_notes_and_refuses_what_is_not_one() {
    assert_eq!(note("C4"), Ok(60));
    assert_eq!(note("A4"), Ok(69));
    assert_eq!(note("~F#3"), Ok(54));
    assert_eq!(note("!Bb5:maj7"), Ok(82));
    assert!(note("H4").is_err());
    assert!(note("C9").is_err());
    assert!(note("C4:huge").is_err());
    assert!(note("C0").is_err());
    let bad = serde_json::json!({
        "id": "x", "title": "X", "bpm": 120,
        "voices": {"a": {"wave": "pulse25"}, "d": {"wave": "noise"}},
        "patterns": {"A": {"a": "C4 . . .", "d": "k . z"}},
        "order": ["A", "B"]
    });
    let errs = check_tune(&bad, TUNE_VOICES).join("\n");
    assert!(errs.contains("`z` is not a drum"), "{errs}");
    assert!(errs.contains("lines of different lengths"), "{errs}");
    assert!(errs.contains("no pattern named B"), "{errs}");
}
