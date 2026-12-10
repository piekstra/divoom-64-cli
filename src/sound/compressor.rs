//! Chromium's DynamicsCompressorNode (its DynamicsCompressorKernel), which
//! the site's master runs through: a soft knee, an adaptive release, a 6 ms
//! look-ahead and an automatic make-up gain. Computed in f32 as Chromium
//! does, so the tune keeps the site's loudness and the same squeeze on its
//! peaks.

const MAX_PRE_DELAY: usize = 1024;
const PI_OVER_TWO: f32 = std::f32::consts::FRAC_PI_2;

fn to_db(x: f32) -> f32 {
    if x == 0.0 {
        -1000.0
    } else {
        20.0 * x.log10()
    }
}

fn to_linear(db: f32) -> f32 {
    10f32.powf(0.05 * db)
}

pub struct Compressor {
    sample_rate: f32,
    threshold_db: f32,
    knee_db: f32,
    ratio: f32,
    attack: f32,
    release: f32,
    pre_delay: f32,
    release_zones: [f32; 4],
    // The static curve.
    linear_threshold: f32,
    slope: f32,
    knee_threshold: f32,
    knee_threshold_db: f32,
    yknee_threshold_db: f32,
    k: f32,
    // State.
    detector_average: f32,
    compressor_gain: f32,
    max_attack_diff_db: f32,
    delay: [Vec<f32>; 2],
    read: usize,
    write: usize,
}

impl Compressor {
    /// The site's: threshold -10 dB, ratio 4, and the node's defaults
    /// otherwise (knee 30 dB, attack 3 ms, release 250 ms).
    pub fn site(sample_rate: f32) -> Compressor {
        let mut c = Compressor {
            sample_rate,
            threshold_db: -10.0,
            knee_db: 30.0,
            ratio: 4.0,
            attack: 0.003,
            release: 0.25,
            pre_delay: 0.006,
            release_zones: [0.09, 0.16, 0.42, 0.98],
            linear_threshold: 0.0,
            slope: 0.0,
            knee_threshold: 0.0,
            knee_threshold_db: 0.0,
            yknee_threshold_db: 0.0,
            k: 0.0,
            detector_average: 0.0,
            compressor_gain: 1.0,
            max_attack_diff_db: -1.0,
            delay: [vec![0.0; MAX_PRE_DELAY], vec![0.0; MAX_PRE_DELAY]],
            read: 0,
            write: 0,
        };
        c.linear_threshold = to_linear(c.threshold_db);
        c.slope = 1.0 / c.ratio;
        c.k = c.k_at_slope(1.0 / c.ratio);
        c.knee_threshold_db = c.threshold_db + c.knee_db;
        c.knee_threshold = to_linear(c.knee_threshold_db);
        c.yknee_threshold_db = to_db(c.knee_curve(c.knee_threshold, c.k));
        let frames = ((c.pre_delay * sample_rate) as usize).min(MAX_PRE_DELAY - 1);
        c.write = frames;
        c
    }

    fn pre_delay_frames(&self) -> usize {
        (self.write + MAX_PRE_DELAY - self.read) % MAX_PRE_DELAY
    }

    fn knee_curve(&self, x: f32, k: f32) -> f32 {
        if x < self.linear_threshold {
            return x;
        }
        self.linear_threshold + (1.0 - (-k * (x - self.linear_threshold)).exp()) / k
    }

    fn saturate(&self, x: f32, k: f32) -> f32 {
        if x < self.knee_threshold {
            self.knee_curve(x, k)
        } else {
            let x_db = to_db(x);
            to_linear(self.yknee_threshold_db + self.slope * (x_db - self.knee_threshold_db))
        }
    }

    fn slope_at(&self, x: f32, k: f32) -> f32 {
        if x < self.linear_threshold {
            return 1.0;
        }
        let x2 = x * 1.001;
        let (x_db, x2_db) = (to_db(x), to_db(x2));
        let (y_db, y2_db) = (to_db(self.knee_curve(x, k)), to_db(self.knee_curve(x2, k)));
        (y2_db - y_db) / (x2_db - x_db)
    }

