//! A playlist's soundtrack: one long tune arranged from its designs' own
//! tunes. Each design's tune becomes a section, moved into the soundtrack's
//! key and played at its tempo (two or four steps to each of its own where
//! that is nearer its own speed). A short composed bridge, a ii-V into the
//! chord the next section starts on, joins each section to the next; the
//! site dissolves one design into the next while it plays.
//!
//! designs/arrangements.json says how each soundtrack is made and holds the
//! bridges, written in C. designs/playlists.json names each playlist's
//! soundtrack. `pixoo tune arrange` writes the result to
//! site/soundtracks.json, and a test fails when that file is not what the
//! arrangements make.

use std::collections::{BTreeMap, BTreeSet};

use pk_cli_core::CliError;
use serde_json::{json, Map, Value};

use super::chip::{chord_tones, note_token};

/// A section is whole patterns of its tune: at least this many seconds,
/// and as near `SECTION_SECONDS` as whole patterns allow without passing
/// `MAX_SECTION_SECONDS`. With its bridge, a design is on screen for about
/// 20-30 s.
pub const MIN_SECTION_SECONDS: f64 = 16.0;
pub const SECTION_SECONDS: f64 = 21.0;
pub const MAX_SECTION_SECONDS: f64 = 28.0;

/// Slowing a tune down sounds better than speeding it up by as much: in
/// fitting a tune to the tempo, a step up costs this much more.
const SPEEDUP_COST: f64 = 1.5;

/// The tempo a bridge is written for: at a fast soundtrack tempo each of
/// its steps lasts two or four.
const BRIDGE_BPM: f64 = 100.0;

const MAJOR: [i32; 7] = [0, 2, 4, 5, 7, 9, 11];
pub const KEYS: [&str; 12] = [
    "C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B",
];
const SHARPS: [&str; 12] = [
    "C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B",
];
/// Keys written with flats: F, Bb, Eb, Ab, Db.
const FLAT_KEYS: [i32; 5] = [5, 10, 3, 8, 1];

/// How a tune is fitted to the soundtrack's tempo: each of its steps
/// becomes this many of the soundtrack's, or every other step is dropped
/// (only when every event is on an even step, so nothing is lost).
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Stretch {
    Half,
    Times(usize),
}

impl Stretch {
    pub fn factor(self) -> f64 {
        match self {
            Stretch::Half => 0.5,
            Stretch::Times(n) => n as f64,
        }
    }
}

/// One design's part of a soundtrack.
#[derive(Debug, Clone)]
pub struct Section {
    pub design: String,
    pub tune: String,
    /// The tune's patterns it plays, in order.
    pub patterns: Vec<String>,
    /// Semitones the tune is moved, -6 to 5.
    pub transpose: i32,
    pub stretch: Stretch,
    /// How fast it plays against the tune's own tempo: 1.1 is 10% faster.
    pub speed: f64,
    /// Steps into the loop where its music starts, and where the bridge to
    /// the next section starts.
    pub start: usize,
    pub bridge: usize,
}

/// A soundtrack, arranged: the tune and how it was made.
#[derive(Debug, Clone)]
pub struct Arranged {
    pub id: String,
    pub playlist: String,
    pub key: String,
    pub bpm: f64,
    pub tune: Value,
    /// Seconds a step lasts, and the intro's and the loop's steps.
    pub step: f64,
    pub intro_steps: usize,
    pub loop_steps: usize,
    pub sections: Vec<Section>,
}

/// What a soundtrack is arranged from.
pub struct Sources<'a> {
    /// designs/arrangements.json.
    pub arrangements: &'a Value,
    /// designs/playlists.json.
    pub playlists: &'a Value,
    /// The tunes it draws on: site/tunes.json's.
    pub tunes: &'a [Value],
    /// The soundtracks as written now, whose gains are kept: site/dev/
    /// check-tunes.cjs sets them.
    pub previous: &'a [Value],
}

fn usage(id: &str, m: impl std::fmt::Display) -> CliError {
    CliError::Usage(format!("{id}: {m}"))
}

/// Every soundtrack the arrangements describe, in the playlists' order.
pub fn arrange_all(src: &Sources) -> Result<Vec<Arranged>, CliError> {
    let empty = Map::new();
    let specs = src.arrangements["soundtracks"]
        .as_object()
        .unwrap_or(&empty);
    let bridges = src.arrangements["bridges"].as_object().unwrap_or(&empty);
    let mut out = Vec::new();
    let mut used = BTreeSet::new();
    for p in src.playlists["playlists"].as_array().into_iter().flatten() {
        let Some(id) = p["soundtrack"].as_str() else {
            continue;
        };
        let playlist = p["id"].as_str().unwrap_or("");
        let spec = specs.get(id).ok_or_else(|| {
            usage(
                playlist,
                format!("its soundtrack {id} is not in designs/arrangements.json"),
            )
        })?;
        if !used.insert(id.to_string()) {
            return Err(usage(id, "is the soundtrack of two playlists"));
        }
        let designs: Vec<String> = p["designs"]
            .as_array()
            .into_iter()
            .flatten()
            .filter_map(|d| d.as_str().map(str::to_string))
            .collect();
        // The gain check-tunes.cjs measured holds while the music it was
        // measured on is unchanged; otherwise it is left unset (null), which
        // the tests refuse until `make soundtracks` measures it again.
        let fresh = arrange(id, spec, playlist, &designs, src.tunes, bridges, None)?;
        let previous = src.previous.iter().find(|t| t["id"].as_str() == Some(id));
        let kept = previous
            .filter(|p| without_gain(p) == without_gain(&fresh.tune))
            .and_then(|p| p["gain"].as_f64());
        out.push(match kept {
            Some(gain) => arrange(id, spec, playlist, &designs, src.tunes, bridges, Some(gain))?,
            None => fresh,
        });
    }
    if let Some(extra) = specs.keys().find(|k| !used.contains(*k)) {
        return Err(usage(
            extra,
            "no playlist in designs/playlists.json names it",
        ));
    }
    Ok(out)
}

