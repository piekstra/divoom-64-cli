#!/usr/bin/env node
/*
 * Check the site's tunes: site/dev/check-tunes.cjs [--file F] [--write] [--voices] [--wav ID ...] [--wav-dir DIR] [ID ...]
 *
 * Needs Playwright's Chromium (`npm i playwright` anywhere, then point
 * NODE_PATH at that node_modules). It loads site/chip.js in a blank page,
 * parses every tune in site/tunes.json, and renders each one offline, intro
 * and one pass of the loop, through the same engine the page plays with.
 *
 * It fails when:
 *   - a tune does not parse;
 *   - a design in designs/catalogue.json has no tune, or a tune's id is
 *     neither a design nor `radio-…`, `bonus-…` or `soundtrack-…`;
 *   - a design's loop is shorter than 16 s or longer than 90 s, or a radio
 *     or bonus track's or a soundtrack's is shorter than 60 s;
 *   - a render is silent, has a NaN, or would clip at full volume.
 *
 * --voices renders each voice alone and prints its level while it sounds
 * against the loudest voice's, marking any under QUIET_DB as quiet.
 *
 * --write sets each tune's "gain" so its loop's RMS is TARGET_DB before the
 * volume control, the level the synthwave radio plays at, and writes
 * tunes.json back. --wav ID writes chip-ID.wav to listen to, in /tmp or
 * --wav-dir DIR (give each run its own when several run at once). --file F
 * checks another file of tunes instead, without asking it to cover every
 * design.
 */
'use strict';
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const ROOT = path.resolve(__dirname, '..', '..');
let TUNES = path.join(ROOT, 'site', 'tunes.json');
const CATALOGUE = path.join(ROOT, 'designs', 'catalogue.json');
const CHIP = path.join(ROOT, 'site', 'chip.js');
const TARGET_DB = -20;
const PEAK_LIMIT_DB = -1;
const RATE = 22050;
// A voice this far under the loudest is lost in the mix: a pitched voice, a noise wash.
const QUIET_DB = { pitched: -24, noise: -29 };

const argv = process.argv.slice(2);
const write = argv.includes('--write');
const voiceLevels = argv.includes('--voices');
const wavs = [];
let wavDir = '/tmp';
const only = [];
for (let i = 0; i < argv.length; i++) {
  if (argv[i] === '--write' || argv[i] === '--voices') continue;
  if (argv[i] === '--wav') { wavs.push(argv[++i]); continue; }
  if (argv[i] === '--file') { TUNES = path.resolve(argv[++i]); continue; }
  if (argv[i] === '--wav-dir') { wavDir = path.resolve(argv[++i]); continue; }
  only.push(argv[i]);
}

const doc = JSON.parse(fs.readFileSync(TUNES, 'utf8'));
const catalogue = JSON.parse(fs.readFileSync(CATALOGUE, 'utf8'));
const designs = catalogue.designs.map((d) => d.template);
const problems = [];

const ids = doc.tunes.map((t) => t.id);
const dupes = ids.filter((id, i) => ids.indexOf(id) !== i);
if (dupes.length) problems.push(`duplicate tune ids: ${[...new Set(dupes)].join(', ')}`);
const partial = path.basename(TUNES) !== 'tunes.json' || path.dirname(TUNES) !== path.join(ROOT, 'site');
if (!partial) for (const d of designs) if (!ids.includes(d)) problems.push(`${d}: no tune`);
for (const id of ids) {
  if (!designs.includes(id) && !/^(radio|bonus|soundtrack)-[a-z0-9-]+$/.test(id)) {
    problems.push(`${id}: not a design, nor radio-…, bonus-… or soundtrack-…`);
  }
}

