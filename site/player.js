// The radio: the synthwave piece (window.SynthwaveRadio, music.js), chiptune
// tracks, every design's tune (window.Chip, chip.js and tunes.json) and the
// playlists' soundtracks (soundtracks.json).
// It never autoplays: a visitor who left it on last time gets a cue to click.

import { timeline, designAt } from './timeline.js';

const PREF_KEY = 'pixoo-designs.radio';
const UNLOCK_KEY = 'pixoo-designs.unlocked';
const DEFAULT_VOLUME = 0.35;

// The radio's tracks, in the order the list shows them. A chip track's title
// comes from tunes.json once it has loaded.
const TRACKS = [
  { id: 'synthwave', title: 'Neon Horizon', note: 'synthwave' },
  { id: 'radio-pixel-highway', title: 'Pixel Highway', note: 'chiptune' },
  { id: 'radio-arcade-after-dark', title: 'Arcade After Dark', note: 'chiptune' },
  { id: 'radio-cartridge-sunrise', title: 'Cartridge Sunrise', note: 'chiptune' },
  { id: 'designs', title: 'Design Tunes', note: 'every design in turn' },
  { id: 'bonus-stage', title: 'Bonus Stage', note: 'unlocked', secret: true },
];

const clamp = (v) => Math.min(1, Math.max(0, Number.isFinite(v) ? v : DEFAULT_VOLUME));

function readJSON(key) {
  try {
    const v = JSON.parse(localStorage.getItem(key));
    return v && typeof v === 'object' ? v : {};
  } catch {
    return {};
  }
}

function writeJSON(key, patch) {
  try {
    localStorage.setItem(key, JSON.stringify({ ...readJSON(key), ...patch }));
  } catch { /* storage unavailable: the choice lasts for this visit only */ }
}

const noop = () => {};
const offline = {
  setDesigns: noop, playDesign: async () => {}, playTrack: async () => {}, stop: noop,
  setPlaylists: noop, playPlaylist: async () => {}, soundtrack: async () => null, position: () => null,
  unlock: () => false, on: () => noop, state: () => ({}),
};

