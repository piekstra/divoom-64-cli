//! Colors: parsing, Oklab distance, and named palettes.

use pk_cli_core::CliError;

pub type Rgb = [u8; 3];

/// Parse `#rgb`, `#rrggbb`, `rrggbb`, or a name from [`NAMED`].
pub fn parse(s: &str) -> Result<Rgb, CliError> {
    let t = s.trim();
    if let Some((_, rgb)) = NAMED.iter().find(|(n, _)| n.eq_ignore_ascii_case(t)) {
        return Ok(*rgb);
    }
    let hex = t.strip_prefix('#').unwrap_or(t);
    let digit = |c: u8| -> Option<u8> { (c as char).to_digit(16).map(|d| d as u8) };
    let b = hex.as_bytes();
    let bad = || {
        CliError::Usage(format!(
            "`{s}` is not a color — use #rgb, #rrggbb, or a name ({})",
            NAMED.iter().map(|(n, _)| *n).collect::<Vec<_>>().join(", ")
        ))
    };
    match b.len() {
        3 => {
            let mut out = [0u8; 3];
            for (i, c) in b.iter().enumerate() {
                let d = digit(*c).ok_or_else(bad)?;
                out[i] = d * 17;
            }
            Ok(out)
        }
        6 => {
            let mut out = [0u8; 3];
            for i in 0..3 {
                let hi = digit(b[2 * i]).ok_or_else(bad)?;
                let lo = digit(b[2 * i + 1]).ok_or_else(bad)?;
                out[i] = hi * 16 + lo;
            }
            Ok(out)
        }
        _ => Err(bad()),
    }
}

pub fn hex(c: Rgb) -> String {
    format!("#{:02X}{:02X}{:02X}", c[0], c[1], c[2])
}

pub const NAMED: &[(&str, Rgb)] = &[
    ("black", [0, 0, 0]),
    ("white", [255, 255, 255]),
    ("red", [255, 40, 40]),
    ("green", [40, 220, 70]),
    ("blue", [40, 90, 255]),
    ("yellow", [255, 220, 40]),
    ("orange", [255, 140, 20]),
    ("purple", [160, 70, 230]),
    ("pink", [255, 105, 180]),
    ("cyan", [40, 220, 230]),
    ("gold", [255, 200, 60]),
    ("warm", [255, 180, 100]),
    ("cream", [255, 236, 200]),
    ("gray", [128, 128, 128]),
    ("grey", [128, 128, 128]),
    ("navy", [12, 18, 48]),
    ("night", [8, 10, 24]),
    ("brown", [110, 62, 30]),
    ("pine", [20, 90, 50]),
    ("crimson", [190, 20, 40]),
];

fn srgb_to_linear(c: u8) -> f32 {
    let c = c as f32 / 255.0;
    if c <= 0.04045 {
        c / 12.92
    } else {
        ((c + 0.055) / 1.055).powf(2.4)
    }
}

fn linear_to_srgb(c: f32) -> u8 {
    let c = c.clamp(0.0, 1.0);
    let v = if c <= 0.003_130_8 {
        c * 12.92
    } else {
        1.055 * c.powf(1.0 / 2.4) - 0.055
    };
    (v * 255.0 + 0.5).clamp(0.0, 255.0) as u8
}

/// sRGB → Oklab. Perceptual distance for palette matching.
pub fn to_oklab(c: Rgb) -> [f32; 3] {
    let r = srgb_to_linear(c[0]);
    let g = srgb_to_linear(c[1]);
    let b = srgb_to_linear(c[2]);
    let l = 0.412_221_46 * r + 0.536_332_55 * g + 0.051_445_995 * b;
    let m = 0.211_903_5 * r + 0.680_699_5 * g + 0.107_396_96 * b;
    let s = 0.088_302_46 * r + 0.281_718_85 * g + 0.629_978_7 * b;
    let (l, m, s) = (l.cbrt(), m.cbrt(), s.cbrt());
    [
        0.210_454_26 * l + 0.793_617_8 * m - 0.004_072_047 * s,
        1.977_998_5 * l - 2.428_592_2 * m + 0.450_593_7 * s,
        0.025_904_037 * l + 0.782_771_77 * m - 0.808_675_77 * s,
    ]
}

