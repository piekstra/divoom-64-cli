//! What the panel showed, read from camera frames: the panel in each frame
//! shrunk to a small grid of mean colours, the timeline cut where the
//! picture changed, the pieces grouped by look, and each look named after
//! the nearest known design.
//!
//! A design's own animation changes frames too. A cut needs a change well
//! above the median change between consecutive frames, a short piece
//! between two showings of the same look is that look animating, and two
//! pieces are the same picture when every frame of one has a near twin in
//! the other.

use image::RgbImage;
use serde::Serialize;

/// Cells a side when frames are compared with each other.
pub const GRID: usize = 16;
/// Cells a side when a frame is compared with a known design's render:
/// coarser, so a crop a few pixels off still lines up.
pub const MATCH_GRID: usize = 12;
/// The least change between frames that starts a new segment: the mean
/// difference per colour channel, 0-255. A clock's minute turning over
/// stays under it.
pub const MIN_CUT: f32 = 12.0;
/// A change this many times the median change between consecutive frames
/// starts a new segment, so a design's own animation does not.
pub const CUT_FACTOR: f32 = 4.0;
/// A change this big always starts a new segment. Without it, frames
/// taken slower than the panel changes (each one a new picture) would put
/// the median itself among the changes. A design animating this much is
/// cut too, and joined again when its pieces look alike.
pub const MAX_CUT: f32 = 30.0;
/// A piece shorter than this is a moment of something else: a frame caught
/// mid-change, or a design's own flash.
const BLIP_SECONDS: f64 = 1.0;
/// A frame caught mid-change lies between the pictures on either side of
/// it: its distances to the two add up to about the distance between them.
const BLEND_SLACK: f32 = 1.25;
/// A known design scoring below this is not named: the picture is unknown.
pub const MATCH_MIN: f32 = 0.6;
/// Grids whose cells vary by about this much (pooled standard deviation,
/// 0-255) or less are plain: one colour and noise.
const FLAT: f32 = 4.0;

/// A rectangle in a camera frame, in pixels.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
pub struct Crop {
    pub x: u32,
    pub y: u32,
    pub w: u32,
    pub h: u32,
}

impl Crop {
    pub fn whole(w: u32, h: u32) -> Self {
        Crop { x: 0, y: 0, w, h }
    }

    /// `x,y,w,h` in pixels, or `None` for `auto`.
    pub fn parse(s: &str) -> Result<Option<Crop>, String> {
        let s = s.trim();
        if s.eq_ignore_ascii_case("auto") {
            return Ok(None);
        }
        let bad = || format!("the crop is x,y,w,h in pixels or auto, not `{s}`");
        let v: Vec<u32> = s
            .split(',')
            .map(|n| n.trim().parse::<u32>())
            .collect::<Result<_, _>>()
            .map_err(|_| bad())?;
        let [x, y, w, h] = v[..] else {
            return Err(bad());
        };
        if w < 8 || h < 8 {
            return Err(format!("the crop `{s}` is under 8 pixels a side"));
        }
        Ok(Some(Crop { x, y, w, h }))
    }

    /// Whether it lies inside a `w`×`h` frame.
    pub fn fits(&self, w: u32, h: u32) -> bool {
        self.x as u64 + self.w as u64 <= w as u64 && self.y as u64 + self.h as u64 <= h as u64
    }

    pub fn text(&self) -> String {
        format!("{},{},{},{}", self.x, self.y, self.w, self.h)
    }

    /// The part inside a margin of `MATCH_INSET` of each side: what is
    /// compared with a known design, so a crop a little off, taking in some
    /// of the room or missing some of the panel, still compares the same
    /// part of the picture.
    pub fn inner(&self) -> Crop {
        let (mx, my) = (self.w / MATCH_INSET, self.h / MATCH_INSET);
        Crop {
            x: self.x + mx,
            y: self.y + my,
            w: self.w - 2 * mx,
            h: self.h - 2 * my,
        }
    }
}

/// A known design is compared within all but 1/16 of each side.
const MATCH_INSET: u32 = 16;

/// The mean colour of each cell of an `n`×`n` grid laid over `crop` of
/// `img`, row by row, three values (0-255) a cell. `crop` must fit `img`.
pub fn cells(img: &RgbImage, crop: Crop, n: usize) -> Vec<f32> {
    let n32 = n as u32;
    let stride = img.width() as usize * 3;
    let raw = img.as_raw();
    let mut out = vec![0.0; n * n * 3];
    for gy in 0..n32 {
        let y0 = crop.y + gy * crop.h / n32;
        let y1 = (crop.y + (gy + 1) * crop.h / n32).max(y0 + 1);
        for gx in 0..n32 {
            let x0 = crop.x + gx * crop.w / n32;
            let x1 = (crop.x + (gx + 1) * crop.w / n32).max(x0 + 1);
            let mut sum = [0u64; 3];
            for y in y0..y1 {
                let row = &raw[y as usize * stride..];
                for x in x0..x1 {
                    let p = &row[x as usize * 3..x as usize * 3 + 3];
                    sum[0] += p[0] as u64;
                    sum[1] += p[1] as u64;
                    sum[2] += p[2] as u64;
                }
            }
            let k = ((y1 - y0) * (x1 - x0)) as f32;
            let i = (gy * n32 + gx) as usize * 3;
            for c in 0..3 {
                out[i + c] = sum[c] as f32 / k;
            }
        }
    }
    out
}

/// How different two grids are: the mean difference per colour channel, 0-255.
pub fn change(a: &[f32], b: &[f32]) -> f32 {
    if a.is_empty() {
        return 0.0;
    }
    a.iter().zip(b).map(|(x, y)| (x - y).abs()).sum::<f32>() / a.len() as f32
}

fn median(v: &[f32]) -> f32 {
    if v.is_empty() {
        return 0.0;
    }
    let mut s = v.to_vec();
    s.sort_by(f32::total_cmp);
    let m = s.len() / 2;
    if s.len() % 2 == 1 {
        s[m]
    } else {
        (s[m - 1] + s[m]) / 2.0
    }
}

