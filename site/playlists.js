// Playlists: a card for each of designs/playlists.json's, and a player that
// shows the playlist's designs in order on a big panel. Each design holds
// for its part of the soundtrack, and the next dissolves in over it while
// the bridge plays, so nothing cuts from one scene to another.

import { frameAt, clock } from './timeline.js';

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
// Back to the start of a design when Previous is pressed this far into it.
const RESTART_AFTER = 3;
const MOSAIC = 5;

// designs/playlists.json, fetched as the page starts, alongside the
// catalogue that setupPlaylists then needs.
export function fetchPlaylists() {
  return fetch('playlists.json', { credentials: 'same-origin' }).then((res) => {
    if (!res.ok) throw new Error(`playlists.json: HTTP ${res.status}`);
    return res.json();
  });
}

export function setupPlaylists({ h, pics, radio, lazyImg, announce, plural, baseTitle, listing }) {
  const section = $('#playlists');
  const dialog = $('dialog.player');
  const P = (name) => $(`[data-p="${name}"]`, dialog);
  let playlists = [];
  const byId = new Map();
  const tls = new Map(); // playlist id -> timeline, once soundtracks.json has loaded

  const s = {
    id: null,
    tl: null,
    playing: false,
    sound: true,
    offset: 0, // seconds into the soundtrack at `since`
    since: 0,
    raf: 0,
    shown: -1, // the section the text below the panel describes
    openedFromPage: false,
    returnFocus: null,
  };
  const layers = $$('.p-layer', dialog);
  let cur = layers[0];
  let nxt = layers[1];

  /* ---------- Data ---------- */

  async function load() {
    const doc = await listing;
    playlists = (doc.playlists || [])
      .map((p) => ({ ...p, designs: (p.designs || []).filter((t) => pics.has(t)) }))
      .filter((p) => p.id && p.designs.length > 1);
    playlists.forEach((p) => byId.set(p.id, p));
    radio.setPlaylists(playlists.filter((p) => p.soundtrack).map((p) => ({ id: p.id, title: p.title, soundtrack: p.soundtrack })));
  }

  // Every soundtrack's timeline, from the radio's copy of soundtracks.json.
  let asked = null;
  function loadTimelines() {
    if (!asked) {
      const first = playlists.find((p) => p.soundtrack);
      asked = first ? radio.soundtrack(first.id).then(async () => {
        for (const p of playlists) {
          const tl = p.soundtrack ? await radio.soundtrack(p.id) : null;
          if (tl) tls.set(p.id, tl);
        }
        renderMeta();
      }).catch((err) => { asked = null; console.warn(err); }) : Promise.resolve();
    }
    return asked;
  }

  /* ---------- The section ---------- */

  const playIcon = () => $('[data-p-play] .i-play', dialog).cloneNode(true);

  function metaText(p) {
    const tl = tls.get(p.id);
    return tl ? `${plural(p.designs.length, 'design')} · ${clock(tl.loop)}` : plural(p.designs.length, 'design');
  }

  function card(p) {
    const tiles = p.designs.slice(0, MOSAIC).map((t, k) => {
      const pic = pics.get(t);
      const img = h('img', { alt: '', width: 256, height: 256, decoding: 'async' });
      lazyImg(img, pic.gif);
      return h('div', { class: `screen pl-tile${k === 0 ? ' pl-tile-big' : ''}` }, img);
    });
    const more = p.designs.length - MOSAIC;
    return h('li', { class: 'pl-card', 'data-playlist': p.id },
      h('div', { class: 'pl-mosaic', 'aria-hidden': 'true' }, tiles,
        more > 0 ? h('span', { class: 'pl-more', text: `+${more}` }) : null),
      h('div', { class: 'pl-text' },
        h('h3', { class: 'pl-title' }, h('a', { href: `#playlists/${p.id}`, text: p.title })),
        h('p', { class: 'pl-desc', text: p.description || '' }),
        h('p', { class: 'pl-meta' },
          h('span', { 'data-pl-meta': '', text: metaText(p) }),
          h('span', { class: 'pl-track', 'data-pl-track': '' }))),
      h('button', { type: 'button', class: 'btn pl-play', 'data-play': p.id, 'aria-label': `Play ${p.title}` },
        playIcon(), h('span', { text: 'Play' })));
  }

  function renderMeta() {
    for (const p of playlists) {
      const el = $(`.pl-card[data-playlist="${CSS.escape(p.id)}"]`, section);
      if (!el) continue;
      $('[data-pl-meta]', el).textContent = metaText(p);
      const tl = tls.get(p.id);
      $('[data-pl-track]', el).textContent = tl ? `♪ ${tl.title}` : '';
    }
  }

  function renderSection() {
    $('.pl-grid', section).replaceChildren(...playlists.map(card));
    section.hidden = !playlists.length;
    $$('[data-playlists-link]').forEach((a) => { a.closest('li').hidden = !playlists.length; });
    // Fetch the soundtracks as the section comes near, so Play can start
    // its sound within the click.
    if ('IntersectionObserver' in window) {
      const io = new IntersectionObserver(([e]) => {
        if (e.isIntersecting) { io.disconnect(); loadTimelines(); }
      }, { rootMargin: '600px 0px' });
      io.observe(section);
    } else {
      loadTimelines();
    }
  }

  /* ---------- The player ---------- */

  // Seconds into the soundtrack now: the sound's own clock while it plays,
  // otherwise the page's.
  function now() {
    if (s.playing && s.sound && radio.state().playlist === s.id) {
      const t = radio.position();
      if (t != null) {
        s.offset = t;
        s.since = performance.now();
        return t;
      }
    }
    return s.playing ? s.offset + (performance.now() - s.since) / 1000 : s.offset;
  }

  function setLayer(layer, template) {
    if (layer.dataset.t === template) return;
    const pic = pics.get(template);
    const img = $('img', layer);
    $('canvas', layer)?.remove();
    layer.dataset.t = template;
    img.alt = pic ? pic.title : '';
    img.src = pic ? pic.gif : '';
  }

  function draw() {
    const tl = s.tl;
    if (!tl) return;
    const f = frameAt(tl, now());
    if (!f) return;
    const want = tl.sections[f.i].design;
    const then = tl.sections[f.next].design;
    if (cur.dataset.t !== want) {
      if (nxt.dataset.t === want) [cur, nxt] = [nxt, cur];
      else setLayer(cur, want);
    }
    setLayer(nxt, then);
    cur.style.zIndex = '1';
    cur.style.opacity = '1';
    nxt.style.zIndex = '2';
    nxt.style.opacity = String(f.mix);

    const named = f.mix >= 0.5 ? f.next : f.i;
    if (named !== s.shown) showText(named);
    const sec = tl.sections[f.i];
    const into = Math.min(1, Math.max(0, (f.at - sec.start) / (sec.end - sec.start)));
    P('bar').style.transform = `scaleX(${f.at < tl.intro ? 0 : into})`;
    P('time').textContent = `${clock(Math.max(0, f.at - tl.intro))} / ${clock(tl.loop)}`;
  }

  function loop() {
    draw();
    s.raf = s.playing && dialog.open ? requestAnimationFrame(loop) : 0;
  }

  function kick() {
    cancelAnimationFrame(s.raf);
    s.raf = 0;
    loop();
  }

  function showText(i) {
    s.shown = i;
    const tl = s.tl;
    const t = tl.sections[i].design;
    const pic = pics.get(t);
    P('pos').textContent = `${i + 1} / ${tl.sections.length}`;
    P('design').textContent = pic?.title || t;
    P('design').href = `#${pic?.face || t}`;
    P('cmd').replaceChildren('pixoo show ', h('span', { class: 'nb', text: `@${t}` }));
    $$('.p-thumb', dialog).forEach((b, k) => {
      if (k === i) b.setAttribute('aria-current', 'true'); else b.removeAttribute('aria-current');
    });
    const on = $(`.p-thumb[data-i="${i}"]`, dialog);
    if (on && dialog.open) {
      const strip = $('.p-strip', dialog);
      const left = on.offsetLeft - (strip.clientWidth - on.offsetWidth) / 2;
      strip.scrollTo({ left, behavior: 'smooth' });
    }
  }

  function renderControls() {
    $('[data-p-play] .p-verb', dialog).textContent = s.playing ? 'Pause' : 'Play';
    $('[data-p-play]', dialog).setAttribute('aria-label', s.playing ? 'Pause the playlist' : 'Play the playlist');
    const sound = $('[data-p-sound]', dialog);
    sound.setAttribute('aria-pressed', String(s.sound));
    sound.setAttribute('aria-label', s.sound ? 'Sound on' : 'Sound off');
    sound.title = s.sound ? 'Sound on' : 'Sound off';
    dialog.classList.toggle('is-playing', s.playing);
  }

  function hear() {
    if (!s.tl) return;
    radio.playPlaylist(s.id, { at: s.offset });
  }

  function play() {
    if (!s.tl) return;
    s.offset = now();
    s.since = performance.now();
    s.playing = true;
    if (s.sound) hear();
    renderControls();
    kick();
  }

  function pause() {
    s.offset = now();
    s.playing = false;
    if (radio.state().playlist === s.id && radio.state().playing) radio.stop();
    renderControls();
    kick();
  }

  function seek(t) {
    s.offset = Math.max(0, t);
    s.since = performance.now();
    if (s.playing && s.sound) hear();
    kick();
  }

  function stepBy(delta) {
    const tl = s.tl;
    if (!tl) return;
    const f = frameAt(tl, now());
    let i = f.i;
    if (delta < 0 && f.at - tl.sections[i].start > RESTART_AFTER) delta = 0;
    i = (i + delta + tl.sections.length) % tl.sections.length;
    seek(tl.sections[i].start);
    announce(`${i + 1} of ${tl.sections.length}: ${pics.get(tl.sections[i].design)?.title || ''}`);
  }

  function setSound(on) {
    s.sound = on;
    if (s.playing) {
      s.offset = now();
      s.since = performance.now();
      if (on) hear();
      else if (radio.state().playlist === s.id) radio.stop();
    }
    renderControls();
  }

  function fill(p) {
    const tl = s.tl;
    dialog.classList.remove('is-failed');
    P('title').textContent = p.title;
    P('desc').textContent = p.description || '';
    P('track').textContent = tl.title;
    $('.p-strip', dialog).replaceChildren(...tl.sections.map((sec, k) => {
      const pic = pics.get(sec.design);
      return h('li', {},
        h('button', { type: 'button', class: 'p-thumb', 'data-i': k, 'aria-label': `From ${pic?.title || sec.design}`, title: pic?.title || sec.design },
          h('span', { class: 'screen' }, h('img', { alt: '', width: 256, height: 256, decoding: 'async', loading: 'lazy', src: pic?.gif || '' }))));
    }));
    layers.forEach((l) => { delete l.dataset.t; l.style.opacity = '0'; });
    s.shown = -1;
  }

  // The soundtrack did not load (offline, or the file missing): say so in
  // the player, with nothing of another playlist left in it, and make Play
  // try again.
  function failed(p) {
    dialog.classList.add('is-failed');
    P('title').textContent = p.title;
    P('desc').textContent = 'Its soundtrack did not load. Check the connection and try again.';
    for (const name of ['pos', 'design', 'track', 'time']) P(name).textContent = '';
    $('.p-strip', dialog).replaceChildren();
    layers.forEach((l) => { delete l.dataset.t; l.style.opacity = '0'; });
    $('[data-p-play] .p-verb', dialog).textContent = 'Try again';
    $('[data-p-play]', dialog).setAttribute('aria-label', 'Try loading the playlist again');
    dialog.classList.remove('is-playing');
    if (!dialog.open) dialog.showModal();
    document.title = `${p.title} · ${baseTitle}`;
    announce(`${p.title}: its soundtrack did not load`);
    $('[data-p-play]', dialog).focus();
  }

  function toggle() {
    if (!s.tl) open(s.id, { play: true });
    else if (s.playing) pause();
    else play();
  }

  async function open(id, { play: start = false, fromPage = false } = {}) {
    const p = byId.get(id);
    if (!p) return false;
    if (!dialog.open) {
      s.openedFromPage = fromPage;
      const active = document.activeElement;
      s.returnFocus = active && active !== document.body ? active : null;
    }
    // Already playing on the radio: pick up where it is.
    const heard = radio.state().playing && radio.state().playlist === id;
    if (s.id !== id) {
      s.id = id;
      s.tl = tls.get(id) || null;
      s.offset = 0;
      s.playing = false;
    }
    if (!s.tl) {
      if (!dialog.open) dialog.showModal();
      P('title').textContent = p.title;
      await loadTimelines();
      // Another open() has the player now.
      if (s.id !== id) return false;
      s.tl = tls.get(id) || null;
      if (!s.tl) {
        failed(p);
        return false;
      }
    }
    fill(p);
    if (heard) {
      s.playing = true;
      s.sound = true;
      s.offset = radio.position() ?? 0;
      s.since = performance.now();
    }
    if (!dialog.open) dialog.showModal();
    document.title = `${p.title} · ${baseTitle}`;
    renderControls();
    if (start && !s.playing) play();
    else kick();
    $('[data-p-play]', dialog).focus();
    return true;
  }

  function close() {
    if (dialog.open) dialog.close();
  }

  /* ---------- Events ---------- */

  section.addEventListener('click', (e) => {
    const b = e.target.closest('[data-play]');
    if (!b) return;
    history.pushState(history.state, '', `#playlists/${encodeURIComponent(b.dataset.play)}`);
    open(b.dataset.play, { play: true, fromPage: true });
  });

  dialog.addEventListener('click', (e) => {
    if (e.target === dialog || e.target.closest('[data-p-close]')) { close(); return; }
    if (e.target.closest('[data-p-play]')) { toggle(); return; }
    const st = e.target.closest('[data-p-step]');
    if (st) { stepBy(Number(st.dataset.pStep)); return; }
    if (e.target.closest('[data-p-sound]')) { setSound(!s.sound); return; }
    const thumb = e.target.closest('.p-thumb');
    if (thumb && s.tl) seek(s.tl.sections[Number(thumb.dataset.i)].start);
    // A design's name opens its page: the player gives way to it.
    const link = e.target.closest('[data-p="design"]');
    if (link) { e.preventDefault(); const to = link.getAttribute('href'); s.openedFromPage = false; close(); location.hash = to; }
  });

  dialog.addEventListener('keydown', (e) => {
    if (e.key === 'Tab') {
      const items = $$('a[href], button:not([disabled])', dialog).filter((n) => n.offsetParent !== null);
      if (!items.length) return;
      const first = items[0];
      const last = items[items.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    } else if ((e.key === 'ArrowRight' || e.key === 'ArrowLeft') && !e.altKey && !e.metaKey && !e.ctrlKey) {
      e.preventDefault();
      stepBy(e.key === 'ArrowRight' ? 1 : -1);
    } else if ((e.key === ' ' || e.key === 'k') && !e.target.closest('button, a, input')) {
      e.preventDefault();
      toggle();
    }
  });

  dialog.addEventListener('close', () => {
    cancelAnimationFrame(s.raf);
    s.raf = 0;
    document.title = baseTitle;
    // Silent, it stops with the player; with sound, the radio plays on and
    // the hero's panel follows it.
    if (!(s.sound && radio.state().playlist === s.id)) { s.offset = now(); s.playing = false; }
    if (location.hash.startsWith('#playlists/')) {
      if (s.openedFromPage) history.back();
      else history.replaceState(history.state, '', location.pathname + location.search);
    }
    const target = s.returnFocus && s.returnFocus.isConnected ? s.returnFocus
      : $(`.pl-card[data-playlist="${CSS.escape(s.id || '')}"] .pl-play`, section);
    s.returnFocus = null;
    target?.focus({ preventScroll: false });
  });

  // The radio paused, or turned to other music: the player follows. Open,
  // it carries on without sound when other music starts; closed, it stops.
  radio.on((r) => {
    if (r.busy || !s.playing || !s.sound || !s.id) return;
    if (r.playlist === s.id && r.playing) return;
    s.offset = now();
    s.since = performance.now();
    if (!r.playing || !dialog.open) s.playing = false;
    else s.sound = false;
    if (dialog.open) { renderControls(); kick(); }
  });

  return {
    async init() {
      try {
        await load();
      } catch (err) {
        console.warn(err);
        section.hidden = true;
        return;
      }
      renderSection();
    },
    open,
    close,
    isOpen: () => dialog.open,
    // The playlist a hash names (`#playlists/cozy-nights`), or null.
    fromHash(hash) {
      const m = /^playlists\/(.+)$/.exec(hash);
      return m && byId.has(m[1]) ? m[1] : null;
    },
  };
}