fn without_gain(tune: &Value) -> Value {
    let mut t = tune.clone();
    if let Some(o) = t.as_object_mut() {
        o.remove("gain");
    }
    t
}

/// The tempo that suits the tunes best: each played one, two or four steps
/// to its own (or every other step), speeding up costing more than slowing
/// down.
fn best_bpm(own: &[(f64, bool)]) -> f64 {
    (50..=240)
        .map(|b| b as f64)
        .min_by(|a, b| {
            let cost = |bpm: f64| -> f64 {
                own.iter()
                    .map(|(t, even)| fit_tempo(bpm, *t, *even).1)
                    .sum()
            };
            cost(*a).total_cmp(&cost(*b)).then(a.total_cmp(b))
        })
        .unwrap_or(120.0)
}

/// The stretch that plays a tune of tempo `own` nearest its speed at `bpm`,
/// and what that costs.
fn fit_tempo(bpm: f64, own: f64, even: bool) -> (Stretch, f64) {
    let cost = |s: Stretch| {
        let dev = (bpm / s.factor() / own).ln();
        if dev > 0.0 {
            dev * SPEEDUP_COST
        } else {
            -dev
        }
    };
    [Stretch::Times(1), Stretch::Times(2), Stretch::Times(4)]
        .into_iter()
        .chain(even.then_some(Stretch::Half))
        .map(|s| (s, cost(s)))
        .min_by(|a, b| a.1.total_cmp(&b.1))
        .unwrap_or((Stretch::Times(1), 0.0))
}

