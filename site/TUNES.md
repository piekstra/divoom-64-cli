# Tunes

Each design has an 8-bit tune, and the radio has a few longer tracks. They
are all in `tunes.json`, played by `chip.js`, a small sound chip built on
the Web Audio API: pulse waves, a triangle, a saw and noise drums, like the
NES and the Game Boy. No audio files.

```json
{"tunes": [
 {"id": "halloween", "title": "Pumpkin Patch Shuffle", "bpm": 132, "swing": 0.12, "gain": 1.4,
  "voices": {
   "lead":  {"wave": "pulse25", "env": "pluck", "vol": 0.5, "vibrato": 0.25, "echo": 0.2},
   "arp":   {"wave": "pulse12", "env": "organ", "vol": 0.25, "pan": -0.3},
   "bass":  {"wave": "triangle", "env": "bass", "vol": 0.8},
   "drums": {"wave": "noise", "vol": 0.5}
  },
  "patterns": {
   "A": {"lead":  "D5 . F5 . A5 . . . | G#5 . A5 . - . . .",
         "bass":  "D2 . . D3 . . A2 . | D2 . . D3 . . F2 .",
         "drums": "k . h . s . h . | k . k h s . h ."}
  },
  "intro": [],
  "order": ["A", "A"]}
]}
```

## A tune

| Field | |
|---|---|
| `id` | The design's template name (`halloween`), or `radio-…` for a radio track, `bonus-…` for a hidden one |
| `title` | Shown while it plays |
| `bpm` | 50-240. A step is a sixteenth note: 4 steps a beat |
| `swing` | 0-0.5 of a step: every second step comes that much late |
| `gain` | Set by `site/dev/check-tunes.cjs --write`, so every tune plays as loud as the others. Do not set it by hand |
| `voices` | 1-6 voices, by name |
| `patterns` | Named patterns: each voice's line of steps. Every line in a pattern has the same number of steps; a voice with no line in a pattern rests |
| `intro` | Patterns played once, first (optional) |
| `order` | Patterns played in turn, then again from the first: the loop |

A design's loop is 16-90 seconds; a radio track's at least 60.

## A voice

| Field | |
|---|---|
| `wave` | `pulse12`, `pulse25`, `pulse50` (or `square`): thin to round pulse waves. `triangle`: soft, for bass. `saw`, `sine`. `noise`: the drums |
| `env` | `pluck`, `stab`, `organ`, `pad`, `bell`, `bass`, `swell`, or `[attack, decay, sustain, release]` in seconds and 0-1. Ignored for drums |
| `vol` | 0-1 |
| `vibrato` | Depth in semitones, 0-1, on notes longer than a beat or so |
| `echo` | 0-0.6: how much goes to an echo three steps behind |
| `pan` | -1 (left) to 1 (right) |
| `arp` | How fast a chord arpeggio cycles: 4-60 notes a second (default 24) |

## A step

Steps are separated by spaces; `|` is ignored, to mark bars.

| Token | |
|---|---|
| `C4`, `F#3`, `Bb5` | A note, C1 to C8. It sounds until the next note or `-` in that voice |
| `.` | Nothing new: a sounding note goes on |
| `-` | Release the sounding note |
| `C4:maj` | A chord as a fast arpeggio from C4: `maj`, `min`, `7`, `maj7`, `min7`, `sus2`, `sus4`, `dim`, `aug`, `5`, `oct`, `add9` |
| `~E5` | Slide from the last note to E5 |
| `!` before a token | Accent; `?` before it: ghost (quiet) |

Drums, in a `noise` voice:

| Token | | Token | |
|---|---|---|---|
| `k` | kick | `h` | closed hat |
| `s` | snare | `o` | open hat |
| `S` | big snare | `O` | long open hat |
| `t` | low tom | `c` | crash |
| `T` | high tom | `C` | wash |
| `x` | clap | `b` | blip |

## Checking

```sh
npm i playwright --prefix /tmp/pw && npx --prefix /tmp/pw playwright install chromium
NODE_PATH=/tmp/pw/node_modules node site/dev/check-tunes.cjs           # check every tune
NODE_PATH=/tmp/pw/node_modules node site/dev/check-tunes.cjs --write   # and set each gain
NODE_PATH=/tmp/pw/node_modules node site/dev/check-tunes.cjs --wav halloween --wav-dir /tmp/mine halloween
NODE_PATH=/tmp/pw/node_modules node site/dev/check-tunes.cjs --voices  # each voice's level
```

`--write` rewrites `tunes.json` in its usual layout: a line per voice and per
pattern line.

`--voices` renders each voice alone and prints its level while it sounds,
in dB against the loudest voice. Keep a pitched voice above about -21 dB and
a noise wash (wind, water, a shaker) above about -26 dB, or it is lost in
the mix. The checker marks a pitched voice under -24 dB and a noise voice
under -29 dB as quiet.

The repository's tests also read `tunes.json`: every design has a tune, and
every line parses.

## The CLI's copy of the chip

`pixoo video` and `pixoo tune render` play the tunes without a browser,
through a port of `chip.js` in `src/sound/chip.rs`. It copies what
Chromium does, not only what the Web Audio spec says, so a change to how
`chip.js` plays a note needs the same change there. `compare-chip.cjs`
renders every tune in Chromium and with `pixoo tune render`, and fails
when their loudness, measured every 50 ms, differs by more than half a
decibel in the median:

```sh
cargo build --release
NODE_PATH=/tmp/pw/node_modules node site/dev/compare-chip.cjs             # every tune, 12 s
NODE_PATH=/tmp/pw/node_modules node site/dev/compare-chip.cjs --seconds 15 --wav-dir /tmp/cmp hearth
```

`--file` compares the tunes in another file, and `--wav-dir` keeps both
renders. The difference between the two, as a level against full scale,
should stay under about -45 dB for every tune.

`make verify` fails on any change to `chip.js` until the port has the
same change: once the comparison passes, set `CHIP_JS` in the tests of
`src/sound/chip.rs` to the fingerprint the failing test prints.
