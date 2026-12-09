/*
 * Synthwave Radio: an original synthwave piece, synthesized live with the
 * Web Audio API. No audio files, no samples, no network.
 *
 *   window.SynthwaveRadio = {
 *     start(),       -> Promise. Call from a click. Fades in over 3 s.
 *     stop(),        -> Promise. Fades out over 1.5 s, then suspends the context.
 *     isPlaying(),   -> boolean
 *     setVolume(v),  0..1, smoothed. Default 0.35; 1.0 is still background level.
 *     onState(cb),   cb({playing, section, bar, loop}) on start, stop and each
 *                    section change. bar counts from 0 within the loop; loop
 *                    counts passes from 0. Returns a function that unsubscribes.
 *   }
 *
 * The piece: 88 BPM, 112 bars (about 5 min 05 s), then it loops. Sections:
 * Intro (A minor), Verse A (A minor), Verse B (C minor), Interlude (A-flat
 * lydian), Breakdown (F minor), Build (E pedal), Reprise (A minor), Lift
 * (D minor), Outro (A minor). Odd-numbered passes swap in alternate arpeggio
 * patterns, lead phrases and timbres, so repeats differ slightly.
 *
 * The composition renders into any BaseAudioContext (live or offline):
 * SynthwaveRadio._dev.createEngine(ctx) is what the tests render.
 */
