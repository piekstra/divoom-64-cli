//! The site's sound chip, `site/chip.js`, rendered offline. The same tune
//! notation and the same graph of voices, envelopes, drums and echo, with
//! each Web Audio node computed as Chromium computes it (band-limited
//! wavetables, AudioParam automation, the spec's biquads, equal-power
//! panning, a linear-interpolating delay), so a tune in a video sounds as it
//! does on the site. `site/dev/compare-chip.cjs` measures the two against
//! each other; a change to chip.js's sound is ported here.

use std::cell::RefCell;
use std::collections::HashMap;
use std::f64::consts::PI;
use std::rc::Rc;

use serde_json::Value;

use super::compressor::Compressor;

/// chip.js's MASTER_TRIM: the bus level before the volume control.
pub const MASTER_TRIM: f64 = 0.25;

const ENVS: &[(&str, [f64; 4])] = &[
    // attack s, decay s, sustain 0..1, release s
    ("pluck", [0.004, 0.18, 0.35, 0.08]),
    ("stab", [0.002, 0.07, 0.0, 0.03]),
    ("organ", [0.006, 0.02, 0.85, 0.06]),
    ("pad", [0.25, 0.4, 0.7, 0.5]),
    ("bell", [0.002, 0.6, 0.15, 0.6]),
    ("bass", [0.004, 0.12, 0.7, 0.05]),
    ("swell", [0.12, 0.2, 0.8, 0.3]),
];

const CHORDS: &[(&str, &[i32])] = &[
    ("maj", &[0, 4, 7]),
    ("min", &[0, 3, 7]),
    ("7", &[0, 4, 7, 10]),
    ("maj7", &[0, 4, 7, 11]),
    ("min7", &[0, 3, 7, 10]),
    ("sus2", &[0, 2, 7]),
    ("sus4", &[0, 5, 7]),
    ("dim", &[0, 3, 6]),
    ("aug", &[0, 4, 8]),
    ("5", &[0, 7]),
    ("oct", &[0, 12]),
    ("add9", &[0, 4, 7, 14]),
];

const WAVES: &[&str] = &[
    "pulse12", "pulse25", "pulse50", "square", "triangle", "saw", "sine", "noise",
];
const DRUMS: &str = "ksSoOhcCtTxb";

/// A soundtrack (site/TUNES.md) draws on many tunes' voices, but no more
/// than `MAX_PLAYING` have a line in any one pattern.
pub const MAX_VOICES: usize = 96;
pub const MAX_PLAYING: usize = 6;

/// A chord's notes, in semitones above its root.
pub fn chord_tones(name: &str) -> Option<&'static [i32]> {
    CHORDS.iter().find(|(n, _)| *n == name).map(|(_, t)| *t)
}

/// Frames in a Web Audio render quantum.
const QUANTUM: usize = 128;

/// The site's volume slider, 0..1, as a gain (chip.js `volumeToGain`).
pub fn volume_to_gain(v: f64) -> f64 {
    if v <= 0.0 {
        0.0
    } else {
        0.8 * v.powf(0.9)
    }
}

fn hz(midi: f64) -> f64 {
    440.0 * 2f64.powf((midi - 69.0) / 12.0)
}

// ---------------------------------------------------------------------------
// Parsing: a tune to a song, a list of note events per voice
// ---------------------------------------------------------------------------

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Wave {
    Pulse12,
    Pulse25,
    /// `pulse50` and `square`.
    Pulse50,
    Triangle,
    Saw,
    Sine,
    Noise,
}

#[derive(Debug, Clone)]
pub struct Voice {
    pub name: String,
    pub wave: Wave,
    pub env: [f64; 4],
    pub vol: f64,
    pub vibrato: f64,
    pub echo: f64,
    pub pan: f64,
    pub arp: f64,
    /// How much its off-beat sixteenths are delayed, and how many steps
    /// make one of its sixteenths (a soundtrack plays a slow tune's notes
    /// two or four steps apart).
    pub swing: f64,
    pub grid: usize,
}

#[derive(Debug, Clone, PartialEq)]
pub enum Hit {
    Note {
        midi: i32,
        glide: bool,
        chord: Option<&'static [i32]>,
        acc: f64,
    },
    Drum {
        drum: char,
        acc: f64,
    },
}

#[derive(Debug, Clone, PartialEq)]
pub struct Event {
    /// Steps from the start of the part.
    pub step: usize,
    /// Steps until the voice's next event or release.
    pub len: usize,
    pub hit: Hit,
}

/// The intro or the loop: patterns laid end to end.
#[derive(Debug, Clone, Default)]
pub struct Part {
    pub steps: usize,
    /// Each pattern's length in steps, in order.
    pub patterns: Vec<usize>,
    /// Per voice, in the song's voice order.
    pub events: Vec<Vec<Event>>,
}

#[derive(Debug, Clone)]
pub struct Song {
    pub id: String,
    pub title: String,
    pub bpm: f64,
    /// Seconds per step (a sixteenth note).
    pub step: f64,
    pub gain: f64,
    pub voices: Vec<Voice>,
    pub intro: Part,
    pub looped: Part,
}

impl Song {
    pub fn intro_seconds(&self) -> f64 {
        self.intro.steps as f64 * self.step
    }
    pub fn loop_seconds(&self) -> f64 {
        self.looped.steps as f64 * self.step
    }

    /// Places the music can stop, up to `until` seconds: the end of each
    /// pattern, of each two bars in it, and of each bar, as (seconds, rank)
    /// with rank 0 for a pattern's end, 1 for two bars, 2 for a bar.
    pub fn boundaries(&self, until: f64) -> Vec<(f64, u8)> {
        let mut out = Vec::new();
        let mut walk = |part: &Part, origin_steps: f64| -> bool {
            let mut at = 0usize;
            for &len in &part.patterns {
                for s in (16..=len).step_by(16) {
                    let rank = if s == len {
                        0
                    } else if s % 32 == 0 {
                        1
                    } else {
                        2
                    };
                    let t = (origin_steps + (at + s) as f64) * self.step;
                    if t > until {
                        return false;
                    }
                    out.push((t, rank));
                }
                if len % 16 != 0 {
                    let t = (origin_steps + (at + len) as f64) * self.step;
                    if t > until {
                        return false;
                    }
                    out.push((t, 0));
                }
                at += len;
            }
            true
        };
        if !walk(&self.intro, 0.0) || self.looped.steps == 0 {
            return out;
        }
        let mut n = 0;
        while walk(
            &self.looped,
            self.intro.steps as f64 + (n * self.looped.steps) as f64,
        ) {
            n += 1;
        }
        out
    }
}

enum Tok {
    Hold,
    Off,
    Hit(Hit),
}

fn accent(c: Option<char>) -> f64 {
    match c {
        Some('!') => 1.35,
        Some('?') => 0.45,
        _ => 1.0,
    }
}

/// `[!?]?[ksoOhcCtTxbS]`
fn drum_token(t: &str) -> Option<Hit> {
    let mut cs = t.chars();
    let first = cs.next()?;
    let (acc, d) = if first == '!' || first == '?' {
        (Some(first), cs.next()?)
    } else {
        (None, first)
    };
    if cs.next().is_some() || !DRUMS.contains(d) {
        return None;
    }
    Some(Hit::Drum {
        drum: d,
        acc: accent(acc),
    })
}

