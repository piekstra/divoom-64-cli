# Tunes

Each design has an 8-bit tune, and the radio has a few longer tracks. They
are all in `tunes.json`, played by `chip.js`, a small sound chip built on
the Web Audio API: pulse waves, a triangle, a saw and noise drums, like the
NES and the Game Boy. No audio files. Each playlist also has a
[soundtrack](#soundtracks), in `soundtracks.json`: one long tune arranged
from its designs' tunes.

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
| `id` | The design's template name (`halloween`), or `radio-…` for a radio track, `bonus-…` for a hidden one, `soundtrack-…` for a playlist's |
| `title` | Shown while it plays |
| `bpm` | 50-240. A step is a sixteenth note: 4 steps a beat |
| `swing` | 0-0.5 of a step: every second step comes that much late |
| `gain` | Set by `site/dev/check-tunes.cjs --write`, so every tune plays as loud as the others. Do not set it by hand |
| `voices` | 1-6 voices, by name. A soundtrack has up to 96, but no more than 6 with a line in any one pattern |
| `patterns` | Named patterns: each voice's line of steps. Every line in a pattern has the same number of steps; a voice with no line in a pattern rests |
| `intro` | Patterns played once, first (optional) |
| `order` | Patterns played in turn, then again from the first: the loop |
| `playlist`, `sections` | A soundtrack's playlist, and where each design's music starts (below) |

A design's loop is 16-90 seconds; a radio track's or a soundtrack's at
least 60.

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
| `swing` | 0-0.5: this voice's own swing (default: the tune's) |
| `grid` | 1, 2 or 4: how many steps make one of this voice's sixteenths, for its swing (default 1). A soundtrack plays a slow tune's notes two or four steps apart, and swings them as the tune did |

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

## Soundtracks

A playlist's soundtrack is a suite: each of its designs' tunes in turn, in
one key and at one tempo, joined by short composed bridges. The site
dissolves one design into the next while a bridge plays.

- **Sections.** Each design's tune plays whole patterns of its loop, 16-28
  seconds, picking up where it left off when its tune came before (a face
  and its art version share a tune). Its voices keep their names under the
  tune's (`winter.lead`), at the level its gain gave it.
- **Key.** The soundtrack's key is the one its tunes move least to reach.
  Each tune moves -6 to 5 semitones, the way that puts most of its notes in
  that key's scale; a voice moves an octave when that keeps it in C1-C8.
- **Tempo.** The one that changes the tunes' speeds least, each tune
  playing one, two or four steps to each of its own (or every other step,
  when all its notes are on even steps), slowing down being preferred to
  speeding up.
- **Bridges.** Two bars, written in C, a ii-V into C, moved to the root of
  the chord the next section starts on. At a fast tempo each of a bridge's
  steps lasts two or four. Bridges `in` (the intro, into the first design),
  `to` and `to2` (between designs, taking turns).

`designs/arrangements.json` says how each soundtrack is made: its `title`,
its `bridge`, and optionally its `bpm`, its `key` and a tune's `transpose`
(`"tunes": {"winter": {"transpose": -2}}`). Its `bridges` are written as
tunes are, each with `voices`, `patterns` (`in`, `to`, optionally `to2`)
and a `gain` that sets their level against the sections. A playlist in
`designs/playlists.json` names its soundtrack.

A soundtrack's `sections` say where each design's music starts in the loop
(`start`) and where its bridge to the next starts (`bridge`), in steps from
the start of the loop. The intro, a bridge into the first design, plays
once before it. The site's playlist player (`playlists.js`, with
`timeline.js` turning these into seconds) shows each design from its
`start` and dissolves into the next over its bridge, timed by
`Chip.position()`, so the picture changes as the music does.

```sh
make soundtracks   # arrange them, set their gains in Chromium, check the file
pixoo tune arrange --json   # each soundtrack's key, tempo and sections
```

`make soundtracks` runs `pixoo tune arrange`, which writes
`soundtracks.json` from the arrangements, the playlists and `tunes.json`,
then `check-tunes.cjs --file site/soundtracks.json --write`, which sets
their gains. The arranger keeps a soundtrack's gain while its music is
unchanged and writes `"gain": null` when the music changed, which the
tests refuse until the gain is measured again. `pixoo tune arrange --check`
exits 1 when the file is not what the arrangements make. The tests fail when `soundtracks.json` is not what the
arrangements make, so run it after changing a playlist, an arrangement or
a design's tune.

`pixoo video --playlist ID` reads the same `sections` to make a
playlist's video (`src/video/playlist.rs`), with each design's picture
timed and dissolved as on the site.

## Checking

```sh
npm i playwright --prefix /tmp/pw && npx --prefix /tmp/pw playwright install chromium
NODE_PATH=/tmp/pw/node_modules node site/dev/check-tunes.cjs           # check every tune
NODE_PATH=/tmp/pw/node_modules node site/dev/check-tunes.cjs --write   # and set each gain
NODE_PATH=/tmp/pw/node_modules node site/dev/check-tunes.cjs --wav halloween --wav-dir /tmp/mine halloween
NODE_PATH=/tmp/pw/node_modules node site/dev/check-tunes.cjs --voices  # each voice's level
```

`--write` rewrites `tunes.json` in its usual layout: a line per voice and per
pattern line. `--file site/soundtracks.json` checks the soundtracks instead.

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
