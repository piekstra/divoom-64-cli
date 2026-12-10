// A playlist's soundtrack as a timeline: where each design's music starts
// and where its bridge to the next starts, in seconds from the start of the
// tune, intro included (site/TUNES.md, "Soundtracks"). The playlist player
// and the radio both read the panel's picture from it.

const stepsOf = (pattern) => {
  const line = Object.values(pattern || {})[0];
  return typeof line === 'string' ? line.split(/\s+/).filter((t) => t && t !== '|').length : 0;
};

export function timeline(soundtrack) {
  const step = 60 / soundtrack.bpm / 4;
  const count = (names) => (names || []).reduce((n, name) => n + stepsOf(soundtrack.patterns[name]), 0);
  const intro = count(soundtrack.intro) * step;
  const loopSteps = count(soundtrack.order);
  const marks = soundtrack.sections || [];
  return {
    id: soundtrack.id,
    title: soundtrack.title,
    intro,
    loop: loopSteps * step,
    sections: marks.map((m, i) => ({
      design: m.design,
      start: intro + m.start * step,
      fade: intro + m.bridge * step,
      end: intro + (i + 1 < marks.length ? marks[i + 1].start : loopSteps) * step,
    })),
  };
}

const ease = (p) => p * p * (3 - 2 * p);

// What the panel shows `t` seconds into the soundtrack: design `i`, with
// design `next` mixed over it by `mix` (0-1) while the bridge plays. The
// first design shows through the intro. `at` is the time within the first
// pass, the loop folded back onto it.
export function frameAt(tl, t) {
  const n = tl.sections.length;
  if (!n || !(tl.loop > 0)) return null;
  if (t < tl.intro) return { i: 0, next: 1 % n, mix: 0, at: Math.max(0, t) };
  const at = tl.intro + ((t - tl.intro) % tl.loop);
  let i = tl.sections.findIndex((s) => at < s.end);
  if (i < 0) i = n - 1;
  const s = tl.sections[i];
  const mix = at > s.fade ? ease(Math.min(1, (at - s.fade) / Math.max(1e-3, s.end - s.fade))) : 0;
  return { i, next: (i + 1) % n, mix, at };
}

// The design to name as playing at `t`: the next one from halfway through
// the bridge into it.
export function designAt(tl, t) {
  const f = frameAt(tl, t);
  if (!f) return null;
  return tl.sections[f.mix >= 0.5 ? f.next : f.i].design;
}

export function clock(seconds) {
  const s = Math.max(0, Math.round(seconds));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
}
