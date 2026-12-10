//! designs/playlists.json: the design library's playlists. Every design is
//! one the catalogue has, none comes twice in a playlist, each step from
//! one design to the next (and from the last back to the first, as the site
//! loops) keeps close to the brightness and colour it leaves, and a
//! playlist's soundtrack in site/soundtracks.json has a section for each of
//! its designs, in order.

use serde_json::Value;
use std::collections::{BTreeMap, BTreeSet};
use std::path::{Path, PathBuf};

fn root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
}

fn read(rel: &str) -> Value {
    let text = std::fs::read_to_string(root().join(rel)).unwrap_or_else(|e| panic!("{rel}: {e}"));
    serde_json::from_str(&text).unwrap_or_else(|e| panic!("{rel}: {e}"))
}

/// Each design's template name and its GIF, faces and art versions alike.
fn catalogue() -> BTreeMap<String, String> {
    let mut out = BTreeMap::new();
    for d in read("designs/catalogue.json")["designs"]
        .as_array()
        .unwrap()
    {
        let face = d["template"].as_str().unwrap().to_string();
        out.insert(face, d["face_gif"].as_str().unwrap().to_string());
        if let Some(art) = d.get("art") {
            out.insert(
                art["template"].as_str().unwrap().to_string(),
                art["gif"].as_str().unwrap().to_string(),
            );
        }
    }
    out
}

fn slug(s: &str) -> bool {
    !s.is_empty()
        && !s.starts_with('-')
        && !s.ends_with('-')
        && s.bytes()
            .all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == b'-')
}

/// The soundtracks in site/soundtracks.json, by id.
fn soundtracks() -> BTreeMap<String, Value> {
    read("site/soundtracks.json")["tunes"]
        .as_array()
        .unwrap()
        .iter()
        .map(|t| (t["id"].as_str().unwrap().to_string(), t.clone()))
        .collect()
}

/// Every problem with a playlists document, given the catalogue's names and
/// the soundtracks.
fn check(
    doc: &Value,
    designs: &BTreeMap<String, String>,
    soundtracks: &BTreeMap<String, Value>,
) -> Vec<String> {
    let mut errs = Vec::new();
    if doc["schema"] != "pixoo-design-playlists/v1" {
        errs.push(format!(
            "schema is {}, not pixoo-design-playlists/v1",
            doc["schema"]
        ));
    }
    let Some(list) = doc["playlists"].as_array().filter(|l| !l.is_empty()) else {
        errs.push("no playlists".into());
        return errs;
    };
    let known = ["id", "title", "description", "soundtrack", "designs"];
    let mut ids = BTreeSet::new();
    for p in list {
        let id = p["id"].as_str().unwrap_or("");
        let mut err =
            |m: String| errs.push(format!("{}: {m}", if id.is_empty() { "?" } else { id }));
        if !slug(id) {
            err("id must be lowercase letters, digits and dashes".into());
        } else if !ids.insert(id.to_string()) {
            err("two playlists have this id".into());
        }
        for key in p.as_object().into_iter().flat_map(|o| o.keys()) {
            if !known.contains(&key.as_str()) {
                err(format!("unknown field `{key}`"));
            }
        }
        for key in ["title", "description"] {
            if p[key].as_str().is_none_or(|s| s.trim().is_empty()) {
                err(format!("a {key} is needed"));
            }
        }
        let Some(names) = p["designs"].as_array() else {
            err("designs is a list of design names".into());
            continue;
        };
        if names.len() < 2 {
            err("a playlist has at least two designs".into());
        }
        let mut seen = BTreeSet::new();
        for n in names {
            match n.as_str() {
                Some(n) if !designs.contains_key(n) => {
                    err(format!("{n} is not a design in designs/catalogue.json"))
                }
                Some(n) if !seen.insert(n) => err(format!("{n} is in it twice")),
                Some(_) => {}
                None => err(format!("{n} is not a design name")),
            }
        }
        match p.get("soundtrack").map(|s| (s, s.as_str())) {
            None => {}
            Some((s, None)) => err(format!("soundtrack {s} is not a tune id")),
            Some((_, Some(s))) => match soundtracks.get(s) {
                None => err(format!(
                    "its soundtrack {s} is not in site/soundtracks.json"
                )),
                Some(t) => {
                    let sections: Vec<&Value> = t["sections"]
                        .as_array()
                        .into_iter()
                        .flatten()
                        .map(|m| &m["design"])
                        .collect();
                    if t["playlist"] != id || sections != names.iter().collect::<Vec<_>>() {
                        err(format!(
                            "its soundtrack {s} is not arranged from its designs in order: run `make soundtracks`"
                        ));
                    }
                }
            },
        }
    }
    errs
}

