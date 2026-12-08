//! Two proportional bitmap fonts drawn for a 64×64 panel, authored for this
//! project: `small` (5×7 capitals, lowercase with descenders) and `tiny`
//! (3×5, capitals only). Glyphs are row strings, `#` lit and `.` dark; a
//! glyph's width is its widest lit column, so text is proportional.

use std::collections::HashMap;
use std::sync::OnceLock;

use serde::{Deserialize, Serialize};

use super::canvas::{Blend, Canvas};
use super::color::Rgb;

#[derive(
    Debug,
    Clone,
    Copy,
    Default,
    PartialEq,
    Eq,
    Hash,
    Serialize,
    Deserialize,
    schemars::JsonSchema,
    clap::ValueEnum,
)]
#[serde(rename_all = "snake_case")]
pub enum Font {
    /// 3×5 capitals and digits: fits about 15 characters across.
    Tiny,
    /// 5×7 with lowercase: about 10 characters across.
    #[default]
    Small,
}

const SMALL: &[(char, &str)] = &[
    ('0', ".###./#...#/#..##/#.#.#/##..#/#...#/.###."),
    ('1', "..#../.##../..#../..#../..#../..#../.###."),
    ('2', ".###./#...#/....#/...#./..#../.#.../#####"),
    ('3', "#####/...#./..#../...#./....#/#...#/.###."),
    ('4', "...#./..##./.#.#./#..#./#####/...#./...#."),
    ('5', "#####/#..../####./....#/....#/#...#/.###."),
    ('6', "..##./.#.../#..../####./#...#/#...#/.###."),
    ('7', "#####/....#/...#./..#../.#.../.#.../.#..."),
    ('8', ".###./#...#/#...#/.###./#...#/#...#/.###."),
    ('9', ".###./#...#/#...#/.####/....#/...#./.##.."),
    ('A', ".###./#...#/#...#/#####/#...#/#...#/#...#"),
    ('B', "####./#...#/#...#/####./#...#/#...#/####."),
    ('C', ".###./#...#/#..../#..../#..../#...#/.###."),
    ('D', "###../#..#./#...#/#...#/#...#/#..#./###.."),
    ('E', "#####/#..../#..../####./#..../#..../#####"),
    ('F', "#####/#..../#..../####./#..../#..../#...."),
    ('G', ".###./#...#/#..../#.###/#...#/#...#/.####"),
    ('H', "#...#/#...#/#...#/#####/#...#/#...#/#...#"),
    ('I', "###/.#./.#./.#./.#./.#./###"),
    ('J', "..###/...#./...#./...#./...#./#..#./.##.."),
    ('K', "#...#/#..#./#.#../##.../#.#../#..#./#...#"),
    ('L', "#..../#..../#..../#..../#..../#..../#####"),
    ('M', "#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#"),
    ('N', "#...#/#...#/##..#/#.#.#/#..##/#...#/#...#"),
    ('O', ".###./#...#/#...#/#...#/#...#/#...#/.###."),
    ('P', "####./#...#/#...#/####./#..../#..../#...."),
    ('Q', ".###./#...#/#...#/#...#/#.#.#/#..#./.##.#"),
    ('R', "####./#...#/#...#/####./#.#../#..#./#...#"),
    ('S', ".####/#..../#..../.###./....#/....#/####."),
    ('T', "#####/..#../..#../..#../..#../..#../..#.."),
    ('U', "#...#/#...#/#...#/#...#/#...#/#...#/.###."),
    ('V', "#...#/#...#/#...#/#...#/#...#/.#.#./..#.."),
    ('W', "#...#/#...#/#...#/#.#.#/#.#.#/#.#.#/.#.#."),
    ('X', "#...#/#...#/.#.#./..#../.#.#./#...#/#...#"),
    ('Y', "#...#/#...#/.#.#./..#../..#../..#../..#.."),
    ('Z', "#####/....#/...#./..#../.#.../#..../#####"),
    ('a', "...../...../.###./....#/.####/#...#/.####"),
    ('b', "#..../#..../#.##./##..#/#...#/#...#/####."),
    ('c', "...../...../.###./#..../#..../#...#/.###."),
    ('d', "....#/....#/.##.#/#..##/#...#/#...#/.####"),
    ('e', "...../...../.###./#...#/#####/#..../.###."),
    ('f', "..##./.#..#/.#.../###../.#.../.#.../.#..."),
    ('g', "...../...../.####/#...#/#...#/.####/....#/.###."),
    ('h', "#..../#..../#.##./##..#/#...#/#...#/#...#"),
    ('i', ".#./.../##./.#./.#./.#./###"),
    ('j', "...#/..../..##/...#/...#/...#/#..#/.##."),
    ('k', "#.../#.../#..#/#.#./##../#.#./#..#"),
    ('l', "##./.#./.#./.#./.#./.#./###"),
    ('m', "...../...../##.#./#.#.#/#.#.#/#.#.#/#.#.#"),
    ('n', "...../...../#.##./##..#/#...#/#...#/#...#"),
    ('o', "...../...../.###./#...#/#...#/#...#/.###."),
    ('p', "...../...../####./#...#/#...#/####./#..../#...."),
    ('q', "...../...../.####/#...#/#...#/.####/....#/....#"),
    ('r', "...../...../#.##./##..#/#..../#..../#...."),
    ('s', "...../...../.####/#..../.###./....#/####."),
    ('t', ".#.../.#.../###../.#.../.#.../.#..#/..##."),
    ('u', "...../...../#...#/#...#/#...#/#..##/.##.#"),
    ('v', "...../...../#...#/#...#/#...#/.#.#./..#.."),
    ('w', "...../...../#...#/#...#/#.#.#/#.#.#/.#.#."),
    ('x', "...../...../#...#/.#.#./..#../.#.#./#...#"),
    ('y', "...../...../#...#/#...#/#...#/.####/....#/.###."),
    ('z', "...../...../#####/...#./..#../.#.../#####"),
    ('!', "#/#/#/#/#/./#"),
    ('"', "#.#/#.#"),
    ('#', "...../.#.#./#####/.#.#./#####/.#.#."),
    ('$', "..#../.####/#.#../.###./..#.#/####./..#.."),
    ('%', "##..#/##..#/...#./..#../.#.../#..##/#..##"),
    ('&', ".##../#..#./#.#../.#.../#.#.#/#..#./.##.#"),
    ('\'', "#/#"),
    ('(', ".#/#./#./#./#./#./.#"),
    (')', "#./.#/.#/.#/.#/.#/#."),
    ('*', "...../..#../#.#.#/.###./#.#.#/..#.."),
    ('+', "...../..#../..#../#####/..#../..#.."),
    (',', "../../../../../.#/.#/#."),
    ('-', "..../..../..../####"),
    ('.', "./././././././#"),
    ('/', "....#/...#./...#./..#../.#.../.#.../#...."),
    (':', "././#/./#/./."),
    (';', "../../.#/../.#/.#/#."),
    ('<', "...#/..#./.#../#.../.#../..#./...#"),
    ('=', "...../...../#####/...../#####"),
    ('>', "#.../.#../..#./...#/..#./.#../#..."),
    ('?', ".###./#...#/....#/...#./..#../...../..#.."),
    ('@', ".###./#...#/#.###/#.#.#/#.###/#..../.###."),
    ('[', "##/#./#./#./#./#./##"),
    ('\\', "#..../.#.../.#.../..#../...#./...#./....#"),
    (']', "##/.#/.#/.#/.#/.#/##"),
    ('^', "..#../.#.#./#...#"),
    ('_', "...../...../...../...../...../...../#####"),
    ('`', "#./.#"),
    ('{', "..#/.#./.#./#../.#./.#./..#"),
    ('|', "#/#/#/#/#/#/#"),
    ('}', "#../.#./.#./..#/.#./.#./#.."),
    ('~', "...../...../.##.#/#.##."),
    ('°', ".#./#.#/.#."),
    ('♥', "...../.#.#./#####/#####/.###./..#.."),
    ('♪', "...##/...#./...#./...#./.###./####./.##.."),
];

