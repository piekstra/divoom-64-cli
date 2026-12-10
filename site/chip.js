/*
 * Chip: the site's 8-bit sound chip, synthesized live with the Web Audio API.
 * Voices after the NES and Game Boy: pulse waves, a triangle, a saw, and
 * noise drums. No samples; the only files fetched are tunes.json, the first
 * time a tune plays, and any other file of this site's tunes that load()
 * names (soundtracks.json, the first time a playlist plays).
 *
 *   window.Chip = {
 *     tunes()            -> Promise<tune[]>, every tune in tunes.json
 *     load(file)         -> Promise<tune[]>, the tunes in another file of this
 *                           site in tunes.json's shape (soundtracks.json),
 *                           fetched once; play() then knows them too.
 *     play(id, opts)     -> Promise. Call from a click. opts.loops: how many
 *                           times to play the loop before ending (default:
 *                           until stopped). opts.from: the file the tune is
 *                           in (default tunes.json). opts.at: start this many
 *                           seconds into the tune, intro included.
 *                           Replaces whatever was playing.
 *     stop()             -> fades out over 0.4 s
 *     isPlaying(), current() -> the playing tune's id, or null
 *     position()         -> {id, seconds, intro, loop} while a tune plays:
 *                           seconds into it as heard (intro included), and
 *                           the intro's and the loop's length; else null.
 *     setVolume(v)       0..1, the same curve as the synthwave radio
 *     onState(cb)        cb({playing, id, title, ended}) on start, stop and
 *                        a natural end. Returns a function that unsubscribes.
 *     sfx(name)          a short sound over whatever plays: coin, oneup,
 *                        blip, down, start. Call from a click or key.
 *   }
 *
 * A tune is JSON (see site/TUNES.md for the notation):
 *
 *   {"id": "halloween", "title": "…", "bpm": 132, "swing": 0, "gain": 1,
 *    "voices": {"lead": {"wave": "pulse25", "env": "pluck", "vol": 0.5}, …},
 *    "patterns": {"A": {"lead": "E5 . G5 . …", …}, …},
 *    "intro": ["I"], "order": ["A", "A", "B"]}
 *
 * Chip._dev.parse(tune) checks a tune and returns {errors, song};
 * Chip._dev.createEngine(ctx) renders into any BaseAudioContext, which is
 * what site/dev/check-tunes.mjs uses to measure every tune offline.
 */