(function () {
  'use strict';

  // ---------------------------------------------------------------------------
  // Tempo and timing
  // ---------------------------------------------------------------------------
  var BPM = 88;
  var STEP = 60 / BPM / 4; // one sixteenth note, in seconds
  var BAR = STEP * 16;
  var LOOKAHEAD = 2.6; // a hidden tab's timers fire about once a second
  var TICK_MS = 200;
  var FADE_IN = 3.0;
  var FADE_OUT = 1.5;
  var DEFAULT_VOLUME = 0.35;

  // Measured offline over a full loop: with this trim the master peaks at
  // -7.6 dBFS and integrates to -20.5 LUFS before the volume control.
  var MASTER_TRIM = 0.62;

  // Per-voice peak levels, before bus gains.
  var LVL = {
    pad: 0.055, // per oscillator, 8 oscillators per chord
    arp: 0.24,
    bass: 0.09,
    kick: 0.3,
    snare: 0.15,
    hat: 0.075,
    lead: 0.09,
    chime: 0.07,
    crash: 0.03,
    riser: 0.04
  };

  // Volume control: v in 0..1 to gain. At the default 0.35 the gain is about
  // -10 dB; at 1.0 about -2 dB, so the loudest setting stays background level.
  function volumeToGain(v) {
    return v <= 0 ? 0 : 0.8 * Math.pow(v, 0.9);
  }

  // ---------------------------------------------------------------------------
  // Pitch and randomness helpers
  // ---------------------------------------------------------------------------
  var PC = { C: 0, 'C#': 1, Db: 1, D: 2, 'D#': 3, Eb: 3, E: 4, F: 5, 'F#': 6, Gb: 6,
    G: 7, 'G#': 8, Ab: 8, A: 9, 'A#': 10, Bb: 10, B: 11 };

  function midi(name) {
    var m = /^([A-G][b#]?)(\d)$/.exec(name);
    return PC[m[1]] + 12 * (+m[2] + 1);
  }

  function hz(m) {
    return 440 * Math.pow(2, (m - 69) / 12);
  }

  function mulberry32(a) {
    return function () {
      a |= 0;
      a = (a + 0x6d2b79f5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
    };
  }

  // Deterministic 0..1 from integers: the same step of the same pass always
  // gets the same humanisation, live or offline.
  function hash3(a, b, c) {
    var h = Math.imul(a | 0, 0x27d4eb2d) ^ Math.imul((b | 0) + 0x165667b1, 0x85ebca6b) ^
      Math.imul((c | 0) + 0x9e3779b1, 0xc2b2ae35);
    h = Math.imul(h ^ (h >>> 15), 0x2c1b3c6d);
    h = Math.imul(h ^ (h >>> 12), 0x297a2d39);
    h ^= h >>> 15;
    return (h >>> 0) / 2 ** 32;
  }

  function human(s, salt) {
    return 1 + (hash3(s, salt, 1) - 0.5) * 0.1;
  }

  function ramp(a, b, from, to) {
    return function (x) {
      var u = (x - from) / (to - from);
      u = u < 0 ? 0 : u > 1 ? 1 : u;
      return a + (b - a) * u;
    };
  }

  function val(v, a, b) {
    return typeof v === 'function' ? v(a, b) : v;
  }

  // ---------------------------------------------------------------------------
  // Harmony: chord qualities, pad voicings, arpeggio pools
  // ---------------------------------------------------------------------------
  // pad: intervals voiced in the pad (four distinct pitch classes).
  // arp: chord tones the arpeggiator draws from.
  var QUALITY = {
    'm9': { pad: [3, 7, 10, 14], arp: [0, 3, 7, 10, 14] },
    'm11': { pad: [3, 10, 14, 17], arp: [0, 3, 7, 10, 17] },
    'm7': { pad: [3, 7, 10, 12], arp: [0, 3, 7, 10] },
    'maj9': { pad: [4, 7, 11, 14], arp: [0, 4, 7, 11, 14] },
    'maj7': { pad: [4, 7, 11, 12], arp: [0, 4, 7, 11] },
    'maj7#11': { pad: [4, 7, 11, 18], arp: [0, 4, 7, 11, 18] },
    'add9': { pad: [4, 7, 12, 14], arp: [0, 4, 7, 14] },
    '6': { pad: [4, 7, 9, 12], arp: [0, 4, 7, 9] },
    '7sus4': { pad: [5, 7, 10, 12], arp: [0, 5, 7, 10] },
    '7': { pad: [4, 7, 10, 12], arp: [0, 4, 7, 10] }
  };

  var ARP_LO = 57; // A3
  var ARP_HI = 84; // C6

  function makeChord(spec) {
    var root = PC[spec[0]];
    var q = QUALITY[spec[1]];
    var bassPc = spec[3] ? PC[spec[3]] : root;
    var bass = 33 + ((bassPc - 9 + 12) % 12); // A1 (55 Hz) up to G#2
    var padPcs = q.pad.map(function (iv) { return (root + iv) % 12; });
    var arpPcs = q.arp.map(function (iv) { return (root + iv) % 12; });
    var pool = [];
    for (var m = ARP_LO; m <= ARP_HI; m++) if (arpPcs.indexOf(m % 12) >= 0) pool.push(m);
    return { name: spec[0] + spec[1] + (spec[3] ? '/' + spec[3] : ''), bars: spec[2],
      padPcs: padPcs, bass: bass, pool: pool, pad: null };
  }

  // Choose the voicing of four pitch classes that moves least from the
  // previous chord, sits a little below the lead's register and avoids
  // semitone rubs between neighbouring voices.
  function voiceChord(pcs, prev) {
    var opts = pcs.map(function (pc) {
      var a = [];
      for (var m = 50; m <= 77; m++) if (m % 12 === pc) a.push(m);
      return a;
    });
    var best = null;
    var bestCost = Infinity;
    var acc = [];
    (function rec(i) {
      if (i === opts.length) {
        var v = acc.slice().sort(function (a, b) { return a - b; });
        var span = v[v.length - 1] - v[0];
        if (span > 17 || span < 7) return;
        var cost = 0;
        var mean = 0;
        for (var k = 0; k < v.length; k++) {
          mean += v[k];
          if (k && v[k] - v[k - 1] === 1) cost += 7;
        }
        mean /= v.length;
        cost += Math.abs(mean - 62.5) * 0.6;
        if (v[0] < 52) cost += (52 - v[0]) * 2;
        if (prev) for (k = 0; k < v.length; k++) cost += Math.abs(v[k] - prev[k]);
        if (cost < bestCost) {
          bestCost = cost;
          best = v;
        }
        return;
      }
      for (var j = 0; j < opts[i].length; j++) {
        acc.push(opts[i][j]);
        rec(i + 1);
        acc.pop();
      }
    })(0);
    return best;
  }

  // ---------------------------------------------------------------------------
  // Rhythm patterns (16 steps per bar)
  // ---------------------------------------------------------------------------
  function hits(str) {
    var a = [];
    for (var i = 0; i < 16; i++) {
      var c = str.charAt(i);
      a.push(c === 'X' ? 1 : c === 'x' ? 0.8 : c === 'g' ? 0.5 : c === 'o' ? 0.32 : 0);
    }
    return a;
  }

  function crescendo(str, from, to) {
    var a = hits(str);
    var n = 0;
    var i;
    for (i = 0; i < 16; i++) if (a[i]) n++;
    var k = 0;
    for (i = 0; i < 16; i++) if (a[i]) a[i] = from + (to - from) * (n > 1 ? k++ / (n - 1) : 1);
    return a;
  }

  var K_HALF = hits('x.......x.......');
  var K_PUSH = hits('x.......x.x.....');
  var K_FOUR = hits('x...x...x...x...');
  var K_FOUR_BREATH = hits('x...x...x.......');
  var K_DOWN = hits('x...............');
  var K_SLOW = hits('x.........x.....');
  var S_BACK = hits('....x.......x...');
  var S_THREE = hits('........x.......');
  var S_FILLS = [hits('....x.......x.gx'), hits('....x.....g.x.gg'), hits('....x.......xg.g')];
  var S_ROLL8 = crescendo('x.x.x.x.x.x.x.x.', 0.3, 0.6);
  var S_ROLL16 = crescendo('xxxxxxxxxxxx....', 0.25, 0.7);
  var H_EIGHT = hits('g.x.g.x.g.x.g.x.');
  var H_SIXT = hits('g.xgg.x.g.xgg.x.');
  var H_SOFT = hits('o.g.o.g.o.g.o.g.');
  var H_BREATH = hits('g.x.g.x.g.x.....');

  // Arpeggio patterns: indexes into the chord's note pool, -1 is a rest.
  var ARP = {
    up8: [0, -1, 1, -1, 2, -1, 3, -1, 4, -1, 3, -1, 2, -1, 1, -1],
    roll16a: [0, 1, 2, 3, 4, 3, 2, 1, 0, 1, 2, 3, 5, 4, 3, 2],
    roll16b: [0, 2, 1, 3, 2, 4, 3, 5, 4, 6, 5, 4, 3, 2, 1, 2],
    broken16: [0, 3, 1, 4, 2, 5, 3, 6, 0, 3, 1, 4, 2, 5, 4, 3],
    skip16: [0, 2, -1, 4, 1, 3, -1, 5, 2, 4, -1, 6, 3, 5, -1, 4],
    tresillo: [0, -1, -1, 2, -1, -1, 4, -1, 1, -1, -1, 3, -1, -1, 5, -1],
    sparse: [0, -1, -1, -1, -1, -1, 4, -1, -1, -1, 2, -1, -1, -1, -1, -1],
    evolve: [0, 4, 2, 6, 1, 5, 3, 7, 2, 6, 4, 8, 3, 7, 5, 4],
    cascade: [7, 6, 5, 4, 6, 5, 4, 3, 5, 4, 3, 2, 4, 3, 2, 1]
  };

  // Bass patterns: [step, length in steps, octave up?, velocity].
  var BASS = {
    octave8: [[0, 2, 0, 1], [2, 2, 1, 0.75], [4, 2, 0, 0.9], [6, 2, 1, 0.75],
      [8, 2, 0, 0.95], [10, 2, 1, 0.75], [12, 2, 0, 0.9], [14, 2, 1, 0.75]],
    pulse8: [[0, 2, 0, 1], [2, 2, 0, 0.7], [4, 2, 0, 0.85], [6, 2, 0, 0.7],
      [8, 2, 0, 0.95], [10, 2, 0, 0.7], [12, 2, 0, 0.85], [14, 2, 0, 0.7]],
    roll: [[0, 2, 0, 1], [2, 1, 0, 0.6], [3, 2, 1, 0.75], [6, 2, 0, 0.85],
      [8, 2, 0, 0.95], [10, 1, 0, 0.6], [11, 2, 1, 0.75], [14, 2, 0, 0.8]],
    halftime: [[0, 5, 0, 1], [6, 2, 0, 0.7], [10, 2, 1, 0.7], [12, 3, 0, 0.85]],
    long: [[0, 16, 0, 0.9]]
  };

  // ---------------------------------------------------------------------------
  // Melodies: [step from the phrase start, length in steps, note]
  // ---------------------------------------------------------------------------
  var MOTIF_A = [[8, 2, 'E5'], [10, 2, 'G5'], [12, 10, 'A5'], [24, 6, 'E5'],
    [38, 2, 'D5'], [40, 4, 'E5'], [44, 12, 'B4'],
    [64, 6, 'D5'], [70, 2, 'F5'], [72, 14, 'E5'],
    [98, 2, 'B4'], [100, 4, 'D5'], [104, 10, 'E5'],
    [118, 2, 'B4'], [120, 8, 'G#4']];
  var ANSWER_B = [[4, 2, 'G4'], [6, 2, 'Bb4'], [8, 12, 'C5'],
    [36, 4, 'Eb5'], [40, 10, 'C5'],
    [68, 2, 'Bb4'], [70, 2, 'C5'], [72, 12, 'D5'],
    [100, 4, 'C5'], [104, 4, 'Ab4'], [108, 12, 'G4']];
  var MOTIF_B = [[0, 6, 'Eb5'], [6, 2, 'F5'], [8, 8, 'G5'], [18, 2, 'Bb5'], [20, 8, 'G5'],
    [36, 4, 'Bb5'], [40, 4, 'G5'], [44, 12, 'Eb5'],
    [66, 2, 'D5'], [68, 2, 'F5'], [70, 12, 'G5'],
    [96, 4, 'F5'], [100, 6, 'D5'], [112, 2, 'B4'], [114, 14, 'D5']];
  var PHRASE_INTERLUDE = [[8, 4, 'C5'], [12, 4, 'Eb5'], [16, 16, 'G5'],
    [40, 4, 'F5'], [44, 4, 'D5'], [48, 14, 'F5'],
    [68, 4, 'D5'], [72, 14, 'Bb4']];
  var MOTIF_REPRISE = [[4, 4, 'A5'], [8, 4, 'G5'], [12, 2, 'E5'], [14, 10, 'G5'],
    [38, 2, 'A5'], [40, 4, 'B5'], [44, 12, 'E5'],
    [68, 4, 'F5'], [72, 4, 'D5'], [76, 12, 'E5'],
    [102, 2, 'D5'], [104, 6, 'E5'], [112, 16, 'C#5']];
  var MOTIF_A_VARIANT = [[8, 2, 'E5'], [10, 2, 'G5'], [12, 10, 'A5'], [24, 6, 'E5'],
    [38, 2, 'D5'], [40, 4, 'E5'], [44, 12, 'B4'],
    [64, 6, 'C5'], [70, 2, 'D5'], [72, 14, 'E5'],
    [98, 2, 'F5'], [100, 4, 'E5'], [104, 12, 'C5']];
  var MOTIF_LIFT = [[2, 2, 'F5'], [4, 2, 'A5'], [6, 10, 'C6'], [20, 4, 'A5'], [24, 6, 'E5'],
    [36, 4, 'F5'], [40, 4, 'D5'], [44, 12, 'C5'],
    [68, 2, 'G5'], [70, 2, 'A5'], [72, 8, 'Bb5'], [80, 8, 'A5'],
    [100, 4, 'E5'], [104, 6, 'D5'], [112, 2, 'B4'], [114, 14, 'G#4']];
  var MOTIF_OUTRO = [[8, 2, 'E5'], [10, 2, 'G5'], [12, 14, 'A5'],
    [38, 2, 'D5'], [40, 4, 'E5'], [44, 18, 'B4']];

  // Chimes: [step from the phrase start, note, velocity]
  var CHIME_BREAKDOWN = [[0, 'C6', 0.9], [6, 'Ab5', 0.6], [12, 'G5', 0.7],
    [32, 'F5', 0.8], [38, 'C6', 0.6], [44, 'G5', 0.7],
    [64, 'Bb5', 0.8], [70, 'G5', 0.6], [76, 'Eb5', 0.7],
    [96, 'C6', 0.8], [102, 'G5', 0.6], [112, 'E5', 0.75], [118, 'G5', 0.55]];

  // ---------------------------------------------------------------------------
  // Arrangement
  // ---------------------------------------------------------------------------
  function verseDrums(fillSalt) {
    return function (b, loop) {
      return {
        k: b % 2 ? K_PUSH : K_HALF,
        s: b % 8 === 7 ? S_FILLS[(loop + fillSalt + (b >> 3)) % 3] : S_BACK,
        h: H_EIGHT,
        oh: b % 4 === 3,
        crash: b === 0
      };
    };
  }

  var SECTIONS = [
    {
      name: 'Intro', bars: 8, key: 'A minor',
      chords: [['A', 'm9', 2], ['F', 'maj7#11', 2], ['D', 'm9', 2], ['E', '7sus4', 2]],
      pad: { level: 0.95, attack: 2.4, cut: ramp(520, 1450, 0, 7) },
      arp: { pat: 'up8', level: ramp(0, 0.65, 1, 7.5), cut: ramp(700, 1900, 0, 8) },
      bass: function (b) { return b >= 2 ? 'long' : null; },
      bassLevel: ramp(0.3, 0.75, 2, 7),
      drums: function (b) { return b >= 4 ? { h: H_SOFT, hv: 0.45 + 0.13 * (b - 4) } : null; },
      chime: [[0, [[0, 'A5', 0.9], [6, 'E6', 0.5]]]],
      chimeOdd: [[0, [[0, 'E5', 0.9], [6, 'B5', 0.5]]]],
      riser: { bar: 6, bars: 2, level: 0.5 }
    },
    {
      name: 'Verse A', bars: 16, key: 'A minor',
      chords: [['A', 'm9', 2], ['F', 'maj7#11', 2], ['C', 'add9', 2, 'E'], ['D', 'm11', 2],
        ['A', 'm9', 2], ['F', 'maj7#11', 2], ['Bb', 'maj7#11', 2], ['E', '7sus4', 1], ['E', '7', 1]],
      pad: { level: 0.8, cut: ramp(1450, 1700, 0, 15) },
      arp: {
        pat: function (b, odd) { return b < 8 ? (odd ? 'roll16b' : 'roll16a') : (odd ? 'skip16' : 'roll16b'); },
        level: 0.75, cut: ramp(1900, 2500, 0, 16)
      },
      bass: 'octave8', bassLevel: 0.9,
      drums: verseDrums(0),
      lead: [[8, MOTIF_A]]
    },
    {
      name: 'Verse B', bars: 16, key: 'C minor',
      chords: [['C', 'm9', 2], ['Ab', 'maj9', 2], ['Eb', 'maj7', 2, 'Bb'], ['F', 'm9', 2],
        ['C', 'm9', 2], ['Ab', 'maj9', 2], ['Bb', '6', 2], ['G', '7sus4', 1], ['G', '7', 1]],
      pad: { level: 0.78, cut: ramp(1600, 1900, 0, 15) },
      arp: { pat: function (b, odd) { return odd ? 'skip16' : 'broken16'; }, level: 0.78, cut: ramp(2200, 2800, 0, 16) },
      bass: 'roll', bassLevel: 0.88,
      drums: function (b, loop) {
        if (b === 15) return { k: K_DOWN, h: H_SOFT, hv: 0.8 };
        return {
          k: b % 2 ? K_PUSH : K_HALF,
          s: b === 7 ? S_FILLS[(loop + 1) % 3] : S_BACK,
          h: H_SIXT,
          oh: b % 2 === 1,
          crash: b === 0
        };
      },
      lead: [[0, ANSWER_B], [8, MOTIF_B]],
      riser: { bar: 15, bars: 1, level: 0.35 }
    },
    {
      name: 'Interlude', bars: 8, key: 'A-flat lydian',
      chords: [['Ab', 'maj9', 2], ['Bb', 'add9', 2, 'Ab'], ['G', 'm7', 2], ['C', '7sus4', 1], ['C', '7', 1]],
      pad: { level: 0.9, cut: ramp(1300, 1100, 0, 7) },
      arp: { pat: 'tresillo', level: 0.7, cut: 1900 },
      bass: 'halftime', bassLevel: 0.85,
      drums: function () { return { k: K_SLOW, s: S_THREE, h: H_EIGHT, hv: 0.75 }; },
      lead: [[0, PHRASE_INTERLUDE]]
    },
    {
      name: 'Breakdown', bars: 16, key: 'F minor',
      chords: [['F', 'm9', 2], ['Db', 'maj7#11', 2], ['Ab', 'add9', 2, 'C'], ['Bb', 'm9', 2],
        ['F', 'm9', 2], ['Db', 'maj7#11', 2], ['Eb', '6', 2], ['C', '7sus4', 1], ['C', '7', 1]],
      pad: { level: 1.0, attack: 1.8, cut: ramp(1100, 850, 0, 15) },
      arp: {
        pat: function (b) { return b < 8 ? 'sparse' : 'up8'; },
        level: function (x) { return x < 8 ? 0.55 : 0.42; }, cut: 1500
      },
      bass: 'long', bassLevel: 0.6,
      drums: function (b) { return b >= 8 ? { h: H_SOFT, hv: 0.5 } : null; },
      chime: [[8, CHIME_BREAKDOWN]]
    },
    {
      name: 'Build', bars: 8, key: 'E pedal (V of A minor)',
      chords: [['E', '7sus4', 2], ['F', 'maj7', 2, 'E'], ['D', 'm9', 2, 'E'], ['E', '7sus4', 1], ['E', '7', 1]],
      pad: { level: 0.82, cut: ramp(700, 2300, 0, 7.5) },
      arp: {
        pat: function (b) { return b < 4 ? 'up8' : 'roll16a'; },
        level: ramp(0.45, 0.85, 0, 8), cut: ramp(900, 3000, 0, 8)
      },
      bass: 'pulse8', bassLevel: ramp(0.5, 0.9, 0, 7),
      drums: function (b) {
        if (b < 2) return { k: K_DOWN, kv: 0.7, h: H_SOFT, hv: 0.6 };
        if (b < 4) return { k: K_FOUR, kv: 0.7, h: H_EIGHT, hv: 0.7 };
        if (b < 6) return { k: K_FOUR, kv: 0.8, s: S_BACK, sv: 0.7, h: H_EIGHT };
        if (b === 6) return { k: K_FOUR, s: S_ROLL8, h: H_EIGHT };
        return { k: K_FOUR_BREATH, s: S_ROLL16, h: H_BREATH };
      },
      riser: { bar: 4, bars: 4, level: 0.7 }
    },
    {
      name: 'Reprise', bars: 16, key: 'A minor',
      chords: [['A', 'm9', 2], ['F', 'maj7#11', 2], ['C', 'add9', 2, 'E'], ['D', 'm11', 2],
        ['A', 'm9', 2], ['F', 'maj7#11', 2], ['Bb', 'maj7#11', 2], ['A', '7sus4', 1], ['A', '7', 1]],
      pad: { level: 0.74, cut: 1800 },
      arp: { pat: function (b, odd) { return odd ? 'roll16b' : 'evolve'; }, level: 0.8, cut: 2600 },
      bass: 'octave8', bassLevel: 0.92,
      drums: verseDrums(2),
      lead: [[8, MOTIF_REPRISE]],
      leadOdd: [[0, MOTIF_A_VARIANT], [8, MOTIF_REPRISE]]
    },
    {
      name: 'Lift', bars: 16, key: 'D minor',
      chords: [['D', 'm9', 2], ['Bb', 'maj9', 2], ['F', 'add9', 2, 'A'], ['G', 'm9', 2],
        ['D', 'm9', 2], ['Bb', 'maj9', 2], ['G', 'm9', 2], ['E', '7sus4', 1], ['E', '7', 1]],
      pad: { level: 0.74, cut: 2000 },
      arp: { pat: function (b, odd) { return odd ? 'broken16' : 'cascade'; }, level: 0.8, cut: 2800 },
      bass: function (b) { return b % 8 === 7 ? 'pulse8' : 'octave8'; }, bassLevel: 0.92,
      drums: function (b, loop) {
        if (b === 7) return { h: H_EIGHT, hv: 0.8 };
        return {
          k: K_FOUR, kv: 0.78,
          s: b === 15 ? S_FILLS[loop % 3] : S_BACK,
          h: H_EIGHT,
          oh: true,
          crash: b === 0 || b === 8
        };
      },
      lead: [[8, MOTIF_LIFT]],
      leadSoftOdd: true
    },
    {
      name: 'Outro', bars: 8, key: 'A minor',
      chords: [['A', 'm9', 2], ['F', 'maj7#11', 2], ['D', 'm9', 2], ['E', '7sus4', 2]],
      pad: { level: 0.9, cut: ramp(1600, 560, 0, 7.5) },
      arp: {
        pat: function (b) { return b < 4 ? 'roll16a' : 'up8'; },
        level: ramp(0.75, 0.12, 0, 8), cut: ramp(2300, 800, 0, 8)
      },
      bass: function (b) { return b < 4 ? 'octave8' : 'long'; },
      bassLevel: ramp(0.85, 0.3, 0, 7.5),
      drums: function (b) {
        if (b < 4) return { k: K_HALF, kv: 0.8, h: H_EIGHT, hv: 0.8 - 0.08 * b };
        if (b < 6) return { h: H_SOFT, hv: 0.5 };
        return null;
      },
      lead: [[0, MOTIF_OUTRO]]
    }
  ];

  // Compile the arrangement into a bar table.
  var BARS = [];
  var LOOP_BARS = 0;

  function phraseMap(list, withLength) {
    if (!list) return null;
    var map = {};
    list.forEach(function (entry) {
      var at = entry[0] * 16;
      entry[1].forEach(function (n) {
        var key = at + n[0];
        (map[key] = map[key] || []).push(withLength
          ? { len: n[1], m: midi(n[2]), v: n[3] || 1 }
          : { m: midi(n[1]), v: n[2] });
      });
    });
    return map;
  }

  SECTIONS.forEach(function (sec, i) {
    sec.index = i;
    sec.startBar = LOOP_BARS;
    var b = 0;
    sec.chordList = sec.chords.map(makeChord);
    sec.chordList.forEach(function (ch) {
      for (var k = 0; k < ch.bars; k++) BARS.push({ sec: sec, b: b + k, chord: ch, chordStart: k === 0 });
      b += ch.bars;
    });
    if (b !== sec.bars) throw new Error('SynthwaveRadio: bar count mismatch in ' + sec.name);
    LOOP_BARS += sec.bars;
    sec.leadMap = phraseMap(sec.lead, true);
    sec.leadMapOdd = phraseMap(sec.leadOdd, true);
    sec.chimeMap = phraseMap(sec.chime, false);
    sec.chimeMapOdd = phraseMap(sec.chimeOdd, false);
  });

  // Voice-lead the pads through the whole loop twice, so the voicing at the
  // loop seam (Outro into Intro) is chosen from the chord before it too.
  (function () {
    var chords = [];
    SECTIONS.forEach(function (sec) { chords = chords.concat(sec.chordList); });
    var prev = null;
    for (var pass = 0; pass < 2; pass++) {
      for (var i = 0; i < chords.length; i++) {
        chords[i].pad = voiceChord(chords[i].padPcs, prev);
        prev = chords[i].pad;
      }
    }
  })();

  var LOOP_STEPS = LOOP_BARS * 16;
  var LOOP_SECONDS = LOOP_STEPS * STEP;

  // ---------------------------------------------------------------------------
  // Engine: builds the audio graph in a context and schedules the arrangement.
  // ---------------------------------------------------------------------------
  function createEngine(ctx, options) {
    options = options || {};
    var only = options.only || null;
    var sr = ctx.sampleRate;
    var active = 0;
    var peakActive = 0;
    var created = 0;

    function on(part) {
      return !only || only.indexOf(part) >= 0;
    }

    function gain(v, dest) {
      var g = ctx.createGain();
      g.gain.value = v;
      if (dest) g.connect(dest);
      return g;
    }

    function filter(type, freq, q, dest) {
      var f = ctx.createBiquadFilter();
      f.type = type;
      f.frequency.value = freq;
      if (q != null) f.Q.value = q;
      if (dest) f.connect(dest);
      return f;
    }

    function panner(v, dest) {
      var p;
      if (ctx.createStereoPanner) {
        p = ctx.createStereoPanner();
        p.pan.value = v;
      } else {
        p = ctx.createGain();
      }
      if (dest) p.connect(dest);
      return p;
    }

    function osc(type, freq) {
      var o = ctx.createOscillator();
      o.type = type;
      o.frequency.value = freq;
      return o;
    }

    // Disconnect a voice's nodes once its source has finished, so long
    // sessions keep a flat node count. `hooks` are [from, to] links from
    // shared nodes into the voice, which must be cut from the shared side.
    function voice(src, nodes, hooks) {
      active++;
      created++;
      if (active > peakActive) peakActive = active;
      src.onended = function () {
        active--;
        src.onended = null;
        src.disconnect();
        for (var i = 0; i < nodes.length; i++) nodes[i].disconnect();
        if (hooks) for (i = 0; i < hooks.length; i++) hooks[i][0].disconnect(hooks[i][1]);
      };
    }

    // ---- generated buffers --------------------------------------------------
    function makeNoise(seconds, seed) {
      var len = Math.floor(seconds * sr);
      var buf = ctx.createBuffer(1, len, sr);
      var d = buf.getChannelData(0);
      var rnd = mulberry32(seed);
      for (var i = 0; i < len; i++) d[i] = rnd() * 2 - 1;
      return buf;
    }

    // Stereo noise with an exponential decay that darkens as it fades.
    function makeHall(seconds, t60, preDelay, seed, brightHz, darkHz) {
      var len = Math.floor(seconds * sr);
      var buf = ctx.createBuffer(2, len, sr);
      var pre = Math.floor(preDelay * sr);
      var body = seconds - preDelay;
      for (var ch = 0; ch < 2; ch++) {
        var d = buf.getChannelData(ch);
        var rnd = mulberry32(seed * 31 + ch);
        var y = 0;
        for (var i = pre; i < len; i++) {
          var tt = (i - pre) / sr;
          var fc = brightHz * Math.pow(darkHz / brightHz, tt / body);
          var a = Math.exp(-2 * Math.PI * fc / sr);
          y = (1 - a) * (rnd() * 2 - 1) + a * y;
          var env = Math.pow(10, -3 * tt / t60);
          if (tt < 0.012) env *= tt / 0.012;
          var left = (len - i) / sr;
          if (left < 0.1) env *= left / 0.1;
          d[i] = y * env;
        }
      }
      return buf;
    }

    // Gated reverb: dense, nearly flat, then cut off.
    function makeGate(seconds, seed) {
      var len = Math.floor(seconds * sr);
      var buf = ctx.createBuffer(2, len, sr);
      var a = Math.exp(-2 * Math.PI * 4500 / sr);
      for (var ch = 0; ch < 2; ch++) {
        var d = buf.getChannelData(ch);
        var rnd = mulberry32(seed * 17 + ch);
        var y = 0;
        for (var i = 0; i < len; i++) {
          var tt = i / sr;
          y = (1 - a) * (rnd() * 2 - 1) + a * y;
          var env = Math.exp(-tt / 0.45);
          if (tt < 0.004) env *= tt / 0.004;
          var left = (len - i) / sr;
          if (left < 0.025) env *= left / 0.025;
          d[i] = y * env;
        }
      }
      return buf;
    }

    function makePulse(duty) {
      var n = 40;
      var re = new Float32Array(n);
      var im = new Float32Array(n);
      for (var k = 1; k < n; k++) {
        var c = 2 / (k * Math.PI) * Math.sin(k * Math.PI * duty);
        re[k] = c * Math.cos(k * Math.PI * duty);
        im[k] = c * Math.sin(k * Math.PI * duty);
      }
      return ctx.createPeriodicWave(re, im);
    }

    var noise = makeNoise(2, 9001);
    var pulse = makePulse(0.28);

    // ---- master chain ---------------------------------------------------------
    var output = gain(MASTER_TRIM);
    var limiter = ctx.createDynamicsCompressor();
    limiter.threshold.value = -18;
    limiter.knee.value = 10;
    limiter.ratio.value = 3.5;
    limiter.attack.value = 0.006;
    limiter.release.value = 0.28;
    limiter.connect(output);
    var lowpass = filter('lowpass', 9000, 0.55, limiter);
    var lowShelf = filter('lowshelf', 120, null, lowpass);
    lowShelf.gain.value = -3;
    var subCut = filter('highpass', 38, 0.7, lowShelf);
    var mix = gain(1, subCut);

    // ---- shared effects -------------------------------------------------------
    var revIn = gain(1);
    var revHp = filter('highpass', 220, 0.7);
    revIn.connect(revHp);
    var hall = ctx.createConvolver();
    hall.buffer = makeHall(2.9, 2.6, 0.018, 7, 6500, 1400);
    revHp.connect(hall);
    var revOut = gain(0.55, mix);
    hall.connect(revOut);

    var gateIn = gain(1);
    var gate = ctx.createConvolver();
    gate.buffer = makeGate(0.26, 3);
    gateIn.connect(gate);
    gate.connect(gain(0.5, mix));

    // Ping-pong delay at a dotted eighth.
    var delayIn = gain(1);
    delayIn.channelCount = 1;
    delayIn.channelCountMode = 'explicit';
    var dl = ctx.createDelay(1.5);
    var dr = ctx.createDelay(1.5);
    dl.delayTime.value = STEP * 3;
    dr.delayTime.value = STEP * 3;
    var merge = ctx.createChannelMerger(2);
    var feedback = gain(0.36);
    var fbHp = filter('highpass', 320, 0.7);
    var fbLp = filter('lowpass', 2600, 0.7);
    delayIn.connect(dl);
    dl.connect(merge, 0, 0);
    dl.connect(dr);
    dr.connect(merge, 0, 1);
    dr.connect(fbHp);
    fbHp.connect(fbLp);
    fbLp.connect(feedback);
    feedback.connect(dl);
    var delayOut = gain(0.5, mix);
    merge.connect(delayOut);
    delayOut.connect(gain(0.25, revIn));

    // Sidechain-style dip on pads and arp at each kick.
    var duck = gain(1, mix);

    // Pads: detuned pairs split hard across two panned buses, one shared filter.
    var padOut = gain(1, duck);
    padOut.connect(gain(0.32, revIn));
    var padFilter = filter('lowpass', 520, 0.6, padOut);
    var padL = panner(-0.5, padFilter);
    var padR = panner(0.5, padFilter);
    var padLfo = osc('sine', 0.071);
    var padLfoAmt = gain(140);
    padLfo.connect(padLfoAmt);
    padLfoAmt.connect(padFilter.frequency);
    padLfo.start();

    var arpOut = gain(1, duck);
    arpOut.connect(gain(0.3, delayIn));
    arpOut.connect(gain(0.2, revIn));
    var arpL = panner(-0.3, arpOut);
    var arpR = panner(0.3, arpOut);

    var bassOut = gain(1, mix);

    var drumOut = gain(1, mix);
    var snareBus = gain(1, drumOut);
    snareBus.connect(gain(0.65, gateIn));
    snareBus.connect(gain(0.12, revIn));
    var hatBus = panner(0.18, drumOut);
    hatBus.connect(gain(0.08, revIn));

    // Lead: chorus of two modulated short delays, plus delay and reverb sends.
    var leadIn = gain(1);
    leadIn.connect(gain(0.75, mix));
    [[-0.6, 0.013, 0.53], [0.6, 0.019, 0.71]].forEach(function (c) {
      var d = ctx.createDelay(0.05);
      d.delayTime.value = c[1];
      var lfo = osc('sine', c[2]);
      var depth = gain(0.0022);
      lfo.connect(depth);
      depth.connect(d.delayTime);
      lfo.start();
      leadIn.connect(d);
      d.connect(panner(c[0], gain(0.6, mix)));
    });
    leadIn.connect(gain(0.32, delayIn));
    leadIn.connect(gain(0.38, revIn));
    var vibLfo = osc('sine', 5.2);
    vibLfo.start();

    var chimeOut = gain(0.9, mix);
    chimeOut.connect(gain(0.6, revIn));
    chimeOut.connect(gain(0.25, delayIn));

    var fxOut = gain(1, mix);
    fxOut.connect(gain(0.35, revIn));

    // ---- instruments ----------------------------------------------------------
    function padChord(t, chord, amp, attack) {
      var dur = chord.bars * BAR;
      // Linear in and out: the next chord's attack starts as this release
      // does, so successive chords crossfade with at most a 3 dB dip.
      var release = Math.max(attack, 1.6);
      var end = t + dur + release;
      var gl = gain(0, padL);
      var gr = gain(0, padR);
      [gl, gr].forEach(function (g) {
        g.gain.setValueAtTime(0, t);
        g.gain.linearRampToValueAtTime(amp, t + attack);
        g.gain.setValueAtTime(amp, t + dur);
        g.gain.linearRampToValueAtTime(0, end);
      });
      var oscs = [];
      chord.pad.forEach(function (m, i) {
        var f = hz(m);
        var a = osc('sawtooth', f);
        a.detune.value = -7 - i;
        a.connect(gl);
        a.start(t);
        var c = osc('sawtooth', f);
        c.detune.value = 7 + i;
        c.connect(gr);
        c.start(t + 0.011 + i * 0.003);
        oscs.push(a, c);
      });
      oscs.forEach(function (o) { o.stop(end + 0.05); });
      voice(oscs[0], oscs.slice(1).concat([gl, gr]));
    }

    function arpNote(t, m, amp, cut, right) {
      var o = osc('sine', hz(m));
      o.setPeriodicWave(pulse);
      var f = filter('lowpass', cut, 2.2);
      f.frequency.setValueAtTime(Math.min(cut * 2.4, 12000), t);
      f.frequency.exponentialRampToValueAtTime(Math.max(cut * 0.55, 200), t + 0.18);
      var g = gain(0, right ? arpR : arpL);
      g.gain.setValueAtTime(0, t);
      g.gain.linearRampToValueAtTime(amp, t + 0.004);
      g.gain.exponentialRampToValueAtTime(amp * 0.0015, t + 0.42);
      o.connect(f);
      f.connect(g);
      o.start(t);
      o.stop(t + 0.44);
      voice(o, [f, g]);
    }

    function bassNote(t, dur, m, amp, long) {
      var f0 = hz(m);
      var o1 = osc('sawtooth', f0);
      var o2 = osc('sine', f0);
      var body = gain(0.4);
      var f = filter('lowpass', 420, 1.2);
      if (!long) {
        f.frequency.setValueAtTime(1150, t);
        f.frequency.exponentialRampToValueAtTime(340, t + 0.2);
      }
      var attack = long ? 0.35 : 0.006;
      var release = long ? 0.7 : 0.07;
      var g = gain(0, bassOut);
      g.gain.setValueAtTime(0, t);
      g.gain.linearRampToValueAtTime(amp, t + attack);
      g.gain.setValueAtTime(amp, t + dur);
      g.gain.exponentialRampToValueAtTime(amp * 0.002, t + dur + release);
      o1.connect(f);
      o2.connect(body);
      body.connect(f);
      f.connect(g);
      var end = t + dur + release + 0.02;
      o1.start(t);
      o2.start(t);
      o1.stop(end);
      o2.stop(end);
      voice(o1, [o2, body, f, g]);
    }

    function leadNote(t, dur, m, amp, soft) {
      var f0 = hz(m);
      var o1 = osc(soft ? 'triangle' : 'sawtooth', f0);
      o1.detune.value = -6;
      var o2 = osc(soft ? 'sine' : 'square', soft ? f0 * 2 : f0);
      o2.detune.value = 6;
      var mix2 = gain(soft ? 0.18 : 0.32);
      var lp = filter('lowpass', soft ? 1700 : 2400, 0.9);
      o1.connect(lp);
      o2.connect(mix2);
      mix2.connect(lp);
      var vib = gain(0);
      vibLfo.connect(vib);
      vib.connect(o1.detune);
      vib.connect(o2.detune);
      if (dur > 0.45) {
        vib.gain.setValueAtTime(0, t + 0.3);
        vib.gain.linearRampToValueAtTime(11, t + Math.min(dur, 0.9));
      }
      var g = gain(0, leadIn);
      var attack = 0.03;
      var release = 0.35;
      var sustain = amp * 0.8;
      var held = sustain + (amp - sustain) * Math.exp(-(dur - attack) / 0.25);
      g.gain.setValueAtTime(0, t);
      g.gain.linearRampToValueAtTime(amp, t + attack);
      g.gain.setTargetAtTime(sustain, t + attack, 0.25);
      g.gain.setValueAtTime(held, t + dur);
      g.gain.exponentialRampToValueAtTime(held * 0.001, t + dur + release);
      lp.connect(g);
      var end = t + dur + release + 0.02;
      o1.start(t);
      o2.start(t);
      o1.stop(end);
      o2.stop(end);
      voice(o1, [o2, mix2, lp, vib, g], [[vibLfo, vib]]);
    }

    function chimeNote(t, m, amp) {
      var f0 = hz(m);
      var c = osc('sine', f0);
      var mod = osc('sine', f0 * 3.5);
      var index = gain(0);
      index.gain.setValueAtTime(f0 * 0.9, t);
      index.gain.exponentialRampToValueAtTime(f0 * 0.02, t + 1.4);
      mod.connect(index);
      index.connect(c.frequency);
      var g = gain(0, chimeOut);
      g.gain.setValueAtTime(0, t);
      g.gain.linearRampToValueAtTime(amp, t + 0.01);
      g.gain.exponentialRampToValueAtTime(amp * 0.001, t + 3.2);
      c.connect(g);
      c.start(t);
      mod.start(t);
      c.stop(t + 3.25);
      mod.stop(t + 3.25);
      voice(c, [mod, index, g]);
    }

    function noiseSource(t, dur, s, salt, loop) {
      var n = ctx.createBufferSource();
      n.buffer = noise;
      n.loop = !!loop;
      var span = noise.duration - (loop ? 0 : dur) - 0.01;
      n.start(t, Math.max(0, hash3(s, salt, 7) * span));
      n.stop(t + dur);
      return n;
    }

    function kick(t, amp, s) {
      var o = osc('sine', 150);
      o.frequency.setValueAtTime(150, t);
      o.frequency.exponentialRampToValueAtTime(62, t + 0.055);
      o.frequency.exponentialRampToValueAtTime(52, t + 0.24);
      var g = gain(0, drumOut);
      g.gain.setValueAtTime(0, t);
      g.gain.linearRampToValueAtTime(amp, t + 0.004);
      g.gain.exponentialRampToValueAtTime(amp * 0.3, t + 0.09);
      g.gain.exponentialRampToValueAtTime(amp * 0.001, t + 0.26);
      o.connect(g);
      o.start(t);
      o.stop(t + 0.28);
      voice(o, [g]);
      // A soft beater click so the kick reads on small speakers without boom.
      var n = noiseSource(t, 0.03, s, 21);
      var bp = filter('bandpass', 2600, 0.9);
      var ng = gain(0, drumOut);
      ng.gain.setValueAtTime(0, t);
      ng.gain.linearRampToValueAtTime(amp * 0.2, t + 0.002);
      ng.gain.exponentialRampToValueAtTime(amp * 0.0002, t + 0.025);
      n.connect(bp);
      bp.connect(ng);
      voice(n, [bp, ng]);
      duck.gain.setTargetAtTime(0.8, t, 0.01);
      duck.gain.setTargetAtTime(1, t + 0.06, 0.12);
    }

    function snare(t, amp, s) {
      var n = noiseSource(t, 0.22, s, 23);
      var hp = filter('highpass', 600, 0.7);
      var bp = filter('bandpass', 1900, 0.6);
      var g = gain(0, snareBus);
      g.gain.setValueAtTime(0, t);
      g.gain.linearRampToValueAtTime(amp, t + 0.002);
      g.gain.exponentialRampToValueAtTime(amp * 0.001, t + 0.2);
      n.connect(hp);
      hp.connect(bp);
      bp.connect(g);
      voice(n, [hp, bp, g]);
      var o = osc('triangle', 210);
      o.frequency.setValueAtTime(210, t);
      o.frequency.exponentialRampToValueAtTime(165, t + 0.06);
      var og = gain(0, snareBus);
      og.gain.setValueAtTime(0, t);
      og.gain.linearRampToValueAtTime(amp * 0.5, t + 0.002);
      og.gain.exponentialRampToValueAtTime(amp * 0.0005, t + 0.09);
      o.connect(og);
      o.start(t);
      o.stop(t + 0.1);
      voice(o, [og]);
    }

    function hat(t, amp, s, open) {
      var dur = open ? 0.32 : 0.05;
      var n = noiseSource(t, dur + 0.01, s, 29);
      var hp = filter('highpass', 7200, 0.8);
      var g = gain(0, hatBus);
      g.gain.setValueAtTime(0, t);
      g.gain.linearRampToValueAtTime(amp, t + 0.001);
      g.gain.exponentialRampToValueAtTime(amp * 0.001, t + dur);
      n.connect(hp);
      hp.connect(g);
      voice(n, [hp, g]);
    }

    function crash(t, amp, s) {
      var n = noiseSource(t, 2.3, s, 31, true);
      var hp = filter('highpass', 3500, 0.7);
      var lp = filter('lowpass', 8000, 0.7);
      var g = gain(0, fxOut);
      g.gain.setValueAtTime(0, t);
      g.gain.linearRampToValueAtTime(amp, t + 0.005);
      g.gain.exponentialRampToValueAtTime(amp * 0.001, t + 2.2);
      n.connect(hp);
      hp.connect(lp);
      lp.connect(g);
      voice(n, [hp, lp, g]);
    }

    function riser(t, dur, level, s) {
      var n = noiseSource(t, dur + 0.02, s, 37, true);
      var bp = filter('bandpass', 300, 2.5);
      bp.frequency.setValueAtTime(300, t);
      bp.frequency.exponentialRampToValueAtTime(3800, t + dur);
      var g = gain(0, fxOut);
      g.gain.setValueAtTime(0, t);
      g.gain.linearRampToValueAtTime(LVL.riser * level, t + dur * 0.92);
      g.gain.linearRampToValueAtTime(0, t + dur);
      n.connect(bp);
      bp.connect(g);
      voice(n, [bp, g]);
    }

    // ---- scheduler ------------------------------------------------------------
    var origin = 0;
    var nextStep = 0;
    var started = false;
    var events = [];

    function drumStep(d, st, t, s) {
      var kv = d.kv == null ? 1 : d.kv;
      var sv = d.sv == null ? 1 : d.sv;
      var hv = d.hv == null ? 1 : d.hv;
      if (d.k && d.k[st]) kick(t, LVL.kick * d.k[st] * kv * human(s, 11), s);
      if (d.s && d.s[st]) snare(t, LVL.snare * d.s[st] * sv * human(s, 13), s);
      if (d.oh && st === 14) hat(t, LVL.hat * 0.6 * hv, s, true);
      else if (d.h && d.h[st]) hat(t, LVL.hat * d.h[st] * hv * human(s, 17), s, false);
      if (d.crash && st === 0) crash(t, LVL.crash, s);
    }

    function scheduleStep(s) {
      var t = origin + s * STEP;
      var loop = Math.floor(s / LOOP_STEPS);
      var ls = s - loop * LOOP_STEPS;
      var barL = ls >> 4;
      var st = ls & 15;
      var info = BARS[barL];
      var sec = info.sec;
      var b = info.b;
      var odd = loop % 2 === 1;
      var x = b + st / 16;
      var pos = b * 16 + st;

      if (st === 0) {
        if (b === 0) events.push({ time: t, section: sec.name, bar: barL, loop: loop });
        if (info.chordStart && on('pad')) {
          padChord(t, info.chord, LVL.pad * val(sec.pad.level, b), sec.pad.attack || 0.9);
        }
        padFilter.frequency.setTargetAtTime(val(sec.pad.cut, b), t, 0.9);
        if (sec.riser && sec.riser.bar === b && on('fx')) riser(t, sec.riser.bars * BAR, sec.riser.level, s);
      }

      var d = sec.drums ? sec.drums(b, loop) : null;
      if (d && on('drums')) drumStep(d, st, t, s);

      var bp = val(sec.bass, b);
      if (bp && on('bass')) {
        var pat = BASS[bp];
        for (var i = 0; i < pat.length; i++) {
          if (pat[i][0] !== st) continue;
          var long = bp === 'long';
          var dur = pat[i][1] * STEP * (long ? 0.97 : 0.82);
          var amp = LVL.bass * pat[i][3] * val(sec.bassLevel, b) * human(s, 5);
          bassNote(t, dur, info.chord.bass + 12 * pat[i][2], amp, long);
        }
      }

      if (on('arp')) {
        var idx = ARP[val(sec.arp.pat, b, odd)][st];
        var lv = val(sec.arp.level, x);
        if (idx >= 0 && lv > 0.01) {
          var pool = info.chord.pool;
          var accent = st % 4 === 0 ? 1 : st % 2 === 0 ? 0.82 : 0.68;
          arpNote(t, pool[idx % pool.length], LVL.arp * lv * accent * human(s, 3),
            val(sec.arp.cut, x), (st & 2) !== 0);
        }
      }

      if (on('lead')) {
        var lm = odd && sec.leadMapOdd ? sec.leadMapOdd : sec.leadMap;
        var notes = lm && lm[pos];
        if (notes) {
          for (i = 0; i < notes.length; i++) {
            leadNote(t, notes[i].len * STEP, notes[i].m, LVL.lead * notes[i].v * human(s, 7),
              odd && !!sec.leadSoftOdd);
          }
        }
      }

      if (on('chime')) {
        var cm = odd && sec.chimeMapOdd ? sec.chimeMapOdd : sec.chimeMap;
        var chimes = cm && cm[pos];
        if (chimes) for (i = 0; i < chimes.length; i++) chimeNote(t, chimes[i].m, LVL.chime * chimes[i].v);
      }
    }

    function positionAt(time) {
      var s = started ? Math.max(0, Math.floor((time - origin) / STEP + 1e-6)) : 0;
      var loop = Math.floor(s / LOOP_STEPS);
      var barL = (s - loop * LOOP_STEPS) >> 4;
      return { section: BARS[barL].sec.name, bar: barL, loop: loop };
    }

    return {
      output: output,
      begin: function (t) {
        origin = t;
        nextStep = 0;
        started = true;
      },
      started: function () { return started; },
      // If the scheduler was starved (a frozen tab), shift the timeline so
      // the music resumes where it was rather than bursting missed notes.
      catchUp: function (now) {
        if (!started) return;
        var t = origin + nextStep * STEP;
        if (t < now + 0.02) origin += now + 0.1 - t;
      },
      scheduleUntil: function (until) {
        if (!started) return;
        while (origin + nextStep * STEP < until) {
          scheduleStep(nextStep);
          nextStep++;
        }
      },
      takeEvents: function (until) {
        var out = [];
        while (events.length && events[0].time <= until) out.push(events.shift());
        return out;
      },
      positionAt: positionAt,
      stats: function () {
        return { active: active, peakActive: peakActive, created: created, origin: origin, nextStep: nextStep };
      }
    };
  }

  // ---------------------------------------------------------------------------
  // Player
  // ---------------------------------------------------------------------------
  var player = {
    ctx: null,
    engine: null,
    volGain: null,
    fadeGain: null,
    fade: { from: 0, to: 0, t0: 0, dur: 0 },
    playing: false,
    token: 0,
    timer: null,
    suspendTimer: null,
    volume: DEFAULT_VOLUME,
    listeners: [],
    current: { section: SECTIONS[0].name, bar: 0, loop: 0 }
  };

  function report(err) {
    if (typeof window.reportError === 'function') window.reportError(err);
    else if (window.console) console.error(err);
  }

  function emit() {
    var pos = player.current;
    if (player.ctx && player.engine.started()) pos = player.engine.positionAt(player.ctx.currentTime);
    var state = { playing: player.playing, section: pos.section, bar: pos.bar, loop: pos.loop };
    player.listeners.slice().forEach(function (cb) {
      try {
        cb(state);
      } catch (err) {
        report(err);
      }
    });
  }

  function setup() {
    var AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) throw new Error('Web Audio is not available in this browser');
    var ctx;
    try {
      ctx = new AC({ latencyHint: 'playback' });
    } catch (e) {
      ctx = new AC();
    }
    var engine = createEngine(ctx);
    player.volGain = ctx.createGain();
    player.volGain.gain.value = volumeToGain(player.volume);
    player.fadeGain = ctx.createGain();
    player.fadeGain.gain.value = 0;
    engine.output.connect(player.volGain);
    player.volGain.connect(player.fadeGain);
    player.fadeGain.connect(ctx.destination);
    player.ctx = ctx;
    player.engine = engine;
    document.addEventListener('visibilitychange', function () {
      if (!player.playing) return;
      if (player.ctx.state !== 'running') Promise.resolve(player.ctx.resume()).catch(function () {});
      tick();
    });
  }

  function fadeValue(t) {
    var f = player.fade;
    var u = f.dur > 0 ? (t - f.t0) / f.dur : 1;
    if (u <= 0) return f.from;
    if (u >= 1) return f.to;
    var e = f.to > f.from ? u * u : 1 - (1 - u) * (1 - u);
    return f.from + (f.to - f.from) * e;
  }

  // Fade along a curve that is roughly even in loudness: a slow start on the
  // way in, a quick drop then a long tail on the way out.
  function fadeTo(target, dur) {
    var g = player.fadeGain.gain;
    var now = player.ctx.currentTime;
    var from = fadeValue(now);
    player.fade = { from: from, to: target, t0: now, dur: dur };
    g.cancelScheduledValues(now);
    g.setValueAtTime(from, now);
    var n = 12;
    for (var i = 1; i <= n; i++) g.linearRampToValueAtTime(fadeValue(now + dur * i / n), now + dur * i / n);
  }

  function tick() {
    var ctx = player.ctx;
    if (!ctx || ctx.state !== 'running' || !player.engine.started()) return;
    var now = ctx.currentTime;
    player.engine.catchUp(now);
    player.engine.scheduleUntil(now + LOOKAHEAD);
    var evs = player.engine.takeEvents(now + 0.02);
    for (var i = 0; i < evs.length; i++) {
      var ev = evs[i];
      var changed = ev.section !== player.current.section || ev.loop !== player.current.loop;
      player.current = { section: ev.section, bar: ev.bar, loop: ev.loop };
      if (changed && player.playing) emit();
    }
  }

  function startTimer() {
    if (player.timer == null) player.timer = setInterval(tick, TICK_MS);
  }

  function stopTimer() {
    if (player.timer != null) clearInterval(player.timer);
    player.timer = null;
  }

  window.SynthwaveRadio = {
    start: function () {
      try {
        if (!player.ctx) setup();
      } catch (err) {
        return Promise.reject(err);
      }
      var wasPlaying = player.playing;
      var token = ++player.token;
      clearTimeout(player.suspendTimer);
      player.playing = true;
      var ctx = player.ctx;
      var resumed = ctx.state === 'running' ? null : ctx.resume();
      return Promise.resolve(resumed).then(function () {
        if (token !== player.token) return;
        if (!player.engine.started()) {
          player.engine.begin(ctx.currentTime + 0.12);
          player.current = player.engine.positionAt(ctx.currentTime + 0.12);
        }
        fadeTo(1, FADE_IN);
        startTimer();
        tick();
        if (!wasPlaying) emit();
      }, function (err) {
        if (token === player.token) {
          player.playing = false;
          emit();
        }
        throw err;
      });
    },

    stop: function () {
      if (!player.playing) return Promise.resolve();
      player.playing = false;
      var token = ++player.token;
      if (player.ctx) fadeTo(0, FADE_OUT);
      emit();
      return new Promise(function (resolve) {
        player.suspendTimer = setTimeout(function () {
          if (token !== player.token) return resolve();
          stopTimer();
          Promise.resolve(player.ctx.suspend()).then(resolve, resolve);
        }, FADE_OUT * 1000 + 120);
      });
    },

    isPlaying: function () {
      return player.playing;
    },

    setVolume: function (v) {
      v = +v;
      if (!(v >= 0)) v = 0;
      if (v > 1) v = 1;
      player.volume = v;
      if (player.ctx) player.volGain.gain.setTargetAtTime(volumeToGain(v), player.ctx.currentTime, 0.08);
    },

    onState: function (cb) {
      if (typeof cb !== 'function') return function () {};
      player.listeners.push(cb);
      return function () {
        var i = player.listeners.indexOf(cb);
        if (i >= 0) player.listeners.splice(i, 1);
      };
    },

    // For tests and offline rendering; not part of the player API.
    _dev: {
      createEngine: createEngine,
      volumeToGain: volumeToGain,
      bpm: BPM,
      stepSeconds: STEP,
      barSeconds: BAR,
      loopBars: LOOP_BARS,
      loopSeconds: LOOP_SECONDS,
      sections: SECTIONS.map(function (s) {
        return { name: s.name, key: s.key, startBar: s.startBar, bars: s.bars,
          start: s.startBar * BAR, chords: s.chordList.map(function (c) { return c.name; }),
          voicings: s.chordList.map(function (c) { return c.pad; }) };
      }),
      player: player
    }
  };
})();
