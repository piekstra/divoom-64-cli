//! Built-in scenes. Each is plain `pixoo-scene/v1` JSON, so a template is
//! also a worked example: print one, edit it, preview it, show it.

use std::collections::HashMap;

use pk_cli_core::CliError;

use super::color;
use serde_json::{json, Value};

pub struct Template {
    pub name: &'static str,
    pub about: &'static str,
    /// The `--set` keys the template reads.
    pub params: &'static [&'static str],
}

pub const TEMPLATES: &[Template] = &[
    Template {
        name: "fireplace",
        about: "Cozy Christmas fireplace: panel-drawn live clock and date, string lights, stockings, crackling fire. With `image`, the photo becomes the backdrop; `fire` = \"x,y,w,h\" puts flames on it.",
        params: &["image", "fire"],
    },
    Template {
        name: "clock",
        about: "A large panel-drawn clock, weekday and date over a starry night, or over `image`.",
        params: &["image", "color"],
    },
    Template {
        name: "snowfall",
        about: "Moonlit pines with falling snow and twinkling stars.",
        params: &[],
    },
    Template {
        name: "now-playing",
        about: "Album art with dancing equalizer bars and the scrolling song title.",
        params: &["art", "title", "artist"],
    },
    Template {
        name: "now-playing-gif",
        about: "A full-screen GIF with the song title scrolling along the bottom.",
        params: &["gif", "title", "artist"],
    },
    Template {
        name: "notification",
        about: "A notification card: small title bar, wrapped message.",
        params: &["title", "text", "color"],
    },
    Template {
        name: "status",
        about: "A status card for a feed: label, large value, detail line, accent colour.",
        params: &["label", "value", "detail", "color"],
    },
];

// The built-in designs (SCENES), one scene file each in scenes/: the
// seasonal scenes, the landscapes and their art versions. A face puts the
// panel's clock and date where the fireplace does, so one clock-face layout
// fits them all (docs/divoom-app.md, "Clock faces"); its
// art version, `<name>-art`, has no panel text and fills that space.
include!(concat!(env!("OUT_DIR"), "/scenes.rs"));

/// Titles, descriptions and collections of the designs.
const CATALOGUE: &str = include_str!("../../designs/catalogue.json");

/// Every template's name: the drawn ones, then the designs.
pub fn names() -> Vec<&'static str> {
    TEMPLATES
        .iter()
        .map(|t| t.name)
        .chain(SCENES.iter().map(|(n, _)| *n))
        .collect()
}

/// The built-in designs' face names; each also has `<name>-art`.
pub fn design_names() -> Vec<&'static str> {
    SCENES
        .iter()
        .map(|(n, _)| *n)
        .filter(|n| !is_art_version(n))
        .collect()
}

/// Whether a built-in scene is a design's art version: `<face>-art` beside a
/// face `<face>`. The suffix alone does not tell: `latte-art` is a face, and
/// `latte-art-art` its art version.
fn is_art_version(name: &str) -> bool {
    name.strip_suffix("-art")
        .is_some_and(|face| SCENES.iter().any(|(n, _)| *n == face))
}

/// The `--set` keys a template reads; None for no such template.
pub fn params(name: &str) -> Option<&'static [&'static str]> {
    TEMPLATES
        .iter()
        .find(|t| t.name == name)
        .map(|t| t.params)
        .or_else(|| SCENES.iter().any(|(n, _)| *n == name).then_some(&[][..]))
}

/// What the catalogue says about one design: its title (an art version's
/// own) and the colours its face draws the panel's clock and date in.
pub struct Catalogued {
    pub title: String,
    pub clock: Option<color::Rgb>,
    pub date: Option<color::Rgb>,
}

/// The catalogue's entry for a built-in design, by its template name: a
/// face (`hearth`) or its art version (`hearth-art`).
pub fn catalogued(template: &str) -> Option<Catalogued> {
    let catalogue: Value = serde_json::from_str(CATALOGUE).ok()?;
    let designs = catalogue["designs"].as_array()?;
    let d = designs.iter().find(|d| {
        d["template"].as_str() == Some(template) || d["art"]["template"].as_str() == Some(template)
    })?;
    let art = d["art"]["template"].as_str() == Some(template);
    let title = if art { &d["art"]["title"] } else { &d["title"] };
    let colour = |k: &str| d[k].as_str().and_then(|c| color::parse(c).ok());
    Some(Catalogued {
        title: title.as_str()?.to_string(),
        clock: colour("clock"),
        date: colour("date"),
    })
}

/// designs/playlists.json: the design library's playlists.
const PLAYLISTS: &str = include_str!("../../designs/playlists.json");

/// One of the design library's playlists: its designs in order, and the
/// soundtrack made of their tunes.
pub struct LibraryPlaylist {
    pub id: String,
    pub title: String,
    pub designs: Vec<String>,
    pub soundtrack: Option<String>,
}