/// One soundtrack: `spec` from designs/arrangements.json, the playlist's
/// designs, the tunes to draw on and the bridges to join them with.
pub fn arrange(
    id: &str,
    spec: &Value,
    playlist: &str,
    designs: &[String],
    tunes: &[Value],
    bridges: &Map<String, Value>,
    gain: Option<f64>,
) -> Result<Arranged, CliError> {
    const FIELDS: [&str; 5] = ["title", "bridge", "bpm", "key", "tunes"];
    if !id.starts_with("soundtrack-") {
        return Err(usage(id, "a soundtrack's id starts with soundtrack-"));
    }
    if let Some(k) = spec
        .as_object()
        .into_iter()
        .flat_map(|o| o.keys())
        .find(|k| !FIELDS.contains(&k.as_str()))
    {
        return Err(usage(
            id,
            format!("unknown field `{k}` ({})", FIELDS.join(", ")),
        ));
    }
    let title = spec["title"]
        .as_str()
        .filter(|t| !t.trim().is_empty())
        .ok_or_else(|| usage(id, "a title is needed"))?;
    let bridge_name = spec["bridge"].as_str().unwrap_or("");
    let bridge = bridges
        .get(bridge_name)
        .ok_or_else(|| usage(id, format!("no bridge named `{bridge_name}`")))?;
    if designs.len() < 2 {
        return Err(usage(id, "its playlist has fewer than two designs"));
    }

    // Each design's tune: its own, or an art version's face's.
    let by_id: BTreeMap<&str, &Value> = tunes
        .iter()
        .filter_map(|t| t["id"].as_str().map(|i| (i, t)))
        .collect();
    let tune_ids: Vec<&str> = designs
        .iter()
        .map(|d| {
            let face = d.strip_suffix("-art").unwrap_or(d);
            [d.as_str(), face]
                .into_iter()
                .find_map(|n| by_id.get_key_value(n).map(|(k, _)| *k))
                .ok_or_else(|| usage(id, format!("{d} has no tune")))
        })
        .collect::<Result<_, _>>()?;
    let mut used: Vec<&str> = Vec::new();
    for t in &tune_ids {
        if !used.contains(t) {
            used.push(t);
        }
    }
    let overrides = spec["tunes"].as_object();
    if let Some(t) = overrides
        .into_iter()
        .flat_map(|o| o.keys())
        .find(|t| !used.contains(&t.as_str()))
    {
        return Err(usage(id, format!("tunes.{t}: not a tune of its designs")));
    }

    // The tempo: as asked, or the one that moves the tunes least.
    let own: Vec<(f64, bool)> = used
        .iter()
        .map(|t| {
            (
                by_id[t]["bpm"].as_f64().unwrap_or(120.0),
                even_only(by_id[t]),
            )
        })
        .collect();
    let bpm = match &spec["bpm"] {
        Value::Null => best_bpm(&own),
        b => b
            .as_f64()
            .filter(|b| (50.0..=240.0).contains(b))
            .ok_or_else(|| usage(id, "bpm must be 50-240"))?,
    };
    let step = 60.0 / bpm / 4.0;

    // The key: as asked, or the one the tunes move least to reach.
    let hists: BTreeMap<&str, [f64; 12]> = used.iter().map(|t| (*t, histogram(by_id[t]))).collect();
    let key = match &spec["key"] {
        Value::Null => (0..12)
            .min_by_key(|k| {
                used.iter()
                    .map(|t| best_shift(&hists[t], *k).abs())
                    .sum::<i32>()
            })
            .unwrap_or(0),
        k => {
            let k = k.as_str().unwrap_or("");
            KEYS.iter()
                .position(|n| *n == k)
                .ok_or_else(|| usage(id, format!("key `{k}` is not one of {}", KEYS.join(", "))))?
                as i32
        }
    };
    let flats = FLAT_KEYS.contains(&key);

    // How each tune is fitted, the same wherever it comes.
    struct Fit {
        stretch: Stretch,
        shift: i32,
        bpm: f64,
        swing: f64,
        /// Per voice: octaves moved so its notes stay in C1-C8.
        octave: BTreeMap<String, i32>,
    }
    let mut fits: BTreeMap<&str, Fit> = BTreeMap::new();
    for (t, (own_bpm, even)) in used.iter().zip(&own) {
        let tune = by_id[t];
        let (stretch, _) = fit_tempo(bpm, *own_bpm, *even);
        let o = overrides.and_then(|o| o.get(*t));
        let shift = match o.map(|o| &o["transpose"]) {
            None | Some(Value::Null) => best_shift(&hists[t], key),
            Some(s) => match s.as_i64() {
                Some(s) if (-6..=5).contains(&s) => s as i32,
                _ => return Err(usage(id, format!("tunes.{t}.transpose must be -6 to 5"))),
            },
        };
        fits.insert(
            t,
            Fit {
                stretch,
                shift,
                bpm: *own_bpm,
                swing: tune["swing"].as_f64().unwrap_or(0.0),
                octave: octaves(id, t, tune, shift)?,
            },
        );
    }

    // Voices: each tune's own, named <tune>.<voice>, at the level its gain
    // gave it against the loudest of them; then the bridge's.
    let bridge_gain = bridge["gain"].as_f64().unwrap_or(1.0);
    let reference = used
        .iter()
        .map(|t| by_id[t]["gain"].as_f64().unwrap_or(1.0))
        .chain([bridge_gain])
        .fold(0.0, f64::max);
    let level = |vol: f64, gain: f64| round3(vol * gain / reference);
    let mut voices = Map::new();
    for t in &used {
        let f = &fits[t];
        let gain = by_id[t]["gain"].as_f64().unwrap_or(1.0);
        for (v, spec) in by_id[t]["voices"].as_object().into_iter().flatten() {
            let mut spec = spec.as_object().cloned().unwrap_or_default();
            let vol = spec.get("vol").and_then(Value::as_f64).unwrap_or(0.5);
            spec.insert("vol".into(), number(level(vol, gain)));
            if f.swing > 0.0 {
                spec.insert("swing".into(), number(f.swing));
                if let Stretch::Times(n @ (2 | 4)) = f.stretch {
                    spec.insert("grid".into(), json!(n));
                }
            }
            voices.insert(format!("{t}.{v}"), Value::Object(spec));
        }
    }
    let empty = Map::new();
    for (v, spec) in bridge["voices"].as_object().unwrap_or(&empty) {
        let mut spec = spec.as_object().cloned().unwrap_or_default();
        let vol = spec.get("vol").and_then(Value::as_f64).unwrap_or(0.5);
        spec.insert("vol".into(), number(level(vol, bridge_gain)));
        voices.insert(format!("bridge.{v}"), Value::Object(spec));
    }
    let noise: BTreeSet<String> = voices
        .iter()
        .filter(|(_, v)| v["wave"] == "noise")
        .map(|(k, _)| k.clone())
        .collect();

    // Sections: whole patterns, from where the tune last left off.
    let mut cursor: BTreeMap<&str, usize> = BTreeMap::new();
    let mut patterns = Map::new();
    let mut parts: Vec<(Vec<String>, usize)> = Vec::new();
    let mut sections = Vec::new();
    for (design, t) in designs.iter().zip(&tune_ids) {
        let tune = by_id[t];
        let f = &fits[t];
        let order: Vec<&str> = tune["order"]
            .as_array()
            .into_iter()
            .flatten()
            .filter_map(Value::as_str)
            .collect();
        if order.is_empty() {
            return Err(usage(id, format!("{t} has no order")));
        }
        let at = cursor.entry(t).or_insert(0);
        let seconds_of =
            |name: &str| pattern_steps(&tune["patterns"][name]) as f64 * f.stretch.factor() * step;
        let mut chosen: Vec<&str> = Vec::new();
        let mut seconds = 0.0;
        loop {
            let next = order[(*at + chosen.len()) % order.len()];
            let longer = seconds + seconds_of(next);
            let take = seconds < MIN_SECTION_SECONDS
                || (longer <= MAX_SECTION_SECONDS
                    && (longer - SECTION_SECONDS).abs() < (seconds - SECTION_SECONDS).abs());
            if !take || chosen.len() >= order.len() * 2 {
                break;
            }
            chosen.push(next);
            seconds = longer;
        }
        *at += chosen.len();
        let mut steps = 0;
        for name in &chosen {
            let label = format!("{t}.{name}");
            let p = &tune["patterns"][*name];
            if !patterns.contains_key(&label) {
                let mut lines = Map::new();
                for (v, line) in p.as_object().into_iter().flatten() {
                    let full = format!("{t}.{v}");
                    let shift = f.shift + 12 * f.octave.get(v).copied().unwrap_or(0);
                    let text = line.as_str().unwrap_or("");
                    let drums = noise.contains(&full);
                    lines.insert(
                        full,
                        Value::String(rewrite(text, shift, f.stretch, drums, flats)),
                    );
                }
                patterns.insert(label.clone(), Value::Object(lines));
            }
            steps += (pattern_steps(p) as f64 * f.stretch.factor()) as usize;
        }
        parts.push((chosen.iter().map(|n| format!("{t}.{n}")).collect(), steps));
        sections.push(Section {
            design: design.clone(),
            tune: t.to_string(),
            patterns: chosen.iter().map(|s| s.to_string()).collect(),
            transpose: f.shift,
            stretch: f.stretch,
            speed: round3(bpm / f.stretch.factor() / f.bpm),
            start: 0,
            bridge: 0,
        });
    }

    // Bridges: into each section, the template moved to the root of the
    // chord the section starts on.
    let bstretch = [1usize, 2, 4]
        .into_iter()
        .min_by(|a, b| {
            let d = |n: usize| (bpm / n as f64 / BRIDGE_BPM).ln().abs();
            d(*a).total_cmp(&d(*b))
        })
        .unwrap_or(1);
    let mut place_bridge = |name: &str, target: usize| -> Result<(String, usize), CliError> {
        let tpl = bridge["patterns"][name].as_object().ok_or_else(|| {
            usage(
                id,
                format!("bridge `{bridge_name}` has no pattern `{name}`"),
            )
        })?;
        let first = &parts[target].0[0];
        let root = first_root(&patterns[first], &noise).unwrap_or(key);
        let shift = (root + 6).rem_euclid(12) - 6;
        let label = format!("bridge.{name}{shift:+}");
        let steps = tpl
            .values()
            .next()
            .and_then(Value::as_str)
            .map_or(0, |l| tokens(l).count())
            * bstretch;
        if !patterns.contains_key(&label) {
            let ranges = line_ranges(tpl, &noise, "bridge");
            let mut lines = Map::new();
            for (v, line) in tpl {
                let full = format!("bridge.{v}");
                if !voices.contains_key(&full) {
                    return Err(usage(
                        id,
                        format!("bridge `{bridge_name}` has no voice {v}"),
                    ));
                }
                let octave = ranges.get(v).map_or(0, |(lo, hi)| {
                    if hi + shift > 108 {
                        -12
                    } else if lo + shift < 24 {
                        12
                    } else {
                        0
                    }
                });
                let text = line.as_str().unwrap_or("");
                let drums = noise.contains(&full);
                lines.insert(
                    full,
                    Value::String(rewrite(
                        text,
                        shift + octave,
                        Stretch::Times(bstretch),
                        drums,
                        flats,
                    )),
                );
            }
            patterns.insert(label.clone(), Value::Object(lines));
        }
        Ok((label, steps))
    };
    let (intro, intro_steps) = place_bridge("in", 0)?;
    let has_to2 = bridge["patterns"].get("to2").is_some();
    let mut order = Vec::new();
    let mut marks = Vec::new();
    let mut at = 0;
    let n = sections.len();
    for i in 0..n {
        sections[i].start = at;
        order.extend(parts[i].0.iter().cloned());
        at += parts[i].1;
        sections[i].bridge = at;
        marks.push(json!({
            "design": sections[i].design,
            "start": sections[i].start,
            "bridge": at,
        }));
        let name = if has_to2 && i % 2 == 1 { "to2" } else { "to" };
        let (label, steps) = place_bridge(name, (i + 1) % n)?;
        order.push(label);
        at += steps;
    }

    let mut tune = Map::new();
    tune.insert("id".into(), json!(id));
    tune.insert("title".into(), json!(title));
    tune.insert("bpm".into(), number(bpm));
    tune.insert("gain".into(), gain.map_or(Value::Null, number));
    tune.insert("playlist".into(), json!(playlist));
    tune.insert("sections".into(), Value::Array(marks));
    tune.insert("voices".into(), Value::Object(voices));
    tune.insert("patterns".into(), Value::Object(patterns));
    tune.insert("intro".into(), json!([intro]));
    tune.insert("order".into(), json!(order));
    Ok(Arranged {
        id: id.to_string(),
        playlist: playlist.to_string(),
        key: KEYS[key as usize].to_string(),
        bpm,
        tune: Value::Object(tune),
        step,
        intro_steps,
        loop_steps: at,
        sections,
    })
}

