//! A playlist's video: its designs in order to its soundtrack, each
//! dissolving into the next over the bridge the music plays into the next
//! design's tune, as the site's player shows them (site/timeline.js).

use pk_cli_core::CliError;
use serde_json::Value;

use super::{frames_of, Caption, Layout, Look, Stage, Timing, FADE, FPS, RING};
use crate::render::Animation;
use crate::sound::Song;

/// One design's part of the soundtrack, in seconds from its start, intro
/// included: its music from `start`, the bridge to the next from `fade`,
/// the next one's music from `end`.
#[derive(Debug, Clone, PartialEq)]
pub struct Section {
    pub design: String,
    pub start: f64,
    pub fade: f64,
    pub end: f64,
}

/// A soundtrack's sections, as site/timeline.js reads them.
#[derive(Debug, Clone, PartialEq)]
pub struct Timeline {
    pub intro: f64,
    pub looped: f64,
    pub sections: Vec<Section>,
}

/// What the panel shows at a moment: design `i`, with design `next` mixed
/// over it by `mix` (0 to 1) while the bridge plays.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Shown {
    pub i: usize,
    pub next: usize,
    pub mix: f64,
}

impl Timeline {
    /// The timeline of `song`, a soundtrack whose JSON is `tune`: its
    /// `sections` give each design's start and bridge in steps of the loop.
    pub fn new(song: &Song, tune: &Value) -> Result<Self, CliError> {
        let bad = |why: String| CliError::Usage(format!("tune {}: {why}", song.id));
        let marks = tune["sections"]
            .as_array()
            .filter(|m| !m.is_empty())
            .ok_or_else(|| bad("has no sections; it is not a playlist's soundtrack".into()))?;
        let steps = song.looped.steps;
        let mut cues = Vec::with_capacity(marks.len());
        for (k, m) in marks.iter().enumerate() {
            let design = m["design"].as_str();
            let (start, bridge) = (m["start"].as_u64(), m["bridge"].as_u64());
            let (Some(design), Some(start), Some(bridge)) = (design, start, bridge) else {
                return Err(bad(format!(
                    "section {} needs a design, a start and a bridge",
                    k + 1
                )));
            };
            cues.push((design.to_string(), start as usize, bridge as usize));
        }
        let intro = song.intro_seconds();
        let mut sections = Vec::with_capacity(cues.len());
        for (k, (design, start, bridge)) in cues.iter().enumerate() {
            let end = cues.get(k + 1).map_or(steps, |c| c.1);
            if !(start <= bridge && bridge <= &end && end <= steps) {
                return Err(bad(format!(
                    "section {} ({design}) is out of order: start {start}, bridge {bridge}, \
                     next {end}, loop {steps} steps",
                    k + 1
                )));
            }
            let at = |s: usize| intro + s as f64 * song.step;
            sections.push(Section {
                design: design.clone(),
                start: at(*start),
                fade: at(*bridge),
                end: at(end),
            });
        }
        Ok(Self {
            intro,
            looped: song.loop_seconds(),
            sections,
        })
    }

    /// What shows `t` seconds into the soundtrack. The first design shows
    /// through the intro; after the loop the timeline starts over at the
    /// loop's start.
    pub fn at(&self, t: f64) -> Shown {
        let n = self.sections.len();
        if t < self.intro || self.looped <= 0.0 {
            return Shown {
                i: 0,
                next: 1 % n,
                mix: 0.0,
            };
        }
        let at = self.intro + (t - self.intro) % self.looped;
        let i = self
            .sections
            .iter()
            .position(|s| at < s.end)
            .unwrap_or(n - 1);
        let s = &self.sections[i];
        let mix = if at > s.fade {
            let p = ((at - s.fade) / (s.end - s.fade).max(1e-3)).min(1.0);
            p * p * (3.0 - 2.0 * p)
        } else {
            0.0
        };
        Shown {
            i,
            next: (i + 1) % n,
            mix,
        }
    }
}