(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    await page.setContent('<!doctype html><title>chip</title>');
    await page.addScriptTag({ content: fs.readFileSync(CHIP, 'utf8') });
    const rows = [];
    for (const tune of doc.tunes) {
      if (only.length && !only.includes(tune.id)) continue;
      const r = await page.evaluate(async ({ tune, rate, wantWav }) => {
        const { parse, createEngine, MASTER_TRIM } = window.Chip._dev;
        const p = parse({ ...tune, gain: 1 });
        if (p.errors.length) return { errors: p.errors };
        const song = p.song;
        const seconds = song.introSeconds + song.loopSeconds + 1.5;
        const ctx = new OfflineAudioContext(2, Math.ceil(seconds * rate), rate);
        const bus = ctx.createGain();
        bus.gain.value = MASTER_TRIM;
        bus.connect(ctx.destination);
        const engine = createEngine(ctx);
        const pb = engine.playback(song, 0, 1, bus);
        pb.scheduleTo(Infinity);
        const buf = await ctx.startRendering();
        const L = buf.getChannelData(0);
        const R = buf.getChannelData(1);
        let peak = 0, sum = 0, n = 0, nan = false;
        const from = Math.floor(song.introSeconds * rate);
        const to = Math.floor((song.introSeconds + song.loopSeconds) * rate);
        for (let i = 0; i < L.length; i++) {
          const a = Math.abs(L[i]), b = Math.abs(R[i]);
          if (Number.isNaN(a) || Number.isNaN(b)) { nan = true; break; }
          if (a > peak) peak = a;
          if (b > peak) peak = b;
          if (i >= from && i < to) { sum += L[i] * L[i] + R[i] * R[i]; n += 2; }
        }
        const rms = Math.sqrt(sum / Math.max(1, n));
        const voices = {};
        for (const [v, list] of Object.entries(song.loop.events)) voices[v] = list.length;
        let wav = null;
        if (wantWav) {
          // 16-bit stereo PCM.
          const frames = L.length;
          const out = new DataView(new ArrayBuffer(44 + frames * 4));
          const str = (o, s) => [...s].forEach((c, i) => out.setUint8(o + i, c.charCodeAt(0)));
          str(0, 'RIFF'); out.setUint32(4, 36 + frames * 4, true); str(8, 'WAVE');
          str(12, 'fmt '); out.setUint32(16, 16, true); out.setUint16(20, 1, true); out.setUint16(22, 2, true);
          out.setUint32(24, rate, true); out.setUint32(28, rate * 4, true); out.setUint16(32, 4, true); out.setUint16(34, 16, true);
          str(36, 'data'); out.setUint32(40, frames * 4, true);
          const g = tune.gain || 1;
          for (let i = 0; i < frames; i++) {
            out.setInt16(44 + i * 4, Math.max(-1, Math.min(1, L[i] * g)) * 32767, true);
            out.setInt16(46 + i * 4, Math.max(-1, Math.min(1, R[i] * g)) * 32767, true);
          }
          // Base64 crosses out of the page far faster than an array of numbers.
          const bytes = new Uint8Array(out.buffer);
          let bin = '';
          for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
          wav = btoa(bin);
        }
        return { errors: [], loop: song.loopSeconds, intro: song.introSeconds, peak, rms, nan, voices, wav };
      }, { tune, rate: RATE, wantWav: wavs.includes(tune.id) });

      if (r.errors.length) { problems.push(...r.errors); continue; }
      const db = (x) => (x > 0 ? 20 * Math.log10(x) : -Infinity);
      const kind = designs.includes(tune.id) ? 'design' : tune.id.split('-')[0];
      if (r.nan) problems.push(`${tune.id}: NaN in the render`);
      if (r.rms < 1e-4) problems.push(`${tune.id}: silent`);
      if (kind === 'design' && (r.loop < 16 || r.loop > 90)) problems.push(`${tune.id}: loop is ${r.loop.toFixed(1)} s; a design's is 16-90 s`);
      if (kind !== 'design' && r.loop < 60) problems.push(`${tune.id}: loop is ${r.loop.toFixed(1)} s; a radio or bonus track's or a soundtrack's is at least 60 s`);
      // Gain for the target RMS, held down so the peak stays under the limit.
      const want = Math.pow(10, (TARGET_DB - db(r.rms)) / 20);
      const room = Math.pow(10, (PEAK_LIMIT_DB - db(r.peak)) / 20);
      const gain = Math.round(Math.min(want, room, 4) * 100) / 100;
      const g = tune.gain || 1;
      if (!write && db(r.peak * g) > PEAK_LIMIT_DB + 0.5) problems.push(`${tune.id}: peaks at ${db(r.peak * g).toFixed(1)} dBFS with gain ${g}; run with --write`);
      if (write) tune.gain = gain;
      rows.push({ id: tune.id, kind, intro: r.intro.toFixed(1), loop: r.loop.toFixed(1), rms_db: (db(r.rms * (write ? gain : g))).toFixed(1), peak_db: db(r.peak * (write ? gain : g)).toFixed(1), gain: write ? gain : g, voices: JSON.stringify(r.voices) });
      if (voiceLevels) {
        const levels = await page.evaluate(async ({ tune, rate }) => {
          const { parse, createEngine, MASTER_TRIM } = window.Chip._dev;
          const out = {};
          for (const voice of Object.keys(tune.voices)) {
            // The tune with every other voice's lines taken out.
            const patterns = Object.fromEntries(Object.entries(tune.patterns).map(([name, pat]) => {
              const steps = Object.values(pat)[0].split(/\s+/).filter((x) => x && x !== '|').length;
              return [name, { [voice]: pat[voice] || Array(steps).fill('.').join(' ') }];
            }));
            const p = parse({ ...tune, gain: 1, voices: { [voice]: tune.voices[voice] }, patterns });
            if (p.errors.length) { out[voice] = null; continue; }
            const song = p.song;
            const ctx = new OfflineAudioContext(2, Math.ceil((song.introSeconds + song.loopSeconds + 1.5) * rate), rate);
            const bus = ctx.createGain();
            bus.gain.value = MASTER_TRIM;
            bus.connect(ctx.destination);
            createEngine(ctx).playback(song, 0, 1, bus).scheduleTo(Infinity);
            const buf = await ctx.startRendering();
            const L = buf.getChannelData(0), R = buf.getChannelData(1);
            const from = Math.floor(song.introSeconds * rate), to = Math.floor((song.introSeconds + song.loopSeconds) * rate);
            // Its level while it sounds: the RMS of the 50 ms windows in which
            // it plays, so a voice of short stabs is not averaged with its rests.
            const win = Math.floor(rate * 0.05);
            let sum = 0, n = 0;
            for (let w = from; w + win <= to; w += win) {
              let e = 0;
              for (let i = w; i < w + win; i++) e += L[i] * L[i] + R[i] * R[i];
              e /= 2 * win;
              if (e > 1e-8) { sum += e; n++; }
            }
            out[voice] = n ? Math.sqrt(sum / n) : 0;
          }
          return out;
        }, { tune, rate: RATE });
        const db = (x) => (x > 0 ? 20 * Math.log10(x) : -Infinity);
        const top = Math.max(...Object.values(levels).map((x) => x || 0));
        const parts = Object.entries(levels).map(([v, x]) => {
          const rel = db(x) - db(top);
          const floor = tune.voices[v].wave === 'noise' ? QUIET_DB.noise : QUIET_DB.pitched;
          return `${v} ${Number.isFinite(rel) ? rel.toFixed(0) : 'silent'}${rel < floor ? ' (quiet)' : ''}`;
        });
        console.log(`${tune.id}: ${parts.join(', ')}`);
      }
      if (r.wav) {
        fs.mkdirSync(wavDir, { recursive: true });
        const file = path.join(wavDir, `chip-${tune.id}.wav`);
        fs.writeFileSync(file, Buffer.from(r.wav, 'base64'));
        console.error(`wrote ${file}`);
      }
    }
    console.table(rows);
  } finally {
    await browser.close();
  }
  if (write) fs.writeFileSync(TUNES, formatTunes(doc));
  if (problems.length) {
    console.error(problems.map((p) => '✗ ' + p).join('\n'));
    process.exit(1);
  }
  console.error(`${doc.tunes.length} tunes checked`);
})().catch((e) => {
  console.error(e);
  process.exit(2);
});