/// Up to `k` of `items`, evenly spread, the first always among them.
pub fn spread<T: Copy>(items: &[T], k: usize) -> Vec<T> {
    if items.len() <= k || k == 0 {
        return items.to_vec();
    }
    (0..k).map(|i| items[i * items.len() / k]).collect()
}

/// The mean over `a`'s frames of the change to the nearest of `b`'s.
fn nearest_mean(t: &[Vec<f32>], a: &[usize], b: &[usize]) -> f32 {
    let total: f32 = a
        .iter()
        .map(|&i| {
            b.iter()
                .map(|&j| change(&t[i], &t[j]))
                .fold(f32::INFINITY, f32::min)
        })
        .sum();
    total / a.len().max(1) as f32
}

/// How far apart two sets of frames look: small when every frame of one
/// has a near twin in the other, so a short showing of an animated design
/// is near a long one that went through its whole loop.
fn set_change(t: &[Vec<f32>], a: &[usize], b: &[usize]) -> f32 {
    nearest_mean(t, a, b).min(nearest_mean(t, b, a))
}

/// A stretch of consecutive frames showing one picture.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Run {
    pub first: usize,
    pub last: usize,
    pub picture: usize,
}

impl Run {
    pub fn len(&self) -> usize {
        self.last - self.first + 1
    }
}

/// What the panel showed over the frames.
#[derive(Debug, Clone)]
pub struct Timeline {
    /// The median change between consecutive frames: the camera's noise
    /// plus the designs' own animation.
    pub median_change: f32,
    /// The change that started a new segment.
    pub threshold: f32,
    pub runs: Vec<Run>,
    /// Each picture's frames, pictures in order of first appearance.
    pub pictures: Vec<Vec<usize>>,
}

/// Cut `grids` (one per frame, `fps` frames a second) into runs where the
/// picture changed, and group the runs by look. `threshold` overrides the
/// change that cuts.
pub fn timeline(grids: &[Vec<f32>], fps: f64, threshold: Option<f32>) -> Timeline {
    let n = grids.len();
    let changes: Vec<f32> = (1..n).map(|i| change(&grids[i], &grids[i - 1])).collect();
    let median_change = median(&changes);
    let threshold = threshold.unwrap_or((CUT_FACTOR * median_change).clamp(MIN_CUT, MAX_CUT));
    if n == 0 {
        return Timeline {
            median_change,
            threshold,
            runs: vec![],
            pictures: vec![],
        };
    }

    let mut segs: Vec<(usize, usize)> = Vec::new();
    let mut start = 0;
    for i in 1..n {
        if changes[i - 1] > threshold {
            segs.push((start, i - 1));
            start = i;
        }
    }
    segs.push((start, n - 1));

    // A blip of frames lying between the pictures on either side is the
    // change itself, caught mid-way: each frame goes to the side it is
    // nearer, keeping both sides in one piece.
    let blip = (fps * BLIP_SECONDS).floor() as usize;
    let mut i = 1;
    while i + 1 < segs.len() {
        let (f, l) = segs[i];
        if l - f + 1 < blip {
            let a = &grids[segs[i - 1].1];
            let b = &grids[segs[i + 1].0];
            let ab = change(a, b);
            let between = (f..=l).all(|k| {
                change(&grids[k], a) + change(&grids[k], b)
                    <= BLEND_SLACK * ab + 2.0 * median_change
            });
            if between {
                let j = (f..=l)
                    .find(|&k| change(&grids[k], b) < change(&grids[k], a))
                    .unwrap_or(l + 1);
                segs[i - 1].1 = j - 1;
                segs[i + 1].0 = j;
                segs.remove(i);
                continue;
            }
        }
        i += 1;
    }

    // Group the pieces by look, each against the pictures seen so far.
    let mut pictures: Vec<Vec<usize>> = Vec::new();
    let mut seg_pic: Vec<usize> = Vec::new();
    for &(f, l) in &segs {
        let frames: Vec<usize> = (f..=l).collect();
        let mine = spread(&frames, 16);
        let nearest = pictures
            .iter()
            .enumerate()
            .map(|(p, pf)| (p, set_change(grids, &mine, &spread(pf, 32))))
            .min_by(|a, b| a.1.total_cmp(&b.1));
        match nearest {
            Some((p, d)) if d <= threshold => {
                pictures[p].extend(frames);
                seg_pic.push(p);
            }
            _ => {
                pictures.push(frames);
                seg_pic.push(pictures.len() - 1);
            }
        }
    }

    // A blip between two showings of the same picture is that picture
    // animating: a flash, a sprite passing.
    for i in 1..segs.len().saturating_sub(1) {
        let (f, l) = segs[i];
        if l - f + 1 < blip && seg_pic[i - 1] == seg_pic[i + 1] {
            seg_pic[i] = seg_pic[i - 1];
        }
    }

    // Join neighbours showing the same picture, then number the pictures
    // in order of first appearance.
    let mut runs: Vec<Run> = Vec::new();
    for (&(f, l), &p) in segs.iter().zip(&seg_pic) {
        match runs.last_mut() {
            Some(r) if r.picture == p => r.last = l,
            _ => runs.push(Run {
                first: f,
                last: l,
                picture: p,
            }),
        }
    }
    let mut order: Vec<usize> = Vec::new();
    for r in &runs {
        if !order.contains(&r.picture) {
            order.push(r.picture);
        }
    }
    let mut pictures: Vec<Vec<usize>> = vec![Vec::new(); order.len()];
    for r in &mut runs {
        r.picture = order
            .iter()
            .position(|&p| p == r.picture)
            .expect("every run's picture is in the order");
        pictures[r.picture].extend(r.first..=r.last);
    }
    Timeline {
        median_change,
        threshold,
        runs,
        pictures,
    }
}