/// `[!?]?~?[A-G][#b]?-?[0-8](:[a-z0-9]+)?`, as chip.js's NOTE_RE: the
/// note, and the chord's name when it has one.
pub fn note_token(t: &str) -> Option<(Option<char>, bool, i32, Option<&str>)> {
    let b = t.as_bytes();
    let mut i = 0;
    let acc = match b.first() {
        Some(b'!') | Some(b'?') => {
            i += 1;
            Some(b[0] as char)
        }
        _ => None,
    };
    let glide = b.get(i) == Some(&b'~');
    if glide {
        i += 1;
    }
    let letter = match b.get(i)? {
        b'C' => 0,
        b'D' => 2,
        b'E' => 4,
        b'F' => 5,
        b'G' => 7,
        b'A' => 9,
        b'B' => 11,
        _ => return None,
    };
    i += 1;
    let shift = match b.get(i) {
        Some(b'#') => {
            i += 1;
            1
        }
        Some(b'b') => {
            i += 1;
            -1
        }
        _ => 0,
    };
    let neg = b.get(i) == Some(&b'-');
    if neg {
        i += 1;
    }
    let d = *b.get(i)?;
    if !(b'0'..=b'8').contains(&d) {
        return None;
    }
    i += 1;
    let octave = if neg {
        -((d - b'0') as i32)
    } else {
        (d - b'0') as i32
    };
    let chord = match b.get(i) {
        None => None,
        Some(b':') => {
            let name = &t[i + 1..];
            if name.is_empty()
                || !name
                    .bytes()
                    .all(|c| c.is_ascii_lowercase() || c.is_ascii_digit())
            {
                return None;
            }
            Some(name)
        }
        Some(_) => return None,
    };
    Some((acc, glide, 12 * (octave + 1) + letter + shift, chord))
}

fn num(v: &Value, default: f64) -> Option<f64> {
    if v.is_null() {
        Some(default)
    } else {
        v.as_f64()
    }
}

/// A tune (site/TUNES.md) as a song, or every reason it is not one, with
/// chip.js's messages.
pub fn parse(tune: &Value) -> Result<Song, Vec<String>> {
    let id = tune["id"].as_str().unwrap_or("");
    let errors: RefCell<Vec<String>> = RefCell::new(Vec::new());
    let prefix = if id.is_empty() {
        String::new()
    } else {
        format!("{id}: ")
    };
    let err = |m: String| errors.borrow_mut().push(format!("{prefix}{m}"));
    if !tune.is_object() {
        return Err(vec!["a tune is an object".into()]);
    }
    let id_ok = !id.is_empty()
        && id
            .bytes()
            .all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == b'-');
    if !id_ok {
        err("id must be lowercase letters, digits and dashes".into());
    }
    let title = tune["title"].as_str().unwrap_or("");
    if title.trim().is_empty() {
        err("a title is needed".into());
    }
    let bpm = tune["bpm"].as_f64().unwrap_or(f64::NAN);
    if !(50.0..=240.0).contains(&bpm) {
        err("bpm must be 50-240".into());
    }
    let swing = num(&tune["swing"], 0.0).unwrap_or(f64::NAN);
    if !(0.0..=0.5).contains(&swing) {
        err("swing must be 0-0.5".into());
    }
    let gain = num(&tune["gain"], 1.0).unwrap_or(f64::NAN);
    if !(gain > 0.0 && gain <= 4.0) {
        err("gain must be above 0 and at most 4".into());
    }

    let empty = serde_json::Map::new();
    let voices_in = tune["voices"].as_object().unwrap_or(&empty);
    if voices_in.is_empty() || voices_in.len() > MAX_VOICES {
        err(format!("a tune has 1-{MAX_VOICES} voices"));
    }
    let mut voices = Vec::new();
    for (name, v) in voices_in {
        let wave_name = v["wave"].as_str().unwrap_or("");
        let wave = match wave_name {
            "pulse12" => Some(Wave::Pulse12),
            "pulse25" => Some(Wave::Pulse25),
            "pulse50" | "square" => Some(Wave::Pulse50),
            "triangle" => Some(Wave::Triangle),
            "saw" => Some(Wave::Saw),
            "sine" => Some(Wave::Sine),
            "noise" => Some(Wave::Noise),
            _ => None,
        };
        if wave.is_none() {
            err(format!(
                "voice {name}: wave must be one of {}",
                WAVES.join(", ")
            ));
        }
        let env = if wave == Some(Wave::Noise) {
            Some(ENVS[1].1)
        } else {
            match &v["env"] {
                Value::Null => Some(ENVS[0].1),
                Value::String(s) => ENVS.iter().find(|(n, _)| n == s).map(|(_, e)| *e),
                Value::Array(a) if a.len() == 4 => {
                    let xs: Vec<f64> = a.iter().filter_map(|x| x.as_f64()).collect();
                    (xs.len() == 4 && xs.iter().all(|x| *x >= 0.0))
                        .then(|| [xs[0], xs[1], xs[2], xs[3]])
                }
                _ => None,
            }
        };
        if env.is_none() {
            let names: Vec<&str> = ENVS.iter().map(|(n, _)| *n).collect();
            err(format!(
                "voice {name}: env must be {} or [attack, decay, sustain, release]",
                names.join(", ")
            ));
        }
        let field = |key: &str, default: f64, lo: f64, hi: f64| -> Option<f64> {
            num(&v[key], default).filter(|x| (lo..=hi).contains(x))
        };
        let vol = field("vol", 0.5, 0.0, 1.0);
        if vol.is_none() {
            err(format!("voice {name}: vol must be 0-1"));
        }
        let vibrato = field("vibrato", 0.0, 0.0, 1.0);
        if vibrato.is_none() {
            err(format!("voice {name}: vibrato must be 0-1 (semitones)"));
        }
        let echo = field("echo", 0.0, 0.0, 0.6);
        if echo.is_none() {
            err(format!("voice {name}: echo must be 0-0.6"));
        }
        let pan = field("pan", 0.0, -1.0, 1.0);
        if pan.is_none() {
            err(format!("voice {name}: pan must be -1 to 1"));
        }
        let arp = field("arp", 24.0, 4.0, 60.0);
        if arp.is_none() {
            err(format!("voice {name}: arp must be 4-60 notes a second"));
        }
        let vswing = field("swing", swing, 0.0, 0.5);
        if vswing.is_none() {
            err(format!("voice {name}: swing must be 0-0.5"));
        }
        let grid = match &v["grid"] {
            Value::Null => Some(1),
            g => g
                .as_f64()
                .and_then(|g| [1, 2, 4].into_iter().find(|n| *n as f64 == g)),
        };
        if grid.is_none() {
            err(format!("voice {name}: grid must be 1, 2 or 4"));
        }
        voices.push(Voice {
            name: name.clone(),
            wave: wave.unwrap_or(Wave::Pulse50),
            env: env.unwrap_or(ENVS[0].1),
            vol: vol.unwrap_or(0.5),
            vibrato: vibrato.unwrap_or(0.0),
            echo: echo.unwrap_or(0.0),
            pan: pan.unwrap_or(0.0),
            arp: arp.unwrap_or(24.0),
            swing: vswing.unwrap_or(0.0),
            grid: grid.unwrap_or(1),
        });
    }

    let names_of = |v: &Value| -> Option<Vec<String>> {
        v.as_array().map(|a| {
            a.iter()
                .map(|x| x.as_str().unwrap_or("").to_string())
                .collect()
        })
    };
    let intro = if tune["intro"].is_null() {
        Some(Vec::new())
    } else {
        names_of(&tune["intro"])
    };
    let order = names_of(&tune["order"]).filter(|o| !o.is_empty());
    if intro.is_none() {
        err("intro is a list of pattern names".into());
    }
    if order.is_none() {
        err("order is a list of at least one pattern name".into());
    }
    if !errors.borrow().is_empty() {
        return Err(errors.take());
    }
    let (intro, order) = (intro.unwrap_or_default(), order.unwrap_or_default());

    // Each pattern: voice -> tokens, every voice the same length.
    struct Pattern {
        len: usize,
        lines: HashMap<usize, Vec<Tok>>,
    }
    let mut parsed: HashMap<String, Pattern> = HashMap::new();
    for (pname, p) in tune["patterns"].as_object().unwrap_or(&empty) {
        let mut len: Option<usize> = None;
        let mut lines = HashMap::new();
        for (vname, line) in p.as_object().unwrap_or(&empty) {
            let Some(vi) = voices.iter().position(|v| &v.name == vname) else {
                err(format!("pattern {pname}: no voice named {vname}"));
                continue;
            };
            let Some(text) = line.as_str() else {
                err(format!("pattern {pname}.{vname} must be a string"));
                continue;
            };
            let toks: Vec<&str> = text.split_whitespace().filter(|t| *t != "|").collect();
            match len {
                None => len = Some(toks.len()),
                Some(l) if l != toks.len() => err(format!(
                    "pattern {pname}.{vname} has {} steps, not {l}",
                    toks.len()
                )),
                _ => {}
            }
            let noise = voices[vi].wave == Wave::Noise;
            let line: Vec<Tok> = toks
                .iter()
                .map(|t| match *t {
                    "." => Tok::Hold,
                    "-" => Tok::Off,
                    t if noise => match drum_token(t) {
                        Some(h) => Tok::Hit(h),
                        None => {
                            err(format!(
                                "pattern {pname}.{vname}: `{t}` is not a drum ({DRUMS})"
                            ));
                            Tok::Hold
                        }
                    },
                    t => match note_token(t) {
                        None => {
                            err(format!("pattern {pname}.{vname}: `{t}` is not a note"));
                            Tok::Hold
                        }
                        Some((acc, glide, midi, chord)) => {
                            if !(24..=108).contains(&midi) {
                                err(format!(
                                    "pattern {pname}.{vname}: `{t}` is out of range (C1-C8)"
                                ));
                            }
                            let tones = chord.map(|c| CHORDS.iter().find(|(n, _)| *n == c));
                            if let Some(None) = tones {
                                err(format!(
                                    "pattern {pname}.{vname}: unknown chord `{}`",
                                    chord.unwrap_or("")
                                ));
                            }
                            Tok::Hit(Hit::Note {
                                midi,
                                glide,
                                chord: tones.flatten().map(|(_, t)| *t),
                                acc: accent(acc),
                            })
                        }
                    },
                })
                .collect();
            lines.insert(vi, line);
        }
        let len = len.unwrap_or(0);
        if len == 0 {
            err(format!("pattern {pname} has no steps"));
        }
        if lines.len() > MAX_PLAYING {
            err(format!(
                "pattern {pname} has lines for {} voices; at most {MAX_PLAYING} play at once",
                lines.len()
            ));
        }
        parsed.insert(pname.clone(), Pattern { len, lines });
    }
    for n in intro.iter().chain(order.iter()) {
        if !parsed.contains_key(n) {
            err(format!("no pattern named {n}"));
        }
    }
    if !errors.borrow().is_empty() {
        return Err(errors.take());
    }

    // Lay the patterns end to end; each note learns how long it lasts.
    let lay = |names: &[String]| -> Part {
        let mut steps = 0usize;
        let mut raw: Vec<Vec<(usize, Option<Hit>)>> = vec![Vec::new(); voices.len()];
        let mut patterns = Vec::new();
        for pname in names {
            let p = &parsed[pname];
            for (vi, events) in raw.iter_mut().enumerate() {
                let line = p.lines.get(&vi);
                for i in 0..p.len {
                    let tok = match line {
                        Some(l) => match &l[i] {
                            Tok::Hold => continue,
                            Tok::Off => None,
                            Tok::Hit(h) => Some(h.clone()),
                        },
                        None if i == 0 => None,
                        None => continue,
                    };
                    events.push((steps + i, tok));
                }
            }
            patterns.push(p.len);
            steps += p.len;
        }
        let events = raw
            .into_iter()
            .map(|list| {
                let nexts: Vec<usize> = list
                    .iter()
                    .skip(1)
                    .map(|(s, _)| *s)
                    .chain(std::iter::once(steps))
                    .collect();
                list.into_iter()
                    .zip(nexts)
                    .filter_map(|((step, hit), next)| {
                        hit.map(|hit| Event {
                            step,
                            len: next - step,
                            hit,
                        })
                    })
                    .collect()
            })
            .collect();
        Part {
            steps,
            patterns,
            events,
        }
    };

    Ok(Song {
        id: id.to_string(),
        title: title.to_string(),
        bpm,
        step: 60.0 / bpm / 4.0,
        gain,
        intro: lay(&intro),
        looped: lay(&order),
        voices,
    })
}