/// The design library's playlists, in designs/playlists.json's order.
pub fn library_playlists() -> Vec<LibraryPlaylist> {
    let doc: Value = serde_json::from_str(PLAYLISTS).unwrap_or_default();
    doc["playlists"]
        .as_array()
        .into_iter()
        .flatten()
        .filter_map(|p| {
            Some(LibraryPlaylist {
                id: p["id"].as_str()?.to_string(),
                title: p["title"].as_str()?.to_string(),
                designs: p["designs"]
                    .as_array()?
                    .iter()
                    .filter_map(|d| d.as_str().map(str::to_string))
                    .collect(),
                soundtrack: p["soundtrack"].as_str().map(str::to_string),
            })
        })
        .collect()
}

/// A built-in design as the catalogue lists it, for `pixoo --profile <NAME> publish-design`.
#[derive(Debug, Clone)]
pub struct Design {
    /// The face's template name, which is the design's name.
    pub template: String,
    pub title: String,
    /// Without hashtags; `tags` holds them, without the `#`.
    pub description: String,
    pub tags: Vec<String>,
    /// The gallery category both posts go under (`pixoo --profile <NAME> publish --category`).
    pub category: Option<String>,
    pub clock: Option<String>,
    pub date: Option<String>,
    pub art: Option<ArtVersion>,
}

/// A design's art version: its own template, title and description.
#[derive(Debug, Clone)]
pub struct ArtVersion {
    pub template: String,
    pub title: String,
    pub description: String,
}

/// The catalogue's design by its name (`hearth`), its art version's name
/// (`hearth-art`) or either with a leading `@`.
pub fn design(name: &str) -> Option<Design> {
    let name = name.trim().trim_start_matches('@');
    let catalogue: Value = serde_json::from_str(CATALOGUE).ok()?;
    let d = catalogue["designs"].as_array()?.iter().find(|d| {
        d["template"].as_str() == Some(name) || d["art"]["template"].as_str() == Some(name)
    })?;
    let text = |v: &Value| v.as_str().map(str::to_string);
    let art = d["art"]["template"].as_str().map(|t| ArtVersion {
        template: t.to_string(),
        title: text(&d["art"]["title"]).unwrap_or_default(),
        description: text(&d["art"]["description"]).unwrap_or_default(),
    });
    Some(Design {
        template: text(&d["template"])?,
        title: text(&d["title"])?,
        description: text(&d["description"]).unwrap_or_default(),
        tags: d["tags"]
            .as_array()
            .map(|t| t.iter().filter_map(&text).collect())
            .unwrap_or_default(),
        category: text(&d["category"]),
        clock: text(&d["clock"]),
        date: text(&d["date"]),
        art,
    })
}

/// One line of `pixoo scene templates`.
pub struct Listed {
    pub name: &'static str,
    pub params: &'static [&'static str],
    pub collection: Option<String>,
    pub about: String,
}

/// Every template with what it is: the drawn ones, then the designs with
/// their catalogue descriptions.
pub fn listing() -> Vec<Listed> {
    let catalogue: Value = serde_json::from_str(CATALOGUE).unwrap_or(Value::Null);
    let designs = catalogue["designs"].as_array().cloned().unwrap_or_default();
    let mut out: Vec<Listed> = TEMPLATES
        .iter()
        .map(|t| Listed {
            name: t.name,
            params: t.params,
            collection: None,
            about: t.about.to_string(),
        })
        .collect();
    let text = |v: &Value| v.as_str().unwrap_or("").to_string();
    let built_in = |t: &str| SCENES.iter().find(|(n, _)| *n == t).map(|(n, _)| *n);
    // In the catalogue's order: each face, then its art version.
    for d in &designs {
        let collection = Some(text(&d["collection"])).filter(|c| !c.is_empty());
        if let Some(name) = d["template"].as_str().and_then(built_in) {
            out.push(Listed {
                name,
                params: &[],
                collection: collection.clone(),
                about: format!("{}: {}", text(&d["title"]), text(&d["description"])),
            });
        }
        if let Some(name) = d["art"]["template"].as_str().and_then(built_in) {
            let (title, art) = (text(&d["title"]), text(&d["art"]["title"]));
            let what = if art == title {
                format!("{title}, art version (no clock)")
            } else {
                format!("{art}, the art version of {title} (no clock)")
            };
            out.push(Listed {
                name,
                params: &[],
                collection,
                about: format!("{what}: {}", text(&d["art"]["description"])),
            });
        }
    }
    // A scene file the catalogue does not list yet still shows.
    for (name, _) in SCENES {
        if !out.iter().any(|l| l.name == *name) {
            out.push(Listed {
                name,
                params: &[],
                collection: None,
                about: "A built-in design.".into(),
            });
        }
    }
    out
}

fn get<'a>(p: &'a HashMap<String, String>, k: &str, d: &'a str) -> &'a str {
    p.get(k)
        .map(String::as_str)
        .filter(|v| !v.is_empty())
        .unwrap_or(d)
}

fn parse_box(s: &str) -> Result<[i64; 4], CliError> {
    let v: Vec<i64> = s
        .split(',')
        .map(|n| n.trim().parse::<i64>())
        .collect::<Result<_, _>>()
        .map_err(|_| CliError::Usage(format!("`{s}` is not x,y,w,h")))?;
    match v.as_slice() {
        [x, y, w, h] if *w > 0 && *h > 0 => Ok([*x, *y, *w, *h]),
        _ => Err(CliError::Usage(format!(
            "`{s}` is not x,y,w,h with positive w and h"
        ))),
    }
}