/// The frame among `frames` that looks most like the rest of them.
pub fn medoid(grids: &[Vec<f32>], frames: &[usize]) -> usize {
    let s = spread(frames, 60);
    let cost = |i: usize| s.iter().map(|&j| change(&grids[i], &grids[j])).sum::<f32>();
    s.iter()
        .copied()
        .min_by(|&a, &b| cost(a).total_cmp(&cost(b)))
        .unwrap_or(0)
}

/// A picture's name: A to Z, then AA, AB…
pub fn label(i: usize) -> String {
    let mut n = i;
    let mut s = Vec::new();
    loop {
        s.push(b'A' + (n % 26) as u8);
        if n < 26 {
            break;
        }
        n = n / 26 - 1;
    }
    s.reverse();
    String::from_utf8(s).expect("A to Z are ASCII")
}

// ---------------------------------------------------------------------------
// Finding the panel
// ---------------------------------------------------------------------------

/// How unlike the room each part of the frame got, over the frames given.
/// A panel's lit LEDs are coloured, and coloured unlike the room around
/// them, even where a design is dark (a night sky is blue next to a warm
/// wall). Brightness would not do: a wall in daylight is brighter than a
/// panel, whose LEDs have dark gaps between them. Those gaps give the panel
/// a fine texture, which the light it throws on a shelf below lacks.
pub struct PanelMap {
    w: usize,
    h: usize,
    cell: u32,
    frame: (u32, u32),
    /// Each cell's greatest difference from the room's colour.
    v: Vec<f32>,
    /// Each cell's greatest texture: the mean difference in brightness
    /// between pixels a step apart.
    tex: Vec<f32>,
}

/// The least difference from the room's colour (red against green plus
/// yellow against blue, 0-255 a channel) a part of the panel shows: a
/// camera's colour noise stays under it, and so does a dark thing in a
/// warm room, about 16 on a camera's view.
const MIN_APART: f32 = 24.0;
/// How many times the room's typical difference from its own colour a
/// part of the panel shows.
const ROOM_FACTOR: f32 = 3.0;
/// Lit parts this many cells or fewer from the panel found so far are part
/// of it: a design's dark band between them is still the panel.
const NEAR_CELLS: usize = 4;
/// An end row or column of the box found with less than this share of the
/// box's typical texture is not the panel: on a 1280-wide camera view, the
/// panel's LEDs and the gaps between them gave 10 to 18, and the panel's
/// light on the surface below it about 1.
const SMOOTH: f32 = 1.0 / 3.0;

impl PanelMap {
    /// For frames of `w`×`h`, in cells of about 8 pixels at 1280 wide.
    pub fn new(w: u32, h: u32) -> Self {
        let cell = (w / 160).max(1);
        let (mw, mh) = ((w / cell) as usize, (h / cell) as usize);
        PanelMap {
            w: mw,
            h: mh,
            cell,
            frame: (w, h),
            v: vec![0.0; mw * mh],
            tex: vec![0.0; mw * mh],
        }
    }

    /// Take in one frame (of the size given to `new`).
    pub fn add(&mut self, img: &RgbImage) {
        let (c, w, h) = (self.cell, self.w, self.h);
        let k = (c * c) as f32;
        // Each cell's colour as red against green and yellow against blue.
        let opp: Vec<[f32; 2]> = (0..w * h)
            .map(|i| {
                let (x0, y0) = ((i % w) as u32 * c, (i / w) as u32 * c);
                let mut s = [0u32; 3];
                for y in y0..y0 + c {
                    for x in x0..x0 + c {
                        let p = img.get_pixel(x, y).0;
                        s[0] += p[0] as u32;
                        s[1] += p[1] as u32;
                        s[2] += p[2] as u32;
                    }
                }
                let [r, g, b] = s.map(|v| v as f32 / k);
                [r - g, (r + g) / 2.0 - b]
            })
            .collect();
        // The room's colour, in this frame's light.
        let room = |ch: usize| median(&self.ring(&opp.iter().map(|o| o[ch]).collect::<Vec<_>>()));
        let (rg, yb) = (room(0), room(1));
        for (v, o) in self.v.iter_mut().zip(&opp) {
            *v = v.max((o[0] - rg).abs() + (o[1] - yb).abs());
        }

        // Texture, at a step of 2 pixels at 1280 wide: an LED's dot and the
        // gap beside it, for a panel half the frame's height.
        let (fw, fh) = self.frame;
        let step = (fw / 640).max(1);
        let lum = |x: u32, y: u32| {
            let p = img.get_pixel(x, y).0;
            p[0].max(p[1]).max(p[2]) as i32
        };
        for (i, t) in self.tex.iter_mut().enumerate() {
            let (x0, y0) = ((i % w) as u32 * c, (i / w) as u32 * c);
            let (mut sum, mut n) = (0i32, 0i32);
            for y in y0..(y0 + c).min(fh - step) {
                for x in x0..(x0 + c).min(fw - step) {
                    let v = lum(x, y);
                    sum += (v - lum(x + step, y)).abs() + (v - lum(x, y + step)).abs();
                    n += 1;
                }
            }
            if n > 0 {
                *t = t.max(sum as f32 / n as f32);
            }
        }
    }