// ---------------------------------------------------------------------------
// Web Audio, as Chromium computes it
// ---------------------------------------------------------------------------

/// An AudioParam's automation: setValueAtTime, linearRampToValueAtTime,
/// exponentialRampToValueAtTime and setTargetAtTime, in the order added.
#[derive(Clone, Copy, Debug)]
enum Kind {
    Set,
    Linear,
    Exponential,
    Target(f64),
}

#[derive(Clone, Copy, Debug)]
struct Ev {
    t: f64,
    /// The first frame it applies to: Chromium's ceil(t * sample rate).
    frame: u64,
    v: f64,
    kind: Kind,
    /// The value when the event begins: where a setTarget starts from.
    from: f64,
}

#[derive(Clone, Debug)]
struct Param {
    default: f64,
    sr: f64,
    evs: Vec<Ev>,
    /// The last event at or before the frame last asked for.
    at: usize,
}

impl Param {
    fn new(default: f64, sr: f64) -> Self {
        Param {
            default,
            sr,
            evs: Vec::new(),
            at: 0,
        }
    }
    fn push(&mut self, t: f64, v: f64, kind: Kind) -> &mut Self {
        // Events come in time order; one at the same time goes after.
        let i = self.evs.partition_point(|e| e.t <= t);
        let frame = event_frame(t, self.sr, i == 0);
        // A setTarget starts from the value of the frame before it takes
        // effect, the last one Chromium computed.
        let before = &self.evs[..i];
        let from = match frame.checked_sub(1) {
            Some(f) => {
                let last = before.iter().rposition(|e| e.frame <= f);
                self.value_in(before, last, f as f64 / self.sr)
            }
            None => self.default,
        };
        self.evs.insert(
            i,
            Ev {
                t,
                frame,
                v,
                kind,
                from,
            },
        );
        self
    }
    fn set(&mut self, v: f64, t: f64) -> &mut Self {
        self.push(t, v, Kind::Set)
    }
    fn linear(&mut self, v: f64, t: f64) -> &mut Self {
        self.push(t, v, Kind::Linear)
    }
    fn exponential(&mut self, v: f64, t: f64) -> &mut Self {
        self.push(t, v, Kind::Exponential)
    }
    fn target(&mut self, v: f64, t: f64, tau: f64) -> &mut Self {
        self.push(t, v, Kind::Target(tau))
    }

    /// The value at `t` given `evs`, `last` being the last event in force.
    fn value_in(&self, evs: &[Ev], last: Option<usize>, t: f64) -> f64 {
        let Some(i) = last else {
            return self.default;
        };
        let e = evs[i];
        if let Some(n) = evs.get(i + 1) {
            let (v0, t0) = (e.v, e.t);
            let x = if n.t > t0 { (t - t0) / (n.t - t0) } else { 1.0 };
            match n.kind {
                Kind::Linear => return v0 + (n.v - v0) * x,
                Kind::Exponential if v0 != 0.0 && v0 * n.v > 0.0 => return v0 * (n.v / v0).powf(x),
                _ => {}
            }
        }
        match e.kind {
            Kind::Target(tau) => e.v + (e.from - e.v) * (-(t - e.t) / tau).exp(),
            _ => e.v,
        }
    }