#[test]
fn every_playlist_names_designs_in_the_catalogue_once_each() {
    let errs = check(
        &read("designs/playlists.json"),
        &catalogue(),
        &soundtracks(),
    );
    assert!(errs.is_empty(), "{}", errs.join("\n"));
}

#[test]
fn the_check_finds_each_kind_of_mistake() {
    let designs: BTreeMap<String, String> = ["hearth", "hearth-art", "winter"]
        .iter()
        .map(|n| (n.to_string(), format!("gallery/{n}.gif")))
        .collect();
    let soundtracks: BTreeMap<String, Value> = [(
        "soundtrack-c".to_string(),
        serde_json::json!({"id": "soundtrack-c", "playlist": "c",
            "sections": [{"design": "winter"}, {"design": "hearth"}]}),
    )]
    .into_iter()
    .collect();
    let doc = serde_json::json!({
        "schema": "pixoo-design-playlists/v1",
        "playlists": [
            {"id": "a", "title": "A", "description": "x", "designs": ["hearth", "nope", "hearth"]},
            {"id": "a", "title": " ", "description": "x", "designs": ["winter"], "extra": 1},
            {"id": "Bad Id", "title": "B", "description": "x", "designs": ["hearth-art", "winter"],
             "soundtrack": "soundtrack-gone"},
            {"id": "c", "title": "C", "description": "x", "designs": ["hearth", "winter"],
             "soundtrack": "soundtrack-c"}
        ]
    });
    let errs = check(&doc, &designs, &soundtracks).join("\n");
    for want in [
        "a: nope is not a design",
        "a: hearth is in it twice",
        "a: two playlists have this id",
        "a: a title is needed",
        "a: unknown field `extra`",
        "a: a playlist has at least two designs",
        "Bad Id: id must be lowercase",
        "Bad Id: its soundtrack soundtrack-gone is not in site/soundtracks.json",
        "c: its soundtrack soundtrack-c is not arranged from its designs in order",
    ] {
        assert!(errs.contains(want), "missing `{want}` in:\n{errs}");
    }
    assert!(check(&serde_json::json!({"schema": "x"}), &designs, &soundtracks).len() == 2);
}

// ---------------------------------------------------------------------------
// Continuity: brightness and colour from one design to the next
// ---------------------------------------------------------------------------

/// The largest step allowed between neighbours, and the most the steps may
/// average, as distances in Oklab between the designs' average colours
/// (lightness 0-1; a calm dusk and a bright noon are about 0.3 apart).
const MAX_STEP: f64 = 0.18;
const MAX_MEAN_STEP: f64 = 0.08;

fn linear(c: u8) -> f64 {
    let c = c as f64 / 255.0;
    if c <= 0.04045 {
        c / 12.92
    } else {
        ((c + 0.055) / 1.055).powf(2.4)
    }
}

fn oklab(p: [u8; 3]) -> [f64; 3] {
    let [r, g, b] = p.map(linear);
    let l = (0.412_221_47 * r + 0.536_332_54 * g + 0.051_445_993 * b).cbrt();
    let m = (0.211_903_5 * r + 0.680_699_55 * g + 0.107_396_96 * b).cbrt();
    let s = (0.088_302_46 * r + 0.281_718_84 * g + 0.629_978_7 * b).cbrt();
    [
        0.210_454_26 * l + 0.793_617_8 * m - 0.004_072_045 * s,
        1.977_998_5 * l - 2.428_592_2 * m + 0.450_593_7 * s,
        0.025_904_037 * l + 0.782_771_77 * m - 0.808_675_77 * s,
    ]
}