    /// The panel: the biggest region unlike the room, with such parts near
    /// it, as a bounding box; `None` when nothing stands out.
    pub fn panel(&self) -> Option<Crop> {
        // The room's own spread of colour sets the bar. A cut between two
        // groups of values, as Otsu's method makes, falls between a fire and
        // the night sky above it, and loses the sky.
        let t = (ROOM_FACTOR * median(&self.ring(&self.v))).max(MIN_APART);
        let mut mask: Vec<bool> = self.v.iter().map(|&v| v > t).collect();
        // Close the small gaps between lit LEDs and lit parts.
        mask = self.erode(&self.dilate(&mask, 2), 2);
        let (w, h) = (self.w, self.h);
        let mut parts = self.regions(&mask);
        parts.sort_by_key(|p| std::cmp::Reverse(p.0));
        let (mut area, mut bb) = *parts.first()?;
        let mut taken = vec![false; parts.len()];
        taken[0] = true;
        loop {
            let mut grew = false;
            for (k, &(a, b)) in parts.iter().enumerate() {
                if taken[k] || a < 3 {
                    continue;
                }
                let gap = |lo0: usize, hi0: usize, lo1: usize, hi1: usize| {
                    lo1.saturating_sub(hi0).max(lo0.saturating_sub(hi1))
                };
                let near = gap(bb[0], bb[2], b[0], b[2]) <= NEAR_CELLS
                    && gap(bb[1], bb[3], b[1], b[3]) <= NEAR_CELLS;
                if near {
                    taken[k] = true;
                    area += a;
                    bb = [
                        bb[0].min(b[0]),
                        bb[1].min(b[1]),
                        bb[2].max(b[2]),
                        bb[3].max(b[3]),
                    ];
                    grew = true;
                }
            }
            if !grew {
                break;
            }
        }
        let [x0, y0, x1, y1] = self.trim_smooth(bb);
        if area * 200 < w * h || x1 - x0 < 3 || y1 - y0 < 3 {
            return None;
        }
        let c = self.cell;
        let crop = Crop {
            x: x0 as u32 * c,
            y: y0 as u32 * c,
            w: ((x1 - x0 + 1) as u32 * c).min(self.frame.0 - x0 as u32 * c),
            h: ((y1 - y0 + 1) as u32 * c).min(self.frame.1 - y0 as u32 * c),
        };
        Some(crop)
    }

    /// `bb` (x0, y0, x1, y1) without the rows and columns at its ends that
    /// are smooth beside the rest: the panel's light on what is around it.
    fn trim_smooth(&self, bb: [usize; 4]) -> [usize; 4] {
        let [mut x0, mut y0, mut x1, mut y1] = bb;
        let w = self.w;
        let row = |y: usize, x0: usize, x1: usize| {
            (x0..=x1).map(|x| self.tex[y * w + x]).sum::<f32>() / (x1 - x0 + 1) as f32
        };
        let col = |x: usize, y0: usize, y1: usize| {
            (y0..=y1).map(|y| self.tex[y * w + x]).sum::<f32>() / (y1 - y0 + 1) as f32
        };
        let rows: Vec<f32> = (y0..=y1).map(|y| row(y, x0, x1)).collect();
        let bar = SMOOTH * median(&rows);
        while y1 > y0 + 3 && row(y0, x0, x1) < bar {
            y0 += 1;
        }
        while y1 > y0 + 3 && row(y1, x0, x1) < bar {
            y1 -= 1;
        }
        let cols: Vec<f32> = (x0..=x1).map(|x| col(x, y0, y1)).collect();
        let bar = SMOOTH * median(&cols);
        while x1 > x0 + 3 && col(x0, y0, y1) < bar {
            x0 += 1;
        }
        while x1 > x0 + 3 && col(x1, y0, y1) < bar {
            x1 -= 1;
        }
        [x0, y0, x1, y1]
    }

    /// The values of `v` (one per cell) in the frame's outer eighth, which
    /// is mostly room: the panel seldom fills it.
    fn ring(&self, v: &[f32]) -> Vec<f32> {
        let (w, h) = (self.w, self.h);
        v.iter()
            .enumerate()
            .filter(|&(i, _)| {
                let (x, y) = (i % w, i / w);
                x < w / 8 || x >= w - w / 8 || y < h / 8 || y >= h - h / 8
            })
            .map(|(_, &x)| x)
            .collect()
    }

    /// The connected regions of `mask`: each one's size in cells and its
    /// bounding box (x0, y0, x1, y1).
    fn regions(&self, mask: &[bool]) -> Vec<(usize, [usize; 4])> {
        let (w, h) = (self.w, self.h);
        let mut seen = vec![false; w * h];
        let mut out = Vec::new();
        for start in 0..w * h {
            if !mask[start] || seen[start] {
                continue;
            }
            let mut stack = vec![start];
            seen[start] = true;
            let (mut area, mut bb) = (0usize, [usize::MAX, usize::MAX, 0, 0]);
            while let Some(i) = stack.pop() {
                let (x, y) = (i % w, i / w);
                area += 1;
                bb = [bb[0].min(x), bb[1].min(y), bb[2].max(x), bb[3].max(y)];
                let next = [
                    (x > 0).then(|| i - 1),
                    (x + 1 < w).then(|| i + 1),
                    (y > 0).then(|| i - w),
                    (y + 1 < h).then(|| i + w),
                ];
                for j in next.into_iter().flatten() {
                    if mask[j] && !seen[j] {
                        seen[j] = true;
                        stack.push(j);
                    }
                }
            }
            out.push((area, bb));
        }
        out
    }

    fn dilate(&self, m: &[bool], r: usize) -> Vec<bool> {
        self.morph(m, r, true)
    }

    fn erode(&self, m: &[bool], r: usize) -> Vec<bool> {
        self.morph(m, r, false)
    }

    /// Dilate (any neighbour within `r` set) or erode (every neighbour
    /// within `r` inside the map set).
    fn morph(&self, m: &[bool], r: usize, dilate: bool) -> Vec<bool> {
        let (w, h) = (self.w, self.h);
        let mut out = vec![false; w * h];
        for y in 0..h {
            for x in 0..w {
                let ys = y.saturating_sub(r)..=(y + r).min(h - 1);
                let mut any = false;
                let mut all = true;
                for yy in ys {
                    for xx in x.saturating_sub(r)..=(x + r).min(w - 1) {
                        let v = m[yy * w + xx];
                        any |= v;
                        all &= v;
                    }
                }
                out[y * w + x] = if dilate { any } else { all };
            }
        }
        out
    }
}

// ---------------------------------------------------------------------------
// Naming pictures after known designs
// ---------------------------------------------------------------------------

