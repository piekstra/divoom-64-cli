#!/usr/bin/env node
/*
 * Compare the CLI's port of the sound chip with the site's own:
 *
 *   site/dev/compare-chip.cjs [--pixoo PATH] [--file F] [--seconds S] [--volume V] [--wav-dir DIR] [ID ...]
 *
 * Needs Playwright's Chromium (see site/TUNES.md). For each tune (every one
 * when no ID is given) it renders the first S seconds (default 12) twice at
 * 48 kHz: in Chromium, through chip.js and the page's master chain (gain,
 * 11 kHz lowpass, compressor), and with `pixoo tune render`. Both read the
 * drums' noise from its start and start the tune at the same audio-clock
 * time, so the two are comparable sample for sample.
 *
 * It prints, per tune: the level of each (RMS and peak, dBFS), how far apart
 * their 50 ms loudness envelopes are (median and worst window, dB), and the
 * difference signal's level under the site's (dB; -40 is a difference
 * 1% as loud). It fails when an envelope differs by more than
 * ENVELOPE_LIMIT_DB in its median window.
 *
 * --wav-dir DIR also writes site-ID.wav and cli-ID.wav there. --file F
 * compares the tunes in another file of tunes.
 */
'use strict';
const fs = require('fs');
const os = require('os');
const path = require('path');
const { execFileSync } = require('child_process');
const { chromium } = require('playwright');

const ROOT = path.resolve(__dirname, '..', '..');
const CHIP = path.join(ROOT, 'site', 'chip.js');
let TUNES = path.join(ROOT, 'site', 'tunes.json');
const RATE = 48000;
// The compressor's look-ahead: the site's output lags its input by this.
const PRE_DELAY = Math.floor(0.006 * RATE);
// The page lets its compressor settle on silence this long before the tune:
// a whole number of render quanta, so the tune starts on a quantum's first
// frame as the CLI's does.
const SETTLE = (192 * 128) / RATE;
const ENVELOPE_LIMIT_DB = 0.5;

const argv = process.argv.slice(2);
let pixoo = path.join(ROOT, 'target', 'release', 'pixoo');
let seconds = 12;
let volume = 1;
let wavDir = null;
const only = [];
for (let i = 0; i < argv.length; i++) {
  if (argv[i] === '--pixoo') pixoo = path.resolve(argv[++i]);
  else if (argv[i] === '--seconds') seconds = Number(argv[++i]);
  else if (argv[i] === '--volume') volume = Number(argv[++i]);
  else if (argv[i] === '--wav-dir') wavDir = path.resolve(argv[++i]);
  else if (argv[i] === '--file') TUNES = path.resolve(argv[++i]);
  else only.push(argv[i]);
}

function readWav(file) {
  const b = fs.readFileSync(file);
  const frames = b.readUInt32LE(40) / 4;
  const L = new Float32Array(frames);
  const R = new Float32Array(frames);
  for (let i = 0; i < frames; i++) {
    L[i] = b.readInt16LE(44 + i * 4) / 32767;
    R[i] = b.readInt16LE(46 + i * 4) / 32767;
  }
  return { L, R };
}

function writeWav(file, L, R) {
  const out = Buffer.alloc(44 + L.length * 4);
  out.write('RIFF', 0); out.writeUInt32LE(36 + L.length * 4, 4); out.write('WAVEfmt ', 8);
  out.writeUInt32LE(16, 16); out.writeUInt16LE(1, 20); out.writeUInt16LE(2, 22);
  out.writeUInt32LE(RATE, 24); out.writeUInt32LE(RATE * 4, 28); out.writeUInt16LE(4, 32); out.writeUInt16LE(16, 34);
  out.write('data', 36); out.writeUInt32LE(L.length * 4, 40);
  const pcm = (x) => Math.round(Math.max(-1, Math.min(1, x)) * 32767);
  for (let i = 0; i < L.length; i++) { out.writeInt16LE(pcm(L[i]), 44 + i * 4); out.writeInt16LE(pcm(R[i]), 46 + i * 4); }
  fs.writeFileSync(file, out);
}

const db = (x) => (x > 0 ? 20 * Math.log10(x) : -Infinity);

// Over the first `seconds`: past them the CLI releases every note at the
// cut, and the site lets a held note run to its length.
function compare(site, cli) {
  const n = Math.min(site.L.length, cli.L.length, Math.floor(seconds * RATE));
  let ss = 0, sd = 0, peakS = 0, peakC = 0, sc = 0;
  for (let i = 0; i < n; i++) {
    for (const [a, b] of [[site.L[i], cli.L[i]], [site.R[i], cli.R[i]]]) {
      ss += a * a; sc += b * b; sd += (a - b) * (a - b);
      peakS = Math.max(peakS, Math.abs(a)); peakC = Math.max(peakC, Math.abs(b));
    }
  }
  const win = Math.floor(RATE * 0.05);
  const diffs = [];
  for (let w = 0; w + win <= n; w += win) {
    let a = 0, b = 0;
    for (let i = w; i < w + win; i++) {
      a += site.L[i] ** 2 + site.R[i] ** 2;
      b += cli.L[i] ** 2 + cli.R[i] ** 2;
    }
    a = Math.sqrt(a / (2 * win)); b = Math.sqrt(b / (2 * win));
    if (db(a) > -50) diffs.push(Math.abs(db(a) - db(b)));
  }
  diffs.sort((x, y) => x - y);
  return {
    site_rms: db(Math.sqrt(ss / (2 * n))).toFixed(2),
    cli_rms: db(Math.sqrt(sc / (2 * n))).toFixed(2),
    site_peak: db(peakS).toFixed(2),
    cli_peak: db(peakC).toFixed(2),
    env_median_db: (diffs[Math.floor(diffs.length / 2)] || 0).toFixed(2),
    env_p95_db: (diffs[Math.floor(diffs.length * 0.95)] || 0).toFixed(2),
    env_worst_db: (diffs[diffs.length - 1] || 0).toFixed(2),
    difference_db: (db(Math.sqrt(sd / ss))).toFixed(1),
  };
}