const TINY: &[(char, &str)] = &[
    ('0', ".#./#.#/#.#/#.#/.#."),
    ('1', ".#./##./.#./.#./###"),
    ('2', "##./..#/.#./#../###"),
    ('3', "##./..#/.#./..#/##."),
    ('4', "#.#/#.#/###/..#/..#"),
    ('5', "###/#../##./..#/##."),
    ('6', ".##/#../###/#.#/###"),
    ('7', "###/..#/..#/.#./.#."),
    ('8', "###/#.#/###/#.#/###"),
    ('9', "###/#.#/###/..#/##."),
    ('A', ".#./#.#/###/#.#/#.#"),
    ('B', "##./#.#/##./#.#/##."),
    ('C', ".##/#../#../#../.##"),
    ('D', "##./#.#/#.#/#.#/##."),
    ('E', "###/#../##./#../###"),
    ('F', "###/#../##./#../#.."),
    ('G', ".##/#../#.#/#.#/.##"),
    ('H', "#.#/#.#/###/#.#/#.#"),
    ('I', "###/.#./.#./.#./###"),
    ('J', "..#/..#/..#/#.#/.#."),
    ('K', "#.#/#.#/##./#.#/#.#"),
    ('L', "#../#../#../#../###"),
    ('M', "#...#/##.##/#.#.#/#...#/#...#"),
    ('N', "#..#/##.#/#.##/#..#/#..#"),
    ('O', ".#./#.#/#.#/#.#/.#."),
    ('P', "##./#.#/##./#../#.."),
    ('Q', ".#./#.#/#.#/##./.##"),
    ('R', "##./#.#/##./#.#/#.#"),
    ('S', ".##/#../.#./..#/##."),
    ('T', "###/.#./.#./.#./.#."),
    ('U', "#.#/#.#/#.#/#.#/###"),
    ('V', "#.#/#.#/#.#/#.#/.#."),
    ('W', "#...#/#...#/#.#.#/##.##/#...#"),
    ('X', "#.#/#.#/.#./#.#/#.#"),
    ('Y', "#.#/#.#/.#./.#./.#."),
    ('Z', "###/..#/.#./#../###"),
    (':', "./#/./#/."),
    ('.', "././././#"),
    (',', "./././#/#"),
    ('-', ".../.../###"),
    ('+', ".../.#./###/.#."),
    ('!', "#/#/#/./#"),
    ('?', "##./..#/.#./.../.#."),
    ('/', "..#/..#/.#./#../#.."),
    ('\'', "#/#"),
    ('"', "#.#/#.#"),
    ('%', "#.#/..#/.#./#../#.#"),
    ('(', ".#/#./#./#./.#"),
    (')', "#./.#/.#/.#/#."),
    ('<', "..#/.#./#../.#./..#"),
    ('>', "#../.#./..#/.#./#.."),
    ('=', ".../###/.../###"),
    ('_', ".../.../.../.../###"),
    ('°', "##/##"),
    ('#', "#.#/###/#.#/###/#.#"),
    ('&', ".#./#.#/.#./#.#/.##"),
    ('*', "#.#/.#./#.#"),
    ('♥', "#.#/###/###/.#."),
    ('♪', ".##/.#./.#./##./##."),
];

