//! The pictures `pixoo observe` writes for a person or an agent to look at:
//! the contact strip (the timeline as a bar, then the frames, each labelled
//! with its picture and time) and the crop check (a frame with the panel's
//! crop outlined).

use image::{imageops, RgbImage};

use super::analyse::Crop;
use crate::render::canvas::{Blend, Canvas};
use crate::render::font::{self, Align, Font, TextStyle};

const TILE_W: u32 = 120;
const COLS: u32 = 10;
const GAP: u32 = 6;
const MARGIN: u32 = 8;
const BAR_H: u32 = 16;
const LABEL_H: u32 = 11;
const BORDER: u32 = 2;
const BACKGROUND: [u8; 3] = [24, 24, 28];

/// Each picture's colour on the strip.
pub fn colour(picture: usize) -> [u8; 3] {
    const P: [[u8; 3]; 12] = [
        [230, 25, 75],
        [60, 180, 75],
        [255, 225, 25],
        [0, 130, 200],
        [245, 130, 48],
        [145, 30, 180],
        [70, 240, 240],
        [240, 50, 230],
        [210, 245, 60],
        [250, 190, 212],
        [0, 128, 128],
        [220, 190, 255],
    ];
    P[picture % P.len()]
}

/// One frame on the strip: the panel's crop and its label.
pub struct Tile {
    pub img: RgbImage,
    pub picture: usize,
    pub label: String,
}

/// One run on the timeline bar, as fractions of the whole.
pub struct Band {
    pub start: f32,
    pub end: f32,
    pub picture: usize,
    pub label: String,
}

/// The tile size for a crop `w`×`h`: 120 wide, as tall as the crop's shape
/// says, within 60-240.
pub fn tile_size(w: u32, h: u32) -> (u32, u32) {
    let th = (TILE_W as f32 * h as f32 / w.max(1) as f32).round() as u32;
    (TILE_W, th.clamp(60, 240))
}

/// The crop of `img`, shrunk to a tile.
pub fn tile_of(img: &RgbImage, crop: Crop) -> RgbImage {
    let (w, h) = tile_size(crop.w, crop.h);
    let part = imageops::crop_imm(img, crop.x, crop.y, crop.w, crop.h).to_image();
    imageops::resize(&part, w, h, imageops::FilterType::Triangle)
}

/// `text` in the small font on a `w`×`h` block of `bg`, centred or from the
/// left, cut to what fits.
fn text_block(text: &str, w: u32, h: u32, fg: [u8; 3], bg: [u8; 3], centre: bool) -> RgbImage {
    let mut c = Canvas::new(w, h, bg);
    let mut t = text.to_string();
    while !t.is_empty() && font::measure(&t, Font::Small, 1).0 + 2 > w {
        t.pop();
    }
    let style = TextStyle {
        font: Font::Small,
        scale: 1,
        color: fg,
        alpha: 1.0,
        outline: None,
        shadow: None,
        align: if centre { Align::Center } else { Align::Left },
        blend: Blend::Normal,
    };
    let y = (h as i32 - 7) / 2;
    font::draw(&mut c, &t, 1, y, Some(w.saturating_sub(2)), &style);
    c.to_rgb()
}

fn ink_on(bg: [u8; 3]) -> [u8; 3] {
    let l = 0.299 * bg[0] as f32 + 0.587 * bg[1] as f32 + 0.114 * bg[2] as f32;
    if l > 140.0 {
        [0, 0, 0]
    } else {
        [255, 255, 255]
    }
}

fn fill(img: &mut RgbImage, x: u32, y: u32, w: u32, h: u32, c: [u8; 3]) {
    for yy in y..(y + h).min(img.height()) {
        for xx in x..(x + w).min(img.width()) {
            img.put_pixel(xx, yy, image::Rgb(c));
        }
    }
}