/// A number as JSON writes it: whole numbers without a fraction.
fn number(x: f64) -> Value {
    if x.fract() == 0.0 && x.abs() < 1e15 {
        json!(x as i64)
    } else {
        json!(x)
    }
}

fn round3(x: f64) -> f64 {
    (x * 1000.0).round() / 1000.0
}

fn tokens(line: &str) -> impl Iterator<Item = &str> {
    line.split_whitespace().filter(|t| *t != "|")
}

fn pattern_steps(p: &Value) -> usize {
    p.as_object()
        .and_then(|o| o.values().next())
        .and_then(Value::as_str)
        .map_or(0, |l| tokens(l).count())
}

fn pitched(tune: &Value) -> BTreeSet<String> {
    tune["voices"]
        .as_object()
        .into_iter()
        .flatten()
        .filter(|(_, v)| v["wave"] != "noise")
        .map(|(k, _)| k.clone())
        .collect()
}

/// How long each pitch class sounds over the tune's loop, in steps; a
/// chord's notes share their step.
fn histogram(tune: &Value) -> [f64; 12] {
    let pitched = pitched(tune);
    let mut h = [0f64; 12];
    let order = tune["order"].as_array().into_iter().flatten();
    for name in order.filter_map(Value::as_str) {
        for (v, line) in tune["patterns"][name].as_object().into_iter().flatten() {
            if !pitched.contains(v) {
                continue;
            }
            let toks: Vec<&str> = tokens(line.as_str().unwrap_or("")).collect();
            for (i, tok) in toks.iter().enumerate() {
                let Some((_, _, midi, chord)) = note_token(tok) else {
                    continue;
                };
                let len = 1 + toks[i + 1..].iter().take_while(|t| **t == ".").count();
                let tones = chord.and_then(chord_tones).unwrap_or(&[0]);
                for x in tones {
                    h[(midi + x).rem_euclid(12) as usize] += len as f64 / tones.len() as f64;
                }
            }
        }
    }
    h
}