/// One glyph: lit pixels as (x, y) and its advance width.
pub struct Glyph {
    pub width: u32,
    pub pixels: Vec<(u32, u32)>,
}

pub struct FontData {
    glyphs: HashMap<char, Glyph>,
    /// Rows including descenders: the line box.
    pub line: u32,
    pub space: u32,
}

fn build(table: &[(char, &str)], line: u32, space: u32) -> FontData {
    let mut glyphs = HashMap::new();
    for (ch, rows) in table {
        let mut pixels = Vec::new();
        let mut width = 0;
        for (y, row) in rows.split('/').enumerate() {
            for (x, c) in row.chars().enumerate() {
                if c == '#' {
                    pixels.push((x as u32, y as u32));
                    width = width.max(x as u32 + 1);
                }
            }
        }
        glyphs.insert(*ch, Glyph { width, pixels });
    }
    FontData {
        glyphs,
        line,
        space,
    }
}

pub fn data(font: Font) -> &'static FontData {
    static SMALL_F: OnceLock<FontData> = OnceLock::new();
    static TINY_F: OnceLock<FontData> = OnceLock::new();
    match font {
        Font::Small => SMALL_F.get_or_init(|| build(SMALL, 8, 3)),
        Font::Tiny => TINY_F.get_or_init(|| build(TINY, 5, 2)),
    }
}

impl FontData {
    fn glyph(&self, ch: char) -> Option<&Glyph> {
        self.glyphs
            .get(&ch)
            .or_else(|| self.glyphs.get(&ch.to_ascii_uppercase()))
            .or_else(|| self.glyphs.get(&'?'))
    }

    /// Width in pixels of one line at scale 1, with 1px between glyphs.
    pub fn line_width(&self, line: &str) -> u32 {
        let mut w = 0u32;
        let mut first = true;
        for ch in line.chars() {
            if !first {
                w += 1;
            }
            first = false;
            w += if ch == ' ' {
                self.space
            } else {
                self.glyph(ch).map(|g| g.width).unwrap_or(self.space)
            };
        }
        w
    }
}

/// Size of a (possibly multi-line) text block.
pub fn measure(text: &str, font: Font, scale: u32) -> (u32, u32) {
    let f = data(font);
    let lines: Vec<&str> = text.split('\n').collect();
    let w = lines.iter().map(|l| f.line_width(l)).max().unwrap_or(0) * scale;
    let h = (lines.len() as u32 * (f.line + 1)).saturating_sub(1) * scale;
    (w, h)
}

#[derive(
    Debug,
    Clone,
    Copy,
    Default,
    PartialEq,
    Eq,
    Serialize,
    Deserialize,
    schemars::JsonSchema,
    clap::ValueEnum,
)]
#[serde(rename_all = "snake_case")]
pub enum Align {
    #[default]
    Left,
    Center,
    Right,
}