/// A design the panel may be showing: its frames as `pixoo preview` renders
/// them, as `MATCH_GRID` grids.
pub struct Known {
    pub name: String,
    grids: Vec<Vec<f32>>,
}

impl Known {
    pub fn new(name: &str, frames: &[RgbImage]) -> Self {
        let grids = frames
            .iter()
            .map(|f| match_cells(f, Crop::whole(f.width(), f.height())))
            .collect();
        Known {
            name: name.to_string(),
            grids,
        }
    }
}

/// The grid a frame is compared with known designs by: `MATCH_GRID` cells
/// a side over the inner part of `crop`.
pub fn match_cells(img: &RgbImage, crop: Crop) -> Vec<f32> {
    cells(img, crop.inner(), MATCH_GRID)
}

/// The known design nearest to a picture.
#[derive(Debug, Clone, PartialEq, Serialize)]
pub struct Match {
    /// The design's name, or `unknown` when none scored `MATCH_MIN`.
    pub design: String,
    /// The nearest design's score, 0-1.
    pub confidence: f32,
    /// The nearest design when it was not close enough to name.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub nearest: Option<String>,
}

/// Name the picture seen in `seen` (`MATCH_GRID` grids of some of its
/// frames) after the nearest of `known`. `None` when nothing is known.
pub fn best_match(seen: &[Vec<f32>], known: &[Known]) -> Option<Match> {
    let score = |k: &Known| {
        seen.iter()
            .map(|s| {
                k.grids
                    .iter()
                    .map(|d| similarity(s, d))
                    .fold(0.0f32, f32::max)
            })
            .sum::<f32>()
            / seen.len().max(1) as f32
    };
    let (k, s) = known
        .iter()
        .map(|k| (k, score(k)))
        .max_by(|a, b| a.1.total_cmp(&b.1))?;
    let confidence = (s * 100.0).round() / 100.0;
    Some(if s >= MATCH_MIN {
        Match {
            design: k.name.clone(),
            confidence,
            nearest: None,
        }
    } else {
        Match {
            design: "unknown".into(),
            confidence,
            nearest: Some(k.name.clone()),
        }
    })
}

/// Each channel's mean, and the cells' spread around them (pooled standard
/// deviation over the three channels).
fn stats(v: &[f32]) -> ([f32; 3], f32) {
    let cells = (v.len() / 3).max(1) as f32;
    let mut m = [0.0f32; 3];
    for (i, x) in v.iter().enumerate() {
        m[i % 3] += x;
    }
    m.iter_mut().for_each(|x| *x /= cells);
    let var = v
        .iter()
        .enumerate()
        .map(|(i, x)| (x - m[i % 3]).powi(2))
        .sum::<f32>()
        / v.len().max(1) as f32;
    (m, var.sqrt())
}

/// How much a camera's view of the panel (`seen`) looks like a render
/// (`design`), 0-1. Mostly the pattern: the correlation of the two grids,
/// each channel taken about its own mean, so the camera's exposure and
/// colour balance do not count. The spreads carry a floor (`FLAT`), as
/// SSIM's constants do, so noise on a plain view does not correlate with
/// anything; two plain grids agree. Then the overall colour: a fifth of
/// the score, most of it when both are plain, since then it is all there is.
fn similarity(seen: &[f32], design: &[f32]) -> f32 {
    let (sm, ss) = stats(seen);
    let (dm, ds) = stats(design);
    let cov = seen
        .iter()
        .zip(design)
        .enumerate()
        .map(|(i, (s, d))| (s - sm[i % 3]) * (d - dm[i % 3]))
        .sum::<f32>()
        / seen.len().max(1) as f32;
    let floor = FLAT * FLAT;
    let r = cov / ((ss * ss + floor) * (ds * ds + floor)).sqrt();
    let plain = floor / (ss * ss + floor) * floor / (ds * ds + floor);
    let pattern = (r.max(0.0) + plain).min(1.0);
    // The hue without its grey part: a camera's glare adds grey, and a
    // render's saturation boost takes it away. A colour near grey has
    // next to no hue.
    let hue = |m: [f32; 3]| {
        let lo = m[0].min(m[1]).min(m[2]);
        let c = [m[0] - lo, m[1] - lo, m[2] - lo];
        let t = (c[0] + c[1] + c[2]).max(120.0);
        [c[0] / t, c[1] / t, c[2] / t]
    };
    let (a, b) = (hue(sm), hue(dm));
    let apart = (a[0] - b[0]).abs() + (a[1] - b[1]).abs() + (a[2] - b[2]).abs();
    let colour = 1.0 - (apart / 0.5).clamp(0.0, 1.0);
    let w = 0.2 + 0.6 * plain;
    (1.0 - w) * pattern + w * colour
}

#[cfg(test)]
mod tests {
    use super::*;
    use image::Rgb;

    /// A small deterministic noise source, so the tests repeat exactly.
    struct Noise(u64);
    impl Noise {
        fn next(&mut self) -> f32 {
            self.0 ^= self.0 << 13;
            self.0 ^= self.0 >> 7;
            self.0 ^= self.0 << 17;
            (self.0 % 10_000) as f32 / 10_000.0
        }
        /// -amp..amp
        fn jitter(&mut self, amp: f32) -> f32 {
            (self.next() * 2.0 - 1.0) * amp
        }
    }

    /// Three designs a panel might show, 64×64, with an animation phase:
    /// a red field with a flickering ember, a blue-and-white checker with a
    /// sprite walking across, green stripes with a blinking dot.
    fn design(which: char, phase: u32) -> RgbImage {
        RgbImage::from_fn(64, 64, |x, y| match which {
            'A' => {
                let ember = (28..36).contains(&x) && (44..52).contains(&y);
                if ember && phase.is_multiple_of(2) {
                    Rgb([250, 200, 60])
                } else {
                    Rgb([180, 40, 30])
                }
            }
            'B' => {
                let sx = (phase * 6) % 56;
                if (sx..sx + 8).contains(&x) && (4..12).contains(&y) {
                    Rgb([240, 220, 40])
                } else if ((x / 8) + (y / 8)) % 2 == 0 {
                    Rgb([30, 60, 200])
                } else {
                    Rgb([230, 230, 230])
                }
            }
            'C' => {
                if (2..6).contains(&x) && (2..6).contains(&y) && phase.is_multiple_of(3) {
                    Rgb([255, 255, 255])
                } else if (y / 4) % 2 == 0 {
                    Rgb([40, 170, 70])
                } else {
                    Rgb([10, 50, 20])
                }
            }
            _ => Rgb([0, 0, 0]),
        })
    }