    /// The value at frame `n`, for frames that only go forward. An event
    /// takes effect from its own frame on, as Chromium decides it: in
    /// frames, not seconds, which differ when n / rate rounds onto the
    /// event's time.
    fn at(&mut self, n: usize) -> f64 {
        let n = n as u64;
        if self.evs.is_empty() || n < self.evs[0].frame {
            return self.default;
        }
        while self.at + 1 < self.evs.len() && self.evs[self.at + 1].frame <= n {
            self.at += 1;
        }
        self.value_in(&self.evs, Some(self.at), n as f64 / self.sr)
    }
}

/// The frame an AudioParam event takes effect on, as Chromium's timeline
/// decides it one render quantum at a time: ceil(t * rate), except that
/// at the start of the quantum that frame falls in, the first event already
/// applies when t <= start / rate, and a later one when t < start / rate,
/// compared in seconds. The two differ when the times round differently.
fn event_frame(t: f64, sr: f64, first: bool) -> u64 {
    let c = (t * sr).ceil().max(0.0) as u64;
    let Some(last_before) = c.checked_sub(1) else {
        return 0;
    };
    let q = last_before / QUANTUM as u64 * QUANTUM as u64;
    let at_q = q as f64 / sr;
    let early = if first { t <= at_q } else { t < at_q };
    if early {
        q
    } else {
        c
    }
}

/// A PeriodicWave's band-limited tables, as Chromium builds them: a table
/// per third of an octave, each with the partials that stay under Nyquist,
/// all scaled so the fullest one peaks at 1.
struct Tables {
    size: usize,
    lowest: f64,
    ranges: Vec<Rc<Vec<f32>>>,
}

#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug)]
enum Shape {
    /// chip.js's own PeriodicWaves, 64 coefficients.
    Pulse(u8),
    Saw,
    /// The OscillatorNode types.
    Triangle,
    Square,
    Sine,
}

fn wave_size(sr: f64) -> usize {
    if sr <= 24000.0 {
        2048
    } else if sr <= 88200.0 {
        4096
    } else {
        16384
    }
}

/// A wave's (cos, sin) coefficient for each harmonic.
type Coefficients = Box<dyn Fn(usize) -> (f64, f64)>;

impl Tables {
    fn build(shape: Shape, sr: f64) -> Tables {
        let size = wave_size(sr);
        let half = size / 2;
        // (cos, sin) coefficients by harmonic.
        let (components, coef): (usize, Coefficients) = match shape {
            Shape::Pulse(eighths) => {
                let duty = eighths as f64 / 8.0;
                (
                    64,
                    Box::new(move |k| {
                        let k = k as f64;
                        ((2.0 / (k * PI)) * (k * PI * duty).sin(), 0.0)
                    }),
                )
            }
            Shape::Saw => (64, Box::new(|k| (0.0, 1.0 / k as f64))),
            Shape::Sine => (half, Box::new(|k| (0.0, if k == 1 { 1.0 } else { 0.0 }))),
            Shape::Square => (
                half,
                Box::new(|k| {
                    let b = if k & 1 == 1 {
                        4.0 / (k as f64 * PI)
                    } else {
                        0.0
                    };
                    (0.0, b)
                }),
            ),
            Shape::Triangle => (
                half,
                Box::new(|k| {
                    if k & 1 == 0 {
                        return (0.0, 0.0);
                    }
                    let sign = if ((k - 1) >> 1) & 1 == 1 { -1.0 } else { 1.0 };
                    (0.0, 8.0 / (PI * PI) / (k * k) as f64 * sign)
                }),
            ),
        };
        let coefs: Vec<(f64, f64)> = (0..components)
            .map(|k| if k == 0 { (0.0, 0.0) } else { coef(k) })
            .collect();
        let sin: Vec<f64> = (0..size)
            .map(|j| (2.0 * PI * j as f64 / size as f64).sin())
            .collect();
        let count = (3.0 * (size as f64).log2()).round() as usize;
        let mut by_partials: HashMap<usize, Rc<Vec<f32>>> = HashMap::new();
        let mut scale = 1.0;
        let mut ranges = Vec::with_capacity(count);
        for r in 0..count {
            let partials = ((2f64).powf(-(r as f64) * 400.0 / 1200.0) * half as f64) as usize;
            let top = components.min(partials + 1);
            if let Some(t) = by_partials.get(&top) {
                ranges.push(t.clone());
                continue;
            }
            let mut table = vec![0f64; size];
            for (k, &(a, b)) in coefs.iter().enumerate().take(top).skip(1) {
                if a == 0.0 && b == 0.0 {
                    continue;
                }
                for (j, x) in table.iter_mut().enumerate() {
                    let idx = (k * j) % size;
                    let s = sin[idx];
                    let c = sin[(idx + size / 4) % size];
                    *x += a * c + b * s;
                }
            }
            if r == 0 {
                let peak = table.iter().fold(0f64, |m, x| m.max(x.abs()));
                if peak > 0.0 {
                    scale = 1.0 / peak;
                }
            }
            let t = Rc::new(table.iter().map(|x| (x * scale) as f32).collect());
            by_partials.insert(top, Rc::clone(&t));
            ranges.push(t);
        }
        Tables {
            size,
            lowest: sr / size as f64,
            ranges,
        }
    }

    /// The two tables a fundamental reads and how far between them.
    fn pick(&self, f: f64) -> (usize, usize, f64) {
        let ratio = if f > 0.0 { f / self.lowest } else { 0.5 };
        let cents = ratio.log2() * 1200.0;
        let last = (self.ranges.len() - 1) as f64;
        let range = (1.0 + cents / 400.0).clamp(0.0, last);
        let r1 = range as usize;
        let r2 = (r1 + 1).min(self.ranges.len() - 1);
        (r1, r2, range - r1 as f64)
    }

    fn sample(&self, phase: f64, pick: (usize, usize, f64)) -> f64 {
        let (r1, r2, between) = pick;
        let x = phase * self.size as f64;
        let i0 = (x as usize) % self.size;
        let i1 = (i0 + 1) % self.size;
        let frac = x - x.floor();
        let read = |t: &[f32]| t[i0] as f64 * (1.0 - frac) + t[i1] as f64 * frac;
        let higher = read(&self.ranges[r1]);
        if r1 == r2 || between == 0.0 {
            return higher;
        }
        (1.0 - between) * higher + between * read(&self.ranges[r2])
    }
}

/// A BiquadFilterNode with the Web Audio spec's formulas: Q in dB for
/// lowpass and highpass, linear for bandpass.
#[derive(Clone, Copy)]
enum Filter {
    Lowpass,
    Highpass,
    Bandpass,
}

#[derive(Clone)]
struct Biquad {
    b0: f64,
    b1: f64,
    b2: f64,
    a1: f64,
    a2: f64,
    x1: f64,
    x2: f64,
    y1: f64,
    y2: f64,
}