pub fn from_oklab(lab: [f32; 3]) -> Rgb {
    let l = lab[0] + 0.396_337_78 * lab[1] + 0.215_803_76 * lab[2];
    let m = lab[0] - 0.105_561_346 * lab[1] - 0.063_854_17 * lab[2];
    let s = lab[0] - 0.089_484_18 * lab[1] - 1.291_485_5 * lab[2];
    let (l, m, s) = (l * l * l, m * m * m, s * s * s);
    [
        linear_to_srgb(4.076_741_7 * l - 3.307_711_6 * m + 0.230_969_94 * s),
        linear_to_srgb(-1.268_438 * l + 2.609_757_4 * m - 0.341_319_38 * s),
        linear_to_srgb(-0.004_196_086_3 * l - 0.703_418_6 * m + 1.707_614_7 * s),
    ]
}

pub fn dist2(a: &[f32; 3], b: &[f32; 3]) -> f32 {
    let d0 = a[0] - b[0];
    let d1 = a[1] - b[1];
    let d2 = a[2] - b[2];
    d0 * d0 + d1 * d1 + d2 * d2
}

pub fn lerp(a: Rgb, b: Rgb, t: f32) -> Rgb {
    let t = t.clamp(0.0, 1.0);
    [
        (a[0] as f32 + (b[0] as f32 - a[0] as f32) * t).round() as u8,
        (a[1] as f32 + (b[1] as f32 - a[1] as f32) * t).round() as u8,
        (a[2] as f32 + (b[2] as f32 - a[2] as f32) * t).round() as u8,
    ]
}

/// A named fixed palette. Hand-picked colour lists; the names are
/// descriptive, not references to any product.
pub fn palette(name: &str) -> Result<Vec<Rgb>, CliError> {
    let hexes: &[&str] = match name.to_ascii_lowercase().as_str() {
        // A 16-colour general-purpose retro palette.
        "retro16" => &[
            "000000", "1D2B53", "7E2553", "008751", "AB5236", "5F574F", "C2C3C7", "FFF1E8",
            "FF004D", "FFA300", "FFEC27", "00E436", "29ADFF", "83769C", "FF77A8", "FFCCAA",
        ],
        // Four greens of a monochrome handheld LCD.
        "handheld" => &["0F380F", "306230", "8BAC0F", "9BBC0F"],
        // Warm firelight: embers, wood, cream, night.
        "cozy" => &[
            "0B0A12", "1E1A2B", "3A2A2A", "5C3A21", "8A4B1F", "B8641E", "E0892B", "F7B44A",
            "FFE08A", "FFF4D6", "7A1F1F", "B32D2D", "2E4A3A", "4F7A4F", "9C8A7A", "D8C8B8",
        ],
        // Cold night: navy through ice white.
        "frost" => &[
            "05070F", "0E1630", "1A2A55", "2C4A80", "4A74B0", "7AA6D8", "B5D3F0", "F2F8FF",
        ],
        "mono" | "grayscale" => &["000000", "404040", "808080", "C0C0C0", "FFFFFF"],
        "neon" => &[
            "07020F", "2B0F54", "AB1F65", "FF4F69", "FF8142", "FFDA45", "3368DC", "49E7EC",
        ],
        other => {
            return Err(CliError::Usage(format!(
                "unknown palette `{other}` — one of: {}",
                PALETTES.join(", ")
            )))
        }
    };
    Ok(hexes
        .iter()
        .map(|h| parse(h).expect("palette literal"))
        .collect())
}

pub const PALETTES: &[&str] = &["retro16", "handheld", "cozy", "frost", "mono", "neon"];

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_short_long_and_named() {
        assert_eq!(parse("#fff").unwrap(), [255, 255, 255]);
        assert_eq!(parse("FF8000").unwrap(), [255, 128, 0]);
        assert_eq!(parse("Gold").unwrap(), [255, 200, 60]);
        assert!(parse("#12").is_err());
        assert!(parse("#zzzzzz").is_err());
    }

    #[test]
    fn oklab_round_trips() {
        for c in [[0, 0, 0], [255, 255, 255], [200, 30, 90], [12, 240, 7]] {
            let back = from_oklab(to_oklab(c));
            for i in 0..3 {
                assert!(
                    (back[i] as i32 - c[i] as i32).abs() <= 1,
                    "{c:?} -> {back:?}"
                );
            }
        }
    }

    #[test]
    fn every_palette_parses() {
        for p in PALETTES {
            assert!(!palette(p).unwrap().is_empty());
        }
    }
}