    /// How a camera sees a design: duller and tinted, with noise.
    fn seen(img: &RgbImage, n: &mut Noise) -> RgbImage {
        let gain = [0.8, 0.72, 0.65];
        RgbImage::from_fn(img.width(), img.height(), |x, y| {
            let p = img.get_pixel(x, y).0;
            Rgb(std::array::from_fn(|c| {
                (p[c] as f32 * gain[c] + 18.0 + n.jitter(10.0)).clamp(0.0, 255.0) as u8
            }))
        })
    }

    fn grid_of(img: &RgbImage) -> Vec<f32> {
        cells(img, Crop::whole(img.width(), img.height()), GRID)
    }

    /// Frames for a sequence of (design, frame count), each animating.
    fn frames(seq: &[(char, usize)], n: &mut Noise) -> Vec<Vec<f32>> {
        let mut out = Vec::new();
        for &(d, k) in seq {
            for p in 0..k {
                out.push(grid_of(&seen(&design(d, p as u32), n)));
            }
        }
        out
    }

    fn summary(t: &Timeline) -> Vec<(String, usize)> {
        t.runs.iter().map(|r| (label(r.picture), r.len())).collect()
    }

    fn runs(v: &[(&str, usize)]) -> Vec<(String, usize)> {
        v.iter().map(|(l, k)| (l.to_string(), *k)).collect()
    }

    #[test]
    fn a_crop_is_four_numbers_or_auto() {
        assert_eq!(Crop::parse("auto").unwrap(), None);
        assert_eq!(Crop::parse(" AUTO ").unwrap(), None);
        assert_eq!(
            Crop::parse("285, 150,600,550").unwrap(),
            Some(Crop {
                x: 285,
                y: 150,
                w: 600,
                h: 550
            })
        );
        for bad in [
            "",
            "1,2,3",
            "1,2,3,4,5",
            "a,b,c,d",
            "-1,0,10,10",
            "0,0,4,40",
        ] {
            assert!(Crop::parse(bad).is_err(), "{bad}");
        }
        let c = Crop::parse("1200,0,80,80").unwrap().unwrap();
        assert!(c.fits(1280, 720));
        assert!(!c.fits(1279, 720));
    }

    #[test]
    fn cells_are_the_mean_colour_of_each_part() {
        let img = RgbImage::from_fn(40, 20, |x, _| {
            if x < 20 {
                Rgb([200, 0, 0])
            } else {
                Rgb([0, 0, 100])
            }
        });
        let g = cells(&img, Crop::whole(40, 20), 2);
        assert_eq!(
            g,
            vec![200., 0., 0., 0., 0., 100., 200., 0., 0., 0., 0., 100.]
        );
        // A crop of the right half alone.
        let g = cells(
            &img,
            Crop {
                x: 20,
                y: 0,
                w: 20,
                h: 20,
            },
            1,
        );
        assert_eq!(g, vec![0., 0., 100.]);
    }

    #[test]
    fn labels_run_past_z() {
        assert_eq!(label(0), "A");
        assert_eq!(label(25), "Z");
        assert_eq!(label(26), "AA");
        assert_eq!(label(27), "AB");
    }

    #[test]
    fn the_timeline_cuts_where_the_picture_changes_and_not_where_it_animates() {
        let mut n = Noise(7);
        let g = frames(&[('A', 10), ('B', 6), ('A', 8), ('C', 5)], &mut n);
        let t = timeline(&g, 2.0, None);
        assert_eq!(
            summary(&t),
            runs(&[("A", 10), ("B", 6), ("A", 8), ("C", 5)])
        );
        assert_eq!(t.pictures.len(), 3);
        assert_eq!(t.pictures[0].len(), 18);
        assert!(t.threshold >= MIN_CUT);
    }

    #[test]
    fn one_design_animating_is_one_picture() {
        let mut n = Noise(11);
        let g = frames(&[('B', 40)], &mut n);
        let t = timeline(&g, 2.0, None);
        assert_eq!(summary(&t), runs(&[("A", 40)]));
    }

    #[test]
    fn a_frame_caught_mid_change_joins_a_side() {
        let mut n = Noise(3);
        let mut g = frames(&[('A', 6)], &mut n);
        // The camera caught the switch half-way down the panel.
        let (a, b) = (design('A', 0), design('B', 0));
        let half = RgbImage::from_fn(64, 64, |x, y| {
            if y < 32 {
                *b.get_pixel(x, y)
            } else {
                *a.get_pixel(x, y)
            }
        });
        g.push(grid_of(&seen(&half, &mut n)));
        g.extend(frames(&[('B', 6)], &mut n));
        let t = timeline(&g, 2.0, None);
        assert_eq!(t.runs.len(), 2, "{:?}", summary(&t));
        assert_eq!(t.pictures.len(), 2);
        assert_eq!(t.runs[0].len() + t.runs[1].len(), 13);
    }

    #[test]
    fn a_flash_within_a_design_stays_that_design() {
        let mut n = Noise(5);
        let mut g = frames(&[('C', 8)], &mut n);
        // The whole panel flashes white for one frame: lightning, say.
        g.push(grid_of(&seen(
            &RgbImage::from_pixel(64, 64, Rgb([255, 255, 255])),
            &mut n,
        )));
        g.extend(frames(&[('C', 8)], &mut n));
        let t = timeline(&g, 2.0, None);
        assert_eq!(summary(&t), runs(&[("A", 17)]));
    }