#[derive(Clone, Copy)]
pub struct TextStyle {
    pub font: Font,
    pub scale: u32,
    pub color: Rgb,
    pub alpha: f32,
    pub outline: Option<Rgb>,
    pub shadow: Option<Rgb>,
    pub align: Align,
    pub blend: Blend,
}

/// Where each line of `text` starts and how wide it is, as `draw` places
/// it: `align` positions each line inside the block's width (or `box_w`
/// when given). Not clipped to the panel.
pub fn lines_x(
    text: &str,
    font: Font,
    scale: u32,
    x: i32,
    box_w: Option<u32>,
    align: Align,
) -> Vec<(i32, i32)> {
    let f = data(font);
    let scale = scale.max(1);
    let (block_w, _) = measure(text, font, scale);
    let box_w = box_w.unwrap_or(block_w) as i32;
    text.split('\n')
        .map(|line| {
            let lw = (f.line_width(line) * scale) as i32;
            let lx = match align {
                Align::Left => x,
                Align::Center => x + (box_w - lw) / 2,
                Align::Right => x + box_w - lw,
            };
            (lx, lw)
        })
        .collect()
}

/// Draw `text` with its box's top-left at (x, y); `align` positions each
/// line inside the block's width (or `box_w` when given).
pub fn draw(c: &mut Canvas, text: &str, x: i32, y: i32, box_w: Option<u32>, s: &TextStyle) {
    let f = data(s.font);
    let scale = s.scale.max(1);
    let starts = lines_x(text, s.font, scale, x, box_w, s.align);
    for (li, line) in text.split('\n').enumerate() {
        let lx = starts[li].0;
        let ly = y + (li as u32 * (f.line + 1) * scale) as i32;
        let mut pen = lx;
        let mut lit: Vec<(i32, i32)> = Vec::new();
        for (i, ch) in line.chars().enumerate() {
            if i > 0 {
                pen += scale as i32;
            }
            if ch == ' ' {
                pen += (f.space * scale) as i32;
                continue;
            }
            let Some(g) = f.glyph(ch) else { continue };
            for (gx, gy) in &g.pixels {
                for sy in 0..scale {
                    for sx in 0..scale {
                        lit.push((
                            pen + (gx * scale + sx) as i32,
                            ly + (gy * scale + sy) as i32,
                        ));
                    }
                }
            }
            pen += (g.width * scale) as i32;
        }
        if let Some(sh) = s.shadow {
            for (px, py) in &lit {
                c.put(px + 1, py + 1, sh, s.alpha, Blend::Normal);
            }
        }
        if let Some(o) = s.outline {
            for (px, py) in &lit {
                for (dx, dy) in [
                    (-1, 0),
                    (1, 0),
                    (0, -1),
                    (0, 1),
                    (-1, -1),
                    (1, 1),
                    (-1, 1),
                    (1, -1),
                ] {
                    c.put(px + dx, py + dy, o, s.alpha, Blend::Normal);
                }
            }
        }
        for (px, py) in &lit {
            c.put(*px, *py, s.color, s.alpha, s.blend);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_glyph_fits_its_cell() {
        for (font, max_w, max_h) in [(Font::Small, 5, 8), (Font::Tiny, 5, 5)] {
            let table = if font == Font::Small { SMALL } else { TINY };
            for (ch, rows) in table {
                let rows: Vec<&str> = rows.split('/').collect();
                assert!(rows.len() <= max_h, "{ch:?} has {} rows", rows.len());
                for r in &rows {
                    assert!(r.len() <= max_w * 4, "{ch:?}");
                    assert!(r.chars().count() <= max_w, "{ch:?} row {r} too wide");
                    assert!(r.chars().all(|c| c == '#' || c == '.'), "{ch:?}");
                }
            }
        }
    }

    #[test]
    fn small_covers_printable_ascii() {
        let f = data(Font::Small);
        for b in 0x21u8..0x7f {
            assert!(
                f.glyphs.contains_key(&(b as char)),
                "missing {:?}",
                b as char
            );
        }
    }

    #[test]
    fn measure_is_proportional() {
        assert!(measure("ii", Font::Small, 1).0 < measure("MM", Font::Small, 1).0);
        assert_eq!(measure("12:30", Font::Small, 2).1, 16);
        assert_eq!(measure("A\nB", Font::Tiny, 1).1, 11);
    }

    #[test]
    fn tiny_falls_back_to_capitals() {
        let mut c = Canvas::new(20, 8, [0, 0, 0]);
        let st = TextStyle {
            font: Font::Tiny,
            scale: 1,
            color: [255, 255, 255],
            alpha: 1.0,
            outline: None,
            shadow: None,
            align: Align::Left,
            blend: Blend::Normal,
        };
        draw(&mut c, "a", 0, 0, None, &st);
        assert_eq!(c.get(1, 0), [255, 255, 255]);
    }
}