(async () => {
  const doc = JSON.parse(fs.readFileSync(TUNES, 'utf8'));
  const tunes = doc.tunes.filter((t) => !only.length || only.includes(t.id));
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'compare-chip-'));
  const browser = await chromium.launch();
  const rows = [];
  const problems = [];
  try {
    const page = await browser.newPage();
    await page.setContent('<!doctype html><title>chip</title>');
    // Every drum reads the noise from its start, as `--noise-offset 0` does.
    await page.evaluate(() => { Math.random = () => 0; });
    await page.addScriptTag({ content: fs.readFileSync(CHIP, 'utf8') });
    for (const tune of tunes) {
      const site = await page.evaluate(async ({ tune, rate, seconds, volume, settle, preDelay }) => {
        const { parse, createEngine, MASTER_TRIM } = window.Chip._dev;
        const p = parse(tune);
        if (p.errors.length) return { errors: p.errors };
        const song = p.song;
        const frames = Math.ceil((settle + seconds + 1.5) * rate) + preDelay;
        const ctx = new OfflineAudioContext(2, frames, rate);
        // The page's master chain (chip.js ensureContext and levelFor).
        const master = ctx.createGain();
        master.gain.value = MASTER_TRIM * song.gain * (volume <= 0 ? 0 : 0.8 * Math.pow(volume, 0.9));
        const tone = ctx.createBiquadFilter();
        tone.type = 'lowpass';
        tone.frequency.value = 11000;
        const comp = ctx.createDynamicsCompressor();
        comp.threshold.value = -10;
        comp.ratio.value = 4;
        master.connect(tone); tone.connect(comp); comp.connect(ctx.destination);
        const engine = createEngine(ctx);
        // Up to `seconds`, as `pixoo tune render --seconds` stops.
        const pb = engine.playback(song, settle, Infinity, master);
        pb.end = settle + seconds;
        pb.scheduleTo(settle + seconds);
        const buf = await ctx.startRendering();
        const from = Math.round(settle * rate) + preDelay;
        const L = Array.from(buf.getChannelData(0).subarray(from));
        const R = Array.from(buf.getChannelData(1).subarray(from));
        return { errors: [], L, R };
      }, { tune, rate: RATE, seconds, volume, settle: SETTLE, preDelay: PRE_DELAY });
      if (site.errors.length) { problems.push(...site.errors); continue; }
      const cliWav = path.join(tmp, `cli-${tune.id}.wav`);
      execFileSync(pixoo, ['tune', 'render', tune.id, '--seconds', String(seconds), '--volume', String(volume),
        '--noise-offset', '0', '--start-at', String(SETTLE), '--sample-rate', String(RATE), '--tune-file', TUNES, '-o', cliWav, '-q'], { stdio: ['ignore', 'ignore', 'inherit'] });
      const cli = readWav(cliWav);
      const siteWav = { L: Float32Array.from(site.L), R: Float32Array.from(site.R) };
      // Through the same 16-bit rounding as the CLI's file.
      for (const ch of [siteWav.L, siteWav.R]) for (let i = 0; i < ch.length; i++) ch[i] = Math.round(Math.max(-1, Math.min(1, ch[i])) * 32767) / 32767;
      const r = compare(siteWav, cli);
      rows.push({ id: tune.id, ...r });
      if (Number(r.env_median_db) > ENVELOPE_LIMIT_DB) problems.push(`${tune.id}: loudness envelopes differ by ${r.env_median_db} dB in the median window`);
      if (wavDir) {
        fs.mkdirSync(wavDir, { recursive: true });
        writeWav(path.join(wavDir, `site-${tune.id}.wav`), siteWav.L, siteWav.R);
        fs.copyFileSync(cliWav, path.join(wavDir, `cli-${tune.id}.wav`));
      }
    }
  } finally {
    await browser.close();
    fs.rmSync(tmp, { recursive: true, force: true });
  }
  console.table(rows);
  if (problems.length) {
    console.error(problems.map((p) => '✗ ' + p).join('\n'));
    process.exit(1);
  }
  console.error(`${rows.length} tunes compared`);
})().catch((e) => {
  console.error(e);
  process.exit(2);
});