fn stocking(x: i32, y: i32, accent: &str) -> Value {
    json!({"type": "sprite", "x": x, "y": y,
        "rows": [".wwww.", ".rrrr.", ".rrrr.", ".rgrr.", ".rrrr.", ".rrrrr", "rrrrrr", "rrrr.."],
        "legend": {"r": "#C0282D", "w": "#F4F1E8", "g": accent}})
}

/// A bauble hanging on a thread from the top edge.
fn bauble(x: i32, drop: i32, color: &str) -> [Value; 2] {
    [
        json!({"type": "line", "from": [x + 1, 0], "to": [x + 1, drop - 1], "color": "#6A5A4A"}),
        json!({"type": "sprite", "x": x, "y": drop,
            "rows": [".c.", "rhr", "rrr", ".r."],
            "legend": {"c": "#C9A227", "r": color, "h": "#FFF4D6"}}),
    ]
}

/// An evergreen runner lying along the mantel top: berries and pinecones,
/// its ends draping over the shelf. Still, so the eye rests on the fire.
fn mantel_runner() -> Value {
    const W: usize = 64;
    let mut g = vec![vec!['.'; W]; 11]; // y 23..=33
                                        // A fixed scatter, so the runner looks the same every frame and run.
    let n = |x: usize, y: usize| (x * 7 + y * 13 + (x * y) % 5) % 9;
    let leaf = |x: usize, y: usize| match n(x, y) {
        0 | 4 => 'l',
        1 | 5 | 7 => 'd',
        _ => 'g',
    };
    for x in 2..62 {
        for (r, row) in g.iter_mut().enumerate().take(5).skip(2) {
            row[x] = leaf(x, r);
        }
        // Tufts above the band, kept clear of the date.
        let under_date = (19..45).contains(&x);
        if !under_date && n(x, 1) % 3 != 1 {
            g[1][x] = leaf(x, 1);
        }
        if !under_date && !(12..=51).contains(&x) && n(x, 0) % 4 == 0 {
            g[0][x] = leaf(x, 0);
        }
        if n(x, 5) % 4 == 0 {
            g[5][x] = 'd';
        }
    }
    // Ends spill over the shelf edges and hang down its sides.
    for (r, row) in g.iter_mut().enumerate().skip(2) {
        let w: usize = if r < 6 {
            4
        } else {
            4 - (r - 5).div_ceil(2).min(3)
        };
        for i in 0..w {
            row[i] = leaf(i, r);
            row[W - 1 - i] = leaf(W - 1 - i, r);
        }
    }
    for &(x, r) in &[
        (5, 3),
        (14, 2),
        (23, 3),
        (40, 2),
        (49, 3),
        (58, 2),
        (1, 8),
        (62, 7),
    ] {
        g[r][x] = 'r';
        g[r][x + 1 - (x == 62) as usize * 2] = 'r';
        g[r + 1][x] = 'r';
        g[r][x] = 'R';
    }
    for &x in &[9, 31, 53] {
        for (dy, row) in ["pP", "Pp", ".p"].iter().enumerate() {
            for (dx, c) in row.chars().enumerate() {
                if c != '.' {
                    g[2 + dy][x + dx] = c;
                }
            }
        }
    }
    let rows: Vec<String> = g.into_iter().map(|r| r.into_iter().collect()).collect();
    json!({"type": "sprite", "x": 0, "y": 23, "rows": rows,
        "legend": {"d": "#1B4526", "g": "#2C6436", "l": "#4C8A46", "r": "#B3182A", "R": "#FF5A4F", "p": "#5A3620", "P": "#8A5A32"}})
}

/// A music note that bobs a pixel up and down, `phase` 0 or 1 setting which
/// way it starts. `beamed` draws a pair of eighth notes.
fn note(x: i32, y: i32, beamed: bool, color: &str, phase: usize) -> Value {
    let shape: &[&str] = if beamed {
        &["..xxxx", "..x..x", "..x..x", ".xx.xx", ".xx.xx"]
    } else {
        &["..xx", "..x.", "..x.", "xxx.", "xx.."]
    };
    let width = shape.first().map_or(0, |r| r.len());
    let low: Vec<String> = std::iter::once(".".repeat(width))
        .chain(shape.iter().map(|r| r.to_string()))
        .collect();
    let high: Vec<String> = shape
        .iter()
        .map(|r| r.to_string())
        .chain(std::iter::once(".".repeat(width)))
        .collect();
    // `rows` plus seven poses make an 8-frame cycle, four frames at each
    // height: a slow bob, not a flicker.
    let (a, b) = if phase == 0 { (low, high) } else { (high, low) };
    let poses = vec![
        a.clone(),
        a.clone(),
        a.clone(),
        b.clone(),
        b.clone(),
        b.clone(),
        b,
    ];
    json!({"type": "sprite", "x": x, "y": y, "rows": a, "poses": poses,
        "legend": {"x": color}, "opacity": 0.9})
}

/// Notes beside the date, shown while music plays.
fn music_notes() -> Vec<Value> {
    vec![
        note(3, 16, false, "#F7D08A", 0),
        note(9, 16, true, "#F29A8E", 1),
        note(48, 16, true, "#F29A8E", 0),
        note(57, 16, false, "#F7D08A", 1),
    ]
}