    fn k_at_slope(&self, desired: f32) -> f32 {
        let x = to_linear(self.threshold_db + self.knee_db);
        let (mut min_k, mut max_k, mut k) = (0.1f32, 10000f32, 5f32);
        for _ in 0..15 {
            if self.slope_at(x, k) < desired {
                max_k = k;
            } else {
                min_k = k;
            }
            k = (min_k * max_k).sqrt();
        }
        k
    }

    /// Compress a stereo signal; the output is as long as the input and
    /// in time with it (the look-ahead is taken back out). The kernel first
    /// settles on silence, as it has by the time the page plays a note.
    // The release curve's coefficients are Chromium's, digit for digit, as
    // it writes them for its 32-bit floats.
    #[allow(clippy::excessive_precision)]
    pub fn run(mut self, left: &[f32], right: &[f32]) -> [Vec<f32>; 2] {
        let lead = self.pre_delay_frames();
        let settle = (0.5 * self.sample_rate) as usize / 32 * 32;
        let n = left.len();
        let total = (settle + n + lead).div_ceil(32) * 32;
        let at = |src: &[f32], i: usize| -> f32 {
            i.checked_sub(settle)
                .and_then(|j| src.get(j))
                .copied()
                .unwrap_or(0.0)
        };
        let mut out = [Vec::with_capacity(n), Vec::with_capacity(n)];
        let k = self.k;
        let full_range_gain = self.saturate(1.0, k);
        let makeup = (1.0 / full_range_gain).powf(0.6);
        let master = makeup; // post gain 0 dB
        let attack_frames = self.attack.max(0.001) * self.sample_rate;
        let release_frames = self.sample_rate * self.release;
        let sat_release_frames = 0.0025 * self.sample_rate;
        let [y1, y2, y3, y4] = self.release_zones.map(|z| z * release_frames);
        let ka = 0.999_999_999_999_999_8 * y1 + 1.843_221_968_432_392_3e-16 * y2
            - 1.937_339_435_167_642_3e-16 * y3
            + 8.824_516_011_816_245e-18 * y4;
        let kb = -1.578_832_035_284_588_8 * y1 + 2.330_583_703_207_428_6 * y2
            - 0.914_119_420_484_042_9 * y3
            + 0.162_367_752_561_203_2 * y4;
        let kc = 0.533_414_286_910_642_4 * y1 - 1.272_736_789_213_631 * y2
            + 0.925_885_604_220_751_2 * y3
            - 0.186_563_101_917_762_26 * y4;
        let kd = 0.087_834_631_382_072_34 * y1 - 0.169_416_296_792_562_2 * y2
            + 0.085_880_579_515_952_72 * y3
            - 0.004_298_914_105_462_83 * y4;
        let ke = -0.042_416_883_008_123_074 * y1 + 0.111_569_382_798_760_2 * y2
            - 0.097_646_763_252_658_72 * y3
            + 0.028_494_263_462_021_576 * y4;

        let mut frame = 0usize;
        while frame < total {
            if !self.detector_average.is_finite() {
                self.detector_average = 1.0;
            }
            let desired = self.detector_average;
            let scaled_desired = desired.asin() / PI_OVER_TWO;
            let releasing = scaled_desired > self.compressor_gain;
            let mut diff_db = to_db(self.compressor_gain / scaled_desired);
            let envelope_rate = if releasing {
                self.max_attack_diff_db = -1.0;
                if !diff_db.is_finite() {
                    diff_db = -1.0;
                }
                let x = 0.25 * (diff_db.clamp(-12.0, 0.0) + 12.0);
                let (x2, x3) = (x * x, x * x * x);
                let x4 = x2 * x2;
                let frames = ka + kb * x + kc * x2 + kd * x3 + ke * x4;
                to_linear(5.0 / frames)
            } else {
                if !diff_db.is_finite() {
                    diff_db = 1.0;
                }
                if self.max_attack_diff_db == -1.0 || self.max_attack_diff_db < diff_db {
                    self.max_attack_diff_db = diff_db;
                }
                let eff = self.max_attack_diff_db.max(0.5);
                1.0 - (0.25 / eff).powf(1.0 / attack_frames)
            };

            for _ in 0..32 {
                let (l, r) = (at(left, frame), at(right, frame));
                self.delay[0][self.write] = l;
                self.delay[1][self.write] = r;
                let input = l.abs().max(r.abs());
                let shaped = self.saturate(input, k);
                let attenuation = if input <= 0.0001 { 1.0 } else { shaped / input };
                let attenuation_db = (-to_db(attenuation)).max(2.0);
                let sat_release_rate = to_linear(attenuation_db / sat_release_frames) - 1.0;
                let rate = if attenuation > self.detector_average {
                    sat_release_rate
                } else {
                    1.0
                };
                self.detector_average += (attenuation - self.detector_average) * rate;
                self.detector_average = self.detector_average.min(1.0);
                if !self.detector_average.is_finite() {
                    self.detector_average = 1.0;
                }
                if envelope_rate < 1.0 {
                    self.compressor_gain += (scaled_desired - self.compressor_gain) * envelope_rate;
                } else {
                    self.compressor_gain = (self.compressor_gain * envelope_rate).min(1.0);
                }
                let warped = (PI_OVER_TWO * self.compressor_gain).sin();
                let total_gain = master * warped;
                let (dl, dr) = (self.delay[0][self.read], self.delay[1][self.read]);
                // Keep what lines up with the input: past the settling, and
                // the look-ahead taken out.
                if frame >= settle + lead && out[0].len() < n {
                    out[0].push(dl * total_gain);
                    out[1].push(dr * total_gain);
                }
                self.read = (self.read + 1) % MAX_PRE_DELAY;
                self.write = (self.write + 1) % MAX_PRE_DELAY;
                frame += 1;
            }
        }
        out
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn quiet_input_comes_out_lifted_by_the_make_up_gain_and_in_time() {
        let sr = 48000.0;
        let n = 4800;
        let left: Vec<f32> = (0..n).map(|i| if i == 1000 { 0.05 } else { 0.0 }).collect();
        let out = Compressor::site(sr).run(&left, &left);
        assert_eq!(out[0].len(), n);
        let (peak_at, peak) =
            out[0].iter().enumerate().fold(
                (0, 0f32),
                |m, (i, x)| if x.abs() > m.1 { (i, x.abs()) } else { m },
            );
        assert_eq!(peak_at, 1000, "the look-ahead is taken back out");
        let c = Compressor::site(sr);
        let makeup = (1.0 / c.saturate(1.0, c.k)).powf(0.6);
        assert!(makeup > 1.0);
        assert!(
            (peak - 0.05 * makeup).abs() < 1e-4,
            "{peak} vs {}",
            0.05 * makeup
        );
    }

    #[test]
    fn a_loud_tone_is_squeezed_more_than_a_quiet_one() {
        let sr = 48000.0;
        let n = 24000;
        let gain = |level: f32| {
            let tone: Vec<f32> = (0..n)
                .map(|i| level * (i as f32 * 440.0 * 2.0 * std::f32::consts::PI / sr).sin())
                .collect();
            let out = Compressor::site(sr).run(&tone, &tone);
            out[0][n / 2..].iter().fold(0f32, |m, x| m.max(x.abs())) / level
        };
        let (quiet, loud) = (gain(0.05), gain(0.9));
        // -0.9 dBFS is 9 dB into the 30 dB knee above the -10 dB threshold.
        assert!(loud < quiet * 0.98, "{loud} vs {quiet}");
        assert!(loud > quiet * 0.8, "{loud} vs {quiet}");
    }
}