/// The move, -6 to 5 semitones, that puts most of the tune's notes in the
/// major scale on `key` (or its relative minor); the smaller move on a tie.
fn best_shift(h: &[f64; 12], key: i32) -> i32 {
    let fit = |t: i32| -> f64 {
        (0..12)
            .filter(|pc| MAJOR.contains(&(pc + t - key).rem_euclid(12)))
            .map(|pc| h[pc as usize])
            .sum()
    };
    (-6..=5)
        .min_by(|a: &i32, b: &i32| {
            fit(*b)
                .total_cmp(&fit(*a))
                .then(a.abs().cmp(&b.abs()))
                .then(a.cmp(b))
        })
        .unwrap_or(0)
}

/// Each pitched voice's lowest and highest note in a set of pattern lines.
fn line_ranges(
    lines: &Map<String, Value>,
    noise: &BTreeSet<String>,
    prefix: &str,
) -> BTreeMap<String, (i32, i32)> {
    let mut out: BTreeMap<String, (i32, i32)> = BTreeMap::new();
    for (v, line) in lines {
        if noise.contains(&format!("{prefix}.{v}")) {
            continue;
        }
        for tok in tokens(line.as_str().unwrap_or("")) {
            if let Some((_, _, midi, chord)) = note_token(tok) {
                let top = chord
                    .and_then(chord_tones)
                    .and_then(|t| t.iter().max())
                    .copied()
                    .unwrap_or(0);
                let e = out.entry(v.clone()).or_insert((midi, midi + top));
                e.0 = e.0.min(midi);
                e.1 = e.1.max(midi + top);
            }
        }
    }
    out
}

/// Per voice, the octaves to move it so that, moved `shift`, it stays in
/// C1-C8.
fn octaves(id: &str, t: &str, tune: &Value, shift: i32) -> Result<BTreeMap<String, i32>, CliError> {
    let pitched = pitched(tune);
    let mut ranges: BTreeMap<String, (i32, i32)> = BTreeMap::new();
    for (_, p) in tune["patterns"].as_object().into_iter().flatten() {
        let lines = p.as_object().cloned().unwrap_or_default();
        let lines: Map<String, Value> = lines
            .into_iter()
            .filter(|(v, _)| pitched.contains(v))
            .collect();
        for (v, (lo, hi)) in line_ranges(&lines, &BTreeSet::new(), t) {
            let e = ranges.entry(v).or_insert((lo, hi));
            e.0 = e.0.min(lo);
            e.1 = e.1.max(hi);
        }
    }
    let mut out = BTreeMap::new();
    for (v, (lo, hi)) in ranges {
        let (lo, hi) = (lo + shift, hi + shift);
        let o = if hi > 108 {
            -1
        } else if lo < 24 {
            1
        } else {
            0
        };
        if lo + 12 * o < 24 || hi + 12 * o > 108 {
            return Err(usage(id, format!("{t}.{v} spans too much to move {shift}")));
        }
        out.insert(v, o);
    }
    Ok(out)
}

/// True when every event of the tune is on an even step, so dropping every
/// other step loses nothing.
fn even_only(tune: &Value) -> bool {
    tune["patterns"]
        .as_object()
        .into_iter()
        .flatten()
        .all(|(_, p)| {
            p.as_object().into_iter().flatten().all(|(_, line)| {
                let toks: Vec<&str> = tokens(line.as_str().unwrap_or("")).collect();
                toks.len().is_multiple_of(2) && toks.iter().skip(1).step_by(2).all(|t| *t == ".")
            })
        })
}