/// String lights along the top edge and baubles in both top corners, leaving
/// the middle for the clock.
fn festive_top() -> Vec<Value> {
    let mut v = vec![
        json!({"type": "effect", "effect": "lights", "from": [0, 0], "to": [63, 0], "sag": 2, "count": 12}),
    ];
    for (x, drop, c) in [
        (1, 6, "#C0282D"),
        (6, 11, "#C9A227"),
        (11, 4, "#2E7D4F"),
        (50, 4, "#2C4A80"),
        (55, 11, "#C0282D"),
        (60, 6, "#C9A227"),
    ] {
        v.extend(bauble(x, drop, c));
    }
    v
}

fn pine(x: i32, y: i32) -> Value {
    json!({"type": "sprite", "x": x, "y": y,
        "rows": ["...w...", "..www..", "..ggg..", ".gwggg.", ".ggggg.", "gggwggg", "ggggggg", "...b..."],
        "legend": {"g": "#1F5A3A", "w": "#E8F0FF", "b": "#4A2A14"}})
}

pub fn build(name: &str, p: &HashMap<String, String>) -> Result<Value, CliError> {
    let known = params(name).ok_or_else(|| {
        CliError::NotFound(format!("no template `{name}`"))
            .with_remedy("`pixoo scene templates` lists them".to_string())
    })?;
    for k in p.keys() {
        if !known.contains(&k.as_str()) {
            return Err(CliError::Usage(format!(
                "template `{name}` takes {}; not `{k}`",
                if known.is_empty() {
                    "no parameters".to_string()
                } else {
                    known.join(", ")
                }
            )));
        }
    }
    let need = |k: &str| -> Result<(), CliError> {
        if p.get(k).is_some_and(|v| !v.trim().is_empty()) {
            Ok(())
        } else {
            Err(CliError::Usage(format!(
                "template `{name}` needs `{k}` (--set {k}=…)"
            )))
        }
    };
    match name {
        "now-playing" => need("art")?,
        "now-playing-gif" => need("gif")?,
        "notification" => need("text")?,
        _ => {}
    }
    let scene = match name {
        "fireplace" => fireplace(p)?,
        "clock" => {
            let mut layers = Vec::new();
            if let Some(img) = p.get("image") {
                layers.push(
                    json!({"type": "image", "src": img, "style": "pixel", "brightness": 0.55}),
                );
            } else {
                layers.push(json!({"type": "effect", "effect": "stars", "x": 0, "y": 0, "w": 64, "h": 64, "count": 22}));
            }
            let c = get(p, "color", "#FFE9C4");
            color::parse(c)?;
            json!({"schema": "pixoo-scene/v1", "name": "clock", "background": {"gradient": ["#05070F", "#141B38"]}, "frames": 12, "speed_ms": 150, "layers": layers,
            "device_text": [
                {"kind": "clock", "x": 0, "y": 20, "w": 64, "font": 22, "align": "center", "color": c},
                {"kind": "weekday_long", "x": 0, "y": 37, "w": 64, "font": 2, "align": "center", "color": "#F7B44A"},
                {"kind": "month_day", "x": 0, "y": 46, "w": 64, "font": 2, "align": "center", "color": "#9AA4B8"}
            ]})
        }
        "snowfall" => json!({
            "schema": "pixoo-scene/v1", "name": "snowfall",
            "background": {"gradient": ["#05070F", "#1A2A55"]}, "frames": 20, "speed_ms": 120,
            "layers": [
                {"type": "effect", "effect": "stars", "x": 0, "y": 0, "w": 64, "h": 36, "count": 18},
                {"type": "circle", "x": 50, "y": 12, "r": 6, "color": "#F2F4E6"},
                {"type": "circle", "x": 52, "y": 10, "r": 5, "color": "#0B1124"},
                {"type": "rect", "x": 0, "y": 54, "w": 64, "h": 10, "color": "#DCE6F5"},
                pine(4, 49), pine(14, 47), pine(40, 48), pine(52, 50),
                {"type": "effect", "effect": "snow", "x": 0, "y": 0, "w": 64, "h": 64, "count": 30}
            ]
        }),
        "now-playing" => json!({
            "schema": "pixoo-scene/v1", "name": "now-playing", "background": "#07070C", "frames": 12, "speed_ms": 110,
            "layers": [
                {"type": "image", "src": get(p, "art", ""), "x": 10, "y": 1, "w": 44, "h": 44, "style": "pixel"},
                {"type": "effect", "effect": "equalizer", "x": 1, "y": 29, "w": 8, "h": 16, "count": 3, "seed": 3},
                {"type": "effect", "effect": "equalizer", "x": 55, "y": 29, "w": 8, "h": 16, "count": 3, "seed": 9},
                {"type": "text", "text": get(p, "title", "{title}"), "x": 0, "y": 47, "w": 64, "h": 9, "scroll": true, "color": "#FFFFFF"},
                {"type": "text", "text": get(p, "artist", "{artist}"), "font": "tiny", "x": 0, "y": 58, "w": 64, "align": "center", "color": "#F7B44A"}
            ]
        }),
        "now-playing-gif" => json!({
            "schema": "pixoo-scene/v1", "name": "now-playing-gif", "background": "#000000", "frames": 16, "speed_ms": 100,
            "layers": [
                {"type": "image", "src": get(p, "gif", ""), "style": "photo"},
                {"type": "rect", "x": 0, "y": 54, "w": 64, "h": 10, "color": "#000000", "opacity": 0.65},
                {"type": "text", "text": format!("♪ {} - {}", get(p, "title", "{title}"), get(p, "artist", "{artist}")), "x": 0, "y": 55, "w": 64, "h": 9, "scroll": true, "color": "#FFFFFF"}
            ]
        }),
        "notification" => {
            let c = get(p, "color", "#3A7BD5");
            json!({
                "schema": "pixoo-scene/v1", "name": "notification", "background": "#0B0E16",
                "layers": [
                    {"type": "rect", "x": 0, "y": 0, "w": 64, "h": 9, "color": c},
                    {"type": "text", "text": get(p, "title", "NOTICE"), "font": "tiny", "x": 0, "y": 2, "w": 64, "align": "center", "color": "#FFFFFF"},
                    {"type": "text", "text": get(p, "text", ""), "x": 1, "y": 13, "w": 62, "h": 50, "align": "center", "wrap": true, "color": "#FFFFFF"}
                ]
            })
        }
        "status" => {
            let c = get(p, "color", "#2ECC71");
            json!({
                "schema": "pixoo-scene/v1", "name": "status", "background": "#0B0E16",
                "layers": [
                    {"type": "rect", "x": 0, "y": 0, "w": 3, "h": 64, "color": c},
                    {"type": "text", "text": get(p, "label", "{label}"), "font": "tiny", "x": 5, "y": 4, "w": 58, "color": "#9AA4B8"},
                    {"type": "text", "text": get(p, "value", "{value}"), "scale": 2, "x": 4, "y": 20, "w": 60, "align": "center", "color": c},
                    {"type": "text", "text": get(p, "detail", "{detail}"), "x": 5, "y": 46, "w": 58, "h": 17, "wrap": true, "color": "#E6E9F0"}
                ]
            })
        }
        n => {
            let (_, text) = SCENES
                .iter()
                .find(|(s, _)| *s == n)
                .unwrap_or_else(|| unreachable!("listed template without a builder"));
            serde_json::from_str(text).map_err(|e| {
                CliError::Other(format!("built-in scene `{n}` is not valid JSON: {e}"))
            })?
        }
    };
    Ok(scene)
}