    #[test]
    fn a_short_showing_of_an_animated_design_is_the_same_picture() {
        // A playlist at one play-through each: B shows briefly, mid-walk.
        let mut n = Noise(9);
        let mut g = frames(&[('B', 12), ('A', 4)], &mut n);
        for p in 5..8 {
            g.push(grid_of(&seen(&design('B', p), &mut n)));
        }
        let t = timeline(&g, 2.0, None);
        assert_eq!(summary(&t), runs(&[("A", 12), ("B", 4), ("A", 3)]));
    }

    #[test]
    fn every_frame_a_new_picture_at_a_low_rate() {
        // One frame every 2 s, the panel changing every 2 s: no quiet
        // stretch to take the median from, so the largest cut applies.
        let mut n = Noise(13);
        let g = frames(&[('A', 1), ('B', 1), ('C', 1), ('A', 1), ('B', 1)], &mut n);
        let t = timeline(&g, 0.5, None);
        assert_eq!(
            summary(&t),
            runs(&[("A", 1), ("B", 1), ("C", 1), ("A", 1), ("B", 1)])
        );
    }

    #[test]
    fn a_threshold_given_overrides_the_median() {
        let mut n = Noise(17);
        let g = frames(&[('A', 5), ('B', 5)], &mut n);
        assert_eq!(timeline(&g, 2.0, Some(250.0)).runs.len(), 1);
        assert!(timeline(&[], 2.0, None).runs.is_empty());
        assert_eq!(timeline(&g[..1], 2.0, None).runs.len(), 1);
    }

    #[test]
    fn the_medoid_is_a_typical_frame() {
        let mut n = Noise(19);
        let mut g = frames(&[('A', 6)], &mut n);
        g.push(grid_of(&seen(&design('B', 0), &mut n)));
        let all: Vec<usize> = (0..g.len()).collect();
        assert!(medoid(&g, &all) < 6);
    }

    /// A dim room 320×180 with the panel at `at`, showing `d`.
    fn room(d: &RgbImage, at: Crop, n: &mut Noise) -> RgbImage {
        let lit = seen(d, n);
        RgbImage::from_fn(320, 180, |x, y| {
            if at.fits(320, 180) && x >= at.x && x < at.x + at.w && y >= at.y && y < at.y + at.h {
                let sx = (x - at.x) * 64 / at.w;
                let sy = (y - at.y) * 64 / at.h;
                *lit.get_pixel(sx, sy)
            } else {
                let base = 30.0 + (x as f32 / 320.0) * 25.0 + n.jitter(6.0);
                Rgb([base as u8, (base * 0.95) as u8, (base * 0.85) as u8])
            }
        })
    }

    #[test]
    fn the_panel_is_the_part_unlike_the_room() {
        let mut n = Noise(23);
        let at = Crop {
            x: 104,
            y: 30,
            w: 110,
            h: 104,
        };
        let mut m = PanelMap::new(320, 180);
        for (d, p) in [('A', 0), ('B', 1), ('C', 0)] {
            m.add(&room(&design(d, p), at, &mut n));
        }
        let c = m.panel().expect("found");
        let off = |a: u32, b: u32| a.abs_diff(b);
        assert!(off(c.x, at.x) <= 4 && off(c.y, at.y) <= 4, "{c:?}");
        assert!(off(c.w, at.w) <= 6 && off(c.h, at.h) <= 6, "{c:?}");
        // A room with nothing lit has no panel.
        let mut dark = PanelMap::new(320, 180);
        dark.add(&RgbImage::from_fn(320, 180, |_, _| Rgb([20, 20, 20])));
        assert!(dark.panel().is_none());
    }

    #[test]
    fn a_panel_dark_at_the_top_beside_a_brighter_wall_is_found_whole() {
        // A clock over a hearth: digits on a night sky above a fire, the
        // panel in a black frame, and a sunlit wall brighter than any LED
        // to its right.
        let hearth = |phase: u32| {
            RgbImage::from_fn(64, 64, |x, y| {
                let digit =
                    (8..24).contains(&y) && ((10..26).contains(&x) || (38..54).contains(&x));
                let fire = (40..60).contains(&y) && (20..44).contains(&x);
                if digit {
                    Rgb([230, 230, 230])
                } else if y < 32 {
                    Rgb([20, 25, 70])
                } else if fire {
                    Rgb([250, 120 + (phase * 37 + x * 11) as u8 % 90, 30])
                } else {
                    Rgb([150, 40, 30])
                }
            })
        };
        let at = Crop {
            x: 100,
            y: 20,
            w: 120,
            h: 120,
        };
        let mut n = Noise(31);
        let mut m = PanelMap::new(320, 180);
        for phase in 0..4 {
            let lit = seen(&hearth(phase), &mut n);
            let frame = RgbImage::from_fn(320, 180, |x, y| {
                let inside = |pad: u32| {
                    x + pad >= at.x
                        && x < at.x + at.w + pad
                        && y + pad >= at.y
                        && y < at.y + at.h + pad
                };
                if inside(0) {
                    *lit.get_pixel((x - at.x) * 64 / at.w, (y - at.y) * 64 / at.h)
                } else if inside(6) {
                    Rgb([18, 18, 18])
                } else if x >= 240 {
                    let v = 210.0 + n.jitter(6.0);
                    Rgb([(v + 5.0) as u8, v as u8, (v - 10.0) as u8])
                } else {
                    let base = 40.0 + n.jitter(6.0);
                    Rgb([base as u8, (base * 0.95) as u8, (base * 0.85) as u8])
                }
            });
            m.add(&frame);
        }
        let c = m.panel().expect("found");
        let off = |a: u32, b: u32| a.abs_diff(b);
        assert!(off(c.x, at.x) <= 4 && off(c.y, at.y) <= 4, "{c:?}");
        assert!(off(c.w, at.w) <= 6 && off(c.h, at.h) <= 6, "{c:?}");
    }