impl Biquad {
    fn new(kind: Filter, freq: f64, q: f64, sr: f64) -> Biquad {
        let nyquist = sr / 2.0;
        let w0 = PI * (freq / nyquist).clamp(0.0, 1.0);
        let (sin, cos) = (w0.sin(), w0.cos());
        let (b0, b1, b2, a0, a1, a2) = match kind {
            Filter::Lowpass => {
                let alpha = sin / (2.0 * 10f64.powf(q / 20.0));
                let beta = (1.0 - cos) / 2.0;
                (beta, 2.0 * beta, beta, 1.0 + alpha, -2.0 * cos, 1.0 - alpha)
            }
            Filter::Highpass => {
                let alpha = sin / (2.0 * 10f64.powf(q / 20.0));
                let beta = (1.0 + cos) / 2.0;
                (
                    beta,
                    -2.0 * beta,
                    beta,
                    1.0 + alpha,
                    -2.0 * cos,
                    1.0 - alpha,
                )
            }
            Filter::Bandpass => {
                let alpha = sin / (2.0 * q);
                (alpha, 0.0, -alpha, 1.0 + alpha, -2.0 * cos, 1.0 - alpha)
            }
        };
        Biquad {
            b0: b0 / a0,
            b1: b1 / a0,
            b2: b2 / a0,
            a1: a1 / a0,
            a2: a2 / a0,
            x1: 0.0,
            x2: 0.0,
            y1: 0.0,
            y2: 0.0,
        }
    }

    fn run(&mut self, x: f64) -> f64 {
        let y = self.b0 * x + self.b1 * self.x1 + self.b2 * self.x2
            - self.a1 * self.y1
            - self.a2 * self.y2;
        self.x2 = self.x1;
        self.x1 = x;
        self.y2 = self.y1;
        self.y1 = y;
        y
    }
}

/// A small deterministic generator for where each drum reads the noise.
struct Lcg(u64);

impl Lcg {
    fn next(&mut self) -> f64 {
        self.0 = self
            .0
            .wrapping_mul(0x5851_F42D_4C95_7F2D)
            .wrapping_add(0x1405_7B7E_F767_814F);
        (self.0 >> 11) as f64 / (1u64 << 53) as f64
    }
}

// ---------------------------------------------------------------------------
// Rendering
// ---------------------------------------------------------------------------

/// What to render and how.
#[derive(Debug, Clone)]
pub struct RenderOpts {
    pub sample_rate: u32,
    /// No note starts at or after this many seconds, and none sounds past
    /// it: they release there.
    pub music_end: f64,
    /// Seconds of audio in all.
    pub total: f64,
    /// The site's volume slider, 0..1.
    pub volume: f64,
    /// Fade the last this many seconds to silence.
    pub fade_out: f64,
    /// Where each drum hit starts reading the noise, in seconds; None for
    /// chip.js's random start in the first half second (seeded here, so a
    /// render is repeatable).
    pub noise_offset: Option<f64>,
    /// The audio clock's time when the song starts, as the page's
    /// `ctx.currentTime` would be: each note lands where Chromium puts it
    /// for that start, rounding included. 0 for a start on a render
    /// quantum's first frame.
    pub start_at: f64,
}

/// Interleaved stereo.
pub struct Audio {
    pub sample_rate: u32,
    pub left: Vec<f32>,
    pub right: Vec<f32>,
}

/// One note or drum hit, placed.
struct Placed<'a> {
    voice: usize,
    hit: &'a Hit,
    at: f64,
    dur: f64,
    /// When the music stops before the note would end: it releases here.
    cut: Option<f64>,
}

/// The notes that start before `until`, in chip.js's order (intro, then
/// each pass of the loop; voice by voice), none lasting past `until`.
fn schedule(song: &Song, start: f64, until: f64) -> Vec<Placed<'_>> {
    let mut out = Vec::new();
    let intro_end = start + song.intro_seconds();
    let until = start + until;
    lay_part(song, &song.intro, start, until, &mut out);
    if song.looped.steps > 0 {
        let mut n = 0usize;
        loop {
            let origin = intro_end + n as f64 * song.loop_seconds();
            if origin >= until {
                break;
            }
            lay_part(song, &song.looped, origin, until, &mut out);
            n += 1;
        }
    }
    out
}

fn lay_part<'a>(
    song: &'a Song,
    part: &'a Part,
    origin: f64,
    until: f64,
    out: &mut Vec<Placed<'a>>,
) {
    for (vi, events) in part.events.iter().enumerate() {
        let v = &song.voices[vi];
        for e in events {
            // Swing delays the off-beat sixteenths, a voice's `grid` steps each.
            let swing = if e.step % v.grid == 0 && (e.step / v.grid) % 2 == 1 {
                v.swing * v.grid as f64 * song.step
            } else {
                0.0
            };
            let rel = e.step as f64 * song.step + swing;
            if rel >= until - origin {
                continue;
            }
            let at = origin + rel;
            let dur = (e.len as f64 * song.step - swing * 0.5).max(0.03);
            let cut = (at + dur > until).then_some(until);
            out.push(Placed {
                voice: vi,
                hit: &e.hit,
                at,
                dur,
                cut,
            });
        }
    }
}

struct Engine {
    sr: f64,
    tables: HashMap<Shape, Tables>,
    noise: Vec<f32>,
    rng: Lcg,
    noise_offset: Option<f64>,
}

/// Samples of one sound, from frame `start` on.
struct Sound {
    start: usize,
    data: Vec<f64>,
}

impl Sound {
    fn new(start: usize, frames: usize) -> Sound {
        Sound {
            start,
            data: vec![0.0; frames],
        }
    }
    fn add(&mut self, frame: usize, x: f64) {
        if frame >= self.start {
            if let Some(d) = self.data.get_mut(frame - self.start) {
                *d += x;
            }
        }
    }
}

impl Engine {
    fn new(sr: f64, noise_offset: Option<f64>, seed: u64) -> Engine {
        // 1-bit noise from a 15-bit shift register, held for a few samples.
        let len = sr.floor() as usize;
        let hold = ((sr / 22000.0).round() as usize).max(1);
        let mut reg: u32 = 1;
        let mut v = 0f32;
        let noise = (0..len)
            .map(|i| {
                if i % hold == 0 {
                    let bit = (reg ^ (reg >> 1)) & 1;
                    reg = (reg >> 1) | (bit << 14);
                    v = if reg & 1 == 1 { 0.8 } else { -0.8 };
                }
                v
            })
            .collect();
        Engine {
            sr,
            tables: HashMap::new(),
            noise,
            rng: Lcg(seed),
            noise_offset,
        }
    }

    /// The frame an oscillator starts or stops on: ceil(t * rate).
    fn frame(&self, t: f64) -> usize {
        (t * self.sr).ceil().max(0.0) as usize
    }

    /// The frame an AudioBufferSourceNode starts or stops on. Chromium
    /// rounds its time to 1/1024 of a frame first, then up to a whole
    /// frame, so it can start a frame before an oscillator given the same
    /// time, and before its gain's first event.
    fn buffer_frame(&self, t: f64) -> usize {
        ((t * self.sr * 1024.0).round() / 1024.0).ceil().max(0.0) as usize
    }

    fn tables(&mut self, shape: Shape) -> &Tables {
        let sr = self.sr;
        self.tables
            .entry(shape)
            .or_insert_with(|| Tables::build(shape, sr))
    }