// tunes.json as people read it: a tune's settings on one line, then a line
// per voice and per pattern line. The result must parse back to the same data.
function formatTunes(doc) {
  const j = (v) => JSON.stringify(v);
  const LATE = ['voices', 'patterns', 'intro', 'order'];
  const tune = (t) => {
    const head = Object.entries(t).filter(([k]) => !LATE.includes(k)).map(([k, v]) => `${j(k)}: ${j(v)}`).join(', ');
    const voices = Object.entries(t.voices).map(([k, v]) => `   ${j(k)}: ${j(v)}`).join(',\n');
    const patterns = Object.entries(t.patterns).map(([name, pat]) =>
      `   ${j(name)}: {\n${Object.entries(pat).map(([k, v]) => `    ${j(k)}: ${j(v)}`).join(',\n')}\n   }`).join(',\n');
    const tail = ['intro', 'order'].filter((k) => k in t).map((k) => `${j(k)}: ${j(t[k])}`).join(', ');
    return ` {${head},\n  "voices": {\n${voices}\n  },\n  "patterns": {\n${patterns}\n  }${tail ? `,\n  ${tail}` : ''}}`;
  };
  const text = `{"tunes": [\n${doc.tunes.map(tune).join(',\n')}\n]}\n`;
  const canon = (v) => JSON.stringify(v, (k, x) => (x && typeof x === 'object' && !Array.isArray(x)
    ? Object.fromEntries(Object.keys(x).sort().map((key) => [key, x[key]])) : x));
  if (canon(JSON.parse(text)) !== canon(doc)) throw new Error('formatTunes changed the data');
  return text;
}
