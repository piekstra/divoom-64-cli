//! An RGBA canvas with the few drawing primitives scenes need.

use image::{Rgb as IRgb, RgbImage, RgbaImage};
use serde::{Deserialize, Serialize};

use super::color::Rgb;

/// How a layer combines with what is under it.
#[derive(
    Debug, Clone, Copy, Default, PartialEq, Eq, Serialize, Deserialize, schemars::JsonSchema,
)]
#[serde(rename_all = "snake_case")]
pub enum Blend {
    #[default]
    Normal,
    /// Brightens: light, glow, fire.
    Add,
    /// Darkens: shadows, tints.
    Multiply,
    /// Brightens softly without blowing out.
    Screen,
}

#[derive(Clone)]
pub struct Canvas {
    pub w: u32,
    pub h: u32,
    px: Vec<[f32; 3]>,
}

impl Canvas {
    pub fn new(w: u32, h: u32, bg: Rgb) -> Self {
        let c = [bg[0] as f32, bg[1] as f32, bg[2] as f32];
        Self {
            w,
            h,
            px: vec![c; (w * h) as usize],
        }
    }

    pub fn get(&self, x: u32, y: u32) -> Rgb {
        let p = self.px[(y * self.w + x) as usize];
        [p[0] as u8, p[1] as u8, p[2] as u8]
    }

    /// Blend one pixel. `alpha` in 0..=1; coordinates outside are ignored.
    pub fn put(&mut self, x: i32, y: i32, c: Rgb, alpha: f32, blend: Blend) {
        if x < 0 || y < 0 || x >= self.w as i32 || y >= self.h as i32 || alpha <= 0.0 {
            return;
        }
        let a = alpha.min(1.0);
        let i = (y as u32 * self.w + x as u32) as usize;
        let d = self.px[i];
        let s = [c[0] as f32, c[1] as f32, c[2] as f32];
        let target = match blend {
            Blend::Normal => s,
            Blend::Add => [
                (d[0] + s[0]).min(255.0),
                (d[1] + s[1]).min(255.0),
                (d[2] + s[2]).min(255.0),
            ],
            Blend::Multiply => [
                d[0] * s[0] / 255.0,
                d[1] * s[1] / 255.0,
                d[2] * s[2] / 255.0,
            ],
            Blend::Screen => [
                255.0 - (255.0 - d[0]) * (255.0 - s[0]) / 255.0,
                255.0 - (255.0 - d[1]) * (255.0 - s[1]) / 255.0,
                255.0 - (255.0 - d[2]) * (255.0 - s[2]) / 255.0,
            ],
        };
        self.px[i] = [
            d[0] + (target[0] - d[0]) * a,
            d[1] + (target[1] - d[1]) * a,
            d[2] + (target[2] - d[2]) * a,
        ];
    }

    #[allow(clippy::too_many_arguments)]
    pub fn fill_rect(&mut self, x: i32, y: i32, w: i32, h: i32, c: Rgb, alpha: f32, blend: Blend) {
        for yy in y.max(0)..(y + h).min(self.h as i32) {
            for xx in x.max(0)..(x + w).min(self.w as i32) {
                self.put(xx, yy, c, alpha, blend);
            }
        }
    }

    #[allow(clippy::too_many_arguments)]
    pub fn stroke_rect(
        &mut self,
        x: i32,
        y: i32,
        w: i32,
        h: i32,
        c: Rgb,
        alpha: f32,
        blend: Blend,
    ) {
        if w <= 0 || h <= 0 {
            return;
        }
        self.line(x, y, x + w - 1, y, c, alpha, blend);
        self.line(x, y + h - 1, x + w - 1, y + h - 1, c, alpha, blend);
        self.line(x, y + 1, x, y + h - 2, c, alpha, blend);
        self.line(x + w - 1, y + 1, x + w - 1, y + h - 2, c, alpha, blend);
    }

    /// Bresenham line, inclusive of both ends.
    #[allow(clippy::too_many_arguments)]
    pub fn line(&mut self, x0: i32, y0: i32, x1: i32, y1: i32, c: Rgb, alpha: f32, blend: Blend) {
        let (mut x, mut y) = (x0, y0);
        let dx = (x1 - x0).abs();
        let dy = -(y1 - y0).abs();
        let sx = if x0 < x1 { 1 } else { -1 };
        let sy = if y0 < y1 { 1 } else { -1 };
        let mut err = dx + dy;
        loop {
            self.put(x, y, c, alpha, blend);
            if x == x1 && y == y1 {
                break;
            }
            let e2 = 2 * err;
            if e2 >= dy {
                err += dy;
                x += sx;
            }
            if e2 <= dx {
                err += dx;
                y += sy;
            }
        }
    }

    #[allow(clippy::too_many_arguments)]
    pub fn circle(
        &mut self,
        cx: i32,
        cy: i32,
        r: i32,
        c: Rgb,
        alpha: f32,
        fill: bool,
        blend: Blend,
    ) {
        let r2 = (r * r) as f32;
        let inner = ((r - 1).max(0) * (r - 1).max(0)) as f32;
        for y in -r..=r {
            for x in -r..=r {
                let d = (x * x + y * y) as f32;
                let inside = d <= r2 + r as f32 * 0.8;
                if inside && (fill || d > inner + (r as f32 - 1.0).max(0.0) * 0.8) {
                    self.put(cx + x, cy + y, c, alpha, blend);
                }
            }
        }
    }

    /// Draw an RGBA image with its top-left at (x, y), honouring its alpha.
    pub fn draw_image(&mut self, img: &RgbaImage, x: i32, y: i32, opacity: f32, blend: Blend) {
        for (ix, iy, p) in img.enumerate_pixels() {
            let a = p[3] as f32 / 255.0 * opacity;
            self.put(x + ix as i32, y + iy as i32, [p[0], p[1], p[2]], a, blend);
        }
    }

    pub fn vertical_gradient(&mut self, top: Rgb, bottom: Rgb) {
        for y in 0..self.h {
            let t = if self.h > 1 {
                y as f32 / (self.h - 1) as f32
            } else {
                0.0
            };
            let c = super::color::lerp(top, bottom, t);
            for x in 0..self.w {
                self.px[(y * self.w + x) as usize] = [c[0] as f32, c[1] as f32, c[2] as f32];
            }
        }
    }

    pub fn to_rgb(&self) -> RgbImage {
        RgbImage::from_fn(self.w, self.h, |x, y| IRgb(self.get(x, y)))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn blends_compose_as_expected() {
        let mut c = Canvas::new(2, 1, [100, 100, 100]);
        c.put(0, 0, [100, 0, 0], 1.0, Blend::Add);
        assert_eq!(c.get(0, 0), [200, 100, 100]);
        c.put(1, 0, [0, 0, 0], 0.5, Blend::Normal);
        assert_eq!(c.get(1, 0), [50, 50, 50]);
        c.put(5, 5, [255, 255, 255], 1.0, Blend::Normal);
    }

    #[test]
    fn line_covers_both_ends() {
        let mut c = Canvas::new(8, 8, [0, 0, 0]);
        c.line(0, 0, 7, 3, [255, 255, 255], 1.0, Blend::Normal);
        assert_eq!(c.get(0, 0), [255, 255, 255]);
        assert_eq!(c.get(7, 3), [255, 255, 255]);
    }
}