/// A design's average colour in Oklab over every frame of its GIF, one
/// sample per panel pixel (the GIFs are the panel at 4x).
fn average(gif: &Path) -> [f64; 3] {
    use image::AnimationDecoder;
    let file = std::io::BufReader::new(
        std::fs::File::open(gif).unwrap_or_else(|e| panic!("{}: {e}", gif.display())),
    );
    let frames = image::codecs::gif::GifDecoder::new(file)
        .unwrap()
        .into_frames()
        .collect_frames()
        .unwrap();
    // Count each colour, then convert each once: a design has few.
    let mut counts: std::collections::HashMap<[u8; 3], u64> = std::collections::HashMap::new();
    for f in &frames {
        let img = f.buffer();
        let (w, h) = (img.width() as usize, img.height() as usize);
        let scale = (w / 64).max(1);
        let raw = img.as_raw();
        for y in (scale / 2..h).step_by(scale) {
            for x in (scale / 2..w).step_by(scale) {
                let i = (y * w + x) * 4;
                *counts.entry([raw[i], raw[i + 1], raw[i + 2]]).or_default() += 1;
            }
        }
    }
    let mut sum = [0f64; 3];
    let mut n = 0f64;
    for (p, c) in counts {
        let lab = oklab(p);
        for i in 0..3 {
            sum[i] += lab[i] * c as f64;
        }
        n += c as f64;
    }
    assert!(n > 0.0, "{}: no pixels to average", gif.display());
    sum.map(|s| s / n)
}

fn distance(a: [f64; 3], b: [f64; 3]) -> f64 {
    ((a[0] - b[0]).powi(2) + (a[1] - b[1]).powi(2) + (a[2] - b[2]).powi(2)).sqrt()
}

#[test]
fn each_design_leads_gently_into_the_next() {
    let designs = catalogue();
    let doc = read("designs/playlists.json");
    let lists: Vec<(&str, Vec<&str>)> = doc["playlists"]
        .as_array()
        .unwrap()
        .iter()
        .map(|p| {
            let names = p["designs"].as_array().unwrap();
            (
                p["id"].as_str().unwrap(),
                names.iter().filter_map(Value::as_str).collect(),
            )
        })
        .collect();
    // Each design's average, decoded on every core.
    let wanted: BTreeSet<&str> = lists.iter().flat_map(|(_, n)| n.iter().copied()).collect();
    let wanted: Vec<&str> = wanted.into_iter().collect();
    let cores = std::thread::available_parallelism().map_or(4, |n| n.get());
    let looks: BTreeMap<&str, [f64; 3]> = std::thread::scope(|s| {
        let jobs: Vec<_> = wanted
            .chunks(wanted.len().div_ceil(cores).max(1))
            .map(|chunk| {
                let designs = &designs;
                s.spawn(move || {
                    chunk
                        .iter()
                        .map(|n| (*n, average(&root().join("designs").join(&designs[*n]))))
                        .collect::<Vec<_>>()
                })
            })
            .collect();
        jobs.into_iter().flat_map(|j| j.join().unwrap()).collect()
    });
    let mut problems = Vec::new();
    for (id, names) in &lists {
        let mut total = 0.0;
        for (i, a) in names.iter().enumerate() {
            let b = names[(i + 1) % names.len()];
            let d = distance(looks[a], looks[b]);
            assert!(d.is_finite(), "{id}: no distance from {a} to {b}");
            total += d;
            if d > MAX_STEP {
                problems.push(format!(
                    "{id}: {a} to {b} is a jump of {d:.3} (at most {MAX_STEP}); move one of them"
                ));
            }
        }
        let mean = total / names.len() as f64;
        if mean > MAX_MEAN_STEP {
            problems.push(format!(
                "{id}: the steps average {mean:.3} (at most {MAX_MEAN_STEP}); order it so each design is nearer the next in brightness and colour"
            ));
        }
    }
    assert!(problems.is_empty(), "{}", problems.join("\n"));
}

#[test]
fn the_average_colour_tells_night_from_day() {
    let designs = catalogue();
    let at = |n: &str| average(&root().join("designs").join(&designs[n]));
    let night = at("new-year-art");
    let day = at("desert-dunes-art");
    assert!(night[0] < 0.3 && day[0] > 0.6, "{night:?} {day:?}");
    assert!(distance(night, day) > MAX_STEP);
}