/// How long a playlist's video runs: the intro and the loop once, and the
/// first bar after it, where the last design's bridge comes home to the
/// first design's tune; then time for the notes to ring and the sound to
/// fade.
pub fn timing(song: &Song) -> Timing {
    let pass = song.intro_seconds() + song.loop_seconds();
    let home = song
        .boundaries(pass + song.loop_seconds())
        .into_iter()
        .find(|&(t, _)| t > pass + 1e-6);
    let music_end = home.map_or(pass, |(t, _)| t);
    let frames = frames_of(music_end + RING + FADE);
    Timing {
        frames,
        seconds: frames as f64 / FPS as f64,
        loops: 1.0,
        stretch: 1.0,
        music_end: Some(music_end),
        phrase: Some(super::phrase_name(home.map_or(0, |(_, r)| r))),
        seamless: false,
    }
}

/// One of the playlist's designs, rendered.
pub struct Design {
    pub anim: Animation,
    pub look: Look,
}

/// The animation frame showing `t` seconds in, at the design's own speed.
fn anim_frame(anim: &Animation, t: f64) -> usize {
    let n = anim.frames.len();
    if n <= 1 {
        return 0;
    }
    let period = f64::from(anim.delay_ms.max(1)) / 1000.0;
    ((t / period + 1e-9).floor() as usize) % n
}

/// `a` and `b` mixed `w` 256ths of the way to `b`, into `out`.
fn blend(a: &[u8], b: &[u8], w: u16, out: &mut Vec<u8>) {
    out.clear();
    out.extend(
        a.iter()
            .zip(b)
            .map(|(&x, &y)| ((u16::from(x) * (256 - w) + u16::from(y) * w + 128) >> 8) as u8),
    );
}

/// The stages of the designs on screen: two at most, each a whole frame's
/// backdrop, made when a design comes on and dropped when it has gone.
struct Stages<'a> {
    layout: Layout,
    designs: &'a [Design],
    title: Option<&'a Caption>,
    site: Option<&'a Caption>,
    made: Vec<(usize, Stage)>,
}

impl Stages<'_> {
    fn keep(&mut self, want: &[usize]) {
        self.made.retain(|(i, _)| want.contains(i));
        for &i in want {
            if !self.made.iter().any(|(k, _)| *k == i) {
                let stage = Stage::new(self.layout, &self.designs[i].look, self.title, self.site);
                self.made.push((i, stage));
            }
        }
    }

    fn get(&self, i: usize) -> &Stage {
        &self
            .made
            .iter()
            .find(|(k, _)| *k == i)
            .expect("keep() was given every design drawn")
            .1
    }
}