    /// An OscillatorNode from `start` to `stop` through a GainNode, added
    /// into `out`. `vibrato`: an LFO at 5.5 Hz from `start`, scaled by its
    /// own automated depth, added to the frequency.
    ///
    /// Chromium starts an oscillator whose frequency is set at its start at
    /// phase 0 on the first whole frame, and in the render quantum it
    /// starts in, it reads its frequency from
    /// the quantum's first frame on rather than from its own: frames before
    /// the frequency's first event read the default 440 Hz. So a note starting
    /// `m` frames into a quantum plays its first min(m, 128 - m) frames at
    /// 440 Hz and the rest of that quantum `m` frames late. The CLI renders
    /// with the song's start on a quantum boundary.
    #[allow(clippy::too_many_arguments)]
    fn oscillator(
        &mut self,
        shape: Shape,
        freq: &mut Param,
        mut vibrato: Option<&mut Param>,
        gain: &mut Param,
        start: f64,
        stop: f64,
        out: &mut Sound,
    ) {
        let sr = self.sr;
        let (n0, n1) = (self.frame(start), self.frame(stop));
        let tables = self.tables(shape);
        let m = n0 % QUANTUM;
        let misread_until = if m == 0 { n0 } else { n0 - m + QUANTUM };
        let mut phase = 0.0f64;
        let mut last_f = f64::NAN;
        let mut pick = (0, 0, 0.0);
        for n in n0..n1 {
            let read = if n < misread_until { n - m } else { n };
            // Before the oscillator's first frame its LFO has not started;
            // the frequency is whatever its automation says by then.
            let mut f = freq.at(read);
            if let Some(depth) = vibrato.as_deref_mut().filter(|_| read >= n0) {
                // The LFO's frequency is fixed, so Chromium starts it between
                // frames, at its exact start time.
                let lfo = (2.0 * PI * 5.5 * (read as f64 / sr - start)).sin();
                f += lfo * depth.at(read);
            }
            if f != last_f {
                pick = tables.pick(f);
                last_f = f;
            }
            let x = tables.sample(phase, pick) * gain.at(n);
            out.add(n, x);
            phase = (phase + f / sr).rem_euclid(1.0);
        }
    }

    /// chip.js `note`: a voice's pitched note. `cut`: release it there
    /// instead, when the music stops first; everything else about the note
    /// (its vibrato, its slide) is as for its whole length.
    #[allow(clippy::too_many_arguments)]
    fn note(
        &mut self,
        song: &Song,
        v: &Voice,
        hit: &Hit,
        t: f64,
        dur: f64,
        cut: Option<f64>,
        prev: &mut Option<f64>,
    ) -> Sound {
        let Hit::Note {
            midi,
            glide,
            chord,
            acc,
        } = hit
        else {
            unreachable!("a pitched voice plays notes");
        };
        let env = v.env;
        let (a, d, s, r) = (env[0].min(dur * 0.5), env[1], env[2], env[3]);
        // A note cut while it is still rising finishes its attack first.
        let end = cut.map_or(t + dur, |c| c.min(t + dur).max(t + a));
        let stop = end + r + 0.05;
        let mut out = Sound::new(self.frame(t), self.frame(stop) - self.frame(t) + 1);
        let shape = match v.wave {
            Wave::Pulse12 => Shape::Pulse(1),
            Wave::Pulse25 => Shape::Pulse(2),
            Wave::Pulse50 => Shape::Pulse(4),
            Wave::Saw => Shape::Saw,
            Wave::Triangle => Shape::Triangle,
            Wave::Sine => Shape::Sine,
            Wave::Noise => unreachable!("drums are not notes"),
        };
        let f = hz(*midi as f64);
        let mut freq = Param::new(440.0, self.sr);
        match (glide, prev.as_ref(), chord) {
            (true, Some(&from), _) => {
                freq.set(from, t)
                    .exponential(f, t + dur.min(song.step * 1.5));
            }
            (_, _, Some(tones)) => {
                let period = 1.0 / v.arp;
                let mut at = t;
                let mut k = 0usize;
                while at < t + dur {
                    freq.set(hz((*midi + tones[k % tones.len()]) as f64), at);
                    at += period;
                    k += 1;
                }
            }
            _ => {
                freq.set(f, t);
            }
        }
        *prev = Some(f);

        let peak = 0.9 * acc;
        let mut gain = Param::new(1.0, self.sr);
        gain.set(0.0, t)
            .linear(peak, t + a)
            .target(peak * s, t + a, (d / 3.0).max(0.005))
            .target(0.0, end, (r / 3.0).max(0.005));

        let mut depth = (v.vibrato > 0.0 && dur > 0.18).then(|| {
            let mut p = Param::new(1.0, self.sr);
            p.set(0.0, t)
                .linear(f * (2f64.powf(v.vibrato / 12.0) - 1.0), t + 0.18);
            p
        });
        self.oscillator(
            shape,
            &mut freq,
            depth.as_mut(),
            &mut gain,
            t,
            stop,
            &mut out,
        );
        out
    }

    /// chip.js `drum`.
    fn drum(&mut self, kind: char, t0: f64, acc: f64) -> Sound {
        let start = self.buffer_frame(t0).min(self.frame(t0));
        let mut out = Sound::new(start, self.frame(t0 + 2.0) - start);
        let mut t = t0;
        let sr = self.sr;
        let hit = |level: f64, decay: f64, t: f64| {
            let mut g = Param::new(1.0, sr);
            g.set(level * acc, t).exponential(0.0008, t + decay);
            g
        };
        macro_rules! noise {
            ($kind:expr, $freq:expr, $q:expr, $level:expr, $decay:expr) => {
                self.noise_burst(
                    $kind,
                    $freq,
                    $q,
                    hit($level, $decay, t),
                    t,
                    $decay,
                    &mut out,
                )
            };
        }
        macro_rules! tone {
            ($shape:expr, $f0:expr, $f1:expr, $sweep:expr, $level:expr, $decay:expr) => {{
                let mut f = Param::new(440.0, sr);
                f.set($f0, t).exponential($f1, t + $sweep);
                let mut g = hit($level, $decay, t);
                self.oscillator($shape, &mut f, None, &mut g, t, t + $decay + 0.02, &mut out);
            }};
        }
        use Filter::*;
        match kind {
            'k' => {
                tone!(Shape::Triangle, 160.0, 42.0, 0.11, 1.0, 0.28);
                noise!(Lowpass, 900.0, 0.7, 0.25, 0.02);
            }
            's' => {
                noise!(Bandpass, 1900.0, 0.8, 0.75, 0.16);
                tone!(Shape::Triangle, 220.0, 170.0, 0.06, 0.35, 0.09);
            }
            'S' => {
                noise!(Bandpass, 1500.0, 0.6, 0.9, 0.32);
                tone!(Shape::Triangle, 200.0, 150.0, 0.08, 0.4, 0.14);
            }
            'h' => noise!(Highpass, 7200.0, 0.7, 0.35, 0.04),
            'o' => noise!(Highpass, 6400.0, 0.7, 0.35, 0.22),
            'O' => noise!(Highpass, 5200.0, 0.5, 0.4, 0.5),
            'c' => noise!(Highpass, 4200.0, 0.4, 0.45, 1.1),
            'C' => noise!(Bandpass, 3000.0, 0.3, 0.5, 1.8),
            't' => tone!(Shape::Triangle, 130.0, 78.0, 0.18, 0.8, 0.26),
            'T' => tone!(Shape::Triangle, 210.0, 140.0, 0.15, 0.7, 0.22),
            'x' => {
                for o in [0.0, 0.012, 0.024] {
                    t += o;
                    noise!(Bandpass, 1300.0, 1.2, 0.55, 0.08);
                }
            }
            'b' => tone!(Shape::Square, 1800.0, 1700.0, 0.01, 0.12, 0.05),
            _ => {}
        }
        out
    }