export function setupRadio() {
  const root = document.querySelector('.radio');
  if (!root) return offline;
  const synth = window.SynthwaveRadio;
  const chip = window.Chip;
  const hasSynth = Boolean(synth && typeof synth.start === 'function');
  const hasChip = Boolean(chip && typeof chip.play === 'function');
  if (!hasSynth && !hasChip) {
    root.hidden = true;
    return offline;
  }

  const btn = root.querySelector('.radio-btn');
  const glyph = root.querySelector('.radio-glyph');
  const verb = root.querySelector('[data-radio-verb]');
  const nowEl = root.querySelector('[data-radio-now]');
  const trackBtn = root.querySelector('.radio-track');
  const nextBtn = root.querySelector('.radio-next');
  const list = root.querySelector('.radio-list');
  const slider = root.querySelector('.radio-vol input');
  const cue = root.querySelector('.radio-cue');

  const pref = readJSON(PREF_KEY);
  const unlocked = new Set(Object.keys(readJSON(UNLOCK_KEY)));
  let volume = clamp(Number(pref.volume ?? DEFAULT_VOLUME));
  slider.value = String(volume);

  const available = (t) => {
    if (t.id === 'synthwave') return hasSynth;
    if (!hasChip) return false;
    return !t.secret || unlocked.has(t.id);
  };
  const designsTrack = TRACKS.find((t) => t.id === 'designs');
  let track = TRACKS.find((t) => t.id === pref.track && available(t)) || TRACKS.find(available);
  let mode = 'track'; // 'track', 'designs' (every design in turn), 'design' (one, looping) or 'playlist'
  let design = null; // the design whose tune is playing, or the playlist's design now showing
  let playlist = null; // in playlist mode: {id, title, soundtrack} (soundtrack: a timeline)
  let playlists = new Map(); // id -> {id, title, soundtrack id}
  let follow = 0; // the timer that keeps `design` on the playlist's design
  let designs = []; // [{template, title}] in catalogue order
  let tuneTitles = new Map();
  let on = false;
  let busy = false;
  let seq = 0; // bumps on every start or stop, so a late answer is ignored
  let target = null; // the engine the latest start or stop wants playing: 'synth', 'chip' or null
  const listeners = new Set();

  const setVolume = () => {
    try { synth?.setVolume?.(volume); } catch (err) { console.warn(err); }
    try { chip?.setVolume?.(volume); } catch (err) { console.warn(err); }
  };
  setVolume();

  // Track titles from tunes.json, fetched once the page is idle.
  let titlesAsked = false;
  const loadTitles = () => {
    if (titlesAsked || !hasChip) return;
    titlesAsked = true;
    chip.tunes().then((tunes) => {
      tuneTitles = new Map(tunes.map((t) => [t.id, t.title]));
      render();
    }).catch(() => { titlesAsked = false; });
  };
  if ('requestIdleCallback' in window) requestIdleCallback(loadTitles, { timeout: 8000 });
  else setTimeout(loadTitles, 3000);

  const titleOf = (t) => (t.id === 'synthwave' || t.id === 'designs' ? t.title : tuneTitles.get(t.id) || t.title);
  const designTitle = (template) => designs.find((d) => d.template === template)?.title || template;

  function snapshot() {
    return {
      playing: on, busy, mode, track: track?.id, design,
      tune: mode === 'playlist' ? playlist?.soundtrack.title || null : (design ? tuneTitles.get(design) || null : null),
      playlist: mode === 'playlist' ? playlist?.id || null : null,
    };
  }

  // A playlist's soundtrack as a timeline, from soundtracks.json (fetched
  // the first time one is asked for).
  const timelines = new Map();
  async function soundtrack(id) {
    const p = playlists.get(id);
    if (!p || !hasChip || typeof chip.load !== 'function') return null;
    if (!timelines.has(p.soundtrack)) {
      const list = await chip.load('soundtracks.json');
      for (const t of list) if (!timelines.has(t.id)) timelines.set(t.id, timeline(t));
    }
    return timelines.get(p.soundtrack) || null;
  }

  // Seconds into the playing soundtrack, as heard; null unless one plays.
  function position() {
    if (mode !== 'playlist' || !on || busy || !hasChip) return null;
    const pos = chip.position?.();
    return pos && pos.id === playlist?.soundtrack.id ? pos.seconds : null;
  }

  function followPlaylist() {
    clearInterval(follow);
    if (mode !== 'playlist' || !playlist) return;
    follow = setInterval(() => {
      const t = position();
      if (t == null) return;
      const d = designAt(playlist.soundtrack, t);
      if (d && d !== design) { design = d; render(); }
    }, 250);
  }

  function render() {
    root.classList.toggle('is-playing', on);
    root.classList.toggle('is-busy', busy);
    btn.setAttribute('aria-busy', String(busy));
    glyph.textContent = on ? '❚❚' : '▶';
    verb.textContent = on ? 'Pause ' : 'Play ';
    let now = titleOf(track);
    if (mode === 'playlist' && playlist) now = `${playlist.soundtrack.title} · ${playlist.title}`;
    else if (mode !== 'track' && design) now = `${tuneTitles.get(design) || 'Design tune'} · ${designTitle(design)}`;
    nowEl.textContent = now;
    trackBtn.setAttribute('aria-label', `Choose a track. Now: ${now}`);
    if (on) cue.hidden = true;
    for (const item of list.querySelectorAll('[data-track]')) {
      const t = TRACKS.find((x) => x.id === item.dataset.track);
      item.hidden = !available(t);
      const current = mode === 'track' ? t.id === track.id : mode !== 'playlist' && t.id === 'designs';
      item.setAttribute('aria-checked', String(current));
      item.querySelector('.rt-title').textContent = titleOf(t);
    }
    listeners.forEach((cb) => { try { cb(snapshot()); } catch (err) { console.warn(err); } });
  }

  function quiet(except) {
    if (except !== 'synth' && hasSynth && synth.isPlaying?.()) Promise.resolve(synth.stop()).catch(noop);
    if (except !== 'chip' && hasChip && chip.isPlaying()) chip.stop().catch(noop);
  }

  // Start what `next` describes; every start goes through here.
  async function start(next) {
    const my = ++seq;
    busy = true;
    cue.hidden = true;
    if (next.track) track = next.track;
    mode = next.mode || 'track';
    design = next.design || null;
    playlist = next.playlist || null;
    clearInterval(follow);
    render();
    const engine = mode === 'track' && track.id === 'synthwave' ? 'synth' : 'chip';
    target = engine;
    try {
      if (engine === 'synth') {
        quiet('synth');
        await synth.start();
      } else {
        quiet('chip');
        if (mode === 'playlist') {
          await chip.play(playlist.soundtrack.id, { from: 'soundtracks.json', at: next.at || 0 });
        } else {
          const id = mode === 'track' ? track.id : design;
          if (!id) throw new Error('no design to play yet');
          await chip.play(id, mode === 'designs' ? { loops: 1 } : {});
        }
      }
      if (my !== seq) {
        // Overtaken while starting. A newer start on the same engine replaces
        // this sound itself; otherwise this sound must not outlive its click.
        if (target !== engine) quiet(target || undefined);
        return;
      }
      setVolume();
      on = true;
      followPlaylist();
      // A playlist's soundtrack is not resumed on the next visit: the track before it is.
      const resume = mode === 'design' || mode === 'designs' ? 'designs' : track.id;
      writeJSON(PREF_KEY, { on: true, volume, track: resume });
    } catch (err) {
      if (my !== seq) return;
      console.warn('The radio could not start:', err);
      on = false;
    } finally {
      if (my === seq) {
        busy = false;
        render();
      }
    }
  }

  // Where a stopped soundtrack would pick up again.
  let resumeAt = 0;

  function stop() {
    if (mode === 'playlist') resumeAt = position() ?? resumeAt;
    seq++;
    target = null;
    clearInterval(follow);
    quiet();
    on = false;
    busy = false;
    writeJSON(PREF_KEY, { on: false, volume });
    render();
  }

  function designAfter(template, step = 1) {
    if (!designs.length) return null;
    const i = designs.findIndex((d) => d.template === template);
    return designs[(i + step + designs.length) % designs.length].template;
  }

  function play() {
    if (mode === 'playlist' && playlist) return start({ mode: 'playlist', playlist, design, at: resumeAt });
    if (mode !== 'track' && design) return start({ mode: 'designs', design, track: designsTrack });
    if (track.id === 'designs') return start({ mode: 'designs', design: designs[0]?.template, track });
    return start({ track });
  }

  function next() {
    if (mode === 'playlist' && playlist) {
      // On to the next design's music.
      const tl = playlist.soundtrack;
      const t = position() ?? resumeAt;
      const at = tl.intro + ((Math.max(t, tl.intro) - tl.intro) % tl.loop);
      const i = tl.sections.findIndex((s) => s.start > at + 0.5);
      const to = tl.sections[i < 0 ? 0 : i];
      return start({ mode: 'playlist', playlist, design: to.design, at: to.start });
    }
    if (mode !== 'track' || track.id === 'designs') {
      const d = designAfter(design || designs[designs.length - 1]?.template);
      if (d) return start({ mode: 'designs', design: d, track: designsTrack });
    }
    const shown = TRACKS.filter(available);
    const t = shown[(shown.findIndex((x) => x.id === track.id) + 1) % shown.length];
    if (t.id === 'designs') return start({ mode: 'designs', design: designs[0]?.template, track: t });
    return start({ track: t });
  }

  // The track list.
  list.replaceChildren(...TRACKS.map((t) => {
    const item = document.createElement('button');
    item.type = 'button';
    item.className = 'rt';
    item.setAttribute('role', 'menuitemradio');
    item.tabIndex = -1;
    item.dataset.track = t.id;
    const title = document.createElement('span');
    title.className = 'rt-title';
    const note = document.createElement('span');
    note.className = 'rt-note';
    note.textContent = t.note;
    item.append(title, note);
    item.addEventListener('click', () => {
      closeList();
      if (t.id === 'designs') start({ mode: 'designs', design: design || designs[0]?.template, track: t });
      else start({ track: t });
      btn.focus();
    });
    return item;
  }));

  const items = () => [...list.querySelectorAll('.rt:not([hidden])')];
  function openList(focus = 'current') {
    loadTitles();
    list.hidden = false;
    trackBtn.setAttribute('aria-expanded', 'true');
    const all = items();
    const pick = focus === 'last' ? all[all.length - 1] : (list.querySelector('.rt[aria-checked="true"]:not([hidden])') || all[0]);
    pick?.focus();
  }
  function closeList() {
    list.hidden = true;
    trackBtn.setAttribute('aria-expanded', 'false');
  }
  trackBtn.addEventListener('click', () => (list.hidden ? openList() : closeList()));
  trackBtn.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown') { e.preventDefault(); openList(); }
    if (e.key === 'ArrowUp') { e.preventDefault(); openList('last'); }
  });
  list.addEventListener('keydown', (e) => {
    const all = items();
    const i = all.indexOf(document.activeElement);
    const go = (j) => { e.preventDefault(); all[(j + all.length) % all.length]?.focus(); };
    if (e.key === 'ArrowDown') go(i + 1);
    else if (e.key === 'ArrowUp') go(i - 1);
    else if (e.key === 'Home') go(0);
    else if (e.key === 'End') go(all.length - 1);
    else if (e.key === 'Escape') { e.preventDefault(); closeList(); trackBtn.focus(); }
    else if (e.key === 'Tab') closeList();
  });
  // Focus moving to something else closes it. Safari and Firefox on macOS
  // do not focus a clicked button, so a click on an item blurs to nothing
  // (relatedTarget null); that must not close the menu before the click lands.
  list.addEventListener('focusout', (e) => {
    const to = e.relatedTarget;
    if (!list.hidden && to && !list.contains(to) && to !== trackBtn) closeList();
  });
  document.addEventListener('click', (e) => {
    if (!list.hidden && !root.contains(e.target)) closeList();
  });

  btn.addEventListener('click', () => (on ? stop() : play()));
  nextBtn.addEventListener('click', () => next());
  slider.addEventListener('input', () => {
    volume = clamp(Number(slider.value));
    setVolume();
    writeJSON(PREF_KEY, { volume });
  });
  root.querySelector('.radio-cue-play').addEventListener('click', () => {
    play();
    btn.focus();
  });
  root.querySelector('.radio-cue-x').addEventListener('click', () => {
    cue.hidden = true;
    writeJSON(PREF_KEY, { on: false });
    btn.focus();
  });

  if (hasSynth && typeof synth.onState === 'function') {
    synth.onState(() => {
      if (mode === 'track' && track.id === 'synthwave' && !busy) {
        on = Boolean(synth.isPlaying?.());
        render();
      }
    });
  }
  if (hasChip) {
    chip.onState((info) => {
      if (busy || !info || info.playing) return;
      if (info.ended && mode === 'designs' && on) {
        // One design's tune ended: on to the next one.
        const d = designAfter(info.id);
        if (d) start({ mode: 'designs', design: d, track: designsTrack });
        return;
      }
      if (chip.isPlaying() || (mode === 'track' && track.id === 'synthwave')) return;
      on = false;
      render();
    });
  }

  root.hidden = false;
  if (pref.on && !on) cue.hidden = false;
  render();

  return {
    setDesigns(all) {
      designs = all;
      render();
    },
    // The playlists: [{id, title, soundtrack}], soundtrack a tune id.
    setPlaylists(all) {
      playlists = new Map(all.map((p) => [p.id, p]));
    },
    soundtrack,
    // Play a playlist's soundtrack from `at` seconds into it. Starts within
    // the click when the soundtrack has loaded (browsers let sound start
    // only there), so load it first with soundtrack(id).
    playPlaylist(id, { at = 0 } = {}) {
      const p = playlists.get(id);
      if (!p) return Promise.resolve();
      const go = (tl) => {
        if (!tl) return undefined;
        resumeAt = at;
        return start({ mode: 'playlist', playlist: { id, title: p.title, soundtrack: tl }, design: designAt(tl, at), at });
      };
      const ready = timelines.get(p.soundtrack);
      return ready ? go(ready) : soundtrack(id).then(go);
    },
    position,
    // Loop one design's tune, from a click in its detail view.
    playDesign(template) {
      return start({ mode: 'design', design: template, track: designsTrack });
    },
    playTrack(id) {
      const t = TRACKS.find((x) => x.id === id);
      return t && available(t) ? start({ track: t }) : Promise.resolve();
    },
    stop,
    unlock(id) {
      if (unlocked.has(id)) return false;
      unlocked.add(id);
      writeJSON(UNLOCK_KEY, { [id]: true });
      render();
      return true;
    },
    on(cb) {
      listeners.add(cb);
      cb(snapshot());
      return () => listeners.delete(cb);
    },
    state: snapshot,
  };
}
