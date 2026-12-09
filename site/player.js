// The synthwave radio control. The music itself is window.SynthwaveRadio, from music.js.
// It never autoplays: a visitor who left it on last time gets a cue to click instead.

const PREF_KEY = 'pixoo-designs.radio';
const DEFAULT_VOLUME = 0.35;

const clamp = (v) => Math.min(1, Math.max(0, Number.isFinite(v) ? v : DEFAULT_VOLUME));

function readPref() {
  try {
    const p = JSON.parse(localStorage.getItem(PREF_KEY));
    return p && typeof p === 'object' ? p : {};
  } catch {
    return {};
  }
}

function writePref(patch) {
  try {
    localStorage.setItem(PREF_KEY, JSON.stringify({ ...readPref(), ...patch }));
  } catch { /* storage unavailable: the choice lasts for this visit only */ }
}

export function setupRadio() {
  const root = document.querySelector('.radio');
  if (!root) return;
  const radio = window.SynthwaveRadio;
  if (!radio || typeof radio.start !== 'function' || typeof radio.stop !== 'function') {
    root.hidden = true;
    return;
  }

  const btn = root.querySelector('.radio-btn');
  const glyph = root.querySelector('.radio-glyph');
  const verb = root.querySelector('[data-radio-verb]');
  const slider = root.querySelector('.radio-vol input');
  const cue = root.querySelector('.radio-cue');

  const pref = readPref();
  let volume = clamp(Number(pref.volume ?? DEFAULT_VOLUME));
  slider.value = String(volume);
  const setVolume = () => { try { radio.setVolume?.(volume); } catch (err) { console.warn(err); } };
  setVolume();

  const playing = () => { try { return Boolean(radio.isPlaying?.()); } catch { return false; } };
  let on = playing();
  let busy = false;
  let stopRequested = false;
  let section = '';

  function render() {
    root.classList.toggle('is-playing', on);
    root.classList.toggle('is-busy', busy);
    btn.setAttribute('aria-pressed', String(on));
    btn.setAttribute('aria-busy', String(busy));
    glyph.textContent = on ? '❚❚' : '▶';
    verb.textContent = on ? 'Pause ' : 'Play ';
    btn.title = on && section ? `Synthwave radio: ${section}` : '';
    if (on) cue.hidden = true;
  }

  async function start() {
    if (busy) return;
    busy = true;
    stopRequested = false;
    cue.hidden = true;
    render();
    try {
      await radio.start();
      setVolume();
      on = true;
      writePref({ on: true, volume });
    } catch (err) {
      console.warn('The synthwave radio could not start:', err);
      on = playing();
    } finally {
      busy = false;
      render();
    }
  }

  function stop() {
    stopRequested = true;
    try { radio.stop(); } catch (err) { console.warn(err); }
    on = false;
    writePref({ on: false, volume });
    render();
  }

  btn.addEventListener('click', () => (on ? stop() : start()));
  slider.addEventListener('input', () => {
    volume = clamp(Number(slider.value));
    setVolume();
    writePref({ volume });
  });
  root.querySelector('.radio-cue-play').addEventListener('click', () => {
    start();
    btn.focus();
  });
  root.querySelector('.radio-cue-x').addEventListener('click', () => {
    cue.hidden = true;
    writePref({ on: false });
    btn.focus();
  });

  if (typeof radio.onState === 'function') {
    radio.onState((info) => {
      const now = playing();
      if (!now) on = false;
      else if (!stopRequested && !busy) on = true;
      if (info && typeof info.section === 'string') section = info.section;
      render();
    });
  }

  root.hidden = false;
  if (pref.on && !on) cue.hidden = false;
  render();
}