    /// A looping AudioBufferSourceNode of the noise from `t` to `t + decay +
    /// 0.02`, through a biquad and `gain`.
    #[allow(clippy::too_many_arguments)]
    fn noise_burst(
        &mut self,
        kind: Filter,
        freq: f64,
        q: f64,
        mut gain: Param,
        t: f64,
        decay: f64,
        out: &mut Sound,
    ) {
        let offset = self.noise_offset.unwrap_or_else(|| self.rng.next() * 0.5);
        let (n0, n1) = (self.buffer_frame(t), self.buffer_frame(t + decay + 0.02));
        let mut filter = Biquad::new(kind, freq, q, self.sr);
        let len = self.noise.len();
        // Chromium starts a buffer between samples: frame n reads the buffer
        // at n - t * rate (plus the offset), interpolating.
        let (offset, from) = (offset * self.sr, t * self.sr);
        // The filter rings on a little after the source stops.
        let ring = (0.01 * self.sr) as usize;
        for n in n0..n1 + ring {
            let x = if n < n1 {
                let pos = offset + (n as f64 - from).max(0.0);
                let i = pos.floor();
                let frac = pos - i;
                let i = (i as usize) % len;
                let (a, b) = (self.noise[i] as f64, self.noise[(i + 1) % len] as f64);
                a + (b - a) * frac
            } else {
                0.0
            };
            let y = filter.run(x);
            out.add(n, y * gain.at(n));
        }
    }
}

/// A DelayNode in a loop with a lowpass and a feedback gain, chip.js's
/// echo: three steps behind, each repeat 0.35 as loud. Chromium runs a
/// cycle a render quantum late, so every repeat after the first comes 128
/// frames later than the delay alone would put it.
fn echo(sr: f64, step: f64, input: [&[f32]; 2]) -> [Vec<f32>; 2] {
    let delay = (step * 3.0).min(1.4) * sr;
    let size = (1.5 * sr) as usize + 4;
    let frames = input[0].len();
    let mut out = [vec![0f32; frames], vec![0f32; frames]];
    for ch in 0..2 {
        let mut buf = vec![0f64; size];
        let mut toned_all = vec![0f64; frames];
        let mut tone = Biquad::new(Filter::Lowpass, 3200.0, 1.0, sr);
        for n in 0..frames {
            let pos = n as f64 - delay;
            let y = if pos < 0.0 {
                0.0
            } else {
                let i0 = pos.floor() as usize;
                let frac = pos - pos.floor();
                buf[i0 % size] * (1.0 - frac) + buf[(i0 + 1) % size] * frac
            };
            let toned = tone.run(y);
            toned_all[n] = toned;
            out[ch][n] = toned as f32;
            let back = n.checked_sub(QUANTUM).map_or(0.0, |k| toned_all[k]);
            buf[n % size] = input[ch][n] as f64 + 0.35 * back;
        }
    }
    out
}

/// Render `song` as the site plays it: the voices into the bus, then the
/// master gain at `volume`, the 11 kHz lowpass and the compressor.
pub fn render(song: &Song, o: &RenderOpts) -> Audio {
    let sr = o.sample_rate as f64;
    let lead = (o.start_at * sr).round() as usize;
    let frames = lead + (o.total * sr).round() as usize;
    let mut engine = Engine::new(sr, o.noise_offset, seed(&song.id));
    let mut bus = [vec![0f32; frames], vec![0f32; frames]];
    let mut send = [vec![0f32; frames], vec![0f32; frames]];
    let mut prev: Vec<Option<f64>> = vec![None; song.voices.len()];
    let mut echoes = false;
    for p in schedule(song, o.start_at, o.music_end) {
        let v = &song.voices[p.voice];
        let sound = match p.hit {
            Hit::Drum { drum, acc } => engine.drum(*drum, p.at, *acc),
            hit => engine.note(song, v, hit, p.at, p.dur, p.cut, &mut prev[p.voice]),
        };
        // The voice's gain, then its panner (equal power) or none.
        let (l, r) = if v.pan != 0.0 {
            let x = (v.pan + 1.0) / 2.0;
            ((x * PI / 2.0).cos() * v.vol, (x * PI / 2.0).sin() * v.vol)
        } else {
            (v.vol, v.vol)
        };
        echoes |= v.echo > 0.0;
        for (i, x) in sound.data.iter().enumerate() {
            let n = sound.start + i;
            if n >= frames {
                break;
            }
            bus[0][n] += (x * l) as f32;
            bus[1][n] += (x * r) as f32;
            if v.echo > 0.0 {
                send[0][n] += (x * l * v.echo) as f32;
                send[1][n] += (x * r * v.echo) as f32;
            }
        }
    }
    if echoes {
        let back = echo(sr, song.step, [&send[0], &send[1]]);
        for ch in 0..2 {
            for (b, e) in bus[ch].iter_mut().zip(&back[ch]) {
                *b += e;
            }
        }
    }

    for ch in &mut bus {
        ch.drain(..lead);
    }
    let frames = frames - lead;

    // The page's master: gain, a lowpass at 11 kHz, the compressor.
    let level = MASTER_TRIM * song.gain * volume_to_gain(o.volume);
    for ch in &mut bus {
        let mut tone = Biquad::new(Filter::Lowpass, 11000.0, 1.0, sr);
        for x in ch.iter_mut() {
            *x = tone.run(*x as f64 * level) as f32;
        }
    }
    let [mut left, mut right] = Compressor::site(sr as f32).run(&bus[0], &bus[1]);

    let fade = ((o.fade_out * sr) as usize).min(frames);
    for i in 0..fade {
        let g = i as f32 / fade.max(1) as f32;
        let n = frames - 1 - i;
        left[n] *= g;
        right[n] *= g;
    }
    Audio {
        sample_rate: o.sample_rate,
        left,
        right,
    }
}