/// A pattern line moved `shift` semitones (notes, not drums) and stretched,
/// with a bar line every 16 steps.
fn rewrite(line: &str, shift: i32, stretch: Stretch, drums: bool, flats: bool) -> String {
    let names = if flats { &KEYS } else { &SHARPS };
    let moved = tokens(line).map(|t| {
        if drums || t == "." || t == "-" {
            return t.to_string();
        }
        let Some((acc, glide, midi, chord)) = note_token(t) else {
            return t.to_string();
        };
        let m = midi + shift;
        let mut s = String::new();
        s.extend(acc);
        if glide {
            s.push('~');
        }
        s.push_str(names[m.rem_euclid(12) as usize]);
        s.push_str(&(m.div_euclid(12) - 1).to_string());
        if let Some(c) = chord {
            s.push(':');
            s.push_str(c);
        }
        s
    });
    let steps: Vec<String> = match stretch {
        Stretch::Times(n) => moved
            .flat_map(|t| std::iter::once(t).chain(std::iter::repeat_n(".".to_string(), n - 1)))
            .collect(),
        Stretch::Half => moved.step_by(2).collect(),
    };
    steps
        .chunks(16)
        .map(|bar| bar.join(" "))
        .collect::<Vec<_>>()
        .join(" | ")
}

/// The pitch class of the lowest note sounding in a pattern's first beat:
/// the root of the chord a section starts on.
fn first_root(p: &Value, noise: &BTreeSet<String>) -> Option<i32> {
    p.as_object()?
        .iter()
        .filter(|(v, _)| !noise.contains(*v))
        .filter_map(|(_, line)| {
            tokens(line.as_str()?)
                .take(4)
                .find_map(|t| note_token(t).map(|(_, _, midi, _)| midi))
        })
        .min()
        .map(|m| m.rem_euclid(12))
}

/// A file of tunes laid out as site/dev/check-tunes.cjs writes
/// site/tunes.json: a tune's settings on one line, then a line per voice
/// and per pattern line.
pub fn format_tunes(tunes: &[Value]) -> String {
    const LATE: [&str; 4] = ["voices", "patterns", "intro", "order"];
    let j = |v: &Value| serde_json::to_string(v).unwrap_or_default();
    let k = |s: &str| j(&json!(s));
    let mut out = Vec::new();
    for t in tunes {
        let Some(o) = t.as_object() else { continue };
        let head: Vec<String> = o
            .iter()
            .filter(|(key, _)| !LATE.contains(&key.as_str()))
            .map(|(key, v)| format!("{}: {}", k(key), j(v)))
            .collect();
        let voices: Vec<String> = o
            .get("voices")
            .and_then(Value::as_object)
            .into_iter()
            .flatten()
            .map(|(key, v)| format!("   {}: {}", k(key), j(v)))
            .collect();
        let patterns: Vec<String> = o
            .get("patterns")
            .and_then(Value::as_object)
            .into_iter()
            .flatten()
            .map(|(name, p)| {
                let lines: Vec<String> = p
                    .as_object()
                    .into_iter()
                    .flatten()
                    .map(|(key, v)| format!("    {}: {}", k(key), j(v)))
                    .collect();
                format!("   {}: {{\n{}\n   }}", k(name), lines.join(",\n"))
            })
            .collect();
        let tail: Vec<String> = ["intro", "order"]
            .iter()
            .filter_map(|key| o.get(*key).map(|v| format!("{}: {}", k(key), j(v))))
            .collect();
        let tail = if tail.is_empty() {
            String::new()
        } else {
            format!(",\n  {}", tail.join(", "))
        };
        out.push(format!(
            " {{{},\n  \"voices\": {{\n{}\n  }},\n  \"patterns\": {{\n{}\n  }}{tail}}}",
            head.join(", "),
            voices.join(",\n"),
            patterns.join(",\n")
        ));
    }
    format!("{{\"tunes\": [\n{}\n]}}\n", out.join(",\n"))
}

fn read_json(path: &std::path::Path) -> Result<Value, CliError> {
    let text = std::fs::read_to_string(path).map_err(|e| {
        let what = format!("reading {}: {e}", path.display());
        if e.kind() == std::io::ErrorKind::NotFound {
            CliError::NotFound(what)
        } else {
            CliError::Other(what)
        }
    })?;
    serde_json::from_str(&text)
        .map_err(|e| CliError::Usage(format!("{}: not JSON: {e}", path.display())))
}

/// The soundtracks a checkout's files make, and site/soundtracks.json as
/// they would write it.
pub fn arrange_checkout(repo: &std::path::Path) -> Result<(Vec<Arranged>, String), CliError> {
    let arrangements = read_json(&repo.join("designs/arrangements.json"))?;
    let playlists = read_json(&repo.join("designs/playlists.json"))?;
    let tunes = read_json(&repo.join("site/tunes.json"))?;
    let out = repo.join("site/soundtracks.json");
    let previous = if out.exists() {
        read_json(&out)?
    } else {
        json!({"tunes": []})
    };
    let list = |v: &Value| v["tunes"].as_array().cloned().unwrap_or_default();
    let arranged = arrange_all(&Sources {
        arrangements: &arrangements,
        playlists: &playlists,
        tunes: &list(&tunes),
        previous: &list(&previous),
    })?;
    let text = format_tunes(&arranged.iter().map(|a| a.tune.clone()).collect::<Vec<_>>());
    Ok((arranged, text))
}