fn fireplace(p: &HashMap<String, String>) -> Result<Value, CliError> {
    if let Some(b) = p.get("fire") {
        parse_box(b)?;
        if !p.contains_key("image") {
            return Err(CliError::Usage(
                "`fire` places flames on `image`; the drawn fireplace has its own".into(),
            ));
        }
    }
    // The panel draws the clock and a quiet date, so both stay current.
    let device_text = json!([
        {"kind": "clock", "x": 0, "y": 6, "w": 64, "font": 22, "align": "center", "color": "#FFE9C4"},
        {"kind": "month_day", "x": 0, "y": 18, "w": 64, "font": 18, "align": "center", "color": "#7A5A40"}
    ]);
    let garland = json!({"type": "effect", "effect": "lights", "from": [2, 29], "to": [61, 29], "sag": 1, "count": 10});
    let mut layers: Vec<Value> = Vec::new();
    if let Some(img) = p.get("image") {
        layers.push(json!({"type": "image", "src": img, "style": "pixel", "brightness": 0.8}));
        layers.push(json!({"type": "rect", "x": 0, "y": 0, "w": 64, "h": 26, "color": "#000000", "opacity": 0.45}));
        layers.extend(festive_top());
        if let Some(b) = p.get("fire") {
            let [x, y, w, h] = parse_box(b)?;
            layers.push(json!({"type": "effect", "effect": "flicker", "x": x - w, "y": y - h, "w": w * 3, "h": h * 3, "radius": (w.max(h) * 3 / 2), "intensity": 0.3, "colors": ["#FF8A3A"]}));
            layers
                .push(json!({"type": "effect", "effect": "fire", "x": x, "y": y, "w": w, "h": h}));
            layers.push(json!({"type": "effect", "effect": "embers", "x": x, "y": y - h / 2, "w": w, "h": h, "count": 5}));
        } else {
            layers.push(json!({"type": "effect", "effect": "flicker", "x": 0, "y": 32, "w": 64, "h": 64, "radius": 40, "intensity": 0.2, "colors": ["#FF8A3A"]}));
            layers.push(json!({"type": "effect", "effect": "snow", "x": 0, "y": 25, "w": 64, "h": 39, "count": 16, "opacity": 0.8}));
        }
        return Ok(
            json!({"schema": "pixoo-scene/v1", "name": "fireplace", "background": "#000000", "frames": 16, "speed_ms": 110, "layers": layers, "device_text": device_text, "music_layers": music_notes()}),
        );
    }
    layers.extend([
        json!({"type": "pattern", "pattern": "stripes", "x": 0, "y": 0, "w": 64, "h": 28, "colors": ["#2A1C2E", "#24172A"], "cell": 3}),
        json!({"type": "rect", "x": 1, "y": 28, "w": 62, "h": 3, "color": "#6B3A1F"}),
        json!({"type": "line", "from": [1, 28], "to": [62, 28], "color": "#8A4B2A"}),
        json!({"type": "pattern", "pattern": "bricks", "x": 5, "y": 31, "w": 54, "h": 33, "colors": ["#7A2E22", "#3D1712"], "cell": 3}),
        json!({"type": "rect", "x": 16, "y": 39, "w": 32, "h": 25, "color": "#120807"}),
        json!({"type": "rect", "x": 18, "y": 37, "w": 28, "h": 2, "color": "#120807"}),
        json!({"type": "effect", "effect": "flicker", "x": 0, "y": 30, "w": 64, "h": 52, "radius": 34, "intensity": 0.28, "colors": ["#FF8A3A"]}),
        json!({"type": "effect", "effect": "fire", "x": 18, "y": 42, "w": 28, "h": 19, "intensity": 0.9}),
        json!({"type": "effect", "effect": "embers", "x": 20, "y": 38, "w": 24, "h": 16, "count": 6}),
        json!({"type": "rect", "x": 21, "y": 60, "w": 22, "h": 2, "color": "#4A2A14"}),
        json!({"type": "rect", "x": 24, "y": 58, "w": 16, "h": 2, "color": "#5C3A21"}),
        json!({"type": "rect", "x": 16, "y": 62, "w": 32, "h": 2, "color": "#2A1712"}),
        stocking(7, 31, "#2E7D4F"),
        stocking(51, 31, "#F7B44A"),
        garland,
        mantel_runner(),
    ]);
    layers.extend(festive_top());
    Ok(
        json!({"schema": "pixoo-scene/v1", "name": "fireplace", "background": "#1B1325", "frames": 16, "speed_ms": 110, "layers": layers, "device_text": device_text, "music_layers": music_notes()}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::render::scene::{self, Scene};

    #[test]
    fn every_template_is_a_valid_scene() {
        let mut p = HashMap::new();
        for k in ["art", "gif"] {
            p.insert(k.to_string(), "/nonexistent/cover.png".to_string());
        }
        p.insert("text".to_string(), "Build passed".to_string());
        for t in TEMPLATES {
            let mine: HashMap<String, String> = p
                .iter()
                .filter(|(k, _)| t.params.contains(&k.as_str()))
                .map(|(k, v)| (k.clone(), v.clone()))
                .collect();
            let v = build(t.name, &mine).unwrap_or_else(|e| panic!("{}: {}", t.name, e.message()));
            let s =
                Scene::parse(v.clone()).unwrap_or_else(|e| panic!("{}: {}", t.name, e.message()));
            if !t.name.starts_with("now-playing") {
                scene::render(&s, &scene::Context::new("."))
                    .unwrap_or_else(|e| panic!("{}: {}", t.name, e.message()));
            }
        }
    }

    #[test]
    fn snowfall_trees_stand_in_the_snow() {
        let v = build("snowfall", &HashMap::new()).unwrap();
        let layers = v["layers"].as_array().unwrap();
        let ground = layers
            .iter()
            .find(|l| l["type"] == "rect" && l["w"] == 64)
            .map(|l| l["y"].as_i64().unwrap())
            .unwrap();
        let trees: Vec<_> = layers.iter().filter(|l| l["type"] == "sprite").collect();
        assert_eq!(trees.len(), 4);
        for t in trees {
            let trunk = t["y"].as_i64().unwrap() + t["rows"].as_array().unwrap().len() as i64 - 1;
            assert!(
                (ground..64).contains(&trunk),
                "a tree at x {} ends on row {trunk}, off the snow (rows {ground}-63)",
                t["x"]
            );
        }
    }

    #[test]
    fn built_in_designs_are_listed_named_and_free_of_findings() {
        use crate::render::check::{self, Purpose};
        assert!(SCENES.len() > 100, "{} designs", SCENES.len());
        let names = names();
        // Each design renders every frame, so they are checked in parallel.
        let threads = std::thread::available_parallelism().map_or(4, |n| n.get());
        std::thread::scope(|sc| {
            for chunk in SCENES.chunks(SCENES.len().div_ceil(threads)) {
                let names = &names;
                sc.spawn(move || {
                    for (n, _) in chunk {
                        assert!(names.contains(n), "{n} is not listed");
                        let v = build(n, &HashMap::new()).unwrap();
                        assert_eq!(v["name"], *n);
                        let s = Scene::parse(v).unwrap();
                        let ctx = scene::Context::new(".");
                        let tr = scene::trace(&s, &ctx).unwrap();
                        let r = check::traced(&s, &ctx, &tr, Purpose::Show).unwrap();
                        assert!(r.findings.is_empty(), "{n}: {:?}", r.findings);
                    }
                });
            }
        });
    }

    #[test]
    fn faces_put_the_clock_and_date_where_the_fireplace_does_and_art_has_none() {
        let fire = build("fireplace", &HashMap::new()).unwrap();
        let at = |v: &Value, kind: &str| -> Vec<Value> {
            let t = v["device_text"]
                .as_array()
                .unwrap()
                .iter()
                .find(|t| t["kind"] == kind)
                .unwrap_or_else(|| panic!("{}: no {kind}", v["name"]));
            ["x", "y", "w", "font", "align"]
                .iter()
                .map(|k| t[*k].clone())
                .collect()
        };
        for (n, _) in SCENES {
            let v = build(n, &HashMap::new()).unwrap();
            if is_art_version(n) {
                let none = v["device_text"].as_array().is_none_or(|t| t.is_empty());
                assert!(none, "{n}: an art version has no panel text");
                continue;
            }
            assert_eq!(v["device_text"].as_array().unwrap().len(), 2, "{n}");
            assert!(
                params(&format!("{n}-art")).is_some(),
                "{n} has no art version"
            );
            for kind in ["clock", "month_day"] {
                assert_eq!(at(&v, kind), at(&fire, kind), "{n}: {kind}");
            }
        }
    }

    #[test]
    fn the_catalogue_lists_each_collection_together_in_order() {
        let catalogue: Value = serde_json::from_str(CATALOGUE).unwrap();
        let ids: Vec<&str> = catalogue["collections"]
            .as_array()
            .unwrap()
            .iter()
            .map(|c| c["id"].as_str().unwrap())
            .collect();
        let mut last = 0;
        for d in catalogue["designs"].as_array().unwrap() {
            let c = d["collection"].as_str().unwrap();
            let i = ids.iter().position(|id| *id == c).unwrap();
            assert!(
                i >= last,
                "{} is in {c} but listed among {}: designs/tools/export.py's MEMBERS and the catalogue disagree",
                d["template"],
                ids[last]
            );
            last = i;
        }
    }

    #[test]
    fn every_design_is_in_the_catalogue_with_its_pictures() {
        let catalogue: Value = serde_json::from_str(CATALOGUE).unwrap();
        let designs = catalogue["designs"].as_array().unwrap();
        let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("designs");
        let collections: Vec<&Value> = catalogue["collections"]
            .as_array()
            .unwrap()
            .iter()
            .map(|c| &c["id"])
            .collect();
        let mut listed = Vec::new();
        for d in designs {
            let t = d["template"].as_str().unwrap();
            assert!(
                collections.contains(&&d["collection"]),
                "{t}: collection {}",
                d["collection"]
            );
            assert!(
                root.join(d["face_gif"].as_str().unwrap()).is_file(),
                "{t}: face GIF"
            );
            assert!(
                params(t).is_some(),
                "{t} is in the catalogue but not built in"
            );
            listed.push(t);
            if let Some(art) = d.get("art") {
                let a = art["template"].as_str().unwrap();
                assert_eq!(a, format!("{t}-art"));
                assert!(
                    root.join(art["gif"].as_str().unwrap()).is_file(),
                    "{a}: GIF"
                );
                listed.push(a);
            }
        }
        for (n, _) in SCENES {
            assert!(
                listed.contains(n),
                "{n} is built in but not in designs/catalogue.json"
            );
        }
        assert!(
            listing().iter().all(|l| !l.about.is_empty()),
            "every template says what it is"
        );
    }

    #[test]
    fn every_design_has_a_gallery_category_and_a_face_publish_design_can_share() {
        let catalogue: Value = serde_json::from_str(CATALOGUE).unwrap();
        for d in catalogue["designs"].as_array().unwrap() {
            let t = d["template"].as_str().unwrap();
            let found = design(t).unwrap();
            let category = found.category.as_deref().unwrap_or_else(|| {
                panic!("{t}: no `category`; designs/tools/export.py takes it from meta.json")
            });
            assert!(
                crate::gallery::category_code(category).is_some(),
                "{t}: category {category} is not one of the gallery's"
            );
            if found.art.is_some() {
                assert!(
                    found.clock.is_some() && found.date.is_some(),
                    "{t}: a face shared on face 284 needs its clock and date colours"
                );
            }
        }
    }

    #[test]
    fn a_design_is_found_by_its_name_its_art_version_or_either_with_an_at() {
        for name in ["hearth", "hearth-art", "@hearth", "@hearth-art"] {
            let d = design(name).unwrap();
            assert_eq!(d.template, "hearth");
            assert_eq!(d.art.as_ref().unwrap().template, "hearth-art");
            assert_eq!(d.category.as_deref(), Some("everyday"));
            assert!(d.tags.iter().all(|t| !t.starts_with('#')));
        }
        assert!(design("fireplace").unwrap().art.is_none());
        assert!(design("no-such-design").is_none());
        assert!(design("").is_none());
    }

    #[test]
    fn unknown_names_and_params_are_refused() {
        assert!(build("nope", &HashMap::new()).is_err());
        let mut p = HashMap::new();
        p.insert("colour".to_string(), "red".to_string());
        assert!(build("status", &p).is_err());
        p.clear();
        p.insert("fire".to_string(), "1,2,3".to_string());
        assert!(build("fireplace", &p).is_err());
    }

    /// Every pixel a sprite (in any pose) or a line can light.
    fn lit_px(v: &Value) -> Vec<(i32, i32)> {
        let n = |k: &str| v[k].as_i64().unwrap() as i32;
        match v["type"].as_str().unwrap() {
            "sprite" => {
                let mut drawings: Vec<Vec<String>> =
                    vec![serde_json::from_value(v["rows"].clone()).unwrap()];
                if let Some(p) = v.get("poses") {
                    drawings.extend(serde_json::from_value::<Vec<Vec<String>>>(p.clone()).unwrap());
                }
                let mut out = Vec::new();
                for rows in drawings {
                    for (ry, row) in rows.iter().enumerate() {
                        for (rx, c) in row.chars().enumerate() {
                            if c != '.' && c != ' ' {
                                out.push((n("x") + rx as i32, n("y") + ry as i32));
                            }
                        }
                    }
                }
                out
            }
            "line" => {
                let (a, b) = (&v["from"], &v["to"]);
                let (x, y0, y1) = (
                    a[0].as_i64().unwrap() as i32,
                    a[1].as_i64().unwrap() as i32,
                    b[1].as_i64().unwrap() as i32,
                );
                assert_eq!(a[0], b[0], "only vertical threads are expected");
                (y0..=y1).map(|y| (x, y)).collect()
            }
            _ => Vec::new(),
        }
    }

    #[test]
    fn fireplace_clock_date_and_runner_keep_a_row_apart() {
        let scene =
            crate::render::scene::Scene::parse(build("fireplace", &HashMap::new()).unwrap())
                .unwrap();
        let now = jiff::civil::date(2026, 12, 24)
            .at(18, 5, 0, 0)
            .to_zoned(jiff::tz::TimeZone::UTC)
            .unwrap();
        let lit = |kind: crate::render::scene::DeviceTextKind| {
            let items: Vec<_> = scene
                .device_text
                .iter()
                .filter(|d| d.kind == kind)
                .cloned()
                .collect();
            assert_eq!(items.len(), 1);
            let mut frames = vec![image::RgbImage::new(64, 64)];
            crate::render::scene::overlay_device_text(&mut frames, &items, &now);
            (0..64i32)
                .flat_map(|y| (0..64i32).map(move |x| (x, y)))
                .filter(|&(x, y)| frames[0].get_pixel(x as u32, y as u32).0 != [0, 0, 0])
                .collect::<Vec<_>>()
        };
        use crate::render::scene::DeviceTextKind::{Clock, MonthDay};
        let (clock, date) = (lit(Clock), lit(MonthDay));
        let bottom = |v: &[(i32, i32)]| v.iter().map(|p| p.1).max().unwrap();
        let top = |v: &[(i32, i32)]| v.iter().map(|p| p.1).min().unwrap();
        assert!(bottom(&clock) + 1 < top(&date), "clock and date touch");
        let runner = lit_px(&mantel_runner());
        for &(x, y) in &date {
            for &(rx, ry) in &runner {
                assert!(
                    (x - rx).abs().max((y - ry).abs()) >= 2,
                    "date ({x},{y}) touches the runner ({rx},{ry})"
                );
            }
        }
    }

    #[test]
    fn music_notes_keep_a_pixel_clear_of_the_runner_and_baubles_in_every_frame() {
        let mut around: Vec<(i32, i32)> = lit_px(&mantel_runner());
        for l in festive_top() {
            around.extend(lit_px(&l));
        }
        for note in music_notes() {
            for (x, y) in lit_px(&note) {
                for &(ax, ay) in &around {
                    assert!(
                        (x - ax).abs().max((y - ay).abs()) >= 2,
                        "note pixel ({x},{y}) touches ({ax},{ay})"
                    );
                }
            }
        }
    }

    #[test]
    fn mantel_runner_fits_the_panel_and_keeps_clear_of_the_date() {
        let v = mantel_runner();
        let rows: Vec<String> = serde_json::from_value(v["rows"].clone()).unwrap();
        assert_eq!(rows.len(), 11);
        let legend = v["legend"].as_object().unwrap();
        for row in &rows {
            assert_eq!(row.chars().count(), 64, "{row}");
            for c in row.chars() {
                assert!(
                    c == '.' || legend.contains_key(&c.to_string()),
                    "`{c}` in {row}"
                );
            }
        }
        for row in &rows[..2] {
            assert!(
                row[19..45].chars().all(|c| c == '.'),
                "tuft under the date: {row}"
            );
        }
        // Both ends drape over the shelf edges (shelf face at y 28-30 = rows 5-7).
        for row in &rows[2..8] {
            assert_ne!(row.as_bytes()[0], b'.');
            assert_ne!(row.as_bytes()[63], b'.');
        }
        let scene =
            crate::render::scene::Scene::parse(build("fireplace", &HashMap::new()).unwrap());
        assert!(scene.is_ok(), "{:?}", scene.err());
    }

    #[test]
    fn a_face_whose_name_ends_in_art_is_a_design_and_not_an_art_version() {
        let names = design_names();
        for (face, art) in [("hearth", "hearth-art"), ("latte-art", "latte-art-art")] {
            assert!(
                names.contains(&face) && !is_art_version(face),
                "{face} is a face"
            );
            assert!(
                !names.contains(&art) && is_art_version(art),
                "{art} is an art version"
            );
        }
    }
}