/// A seed from the tune's id, so each tune's drums read the same noise in
/// every render.
fn seed(id: &str) -> u64 {
    id.bytes().fold(0xcbf29ce484222325u64, |h, b| {
        (h ^ b as u64).wrapping_mul(0x100000001b3)
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn tune(voices: Value, patterns: Value, order: Value) -> Value {
        json!({"id": "t", "title": "T", "bpm": 120, "voices": voices,
               "patterns": patterns, "order": order})
    }

    fn one_voice(wave: &str, notes: &str) -> Song {
        parse(&tune(
            json!({"v": {"wave": wave, "env": "organ", "vol": 1}}),
            json!({"A": {"v": notes}}),
            json!(["A"]),
        ))
        .unwrap()
    }

    fn opts(total: f64) -> RenderOpts {
        RenderOpts {
            sample_rate: 48_000,
            music_end: total,
            total,
            volume: 1.0,
            fade_out: 0.0,
            noise_offset: Some(0.0),
            start_at: 0.0,
        }
    }

    /// FNV-1a of the `site/chip.js` this file is a port of. When chip.js
    /// changes, make the same change here, run `site/dev/compare-chip.cjs`
    /// until it passes, then update this to the new value the test prints.
    const CHIP_JS: u64 = 0xc6c0_e221_1e03_e74f;

    #[test]
    fn the_port_follows_this_chip_js() {
        let path = concat!(env!("CARGO_MANIFEST_DIR"), "/site/chip.js");
        let text = std::fs::read_to_string(path).unwrap().replace("\r\n", "\n");
        let h = seed(&text);
        assert_eq!(
            h, CHIP_JS,
            "site/chip.js changed ({h:#x}): port the change to src/sound/chip.rs, \
             check it with site/dev/compare-chip.cjs (site/TUNES.md), then set CHIP_JS"
        );
    }

    #[test]
    fn every_built_in_tune_parses() {
        for (id, _) in crate::sound::list() {
            let s = crate::sound::song(&id).unwrap_or_else(|e| panic!("{id}: {e}"));
            assert!(s.loop_seconds() > 0.0, "{id}");
        }
    }

    #[test]
    fn a_bad_tune_is_refused_with_every_reason() {
        let errs = parse(&json!({"id": "Bad Id", "title": "", "bpm": 20,
            "voices": {"v": {"wave": "kazoo", "vol": 3}},
            "patterns": {"A": {"v": "C4 H9"}}, "order": ["A", "Z"]}))
        .unwrap_err();
        let all = errs.join("\n");
        for needle in [
            "id must be",
            "a title is needed",
            "bpm must be",
            "wave must be",
            "vol must be",
        ] {
            assert!(all.contains(needle), "{needle} not in {all}");
        }
    }

    #[test]
    fn a_voice_swings_its_own_off_beats_on_its_own_grid() {
        let song = parse(&json!({"id": "t", "title": "T", "bpm": 120, "swing": 0.1,
            "voices": {"a": {"wave": "sine"}, "b": {"wave": "sine", "swing": 0.2, "grid": 2}},
            "patterns": {"A": {"a": "C4 C4 C4 C4 C4 C4 C4 C4", "b": "C4 C4 C4 C4 C4 C4 C4 C4"}},
            "order": ["A"]}))
        .unwrap();
        let step = song.step;
        let starts = |voice: usize| -> Vec<f64> {
            schedule(&song, 0.0, 8.0 * step)
                .iter()
                .filter(|p| p.voice == voice)
                .map(|p| ((p.at / step) * 1000.0).round() / 1000.0)
                .collect()
        };
        // `a` takes the tune's swing on every odd step.
        assert_eq!(starts(0), [0.0, 1.1, 2.0, 3.1, 4.0, 5.1, 6.0, 7.1]);
        // `b` swings the second of each pair of two-step sixteenths: steps
        // 2 and 6, by 0.2 of its two steps.
        assert_eq!(starts(1), [0.0, 1.0, 2.4, 3.0, 4.0, 5.0, 6.4, 7.0]);
    }

    #[test]
    fn a_soundtrack_has_many_voices_but_six_play_at_once() {
        let voices: serde_json::Map<String, Value> = (0..MAX_VOICES)
            .map(|i| (format!("v{i}"), json!({"wave": "sine"})))
            .collect();
        let six: serde_json::Map<String, Value> =
            (0..6).map(|i| (format!("v{i}"), json!("C4 ."))).collect();
        let seven: serde_json::Map<String, Value> =
            (0..7).map(|i| (format!("v{i}"), json!("C4 ."))).collect();
        assert!(parse(&tune(json!(voices), json!({"A": six}), json!(["A"]))).is_ok());
        let errs = parse(&tune(json!(voices), json!({"A": seven}), json!(["A"])))
            .unwrap_err()
            .join("\n");
        assert!(errs.contains("at most 6 play at once"), "{errs}");
        let mut more = voices.clone();
        more.insert("extra".into(), json!({"wave": "sine"}));
        let errs = parse(&tune(json!(more), json!({"A": {"v0": "C4"}}), json!(["A"])))
            .unwrap_err()
            .join("\n");
        assert!(errs.contains("a tune has 1-96 voices"), "{errs}");
        let errs = parse(&tune(
            json!({"v": {"wave": "sine", "grid": 3, "swing": 0.7}}),
            json!({"A": {"v": "C4"}}),
            json!(["A"]),
        ))
        .unwrap_err()
        .join("\n");
        assert!(errs.contains("grid must be 1, 2 or 4"), "{errs}");
        assert!(errs.contains("swing must be 0-0.5"), "{errs}");
    }

    #[test]
    fn a_patterns_end_bars_and_two_bars_are_its_phrase_ends() {
        let notes = vec!["C4"; 64].join(" ");
        let song = one_voice("sine", &notes);
        let step = 60.0 / 120.0 / 4.0;
        assert_eq!(song.step, step);
        let b = song.boundaries(16.0 * 64.0 * step / 16.0 * 2.0);
        let at = |steps: f64| {
            b.iter()
                .find(|x| (x.0 - steps * step).abs() < 1e-9)
                .map(|x| x.1)
        };
        assert_eq!(at(16.0), Some(2));
        assert_eq!(at(32.0), Some(1));
        assert_eq!(at(64.0), Some(0));
        assert_eq!(at(128.0), Some(0), "the loop repeats");
    }

    #[test]
    fn automation_follows_the_web_audio_curves() {
        let mut p = Param::new(0.0, 100.0);
        p.set(0.0, 0.0).linear(1.0, 1.0);
        assert!((p.at(50) - 0.5).abs() < 1e-9);
        let mut p = Param::new(0.0, 100.0);
        p.set(1.0, 0.0).exponential(4.0, 1.0);
        assert!((p.at(50) - 2.0).abs() < 1e-9);
        let mut p = Param::new(0.0, 100.0);
        p.set(1.0, 0.0).target(0.0, 0.5, 0.1);
        assert_eq!(p.at(10), 1.0);
        // From the value of the frame before it takes effect, e^-1 a tau later.
        assert!((p.at(60) - (-1.0f64).exp()).abs() < 1e-9);
    }

    #[test]
    fn an_event_lands_on_the_frame_chromium_puts_it() {
        assert_eq!(event_frame(1000.4 / 48_000.0, 48_000.0, true), 1001);
        // 1.112 s is frame 53376.00000000001, a rounding error past the
        // first frame of a render quantum; in seconds it is not past it,
        // and that is what Chromium compares: a setValueAtTime there
        // applies from frame 53376 (site/dev/compare-chip.cjs's probes).
        assert_eq!(event_frame(1.112, 48_000.0, true), 53_376);
        // A later event at the same time does not.
        assert_eq!(event_frame(1.112, 48_000.0, false), 53_377);
        // Away from a quantum's start it is plain ceil(t * rate).
        let mut t = 0.512;
        for _ in 0..19 {
            t += 1.0 / 24.0;
        }
        assert_eq!(event_frame(t, 48_000.0, true), 62_577);
    }

    #[test]
    fn a_note_plays_at_its_pitch() {
        let song = one_voice("sine", "A4 . . . . . . . . . . . . . . .");
        let a = render(&song, &opts(1.0));
        let x = &a.left[4_800..43_200];
        let crossings = x.windows(2).filter(|w| w[0] < 0.0 && w[1] >= 0.0).count();
        let hz = crossings as f64 / (x.len() as f64 / 48_000.0);
        assert!((hz - 440.0).abs() < 3.0, "{hz}");
    }

    #[test]
    fn a_render_is_the_same_every_time_and_as_long_as_asked() {
        let song = crate::sound::song("hearth").unwrap();
        let mut o = opts(2.0);
        o.noise_offset = None;
        let a = render(&song, &o);
        let b = render(&song, &o);
        assert_eq!(a.left.len(), 96_000);
        assert_eq!(a.left, b.left);
        assert_eq!(a.right, b.right);
        assert!(a.left.iter().any(|x| x.abs() > 0.01));
    }

    #[test]
    fn nothing_sounds_after_the_music_ends_and_its_echo_dies() {
        let song = one_voice("pulse25", &vec!["C5"; 16].join(" "));
        let mut o = opts(4.0);
        o.music_end = 0.5;
        let a = render(&song, &o);
        let tail = a.left[3 * 48_000..]
            .iter()
            .fold(0f32, |m, x| m.max(x.abs()));
        assert!(tail < 1e-4, "{tail}");
    }

    #[test]
    fn volume_follows_the_sites_slider_curve() {
        assert_eq!(volume_to_gain(0.0), 0.0);
        assert!((volume_to_gain(1.0) - 0.8).abs() < 1e-12);
        assert!((volume_to_gain(0.35) - 0.8 * 0.35f64.powf(0.9)).abs() < 1e-12);
    }
}