/// The soundtracks the built-in files make, and site/soundtracks.json as
/// they would write it.
#[cfg(test)]
pub fn arrange_built_in() -> Result<(Vec<Arranged>, String), CliError> {
    let parse = |s: &str| -> Value { serde_json::from_str(s).expect("built-in JSON") };
    let arrangements = parse(include_str!("../../designs/arrangements.json"));
    let playlists = parse(include_str!("../../designs/playlists.json"));
    let arranged = arrange_all(&Sources {
        arrangements: &arrangements,
        playlists: &playlists,
        tunes: &super::design_tunes(),
        previous: &super::soundtracks(),
    })?;
    let text = format_tunes(&arranged.iter().map(|a| a.tune.clone()).collect::<Vec<_>>());
    Ok((arranged, text))
}

/// What `pixoo tune arrange` reports of a soundtrack.
pub fn summary(a: &Arranged) -> Value {
    let secs = |steps: usize| (steps as f64 * a.step * 10.0).round() / 10.0;
    json!({
        "id": a.id,
        "playlist": a.playlist,
        "title": a.tune["title"],
        "key": a.key,
        "bpm": number(a.bpm),
        "intro_seconds": secs(a.intro_steps),
        "loop_seconds": secs(a.loop_steps),
        "voices": a.tune["voices"].as_object().map_or(0, |v| v.len()),
        "gain": a.tune["gain"],
        "sections": a.sections.iter().map(|s| json!({
            "design": s.design,
            "tune": s.tune,
            "patterns": s.patterns,
            "transpose": s.transpose,
            "stretch": s.stretch.factor(),
            "speed": s.speed,
            "start_seconds": secs(s.start),
            "bridge_seconds": secs(s.bridge),
        })).collect::<Vec<_>>(),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_soundtracks_file_is_what_the_arrangements_make() {
        let (_, text) = arrange_built_in().unwrap();
        assert!(
            text == include_str!("../../site/soundtracks.json"),
            "site/soundtracks.json is not what designs/arrangements.json makes: run `make soundtracks`"
        );
    }

    #[test]
    fn each_soundtrack_holds_each_design_long_enough_and_loops_whole() {
        let (arranged, _) = arrange_built_in().unwrap();
        assert!(!arranged.is_empty());
        for a in &arranged {
            let song = super::super::chip::parse(&a.tune)
                .unwrap_or_else(|e| panic!("{}: {}", a.id, e.join("; ")));
            assert_eq!(song.looped.steps, a.loop_steps, "{}", a.id);
            assert_eq!(song.intro.steps, a.intro_steps, "{}", a.id);
            for (i, s) in a.sections.iter().enumerate() {
                let music = (s.bridge - s.start) as f64 * a.step;
                let next = a.sections.get(i + 1).map_or(a.loop_steps, |n| n.start);
                let on_screen = (next - s.start) as f64 * a.step;
                assert!(
                    music >= MIN_SECTION_SECONDS - 1e-9,
                    "{} {}: {music}",
                    a.id,
                    s.design
                );
                assert!(
                    (MIN_SECTION_SECONDS..=40.0).contains(&on_screen),
                    "{} {}: {on_screen}",
                    a.id,
                    s.design
                );
                assert!(next > s.bridge, "{} {}: no bridge", a.id, s.design);
            }
        }
    }

    #[test]
    fn a_soundtrack_keeps_its_gain_only_while_its_music_is_unchanged() {
        let parse = |s: &str| -> Value { serde_json::from_str(s).unwrap() };
        let arrangements = parse(include_str!("../../designs/arrangements.json"));
        let playlists = parse(include_str!("../../designs/playlists.json"));
        let mut previous = crate::sound::soundtracks();
        let gains: Vec<f64> = previous
            .iter()
            .map(|t| t["gain"].as_f64().unwrap())
            .collect();
        // A change to one soundtrack's music since its gain was measured.
        previous[1]["patterns"]
            .as_object_mut()
            .unwrap()
            .insert("stale".into(), json!({}));
        let arranged = arrange_all(&Sources {
            arrangements: &arrangements,
            playlists: &playlists,
            tunes: &crate::sound::design_tunes(),
            previous: &previous,
        })
        .unwrap();
        assert_eq!(arranged.len(), gains.len());
        for (i, (a, gain)) in arranged.iter().zip(&gains).enumerate() {
            if i == 1 {
                assert!(a.tune["gain"].is_null(), "{}: kept a stale gain", a.id);
            } else {
                assert_eq!(a.tune["gain"].as_f64(), Some(*gain), "{}", a.id);
            }
        }
        // Null keeps the gain's place, so check-tunes.cjs sets it in place.
        let keys: Vec<&String> = arranged[1].tune.as_object().unwrap().keys().collect();
        assert_eq!(keys[3], "gain");
        // With nothing to go on, every gain is left to measure.
        let fresh = arrange_all(&Sources {
            arrangements: &arrangements,
            playlists: &playlists,
            tunes: &crate::sound::design_tunes(),
            previous: &[],
        })
        .unwrap();
        assert!(fresh.iter().all(|a| a.tune["gain"].is_null()));
    }

    #[test]
    fn a_line_is_moved_and_stretched_note_by_note() {
        let up = rewrite("C4 . E4:maj | ~G4 -", 2, Stretch::Times(2), false, false);
        assert_eq!(up, "D4 . . . F#4:maj . ~A4 . - .");
        assert_eq!(
            rewrite("!Bb3 . C4 .", 1, Stretch::Times(1), false, true),
            "!B3 . Db4 ."
        );
        assert_eq!(
            rewrite("C4 . E4 . G4 . . .", 0, Stretch::Half, false, false),
            "C4 E4 G4 ."
        );
        assert_eq!(
            rewrite("k . s .", 3, Stretch::Times(1), true, false),
            "k . s ."
        );
        let long = ["C4"; 8].join(" ");
        assert_eq!(
            rewrite(&long, 0, Stretch::Times(4), false, false)
                .split(" | ")
                .count(),
            2
        );
    }

    #[test]
    fn a_tune_is_fitted_to_the_tempo_it_suits_best() {
        assert_eq!(fit_tempo(180.0, 90.0, false).0, Stretch::Times(2));
        assert_eq!(fit_tempo(180.0, 176.0, false).0, Stretch::Times(1));
        assert_eq!(fit_tempo(224.0, 54.0, false).0, Stretch::Times(4));
        assert_eq!(fit_tempo(90.0, 176.0, true).0, Stretch::Half);
        assert_eq!(fit_tempo(90.0, 176.0, false).0, Stretch::Times(1));
        // Two tunes an octave apart in tempo share one: 120 plays the slow
        // one two steps a step.
        assert_eq!(best_bpm(&[(60.0, false), (120.0, false)]), 120.0);
    }

    #[test]
    fn a_tune_moves_the_least_way_into_the_key() {
        let scale = json!({"voices": {"v": {"wave": "sine"}},
            "patterns": {"A": {"v": "C4 D4 E4 F4 G4 A4 B4 C5"}}, "order": ["A"]});
        let h = histogram(&scale);
        assert_eq!(best_shift(&h, 0), 0);
        assert_eq!(best_shift(&h, 2), 2);
        assert_eq!(best_shift(&h, 10), -2);
        // A minor's notes are C major's: it stays put.
        let minor = json!({"voices": {"v": {"wave": "sine"}},
            "patterns": {"A": {"v": "A3 B3 C4 D4 E4 F4 G4 A4"}}, "order": ["A"]});
        assert_eq!(best_shift(&histogram(&minor), 0), 0);
    }

    #[test]
    fn a_bridge_leads_into_the_root_of_the_next_section() {
        let (arranged, _) = arrange_built_in().unwrap();
        let a = &arranged[0];
        let order: Vec<&str> = a.tune["order"]
            .as_array()
            .unwrap()
            .iter()
            .filter_map(Value::as_str)
            .collect();
        let noise: BTreeSet<String> = a.tune["voices"]
            .as_object()
            .unwrap()
            .iter()
            .filter(|(_, v)| v["wave"] == "noise")
            .map(|(k, _)| k.clone())
            .collect();
        let mut checked = 0;
        for (i, name) in order.iter().enumerate() {
            let Some(shift) = name
                .strip_prefix("bridge.to")
                .map(|s| s.trim_start_matches('2'))
            else {
                continue;
            };
            let shift: i32 = shift.parse().unwrap();
            let next = order[(i + 1) % order.len()];
            let root = first_root(&a.tune["patterns"][next], &noise).unwrap();
            assert_eq!((shift).rem_euclid(12), root, "{name} into {next}");
            checked += 1;
        }
        assert_eq!(checked, a.sections.len());
    }

    #[test]
    fn a_bad_arrangement_says_what_is_wrong() {
        let tunes = super::super::design_tunes();
        let bridges = Map::new();
        let designs = vec!["hearth".to_string(), "winter".to_string()];
        let e = |spec: Value, designs: &[String]| {
            arrange("soundtrack-x", &spec, "x", designs, &tunes, &bridges, None)
                .unwrap_err()
                .to_string()
        };
        assert!(e(json!({"title": "X", "bridge": "none"}), &designs).contains("no bridge named"));
        assert!(
            e(json!({"title": "X", "bridge": "b", "tempo": 1}), &designs)
                .contains("unknown field `tempo`")
        );
        assert!(e(json!({"bridge": "b"}), &designs).contains("a title is needed"));
        let mut b = Map::new();
        b.insert("b".into(), json!({"voices": {}, "patterns": {}}));
        let r = arrange(
            "soundtrack-x",
            &json!({"title": "X", "bridge": "b"}),
            "x",
            &["hearth".to_string(), "no-such-design".to_string()],
            &tunes,
            &b,
            None,
        );
        assert!(r
            .unwrap_err()
            .to_string()
            .contains("no-such-design has no tune"));
    }

    #[test]
    fn the_file_is_laid_out_as_check_tunes_writes_it() {
        let t = json!({"id": "a", "title": "A", "bpm": 90,
            "voices": {"v": {"wave": "sine"}}, "patterns": {"P": {"v": "C4 ."}},
            "intro": [], "order": ["P"]});
        assert_eq!(
            format_tunes(&[t]),
            "{\"tunes\": [\n {\"id\": \"a\", \"title\": \"A\", \"bpm\": 90,\n  \"voices\": {\n   \"v\": {\"wave\":\"sine\"}\n  },\n  \"patterns\": {\n   \"P\": {\n    \"v\": \"C4 .\"\n   }\n  },\n  \"intro\": [], \"order\": [\"P\"]}\n]}\n"
        );
    }
}