/// The frames of a playlist's video: each design on its own backdrop, and
/// over a bridge the next design and its backdrop dissolving in over it.
/// `designs` are the timeline's sections' designs, in order.
pub fn frames<'a>(
    timeline: &'a Timeline,
    designs: &'a [Design],
    layout: Layout,
    title: Option<&'a Caption>,
    site: Option<&'a Caption>,
) -> impl FnMut(usize, &mut Vec<u8>) + 'a {
    assert_eq!(
        designs.len(),
        timeline.sections.len(),
        "one design for each section of the timeline"
    );
    let mut stages = Stages {
        layout,
        designs,
        title,
        site,
        made: Vec::new(),
    };
    let (mut a, mut b) = (Vec::new(), Vec::new());
    let mut drawn = None;
    move |frame, buf| {
        let t = frame as f64 / f64::from(FPS);
        let s = timeline.at(t);
        let w = (s.mix * 256.0).round() as u16;
        let fa = anim_frame(&designs[s.i].anim, t);
        let fb = anim_frame(&designs[s.next].anim, t);
        let key = match w {
            0 => (s.i, fa, s.i, fa, 0),
            256 => (s.next, fb, s.next, fb, 0),
            _ => (s.i, fa, s.next, fb, w),
        };
        if drawn == Some(key) {
            return;
        }
        drawn = Some(key);
        let (i, fi, j, fj, w) = key;
        if w == 0 {
            stages.keep(&[i]);
            stages.get(i).compose(&designs[i].anim.frames[fi], buf);
        } else {
            stages.keep(&[i, j]);
            stages.get(i).compose(&designs[i].anim.frames[fi], &mut a);
            stages.get(j).compose(&designs[j].anim.frames[fj], &mut b);
            blend(&a, &b, w, buf);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use image::RgbImage;

    fn soundtrack(id: &str) -> (Song, Value) {
        let tune = crate::sound::tune_value(id, None).unwrap();
        (crate::sound::chip::parse(&tune).unwrap(), tune)
    }

    #[test]
    fn every_soundtrack_reads_as_a_timeline_of_its_playlist() {
        let playlists = crate::render::templates::library_playlists();
        assert!(!playlists.is_empty());
        for p in &playlists {
            let id = p.soundtrack.as_deref().expect("every playlist has one");
            let (song, tune) = soundtrack(id);
            let tl = Timeline::new(&song, &tune).unwrap();
            let names: Vec<&str> = tl.sections.iter().map(|s| s.design.as_str()).collect();
            assert_eq!(names, p.designs, "{id}");
            // The site counts a step as a sixteenth at the tune's bpm.
            assert!((song.step - 60.0 / song.bpm / 4.0).abs() < 1e-12, "{id}");
            for w in tl.sections.windows(2) {
                assert_eq!(w[0].end, w[1].start, "{id}");
            }
            let last = tl.sections.last().unwrap();
            assert!((last.end - (tl.intro + tl.looped)).abs() < 1e-9, "{id}");
            for s in &tl.sections {
                assert!(s.start < s.fade && s.fade < s.end, "{id} {}", s.design);
            }
        }
    }

    #[test]
    fn the_picture_follows_the_site_players_timeline() {
        let (song, tune) = soundtrack("soundtrack-cozy-nights");
        let tl = Timeline::new(&song, &tune).unwrap();
        let first = &tl.sections[0];
        // Through the intro, the first design alone.
        assert_eq!(
            tl.at(0.0),
            Shown {
                i: 0,
                next: 1,
                mix: 0.0
            }
        );
        assert_eq!(tl.at(tl.intro - 0.01).mix, 0.0);
        // Halfway through its bridge, the next one half over it.
        let mid = tl.at((first.fade + first.end) / 2.0);
        assert_eq!((mid.i, mid.next), (0, 1));
        assert!((mid.mix - 0.5).abs() < 1e-9);
        // Eased: slow at either end of the bridge.
        let quarter = tl.at(first.fade + (first.end - first.fade) / 4.0).mix;
        assert!(quarter < 0.25 && quarter > 0.1, "{quarter}");
        assert_eq!(tl.at(first.end).i, 1);
        // The last design bridges into the first, and the loop starts over.
        let n = tl.sections.len();
        let last = &tl.sections[n - 1];
        let end = tl.at(last.end - 1e-6);
        assert_eq!((end.i, end.next), (n - 1, 0));
        assert!(end.mix > 0.999);
        assert_eq!(tl.at(tl.intro + tl.looped + 1.0).i, 0);
    }

    #[test]
    fn the_video_ends_a_bar_into_the_first_design_and_rings_out() {
        let (song, _) = soundtrack("soundtrack-under-the-water");
        let t = timing(&song);
        let pass = song.intro_seconds() + song.loop_seconds();
        let end = t.music_end.unwrap();
        assert!(
            (end - (pass + 16.0 * song.step)).abs() < 1e-9,
            "{end} {pass}"
        );
        assert_eq!(t.phrase, Some("bar"));
        assert!(t.seconds >= end + RING + FADE - 0.5 / f64::from(FPS));
        assert_eq!(t.frames, (t.seconds * f64::from(FPS)).round() as usize);
        assert!(!t.seamless);
    }

    #[test]
    fn a_soundtrack_whose_sections_do_not_read_is_refused() {
        let (song, tune) = soundtrack("soundtrack-cozy-nights");
        let steps = song.looped.steps as u64;
        let last = tune["sections"].as_array().unwrap().len() - 1;
        type Change = Box<dyn Fn(&mut Value)>;
        let cases: Vec<(&str, Change, &str)> = vec![
            (
                "no sections",
                Box::new(|t| {
                    t.as_object_mut().unwrap().remove("sections");
                }),
                "has no sections",
            ),
            (
                "an empty list",
                Box::new(|t| t["sections"] = Value::Array(vec![])),
                "has no sections",
            ),
            (
                "no design",
                Box::new(|t| {
                    t["sections"][2].as_object_mut().unwrap().remove("design");
                }),
                "section 3 needs a design, a start and a bridge",
            ),
            (
                "no bridge",
                Box::new(|t| {
                    t["sections"][0].as_object_mut().unwrap().remove("bridge");
                }),
                "section 1 needs",
            ),
            (
                "a fraction of a step",
                Box::new(|t| t["sections"][1]["start"] = Value::from(16.5)),
                "section 2 needs",
            ),
            (
                "a negative start",
                Box::new(|t| t["sections"][1]["start"] = Value::from(-16)),
                "section 2 needs",
            ),
            (
                "a bridge before its start",
                Box::new(|t| t["sections"][1]["bridge"] = Value::from(1)),
                "section 2 (",
            ),
            (
                "a next section starting inside a bridge",
                Box::new(|t| t["sections"][2]["start"] = t["sections"][1]["start"].clone()),
                "section 2 (",
            ),
            (
                "a last bridge past the loop",
                Box::new(move |t| t["sections"][last]["bridge"] = Value::from(steps + 16)),
                "out of order",
            ),
        ];
        for (what, change, says) in cases {
            let mut t = tune.clone();
            change(&mut t);
            let e = Timeline::new(&song, &t).unwrap_err().to_string();
            assert!(e.contains(says), "{what}: {e}");
        }
    }

    #[test]
    #[should_panic(expected = "one design for each section")]
    fn frames_need_a_design_for_each_section() {
        let (song, tune) = soundtrack("soundtrack-under-the-water");
        let tl = Timeline::new(&song, &tune).unwrap();
        let layout = Layout::new(super::super::Aspect::Square, false);
        let _ = frames(&tl, &[plain([0, 0, 0], 1)], layout, None, None);
    }

    /// site/timeline.js's `timeline()` and `frameAt()`, run by node on the
    /// built-in soundtracks at `times[k]` for soundtrack `k`.
    fn site_timelines(ids: &[&str], times: &[Vec<f64>]) -> Option<Value> {
        let module = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("site/timeline.js");
        let script = format!(
            "import {{ timeline, frameAt }} from {url};\n\
             let input = '';\n\
             for await (const chunk of process.stdin) input += chunk;\n\
             const {{ tunes, times }} = JSON.parse(input);\n\
             console.log(JSON.stringify(tunes.map((t, k) => {{\n\
               const tl = timeline(t);\n\
               return {{ tl, at: times[k].map((x) => frameAt(tl, x)) }};\n\
             }})));",
            url = serde_json::to_string(&format!("file://{}", module.display())).unwrap()
        );
        let tunes: Vec<Value> = ids
            .iter()
            .map(|id| crate::sound::tune_value(id, None).unwrap())
            .collect();
        let input = serde_json::json!({ "tunes": tunes, "times": times }).to_string();
        let mut child = std::process::Command::new("node")
            .args(["--input-type=module", "-e", &script])
            .stdin(std::process::Stdio::piped())
            .stdout(std::process::Stdio::piped())
            .spawn()
            .ok()?;
        use std::io::Write;
        child.stdin.take()?.write_all(input.as_bytes()).ok()?;
        let out = child.wait_with_output().ok()?;
        assert!(out.status.success(), "node could not run site/timeline.js");
        Some(serde_json::from_slice(&out.stdout).unwrap())
    }

    #[test]
    fn the_timeline_is_the_site_players_to_the_microsecond() {
        let playlists = crate::render::templates::library_playlists();
        let ids: Vec<&str> = playlists
            .iter()
            .filter_map(|p| p.soundtrack.as_deref())
            .collect();
        let mut ours = Vec::new();
        let mut times = Vec::new();
        for id in &ids {
            let (song, tune) = soundtrack(id);
            let tl = Timeline::new(&song, &tune).unwrap();
            // Every section's start, bridge, quarter, middle and end, just
            // either side, and a sweep through two passes of the loop.
            let mut t = vec![0.0, tl.intro - 1e-6, tl.intro + 1e-6];
            for s in &tl.sections {
                for x in [s.start, s.fade, s.end] {
                    t.extend([x - 1e-6, x + 1e-6]);
                }
                let span = s.end - s.fade;
                t.extend([
                    s.fade + span / 4.0,
                    s.fade + span / 2.0,
                    s.fade + span * 0.9,
                ]);
            }
            let whole = tl.intro + 2.0 * tl.looped;
            t.extend((0..400).map(|k| whole * (k as f64 + 0.5) / 400.0));
            ours.push(tl);
            times.push(t);
        }
        let Some(site) = site_timelines(&ids, &times) else {
            eprintln!("skipped: no node to run site/timeline.js");
            return;
        };
        for (k, id) in ids.iter().enumerate() {
            let theirs = &site[k];
            let tl = &ours[k];
            let close = |a: f64, b: &Value| (a - b.as_f64().unwrap()).abs() < 1e-6;
            assert!(close(tl.intro, &theirs["tl"]["intro"]), "{id} intro");
            assert!(close(tl.looped, &theirs["tl"]["loop"]), "{id} loop");
            let sections = theirs["tl"]["sections"].as_array().unwrap();
            assert_eq!(sections.len(), tl.sections.len(), "{id}");
            for (s, j) in tl.sections.iter().zip(sections) {
                assert_eq!(j["design"], s.design.as_str(), "{id}");
                for (ours, key) in [(s.start, "start"), (s.fade, "fade"), (s.end, "end")] {
                    assert!(close(ours, &j[key]), "{id} {} {key}", s.design);
                }
            }
            for (t, f) in times[k].iter().zip(theirs["at"].as_array().unwrap()) {
                let s = tl.at(*t);
                assert_eq!(
                    (s.i as u64, s.next as u64),
                    (f["i"].as_u64().unwrap(), f["next"].as_u64().unwrap()),
                    "{id} at {t}"
                );
                assert!(
                    close(s.mix, &f["mix"]),
                    "{id} at {t}: {} {}",
                    s.mix,
                    f["mix"]
                );
            }
        }
    }

    fn plain(colour: [u8; 3], frames: usize) -> Design {
        let anim = Animation {
            frames: (0..frames)
                .map(|k| RgbImage::from_pixel(64, 64, image::Rgb([colour[0], colour[1], k as u8])))
                .collect(),
            delay_ms: 100,
        };
        Design {
            look: Look {
                top: colour,
                bottom: colour,
                glow: None,
            },
            anim,
        }
    }

    #[test]
    fn over_a_bridge_the_next_design_and_its_backdrop_dissolve_in() {
        let tl = Timeline {
            intro: 0.0,
            looped: 4.0,
            sections: vec![
                Section {
                    design: "a".into(),
                    start: 0.0,
                    fade: 1.0,
                    end: 2.0,
                },
                Section {
                    design: "b".into(),
                    start: 2.0,
                    fade: 3.0,
                    end: 4.0,
                },
            ],
        };
        let designs = [plain([200, 0, 0], 1), plain([0, 0, 200], 3)];
        let layout = Layout::new(super::super::Aspect::Square, false);
        let mut draw = frames(&tl, &designs, layout, None, None);
        let pixel = |buf: &[u8], x: u32, y: u32| {
            let i = ((y * layout.width + x) * 3) as usize;
            [buf[i], buf[i + 1], buf[i + 2]]
        };
        let (cx, cy) = (
            layout.panel.0 + layout.panel_side() / 2,
            layout.panel.1 + layout.panel_side() / 2,
        );
        let mut buf = Vec::new();
        draw(0, &mut buf);
        assert_eq!(buf.len(), (layout.width * layout.height * 3) as usize);
        assert_eq!(pixel(&buf, cx, cy), [200, 0, 0]);
        let corner = pixel(&buf, 2, 2);
        // Halfway through the bridge, at 1.5 s: half of each, panel and
        // backdrop alike.
        draw(45, &mut buf);
        assert_eq!(pixel(&buf, cx, cy), [100, 0, 0]);
        let back = pixel(&buf, 2, 2);
        assert!(
            back[0] < corner[0] && back[2] > corner[2],
            "{back:?} {corner:?}"
        );
        // The second design alone, on its own backdrop, animating at its
        // own speed: 100 ms a frame, three frames.
        draw(63, &mut buf);
        assert_eq!(pixel(&buf, cx, cy), [0, 0, 0]);
        draw(66, &mut buf);
        assert_eq!(pixel(&buf, cx, cy), [0, 0, 1]);
        assert_eq!(pixel(&buf, 2, 2)[2], designs[1].look.top[2]);
    }
}