    #[test]
    fn the_panels_light_on_a_shelf_below_is_not_the_panel() {
        // The panel's LEDs with dark gaps between them, and its fire's
        // light thrown, smooth, on the shelf it stands on.
        let at = Crop {
            x: 100,
            y: 20,
            w: 120,
            h: 120,
        };
        let mut n = Noise(37);
        let mut m = PanelMap::new(320, 180);
        for phase in 0..4 {
            let lit = seen(&design('A', phase), &mut n);
            let frame = RgbImage::from_fn(320, 180, |x, y| {
                let inside = x >= at.x && x < at.x + at.w && y >= at.y && y < at.y + at.h;
                if inside {
                    let p = lit
                        .get_pixel((x - at.x) * 64 / at.w, (y - at.y) * 64 / at.h)
                        .0;
                    let gap = (x - at.x) % 2 == 1 || (y - at.y) % 2 == 1;
                    Rgb(p.map(|v| if gap { v / 4 } else { v }))
                } else if y >= at.y + at.h && (90..230).contains(&x) {
                    let v = 1.0 - (y - at.y - at.h) as f32 / 50.0 + n.jitter(0.01);
                    Rgb([(160.0 * v) as u8, (70.0 * v) as u8, (25.0 * v) as u8])
                } else {
                    let base = 40.0 + n.jitter(6.0);
                    Rgb([base as u8, (base * 0.95) as u8, (base * 0.85) as u8])
                }
            });
            m.add(&frame);
        }
        let c = m.panel().expect("found");
        let off = |a: u32, b: u32| a.abs_diff(b);
        assert!(off(c.x, at.x) <= 4 && off(c.y, at.y) <= 4, "{c:?}");
        assert!(off(c.w, at.w) <= 6 && off(c.h, at.h) <= 6, "{c:?}");
    }

    #[test]
    fn a_view_of_a_design_is_named_after_it() {
        let mut n = Noise(29);
        let known: Vec<Known> = ['A', 'B', 'C']
            .iter()
            .map(|&d| {
                let frames: Vec<RgbImage> = (0..4).map(|p| design(d, p)).collect();
                Known::new(&d.to_string(), &frames)
            })
            .collect();
        for d in ['A', 'B', 'C'] {
            let views: Vec<Vec<f32>> = (0..3)
                .map(|p| {
                    let v = seen(&design(d, p), &mut n);
                    match_cells(&v, Crop::whole(64, 64))
                })
                .collect();
            let m = best_match(&views, &known).unwrap();
            assert_eq!(m.design, d.to_string(), "{m:?}");
            assert!(m.confidence >= 0.7, "{m:?}");
        }
        // Something none of them: diagonal purple and orange bands.
        let other = RgbImage::from_fn(64, 64, |x, y| {
            if ((x + y) / 6) % 2 == 0 {
                Rgb([150, 40, 170])
            } else {
                Rgb([250, 140, 20])
            }
        });
        let v = match_cells(&seen(&other, &mut n), Crop::whole(64, 64));
        let m = best_match(&[v], &known).unwrap();
        assert_eq!(m.design, "unknown", "{m:?}");
        assert!(m.nearest.is_some());
        assert!(best_match(&[], &[]).is_none());
    }

    #[test]
    fn a_flat_design_is_matched_by_its_colour() {
        let mut n = Noise(31);
        let red = Known::new("red", &[RgbImage::from_pixel(64, 64, Rgb([220, 30, 30]))]);
        let blue = Known::new("blue", &[RgbImage::from_pixel(64, 64, Rgb([30, 40, 220]))]);
        let v = match_cells(
            &seen(&RgbImage::from_pixel(64, 64, Rgb([220, 30, 30])), &mut n),
            Crop::whole(64, 64),
        );
        let m = best_match(&[v], &[blue, red]).unwrap();
        assert_eq!(m.design, "red", "{m:?}");
        assert!(m.confidence >= 0.8, "{m:?}");
    }

    #[test]
    fn a_view_scores_its_own_design_first() {
        // Patterned and plain designs, each seen through the camera, scored
        // against all of them: its own clearly first.
        let mut n = Noise(41);
        let plain = |c: [u8; 3]| RgbImage::from_pixel(64, 64, Rgb(c));
        let designs = [
            design('A', 0),
            design('B', 0),
            design('C', 1),
            plain([240, 140, 30]),
            plain([30, 60, 200]),
            plain([128, 128, 128]),
        ];
        let grids: Vec<Vec<f32>> = designs
            .iter()
            .map(|d| match_cells(d, Crop::whole(64, 64)))
            .collect();
        for (i, d) in designs.iter().enumerate() {
            let s = match_cells(&seen(d, &mut n), Crop::whole(64, 64));
            let own = similarity(&s, &grids[i]);
            assert!(own >= MATCH_MIN, "design {i}: {own}");
            for (j, g) in grids.iter().enumerate().filter(|(j, _)| *j != i) {
                let other = similarity(&s, g);
                assert!(own - other >= 0.3, "design {i} against {j}: {own} {other}");
            }
        }
    }

    #[test]
    fn a_crop_a_little_off_still_matches() {
        // The crop takes in 4% of the room on the left and top, and misses
        // as much of the panel on the right and bottom.
        let mut n = Noise(37);
        let frames: Vec<RgbImage> = (0..2).map(|p| design('A', p)).collect();
        let known = [Known::new("A", &frames), Known::new("B", &[design('B', 0)])];
        let at = Crop {
            x: 100,
            y: 30,
            w: 120,
            h: 120,
        };
        let off = Crop {
            x: 95,
            y: 25,
            w: 120,
            h: 120,
        };
        let views: Vec<Vec<f32>> = (0..4)
            .map(|p| match_cells(&room(&design('A', p), at, &mut n), off))
            .collect();
        let m = best_match(&views, &known).unwrap();
        assert_eq!(m.design, "A", "{m:?}");
        assert!(m.confidence >= 0.8, "{m:?}");
    }
}