(function () {
  'use strict';

  var LOOKAHEAD = 1.6; // a hidden tab's timers fire about once a second
  var TICK_MS = 250;
  var FADE_IN = 0.08;
  var FADE_OUT = 0.4;
  var DEFAULT_VOLUME = 0.35;
  var MASTER_TRIM = 0.25;

  var WAVES = ['pulse12', 'pulse25', 'pulse50', 'square', 'triangle', 'saw', 'sine', 'noise'];
  var ENVS = {
    // attack s, decay s, sustain 0..1, release s
    pluck: [0.004, 0.18, 0.35, 0.08],
    stab: [0.002, 0.07, 0.0, 0.03],
    organ: [0.006, 0.02, 0.85, 0.06],
    pad: [0.25, 0.4, 0.7, 0.5],
    bell: [0.002, 0.6, 0.15, 0.6],
    bass: [0.004, 0.12, 0.7, 0.05],
    swell: [0.12, 0.2, 0.8, 0.3]
  };
  var CHORDS = {
    maj: [0, 4, 7], min: [0, 3, 7], '7': [0, 4, 7, 10], maj7: [0, 4, 7, 11],
    min7: [0, 3, 7, 10], sus2: [0, 2, 7], sus4: [0, 5, 7], dim: [0, 3, 6],
    aug: [0, 4, 8], '5': [0, 7], oct: [0, 12], add9: [0, 4, 7, 14]
  };
  var DRUMS = 'ksSoOhcCtTxb';
  var NOTE_RE = /^([!?]?)(~?)([A-G])([#b]?)(-?[0-8])(?::([a-z0-9]+))?$/;
  var DRUM_RE = /^([!?]?)([ksoOhcCtTxbS])$/;
  var LETTER = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
  // A soundtrack (TUNES.md) draws on many tunes' voices, but no more than
  // MAX_PLAYING have a line in any one pattern.
  var MAX_VOICES = 96;
  var MAX_PLAYING = 6;

  function volumeToGain(v) {
    return v <= 0 ? 0 : 0.8 * Math.pow(v, 0.9);
  }
  function hz(midi) {
    return 440 * Math.pow(2, (midi - 69) / 12);
  }

  // ---------------------------------------------------------------------------
  // Parsing: a tune to a song, a flat list of note events per voice
  // ---------------------------------------------------------------------------

  function envOf(spec) {
    if (Array.isArray(spec) && spec.length === 4 && spec.every(function (n) { return typeof n === 'number' && n >= 0; })) {
      return spec;
    }
    return ENVS[spec] || null;
  }

  function parse(tune) {
    var errors = [];
    var err = function (m) { errors.push((tune && tune.id ? tune.id + ': ' : '') + m); };
    if (!tune || typeof tune !== 'object') return { errors: ['a tune is an object'], song: null };
    if (typeof tune.id !== 'string' || !/^[a-z0-9-]+$/.test(tune.id)) err('id must be lowercase letters, digits and dashes');
    if (typeof tune.title !== 'string' || !tune.title.trim()) err('a title is needed');
    var bpm = tune.bpm;
    if (typeof bpm !== 'number' || bpm < 50 || bpm > 240) err('bpm must be 50-240');
    var swing = tune.swing == null ? 0 : tune.swing;
    if (typeof swing !== 'number' || swing < 0 || swing > 0.5) err('swing must be 0-0.5');
    var gain = tune.gain == null ? 1 : tune.gain;
    if (typeof gain !== 'number' || gain <= 0 || gain > 4) err('gain must be above 0 and at most 4');

    var voices = tune.voices && typeof tune.voices === 'object' ? tune.voices : {};
    var names = Object.keys(voices);
    if (names.length < 1 || names.length > MAX_VOICES) err('a tune has 1-' + MAX_VOICES + ' voices');
    var vs = {};
    names.forEach(function (name) {
      var v = voices[name] || {};
      if (WAVES.indexOf(v.wave) < 0) err('voice ' + name + ': wave must be one of ' + WAVES.join(', '));
      var env = v.wave === 'noise' ? ENVS.stab : envOf(v.env == null ? 'pluck' : v.env);
      if (!env) err('voice ' + name + ': env must be ' + Object.keys(ENVS).join(', ') + ' or [attack, decay, sustain, release]');
      var vol = v.vol == null ? 0.5 : v.vol;
      if (typeof vol !== 'number' || vol < 0 || vol > 1) err('voice ' + name + ': vol must be 0-1');
      var vib = v.vibrato == null ? 0 : v.vibrato;
      if (typeof vib !== 'number' || vib < 0 || vib > 1) err('voice ' + name + ': vibrato must be 0-1 (semitones)');
      var echo = v.echo == null ? 0 : v.echo;
      if (typeof echo !== 'number' || echo < 0 || echo > 0.6) err('voice ' + name + ': echo must be 0-0.6');
      var pan = v.pan == null ? 0 : v.pan;
      if (typeof pan !== 'number' || pan < -1 || pan > 1) err('voice ' + name + ': pan must be -1 to 1');
      var arp = v.arp == null ? 24 : v.arp;
      if (typeof arp !== 'number' || arp < 4 || arp > 60) err('voice ' + name + ': arp must be 4-60 notes a second');
      var vswing = v.swing == null ? swing : v.swing;
      if (typeof vswing !== 'number' || vswing < 0 || vswing > 0.5) err('voice ' + name + ': swing must be 0-0.5');
      var grid = v.grid == null ? 1 : v.grid;
      if (grid !== 1 && grid !== 2 && grid !== 4) err('voice ' + name + ': grid must be 1, 2 or 4');
      vs[name] = { wave: v.wave, env: env || ENVS.pluck, vol: vol, vibrato: vib, echo: echo, pan: pan, arp: arp, swing: vswing, grid: grid };
    });

    var patterns = tune.patterns && typeof tune.patterns === 'object' ? tune.patterns : {};
    var intro = tune.intro == null ? [] : tune.intro;
    var order = tune.order;
    if (!Array.isArray(intro)) err('intro is a list of pattern names');
    if (!Array.isArray(order) || order.length < 1) err('order is a list of at least one pattern name');
    if (errors.length) return { errors: errors, song: null };

    // Each pattern: voice -> list of tokens, every voice the same length.
    var parsed = {};
    Object.keys(patterns).forEach(function (pname) {
      var p = patterns[pname] || {};
      var len = -1;
      var lines = {};
      Object.keys(p).forEach(function (vname) {
        if (!vs[vname]) { err('pattern ' + pname + ': no voice named ' + vname); return; }
        if (typeof p[vname] !== 'string') { err('pattern ' + pname + '.' + vname + ' must be a string'); return; }
        var toks = p[vname].split(/\s+/).filter(function (t) { return t && t !== '|'; });
        if (len < 0) len = toks.length;
        else if (toks.length !== len) err('pattern ' + pname + '.' + vname + ' has ' + toks.length + ' steps, not ' + len);
        lines[vname] = toks.map(function (t) {
          if (t === '.' ) return { k: 'hold' };
          if (t === '-') return { k: 'off' };
          if (vs[vname].wave === 'noise') {
            var d = DRUM_RE.exec(t);
            if (!d) { err('pattern ' + pname + '.' + vname + ': `' + t + '` is not a drum (' + DRUMS + ')'); return { k: 'hold' }; }
            return { k: 'drum', drum: d[2], acc: d[1] };
          }
          var m = NOTE_RE.exec(t);
          if (!m) { err('pattern ' + pname + '.' + vname + ': `' + t + '` is not a note'); return { k: 'hold' }; }
          var midi = 12 * (Number(m[5]) + 1) + LETTER[m[3]] + (m[4] === '#' ? 1 : m[4] === 'b' ? -1 : 0);
          if (midi < 24 || midi > 108) err('pattern ' + pname + '.' + vname + ': `' + t + '` is out of range (C1-C8)');
          if (m[6] && !CHORDS[m[6]]) err('pattern ' + pname + '.' + vname + ': unknown chord `' + m[6] + '`');
          return { k: 'on', midi: midi, glide: m[2] === '~', chord: m[6] || null, acc: m[1] };
        });
      });
      if (len <= 0) err('pattern ' + pname + ' has no steps');
      var playing = Object.keys(lines).length;
      if (playing > MAX_PLAYING) err('pattern ' + pname + ' has lines for ' + playing + ' voices; at most ' + MAX_PLAYING + ' play at once');
      parsed[pname] = { len: len, lines: lines };
    });
    intro.concat(order).forEach(function (n) {
      if (!parsed[n]) err('no pattern named ' + n);
    });
    if (errors.length) return { errors: errors, song: null };

    // Lay the patterns end to end; each note learns how long it lasts.
    function lay(names) {
      var steps = 0;
      var events = {};
      Object.keys(vs).forEach(function (v) { events[v] = []; });
      names.forEach(function (pname) {
        var p = parsed[pname];
        Object.keys(vs).forEach(function (v) {
          var line = p.lines[v];
          for (var i = 0; i < p.len; i++) {
            var t = line ? line[i] : (i === 0 ? { k: 'off' } : { k: 'hold' });
            if (t.k === 'hold') continue;
            events[v].push({ step: steps + i, t: t });
          }
        });
        steps += p.len;
      });
      Object.keys(events).forEach(function (v) {
        var list = events[v];
        list.forEach(function (e, i) {
          var next = i + 1 < list.length ? list[i + 1].step : steps;
          e.len = next - e.step;
        });
        events[v] = list.filter(function (e) { return e.t.k !== 'off'; });
      });
      return { steps: steps, events: events };
    }

    var song = {
      id: tune.id,
      title: tune.title,
      step: 60 / bpm / 4,
      swing: swing,
      gain: gain,
      voices: vs,
      intro: lay(intro),
      loop: lay(order)
    };
    song.loopSeconds = song.loop.steps * song.step;
    song.introSeconds = song.intro.steps * song.step;
    return { errors: errors, song: song };
  }

  // ---------------------------------------------------------------------------
  // Sound: an engine renders songs into one AudioContext
  // ---------------------------------------------------------------------------

  function createEngine(ctx) {
    var waves = {};
    function wave(name) {
      if (waves[name]) return waves[name];
      var n = 64;
      var real = new Float32Array(n);
      var imag = new Float32Array(n);
      var duty = name === 'pulse12' ? 0.125 : name === 'pulse25' ? 0.25 : 0.5;
      for (var k = 1; k < n; k++) {
        if (name === 'saw') imag[k] = 1 / k;
        else real[k] = (2 / (k * Math.PI)) * Math.sin(k * Math.PI * duty);
      }
      waves[name] = ctx.createPeriodicWave(real, imag);
      return waves[name];
    }

    // 1-bit noise from a 15-bit shift register, as the NES makes it, held
    // for a few samples so it has the chip's grain.
    var noise = (function () {
      var len = Math.floor(ctx.sampleRate * 1.0);
      var buf = ctx.createBuffer(1, len, ctx.sampleRate);
      var d = buf.getChannelData(0);
      var reg = 1;
      var hold = Math.max(1, Math.round(ctx.sampleRate / 22000));
      var v = 0;
      for (var i = 0; i < len; i++) {
        if (i % hold === 0) {
          var bit = (reg ^ (reg >> 1)) & 1;
          reg = (reg >> 1) | (bit << 14);
          v = reg & 1 ? 0.8 : -0.8;
        }
        d[i] = v;
      }
      return buf;
    })();

    function Player(song, out) {
      this.song = song;
      this.out = out;
      this.voiceOut = {};
      var echoIn = ctx.createGain();
      var delay = ctx.createDelay(1.5);
      delay.delayTime.value = Math.min(1.4, song.step * 3);
      var fb = ctx.createGain();
      fb.gain.value = 0.35;
      var tone = ctx.createBiquadFilter();
      tone.type = 'lowpass';
      tone.frequency.value = 3200;
      echoIn.connect(delay);
      delay.connect(tone);
      tone.connect(fb);
      fb.connect(delay);
      tone.connect(out);
      this.nodes = [echoIn, delay, fb, tone];
      var self = this;
      Object.keys(song.voices).forEach(function (name) {
        var v = song.voices[name];
        var g = ctx.createGain();
        g.gain.value = v.vol;
        var last = g;
        if (v.pan && typeof ctx.createStereoPanner === 'function') {
          var p = ctx.createStereoPanner();
          p.pan.value = v.pan;
          g.connect(p);
          last = p;
          self.nodes.push(p);
        }
        last.connect(out);
        if (v.echo > 0) {
          var send = ctx.createGain();
          send.gain.value = v.echo;
          last.connect(send);
          send.connect(echoIn);
          self.nodes.push(send);
        }
        self.voiceOut[name] = g;
        self.nodes.push(g);
      });
      this.prev = {};
    }

    Player.prototype.note = function (name, e, t, dur) {
      var v = this.song.voices[name];
      var dest = this.voiceOut[name];
      var acc = e.t.acc === '!' ? 1.35 : e.t.acc === '?' ? 0.45 : 1;
      if (v.wave === 'noise') return this.drum(e.t.drum, t, dest, acc);
      var env = v.env;
      var osc = ctx.createOscillator();
      if (v.wave === 'triangle' || v.wave === 'sine') osc.type = v.wave;
      else if (v.wave === 'square') osc.setPeriodicWave(wave('pulse50'));
      else osc.setPeriodicWave(wave(v.wave));
      var f = hz(e.t.midi);
      var from = this.prev[name];
      if (e.t.glide && from) {
        osc.frequency.setValueAtTime(from, t);
        osc.frequency.exponentialRampToValueAtTime(f, t + Math.min(dur, this.song.step * 1.5));
      } else if (e.t.chord) {
        var tones = CHORDS[e.t.chord];
        var period = 1 / v.arp;
        var k = 0;
        for (var at = t; at < t + dur; at += period, k++) {
          osc.frequency.setValueAtTime(hz(e.t.midi + tones[k % tones.length]), at);
        }
      } else {
        osc.frequency.setValueAtTime(f, t);
      }
      this.prev[name] = f;

      var g = ctx.createGain();
      var peak = 0.9 * acc;
      // A note shorter than its attack still reaches its peak before release.
      var a = Math.min(env[0], dur * 0.5), d = env[1], s = env[2], r = env[3];
      var end = t + dur;
      g.gain.setValueAtTime(0, t);
      g.gain.linearRampToValueAtTime(peak, t + a);
      g.gain.setTargetAtTime(peak * s, t + a, Math.max(0.005, d / 3));
      g.gain.setTargetAtTime(0, end, Math.max(0.005, r / 3));
      osc.connect(g);
      g.connect(dest);

      var lfo = null;
      if (v.vibrato > 0 && dur > 0.18) {
        lfo = ctx.createOscillator();
        lfo.frequency.value = 5.5;
        var depth = ctx.createGain();
        depth.gain.setValueAtTime(0, t);
        depth.gain.linearRampToValueAtTime(f * (Math.pow(2, v.vibrato / 12) - 1), t + 0.18);
        lfo.connect(depth);
        depth.connect(osc.frequency);
        lfo.start(t);
        lfo.stop(end + r + 0.05);
      }
      osc.start(t);
      osc.stop(end + r + 0.05);
    };

    Player.prototype.drum = function (kind, t, dest, acc) {
      function hit(gainAt, decay) {
        var g = ctx.createGain();
        g.gain.setValueAtTime(gainAt * acc, t);
        g.gain.exponentialRampToValueAtTime(0.0008, t + decay);
        g.connect(dest);
        return g;
      }
      function noiseBurst(type, freq, q, level, decay) {
        var src = ctx.createBufferSource();
        src.buffer = noise;
        src.loop = true;
        var flt = ctx.createBiquadFilter();
        flt.type = type;
        flt.frequency.value = freq;
        flt.Q.value = q;
        var g = hit(level, decay);
        src.connect(flt);
        flt.connect(g);
        src.start(t, Math.random() * 0.5);
        src.stop(t + decay + 0.02);
      }
      function tone(type, f0, f1, sweep, level, decay) {
        var osc = ctx.createOscillator();
        osc.type = type;
        osc.frequency.setValueAtTime(f0, t);
        osc.frequency.exponentialRampToValueAtTime(f1, t + sweep);
        var g = hit(level, decay);
        osc.connect(g);
        osc.start(t);
        osc.stop(t + decay + 0.02);
      }
      switch (kind) {
        case 'k': tone('triangle', 160, 42, 0.11, 1.0, 0.28); noiseBurst('lowpass', 900, 0.7, 0.25, 0.02); break;
        case 's': noiseBurst('bandpass', 1900, 0.8, 0.75, 0.16); tone('triangle', 220, 170, 0.06, 0.35, 0.09); break;
        case 'S': noiseBurst('bandpass', 1500, 0.6, 0.9, 0.32); tone('triangle', 200, 150, 0.08, 0.4, 0.14); break;
        case 'h': noiseBurst('highpass', 7200, 0.7, 0.35, 0.04); break;
        case 'o': noiseBurst('highpass', 6400, 0.7, 0.35, 0.22); break;
        case 'O': noiseBurst('highpass', 5200, 0.5, 0.4, 0.5); break;
        case 'c': noiseBurst('highpass', 4200, 0.4, 0.45, 1.1); break;
        case 'C': noiseBurst('bandpass', 3000, 0.3, 0.5, 1.8); break;
        case 't': tone('triangle', 130, 78, 0.18, 0.8, 0.26); break;
        case 'T': tone('triangle', 210, 140, 0.15, 0.7, 0.22); break;
        case 'x': [0, 0.012, 0.024].forEach(function (o) { t += o; noiseBurst('bandpass', 1300, 1.2, 0.55, 0.08); }); break;
        case 'b': tone('square', 1800, 1700, 0.01, 0.12, 0.05); break; // blip
      }
    };

    // Schedule the notes of one pass (intro or loop) that start in [from, to)
    // seconds after `origin`.
    Player.prototype.schedule = function (part, origin, from, to) {
      var song = this.song;
      var self = this;
      Object.keys(part.events).forEach(function (name) {
        var v = song.voices[name];
        part.events[name].forEach(function (e) {
          // Swing delays the off-beat sixteenths, a voice's `grid` steps each.
          var off = e.step % v.grid === 0 && (e.step / v.grid) % 2 === 1;
          var swing = off ? v.swing * v.grid * song.step : 0;
          var at = e.step * song.step + swing;
          if (at < from || at >= to) return;
          self.note(name, e, origin + at, Math.max(0.03, e.len * song.step - swing * 0.5));
        });
      });
    };

    Player.prototype.dispose = function () {
      this.nodes.forEach(function (n) { try { n.disconnect(); } catch (e) { /* already gone */ } });
    };

    // Render `song` from `start` for `loops` passes of the loop (Infinity for
    // live play, scheduled by tick()).
    function Playback(song, start, loops, out) {
      this.player = new Player(song, out);
      this.song = song;
      this.start = start;
      this.loops = loops;
      this.until = start; // scheduled up to this time
      this.end = loops === Infinity ? Infinity : start + song.introSeconds + loops * song.loopSeconds;
    }
    Playback.prototype.scheduleTo = function (time) {
      var song = this.song;
      var t0 = this.until;
      var t1 = Math.min(time, this.end);
      if (t1 <= t0) return;
      var introEnd = this.start + song.introSeconds;
      if (t0 < introEnd && song.intro.steps) {
        this.player.schedule(song.intro, this.start, t0 - this.start, Math.min(t1, introEnd) - this.start);
      }
      var a = Math.max(t0, introEnd);
      while (a < t1) {
        var n = Math.floor((a - introEnd) / song.loopSeconds + 1e-9);
        var origin = introEnd + n * song.loopSeconds;
        var b = Math.min(t1, origin + song.loopSeconds);
        this.player.schedule(song.loop, origin, a - origin, b - origin);
        a = b;
      }
      this.until = t1;
    };

    return {
      ctx: ctx,
      playback: function (song, start, loops, out) {
        return new Playback(song, start, loops, out);
      }
    };
  }

  // ---------------------------------------------------------------------------
  // Live playback for the page
  // ---------------------------------------------------------------------------

  // Short sounds, as tiny tunes played once.
  var SFX = {
    coin: { bpm: 220, v: { a: { wave: 'pulse50', env: [0.002, 0.25, 0.4, 0.15], vol: 0.6 } }, p: { a: 'B5 E6 . . . . . -' } },
    oneup: { bpm: 300, v: { a: { wave: 'pulse25', env: 'organ', vol: 0.55 } }, p: { a: 'E5 G5 E6 C6 D6 G6 . -' } },
    blip: { bpm: 300, v: { a: { wave: 'pulse12', env: 'stab', vol: 0.45 } }, p: { a: 'C6 - . .' } },
    down: { bpm: 140, v: { a: { wave: 'pulse50', env: 'organ', vol: 0.5 } }, p: { a: 'G5 ~C5 . . . -' } },
    start: { bpm: 260, v: { a: { wave: 'pulse25', env: 'organ', vol: 0.5 }, b: { wave: 'triangle', env: 'bass', vol: 0.8 } },
      p: { a: 'C5 E5 G5 C6 . . . -', b: 'C3 . . . C4 . . -' } }
  };

  var state = {
    ctx: null, engine: null, master: null, post: null, volume: DEFAULT_VOLUME,
    playing: null, timer: null, files: {}, songs: {}, raw: {}, listeners: []
  };

  function emit(info) {
    state.listeners.slice().forEach(function (cb) {
      try { cb(info); } catch (e) { console.warn(e); }
    });
  }

  function load(file) {
    if (!state.files[file]) {
      state.files[file] = fetch(file, { cache: 'force-cache' })
        .then(function (r) {
          if (!r.ok) throw new Error(file + ': HTTP ' + r.status);
          return r.json();
        })
        .then(function (doc) {
          // Kept as written; each tune is parsed when it first plays.
          var list = ((doc && doc.tunes) || []).filter(function (t) { return t && t.id; });
          list.forEach(function (t) { state.raw[t.id] = t; });
          return list;
        })
        .catch(function (e) {
          delete state.files[file];
          throw e;
        });
    }
    return state.files[file];
  }

  function tunes() {
    return load('tunes.json');
  }

  function ensureContext() {
    if (state.ctx) return state.ctx;
    var AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) throw new Error('Web Audio is not available');
    var ctx = new AC({ latencyHint: 'playback' });
    var master = ctx.createGain();
    master.gain.value = 0;
    var tone = ctx.createBiquadFilter();
    tone.type = 'lowpass';
    tone.frequency.value = 11000;
    var comp = ctx.createDynamicsCompressor();
    comp.threshold.value = -10;
    comp.ratio.value = 4;
    master.connect(tone);
    state.post = tone;
    tone.connect(comp);
    comp.connect(ctx.destination);
    state.ctx = ctx;
    state.master = master;
    state.engine = createEngine(ctx);
    return ctx;
  }

  function levelFor(song) {
    return MASTER_TRIM * song.gain * volumeToGain(state.volume);
  }

  function tick() {
    var p = state.playing;
    if (!p) return;
    var now = state.ctx.currentTime;
    p.playback.scheduleTo(now + LOOKAHEAD);
    if (now >= p.playback.end + 0.3) {
      var id = p.song.id;
      finish(p);
      emit({ playing: false, id: id, title: p.song.title, ended: true });
    }
  }

  function finish(p) {
    if (state.playing === p) {
      state.playing = null;
      clearInterval(state.timer);
      state.timer = null;
    }
    var bus = p.bus;
    var ctx = state.ctx;
    var t = ctx.currentTime;
    bus.gain.cancelScheduledValues(t);
    bus.gain.setValueAtTime(bus.gain.value, t);
    bus.gain.linearRampToValueAtTime(0, t + FADE_OUT);
    setTimeout(function () {
      try { bus.disconnect(); } catch (e) { /* gone */ }
      p.playback.player.dispose();
    }, (FADE_OUT + 0.2) * 1000);
  }

  function songFor(id) {
    if (state.songs[id]) return state.songs[id];
    var t = state.raw[id];
    if (!t) throw new Error('no tune named ' + id);
    var p = parse(t);
    if (p.errors.length) throw new Error('tune ' + id + ': ' + p.errors.join('; '));
    state.songs[id] = p.song;
    return p.song;
  }

  function play(id, opts) {
    opts = opts || {};
    var ctx;
    try { ctx = ensureContext(); } catch (e) { return Promise.reject(e); }
    // Resume inside the click, before any await, as browsers require.
    var resumed = ctx.state === 'suspended' ? ctx.resume() : Promise.resolve();
    return Promise.all([load(opts.from || 'tunes.json'), resumed]).then(function () {
      var song = songFor(id);
      if (state.playing) finish(state.playing);
      var bus = ctx.createGain();
      var t = ctx.currentTime + 0.06;
      bus.gain.setValueAtTime(0, t);
      bus.gain.linearRampToValueAtTime(1, t + FADE_IN);
      bus.connect(state.master);
      state.master.gain.cancelScheduledValues(ctx.currentTime);
      state.master.gain.setTargetAtTime(levelFor(song), ctx.currentTime, 0.02);
      var loops = opts.loops > 0 ? opts.loops : Infinity;
      var at = opts.at > 0 ? opts.at : 0;
      var playback = state.engine.playback(song, t - at, loops, bus);
      playback.until = t; // nothing before now
      state.playing = { song: song, bus: bus, playback: playback };
      playback.scheduleTo(ctx.currentTime + LOOKAHEAD);
      clearInterval(state.timer);
      state.timer = setInterval(tick, TICK_MS);
      emit({ playing: true, id: song.id, title: song.title, ended: false });
    });
  }

  function stop() {
    var p = state.playing;
    if (!p) return Promise.resolve();
    finish(p);
    emit({ playing: false, id: p.song.id, title: p.song.title, ended: false });
    return new Promise(function (resolve) { setTimeout(resolve, FADE_OUT * 1000); });
  }

  function sfx(name) {
    var def = SFX[name];
    if (!def || state.volume <= 0) return;
    var ctx;
    try { ctx = ensureContext(); } catch (e) { return; }
    if (ctx.state === 'suspended') ctx.resume();
    var p = parse({ id: 'sfx-' + name, title: name, bpm: def.bpm, voices: def.v, patterns: { A: def.p }, order: ['A'] });
    if (p.errors.length) { console.warn(p.errors); return; }
    var bus = ctx.createGain();
    bus.gain.value = MASTER_TRIM * 1.4 * volumeToGain(state.volume);
    bus.connect(state.post);
    var pb = state.engine.playback(p.song, ctx.currentTime + 0.02, 1, bus);
    pb.scheduleTo(Infinity);
    setTimeout(function () {
      try { bus.disconnect(); } catch (e) { /* gone */ }
      pb.player.dispose();
    }, (p.song.loopSeconds + 1.5) * 1000);
  }

  function position() {
    var p = state.playing;
    if (!p) return null;
    var ctx = state.ctx;
    // What is heard now left the graph this long ago.
    var latency = (ctx.baseLatency || 0) + (ctx.outputLatency || 0);
    return {
      id: p.song.id,
      seconds: Math.max(0, ctx.currentTime - latency - p.playback.start),
      intro: p.song.introSeconds,
      loop: p.song.loopSeconds
    };
  }

  window.Chip = {
    tunes: tunes,
    load: load,
    sfx: sfx,
    play: play,
    stop: stop,
    position: position,
    isPlaying: function () { return Boolean(state.playing); },
    current: function () { return state.playing ? state.playing.song.id : null; },
    setVolume: function (v) {
      state.volume = Math.min(1, Math.max(0, Number(v) || 0));
      if (state.playing && state.ctx) {
        state.master.gain.setTargetAtTime(levelFor(state.playing.song), state.ctx.currentTime, 0.05);
      }
    },
    onState: function (cb) {
      state.listeners.push(cb);
      return function () {
        state.listeners = state.listeners.filter(function (x) { return x !== cb; });
      };
    },
    _dev: { parse: parse, createEngine: createEngine, MASTER_TRIM: MASTER_TRIM, ENVS: ENVS, CHORDS: CHORDS }
  };
})();