/// The contact strip: the timeline bar across the top, then the tiles in
/// rows of ten, each framed in its picture's colour over its label.
pub fn strip(tiles: &[Tile], bands: &[Band]) -> RgbImage {
    let (tw, th) = tiles
        .first()
        .map(|t| (t.img.width(), t.img.height()))
        .unwrap_or((TILE_W, TILE_W));
    let cols = (tiles.len() as u32).clamp(1, COLS);
    let rows = (tiles.len() as u32).div_ceil(cols).max(1);
    let cell_w = tw + 2 * BORDER;
    let cell_h = th + 2 * BORDER + LABEL_H;
    let width = 2 * MARGIN + cols * cell_w + (cols - 1) * GAP;
    let height = MARGIN + BAR_H + GAP + rows * (cell_h + GAP) + MARGIN - GAP;
    let mut img = RgbImage::from_pixel(width, height, image::Rgb(BACKGROUND));

    let bar_w = width - 2 * MARGIN;
    for b in bands {
        let x0 = MARGIN + (b.start.clamp(0.0, 1.0) * bar_w as f32).round() as u32;
        let x1 = MARGIN + (b.end.clamp(0.0, 1.0) * bar_w as f32).round() as u32;
        let w = x1.saturating_sub(x0).max(1);
        let c = colour(b.picture);
        let block = text_block(&b.label, w, BAR_H, ink_on(c), c, true);
        imageops::replace(&mut img, &block, x0 as i64, MARGIN as i64);
        // A dark line where one run meets the next.
        fill(&mut img, x0, MARGIN, 1, BAR_H, BACKGROUND);
    }

    for (i, t) in tiles.iter().enumerate() {
        let (col, row) = (i as u32 % cols, i as u32 / cols);
        let x = MARGIN + col * (cell_w + GAP);
        let y = MARGIN + BAR_H + GAP + row * (cell_h + GAP);
        let c = colour(t.picture);
        fill(&mut img, x, y, cell_w, th + 2 * BORDER, c);
        imageops::replace(&mut img, &t.img, (x + BORDER) as i64, (y + BORDER) as i64);
        let label = text_block(
            &t.label,
            cell_w,
            LABEL_H,
            [235, 235, 235],
            BACKGROUND,
            false,
        );
        imageops::replace(&mut img, &label, x as i64, (y + th + 2 * BORDER) as i64);
    }
    img
}

/// `frame` at most 640 wide with `crop` outlined, to check the crop by eye.
pub fn crop_check(frame: &RgbImage, crop: Crop) -> RgbImage {
    let scale = (640.0 / frame.width().max(1) as f32).min(1.0);
    let (w, h) = (
        ((frame.width() as f32 * scale).round() as u32).max(1),
        ((frame.height() as f32 * scale).round() as u32).max(1),
    );
    let mut img = imageops::resize(frame, w, h, imageops::FilterType::Triangle);
    let s = |v: u32| (v as f32 * scale).round() as u32;
    let (x0, y0) = (s(crop.x).min(w - 1), s(crop.y).min(h - 1));
    let (x1, y1) = (
        s(crop.x + crop.w).clamp(x0 + 1, w),
        s(crop.y + crop.h).clamp(y0 + 1, h),
    );
    let c = [0, 255, 90];
    for t in 0..3 {
        fill(&mut img, x0, y0 + t, x1 - x0, 1, c);
        fill(&mut img, x0, (y1 - 1).saturating_sub(t), x1 - x0, 1, c);
        fill(&mut img, x0 + t, y0, 1, y1 - y0, c);
        fill(&mut img, (x1 - 1).saturating_sub(t), y0, 1, y1 - y0, c);
    }
    img
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_strip_holds_a_bar_and_a_tile_per_frame() {
        let tiles: Vec<Tile> = (0..12)
            .map(|i| Tile {
                img: RgbImage::from_pixel(120, 110, image::Rgb([200, 40, 40])),
                picture: i / 6,
                label: format!("{} {}.0s", if i < 6 { "A" } else { "B" }, i),
            })
            .collect();
        let bands = vec![
            Band {
                start: 0.0,
                end: 0.5,
                picture: 0,
                label: "A 3.0s".into(),
            },
            Band {
                start: 0.5,
                end: 1.0,
                picture: 1,
                label: "B 3.0s".into(),
            },
        ];
        let img = strip(&tiles, &bands);
        // Ten across, two rows.
        assert_eq!(img.width(), 2 * MARGIN + 10 * 124 + 9 * GAP);
        assert_eq!(
            img.height(),
            MARGIN + BAR_H + GAP + 2 * (114 + LABEL_H + GAP) + MARGIN - GAP
        );
        // The bar's first run is picture A's colour, the second B's.
        assert_eq!(img.get_pixel(MARGIN + 2, MARGIN + 1).0, colour(0));
        assert_eq!(
            img.get_pixel(img.width() - MARGIN - 2, MARGIN + 1).0,
            colour(1)
        );
        // The first tile's frame is A's colour around its picture.
        let y = MARGIN + BAR_H + GAP;
        assert_eq!(img.get_pixel(MARGIN, y).0, colour(0));
        assert_eq!(img.get_pixel(MARGIN + 5, y + 5).0, [200, 40, 40]);
    }

    #[test]
    fn the_crop_check_outlines_the_crop() {
        let frame = RgbImage::from_pixel(1280, 720, image::Rgb([10, 10, 10]));
        let img = crop_check(
            &frame,
            Crop {
                x: 280,
                y: 150,
                w: 600,
                h: 550,
            },
        );
        assert_eq!((img.width(), img.height()), (640, 360));
        assert_eq!(img.get_pixel(140, 75).0, [0, 255, 90]);
        assert_eq!(img.get_pixel(300, 200).0, [10, 10, 10]);
        assert_eq!(tile_size(600, 550), (120, 110));
        assert_eq!(tile_size(100, 1000), (120, 240));
    }
}
