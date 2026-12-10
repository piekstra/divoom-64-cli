import { setupRadio } from './player.js';
import { setupEggs } from './eggs.js';
import { fetchPlaylists, setupPlaylists } from './playlists.js';

const REPO = 'https://github.com/piekstra/divoom-64-cli';
const SCENES = `${REPO}/blob/main/src/render/scenes/`;
// Designs built into the CLI's code rather than kept as a scene file.
const SOURCE_OVERRIDE = { fireplace: `${REPO}/blob/main/src/render/templates.rs` };
// The install snippet names the first of these that the catalogue has.
const EXAMPLES = ['tropical-beach', 'caribbean-lagoon', 'summer'];
// Designs the hero's panel cycles through, when the catalogue has them.
const SHOWCASE = ['city-lights', 'desert-night', 'northern-lights', 'pier-sunset', 'new-year',
  'moonlit-sea', 'halloween', 'koi-pond', 'summer', 'mount-fuji'];
const SHOWCASE_MS = 7000;
const ANIMATE_KEY = 'pixoo-designs.animate';

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');

// The radio; replaced in main() once the page is ready.
let radio = { on: () => () => {}, state: () => ({}), playDesign: async () => {}, stop: () => {}, setDesigns: () => {} };
// The playlists and their player; set up in main().
let playlists = null;
// Every picture by template name, faces and art versions: {title, gif, face}.
const pics = new Map();
// Each design's tune title, once tunes.json has loaded.
const tuneTitles = new Map();

const state = {
  designs: [],
  byTemplate: new Map(),
  collections: [],
  collection: 'all',
  query: '',
  view: 'face',
  animate: !reduceMotion.matches,
  visible: [],
  current: null,
  openedFromPage: false,
  returnFocus: null,
};

function h(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === 'class') node.className = v;
    else if (k === 'text') node.textContent = v;
    else node.setAttribute(k, v === true ? '' : v);
  }
  for (const c of children.flat()) if (c != null) node.append(c);
  return node;
}

const isColor = (c) => typeof c === 'string' && /^#[0-9a-f]{6}$/i.test(c);
const fold = (s) => String(s ?? '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
const plural = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

function announce(msg) {
  const live = $('[data-announce]');
  live.textContent = '';
  requestAnimationFrame(() => { live.textContent = msg; });
}

/* ---------- Catalogue ---------- */

async function loadCatalogue() {
  const res = await fetch('catalogue.json', { credentials: 'same-origin' });
  if (!res.ok) throw new Error(`catalogue.json: HTTP ${res.status}`);
  const data = await res.json();
  if (data.schema !== 'pixoo-designs/v1') console.warn('Unexpected catalogue schema', data.schema);
  const collections = (data.collections || []).map((c) => ({ ...c, designs: [] }));
  const byId = new Map(collections.map((c) => [c.id, c]));
  const designs = [];
  for (const d of data.designs || []) {
    if (!d || !d.template || !d.face_gif) continue;
    let col = byId.get(d.collection);
    if (!col) {
      col = byId.get('_other') || { id: '_other', title: 'More', about: '', designs: [] };
      if (!byId.has('_other')) { byId.set('_other', col); collections.push(col); }
    }
    const art = d.art && d.art.gif && d.art.template ? d.art : null;
    const design = {
      ...d,
      art,
      collectionTitle: col.title,
      haystack: fold([d.template, d.title, d.description, ...(d.tags || []), art?.title, art?.description, col.title].join(' ')),
    };
    col.designs.push(design);
    designs.push(design);
  }
  state.collections = collections.filter((c) => c.designs.length);
  // Display order: collections in catalogue order, designs in catalogue order within each.
  state.designs = state.collections.flatMap((c) => c.designs);
  state.byTemplate = new Map(state.designs.map((d) => [d.template, d]));
  for (const d of state.designs) {
    pics.set(d.template, { title: d.title, gif: d.face_gif, face: d.template });
    if (d.art) pics.set(d.art.template, { title: d.art.title || d.title, gif: d.art.gif, face: d.template });
  }
}

/* ---------- Library ---------- */

// Pictures load as their card nears the screen. The browser's own lazy loading starts
// much further out, which would fetch about a third of the 10 MB gallery up front.
const lazy = 'IntersectionObserver' in window
  ? new IntersectionObserver((entries) => {
    for (const e of entries) {
      if (!e.isIntersecting) continue;
      const img = e.target;
      lazy.unobserve(img);
      if (img.dataset.src) { img.src = img.dataset.src; delete img.dataset.src; }
    }
  }, { rootMargin: '400px 0px' })
  : null;

function setSrc(img, src) {
  if (lazy && !img.hasAttribute('src')) img.dataset.src = src;
  else img.src = src;
}

function lazyImg(img, src) {
  setSrc(img, src);
  lazy?.observe(img);
}

function cardFor(d) {
  const img = h('img', { alt: `${d.title}, clock face`, width: 256, height: 256, decoding: 'async' });
  setSrc(img, d.face_gif);
  lazy?.observe(img);
  const toggle = d.art
    ? h('button', { type: 'button', class: 'ver', 'aria-pressed': 'false', 'aria-label': `Art version of ${d.title}`, title: 'Face or art' },
      h('span', { text: 'Face' }), h('span', { text: 'Art' }))
    : null;
  const card = h('li', { class: 'card', 'data-template': d.template, 'data-version': 'face' },
    h('div', { class: 'bezel' }, h('div', { class: 'screen' }, img)),
    h('div', { class: 'card-meta' },
      h('div', { class: 'card-text' },
        h('h3', { class: 'card-title' }, h('a', { href: `#${d.template}`, text: d.title })),
        h('p', { class: 'card-sub', text: `@${d.template}` })),
      toggle));
  if (isColor(d.date)) card.style.setProperty('--accent', d.date);
  return card;
}

function setCardVersion(card, version) {
  const d = state.byTemplate.get(card.dataset.template);
  if (!d) return;
  const v = version === 'art' && d.art ? 'art' : 'face';
  if (card.dataset.version === v) return;
  card.dataset.version = v;
  const img = $('img', card);
  setSrc(img, v === 'art' ? d.art.gif : d.face_gif);
  img.alt = v === 'art' ? `${d.art.title}, art version` : `${d.title}, clock face`;
  $('.ver', card)?.setAttribute('aria-pressed', String(v === 'art'));
}

function renderLibrary() {
  const root = $('.collections');
  root.replaceChildren(...state.collections.map((c) => {
    const headId = `h-${c.id}`;
    return h('section', { class: 'collection', id: `c-${c.id}`, 'aria-labelledby': headId, 'data-collection': c.id },
      h('div', { class: 'collection-head' },
        h('h2', { id: headId, text: c.title }),
        c.about ? h('p', { text: c.about }) : null,
        h('span', { class: 'count' })),
      h('ul', { class: 'grid' }, c.designs.map(cardFor)));
  }));

  const chips = $('.chips');
  chips.replaceChildren(
    h('button', { type: 'button', class: 'chip', 'data-collection': 'all', 'aria-pressed': 'true' },
      h('span', { text: 'All' }), h('span', { class: 'n' })),
    ...state.collections.map((c) => h('button', { type: 'button', class: 'chip', 'data-collection': c.id, 'aria-pressed': 'false' },
      h('span', { text: c.title }), h('span', { class: 'n' }))));

  $$('[data-count]').forEach((n) => { n.textContent = state.designs.length; });
}

function matches(d, terms) {
  return terms.every((t) => d.haystack.includes(t));
}

function applyFilter({ syncUrl = true } = {}) {
  const terms = fold(state.query).split(/\s+/).filter(Boolean);
  const visible = [];
  const perCollection = new Map();
  for (const c of state.collections) {
    let shown = 0;
    let hits = 0;
    for (const d of c.designs) {
      const hit = matches(d, terms);
      if (hit) hits += 1;
      const show = hit && (state.collection === 'all' || state.collection === c.id);
      const card = $(`.card[data-template="${CSS.escape(d.template)}"]`);
      card.hidden = !show;
      if (show) { shown += 1; visible.push(d.template); }
    }
    perCollection.set(c.id, hits);
    const section = $(`#c-${CSS.escape(c.id)}`);
    section.hidden = shown === 0;
    $('.count', section).textContent = plural(shown, 'design');
  }
  state.visible = visible;

  let total = 0;
  for (const chip of $$('.chip')) {
    const id = chip.dataset.collection;
    const n = id === 'all' ? [...perCollection.values()].reduce((a, b) => a + b, 0) : perCollection.get(id) ?? 0;
    if (id === 'all') total = n;
    $('.n', chip).textContent = n;
    chip.setAttribute('aria-pressed', String(id === state.collection));
  }

  const col = state.collections.find((c) => c.id === state.collection);
  const q = state.query.trim();
  let msg;
  if (!visible.length) msg = 'No designs match';
  else if (q && col) msg = `${plural(visible.length, 'design')} in ${col.title} match “${q}”`;
  else if (q) msg = `${plural(visible.length, 'design')} match “${q}”`;
  else if (col) msg = `${plural(visible.length, 'design')} in ${col.title}`;
  else msg = `${plural(visible.length, 'design')}, ${plural(state.designs.filter((d) => d.art).length, 'with an art version', 'with art versions')}`;
  $('.result-count').textContent = msg;

  const empty = $('.empty');
  empty.hidden = visible.length > 0;
  if (!visible.length) $('[data-empty-q]', empty).textContent = q ? `“${q}”` : (col ? `in ${col.title}` : '');
  void total;

  if (syncUrl) {
    const url = new URL(location.href);
    if (state.collection !== 'all') url.searchParams.set('c', state.collection); else url.searchParams.delete('c');
    if (q) url.searchParams.set('q', q); else url.searchParams.delete('q');
    if (url.href !== location.href) history.replaceState(history.state, '', url);
  }
}

function setView(view) {
  state.view = view === 'art' ? 'art' : 'face';
  $$('.view-switch button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.view === state.view)));
  $$('.card').forEach((card) => setCardVersion(card, state.view));
}

function bindLibrary() {
  const input = $('#q');
  let timer = 0;
  input.addEventListener('input', () => {
    clearTimeout(timer);
    timer = setTimeout(() => { state.query = input.value; applyFilter(); }, 90);
  });
  input.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && input.value) { e.preventDefault(); input.value = ''; state.query = ''; applyFilter(); }
  });

  $('.chips').addEventListener('click', (e) => {
    const chip = e.target.closest('.chip');
    if (!chip) return;
    state.collection = chip.dataset.collection;
    applyFilter();
    chip.scrollIntoView({ block: 'nearest', inline: 'nearest' });
    // A chip chosen further down the page starts the filtered list from its top.
    const top = $('#library').getBoundingClientRect().top;
    if (top < 0) window.scrollTo({ top: window.scrollY + top, behavior: 'auto' });
  });

  $('.view-switch').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-view]');
    if (b) setView(b.dataset.view);
  });

  $('.collections').addEventListener('click', (e) => {
    const toggle = e.target.closest('.ver');
    if (!toggle) return;
    const card = toggle.closest('.card');
    setCardVersion(card, card.dataset.version === 'art' ? 'face' : 'art');
  });

  $('[data-clear]').addEventListener('click', () => {
    input.value = '';
    state.query = '';
    state.collection = 'all';
    applyFilter();
    input.focus();
  });
}

/* ---------- Still frames when animation is off ---------- */

function freeze(img) {
  if (state.animate || !img.complete || !img.naturalWidth) return;
  // The playlist player's panel has two pictures, one over the other.
  const screen = img.closest('.p-layer') || img.closest('.screen');
  if (!screen) return;
  let canvas = $('canvas', screen);
  if (!canvas) {
    canvas = h('canvas', { 'aria-hidden': 'true' });
    screen.append(canvas);
  }
  canvas.width = img.naturalWidth;
  canvas.height = img.naturalHeight;
  const ctx = canvas.getContext('2d');
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(img, 0, 0);
}

function setAnimate(on, { save = true } = {}) {
  state.animate = on;
  const btn = $('.motion-btn');
  btn.setAttribute('aria-pressed', String(on));
  if (on) $$('.screen canvas').forEach((c) => c.remove());
  else $$('.screen img').forEach((img) => { if (!img.classList.contains('showcase-img') || img.classList.contains('is-on')) freeze(img); });
  if (save) {
    try { localStorage.setItem(ANIMATE_KEY, on ? '1' : '0'); } catch { /* private mode */ }
  }
  showcase.sync();
}

function bindMotion() {
  let saved = null;
  try { saved = localStorage.getItem(ANIMATE_KEY); } catch { /* private mode */ }
  const initial = saved === null ? !reduceMotion.matches : saved === '1';
  $('.motion-btn').addEventListener('click', () => setAnimate(!state.animate));
  // A still image is drawn once each picture loads, including lazy ones and version switches.
  document.addEventListener('load', (e) => {
    const img = e.target;
    if (img instanceof HTMLImageElement && img.closest('.screen')) {
      if (img.classList.contains('showcase-img') && !img.classList.contains('is-on')) return;
      freeze(img);
    }
  }, true);
  reduceMotion.addEventListener?.('change', (e) => {
    let stored = null;
    try { stored = localStorage.getItem(ANIMATE_KEY); } catch { /* private mode */ }
    if (stored === null) setAnimate(!e.matches, { save: false });
  });
  setAnimate(initial, { save: false });
}

/* ---------- Hero showcase ---------- */

const showcase = {
  list: [],
  index: 0,
  timer: 0,
  inView: true,
  init() {
    this.list = SHOWCASE.filter((t) => state.byTemplate.has(t));
    if (!this.list.length) this.list = state.designs.slice(0, 6).map((d) => d.template);
    if (!this.list.length) return;
    this.index = Math.floor(Math.random() * this.list.length);
    this.show(this.list[this.index], true);
    const hero = $('.hero');
    new IntersectionObserver(([entry]) => {
      this.inView = entry.isIntersecting;
      hero.classList.toggle('is-offscreen', !entry.isIntersecting);
      this.sync();
    }, { threshold: 0 }).observe(hero);
    document.addEventListener('visibilitychange', () => this.sync());
  },
  show(template, immediate = false) {
    const d = pics.get(template);
    if (!d) return;
    const imgs = $$('.showcase-img');
    const on = imgs.find((i) => i.classList.contains('is-on')) || imgs[0];
    const next = immediate ? on : imgs.find((i) => i !== on);
    const reveal = () => {
      if (next !== on) { on.classList.remove('is-on'); next.classList.add('is-on'); }
      $('.screen canvas', $('.showcase'))?.remove();
      freeze(next);
      $('[data-showcase-title]').textContent = d.title;
      $('[data-showcase-link]').setAttribute('href', `#${d.face}`);
      $('[data-showcase-link]').setAttribute('aria-label', `${d.title}: open the design`);
    };
    next.alt = d.title;
    if (next.getAttribute('src') === d.gif && next.complete) { reveal(); return; }
    next.addEventListener('load', reveal, { once: true });
    next.src = d.gif;
  },
  // While the radio plays design tunes, the panel shows the design playing.
  follow(template) {
    if ((this.following || null) === (template || null)) return;
    this.following = template || null;
    $('.showcase .now-label').textContent = template ? 'Now playing' : 'Now showing';
    if (template) this.show(template);
    this.sync();
  },
  sync() {
    clearInterval(this.timer);
    const run = !this.following && this.list.length > 1 && state.animate && this.inView && !document.hidden && !reduceMotion.matches;
    if (!run) return;
    this.timer = setInterval(() => {
      this.index = (this.index + 1) % this.list.length;
      this.show(this.list[this.index]);
    }, SHOWCASE_MS);
  },
};

/* ---------- Detail view ---------- */

const dialog = $('dialog.detail');
const D = (name) => $(`[data-d="${name}"]`, dialog);

function sourceUrl(template) {
  return SOURCE_OVERRIDE[template] || `${SCENES}${encodeURIComponent(template)}.json`;
}

function setTab(version) {
  const screens = $('.d-screens', dialog);
  screens.dataset.show = version;
  $$('.d-tabs button', dialog).forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.tab === version)));
}

function fillDetail(d, version) {
  state.current = d.template;
  const list = state.visible.includes(d.template) ? state.visible : state.designs.map((x) => x.template);
  const i = list.indexOf(d.template);
  D('collection').textContent = d.collectionTitle;
  D('pos').textContent = `${i + 1} / ${list.length}`;
  D('title').textContent = d.title;
  D('desc').textContent = d.description || '';
  D('tags').replaceChildren(...(d.tags || []).map((t) => h('li', { text: `#${t}` })));
  D('tags').hidden = !(d.tags || []).length;

  const faceImg = D('face-img');
  const artImg = D('art-img');
  faceImg.src = d.face_gif;
  faceImg.alt = `${d.title}, clock face`;
  const screens = $('.d-screens', dialog);
  screens.classList.toggle('is-single', !d.art);
  $('.d-tabs', dialog).classList.toggle('is-hidden', !d.art);
  if (d.art) {
    artImg.src = d.art.gif;
    artImg.alt = `${d.art.title}, art version`;
    D('art-name').textContent = d.art.title && d.art.title !== d.title ? ` · ${d.art.title}` : '';
    D('art-desc').textContent = d.art.description ? `${d.art.description.replace(/\.?$/, '.')} No clock: the whole panel is the picture.` : 'No clock: the whole panel is the picture.';
  } else {
    artImg.removeAttribute('src');
  }
  setTab(d.art && version === 'art' ? 'art' : 'face');

  const command = (t) => ['pixoo show ', h('span', { class: 'nb', text: `@${t}` })];
  D('cmd-face').replaceChildren(...command(d.template));
  D('cmd-art-row').hidden = !d.art;
  D('cmd-art').replaceChildren(...(d.art ? command(d.art.template) : []));
  const srcFace = D('src-face');
  srcFace.href = sourceUrl(d.template);
  srcFace.textContent = SOURCE_OVERRIDE[d.template] ? 'Source on GitHub' : 'Scene JSON on GitHub';
  const srcArt = D('src-art');
  srcArt.hidden = !d.art;
  if (d.art) srcArt.href = sourceUrl(d.art.template);

  const specs = [];
  if (d.frames && d.speed_ms) {
    const loop = (d.frames * d.speed_ms / 1000).toFixed(2).replace(/\.?0+$/, '');
    specs.push(['Loop', `${d.frames} frames, ${loop} s`]);
  }
  if (isColor(d.clock)) specs.push(['Clock', d.clock.toUpperCase(), d.clock]);
  if (isColor(d.date)) specs.push(['Date', d.date.toUpperCase(), d.date]);
  D('specs').replaceChildren(...specs.map(([k, v, color]) => h('div', {},
    h('dt', { text: k }),
    h('dd', {}, color ? h('span', { class: 'swatch', style: `background:${color}`, 'aria-hidden': 'true' }) : null, h('span', { text: v })))));
  D('specs').hidden = !specs.length;

  if (isColor(d.date)) dialog.style.setProperty('--accent', d.date);
  dialog.scrollTop = 0;
  renderTune();
}

// Tune titles, fetched the first time a design's page opens.
let titlesAsked = false;
function loadTuneTitles() {
  if (titlesAsked || !window.Chip) return;
  titlesAsked = true;
  window.Chip.tunes().then((tunes) => {
    tunes.forEach((t) => tuneTitles.set(t.id, t.title));
    if (dialog.open) renderTune();
  }).catch(() => { titlesAsked = false; });
}

// The detail view's tune button: plays this design's tune on the radio.
function renderTune() {
  const row = D('tune-row');
  if (!window.Chip || !state.current) { row.hidden = true; return; }
  row.hidden = false;
  const s = radio.state();
  const playing = Boolean(s.playing && (s.mode === 'design' || s.mode === 'designs') && s.design === state.current);
  const btn = D('tune-btn');
  btn.classList.toggle('is-playing', playing);
  D('tune-verb').textContent = playing ? 'Stop its tune' : 'Play its tune';
  if (!tuneTitles.size) loadTuneTitles();
  const title = tuneTitles.get(state.current);
  D('tune-name').textContent = title ? `“${title}”` : '';
}

function openDetail(template, { fromPage }) {
  const d = state.byTemplate.get(template);
  if (!d) return false;
  const card = $(`.card[data-template="${CSS.escape(template)}"]`);
  const version = card?.dataset.version || state.view;
  if (!dialog.open) {
    state.openedFromPage = fromPage;
    const active = document.activeElement;
    state.returnFocus = active && active !== document.body ? active : null;
  }
  fillDetail(d, version);
  if (!dialog.open) {
    dialog.showModal();
    $('[data-close]', dialog).focus();
  }
  document.title = `${d.title} · Pixoo Design Library`;
  return true;
}

function step(delta) {
  const list = state.visible.includes(state.current) ? state.visible : state.designs.map((x) => x.template);
  if (!list.length) return;
  const i = list.indexOf(state.current);
  const next = list[(i + delta + list.length) % list.length];
  history.replaceState(history.state, '', `#${next}`);
  const d = state.byTemplate.get(next);
  fillDetail(d, state.view);
  document.title = `${d.title} · Pixoo Design Library`;
}

const baseTitle = document.title;

/** The design the URL's hash names, or '' when it names none or is malformed. */
function hashTemplate() {
  try {
    return decodeURIComponent(location.hash.slice(1));
  } catch {
    return '';
  }
}

function onDialogClose() {
  document.title = baseTitle;
  const template = hashTemplate();
  if (state.byTemplate.has(template)) {
    if (state.openedFromPage) history.back();
    else history.replaceState(history.state, '', location.pathname + location.search);
  }
  // Return focus to where it was, or to the card of the design last shown.
  const card = state.current && $(`.card[data-template="${CSS.escape(state.current)}"]:not([hidden]) .card-title a`);
  const target = (state.returnFocus && state.returnFocus.isConnected && !state.returnFocus.closest('[hidden]'))
    ? state.returnFocus : card;
  state.returnFocus = null;
  if (target) target.focus({ preventScroll: false });
}

function route({ initial = false } = {}) {
  const template = hashTemplate();
  const playlist = playlists?.fromHash(template);
  if (playlist) {
    if (dialog.open) { state.openedFromPage = false; dialog.close(); }
    if (!playlists.isOpen()) playlists.open(playlist, { fromPage: !initial });
    return;
  }
  if (playlists?.isOpen()) playlists.close();
  if (state.byTemplate.has(template)) {
    openDetail(template, { fromPage: !initial && !dialog.open ? true : state.openedFromPage });
  } else if (dialog.open) {
    state.openedFromPage = false;
    dialog.close();
  }
}

function focusables(root) {
  return $$('a[href], button:not([disabled]), input:not([disabled]), [tabindex]:not([tabindex="-1"])', root)
    .filter((n) => !n.closest('[hidden]') && n.offsetParent !== null);
}

function bindDetail() {
  dialog.addEventListener('close', onDialogClose);
  D('tune-btn').addEventListener('click', () => {
    const s = radio.state();
    if (s.playing && (s.mode === 'design' || s.mode === 'designs') && s.design === state.current) radio.stop();
    else radio.playDesign(state.current);
  });
  dialog.addEventListener('click', (e) => {
    if (e.target === dialog) dialog.close();
    if (e.target.closest('[data-close]')) dialog.close();
    const stepBtn = e.target.closest('[data-step]');
    if (stepBtn) step(Number(stepBtn.dataset.step));
    const tab = e.target.closest('[data-tab]');
    if (tab) setTab(tab.dataset.tab);
  });
  dialog.addEventListener('keydown', (e) => {
    if (e.key === 'Tab') {
      const items = focusables(dialog);
      if (!items.length) return;
      const first = items[0];
      const last = items[items.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    } else if ((e.key === 'ArrowRight' || e.key === 'ArrowLeft') && !e.altKey && !e.metaKey && !e.ctrlKey) {
      if (e.target.closest('input, textarea')) return;
      e.preventDefault();
      step(e.key === 'ArrowRight' ? 1 : -1);
    }
  });
  window.addEventListener('hashchange', () => route());
}

/* ---------- Copy buttons ---------- */

async function copyText(text, near) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const ta = h('textarea', { readonly: true, 'aria-hidden': 'true' });
    ta.value = text;
    ta.style.cssText = 'position:fixed;top:0;left:0;opacity:0;pointer-events:none';
    (near.closest('dialog') || document.body).append(ta);
    ta.select();
    let ok = false;
    try { ok = document.execCommand('copy'); } catch { ok = false; }
    ta.remove();
    return ok;
  }
}

function bindCopy() {
  document.addEventListener('click', async (e) => {
    const btn = e.target.closest('[data-copy-from]');
    if (!btn) return;
    const src = $(btn.dataset.copyFrom, btn.closest('dialog') || document);
    if (!src) return;
    const cmds = $$('.t-cmd', src);
    const text = (cmds.length ? cmds.map((c) => c.textContent).join('\n') : src.textContent).trim();
    const ok = await copyText(text, btn);
    const label = $('.copy-text', btn);
    btn.classList.toggle('is-copied', ok);
    label.textContent = ok ? 'Copied' : 'Press ⌘C';
    announce(ok ? `Copied ${btn.dataset.copyLabel || 'text'} to the clipboard` : 'Could not copy; select the text and copy it');
    clearTimeout(btn._t);
    btn._t = setTimeout(() => { btn.classList.remove('is-copied'); label.textContent = 'Copy'; }, 1800);
  });
}

/* ---------- Start ---------- */

function readUrl() {
  const params = new URL(location.href).searchParams;
  const c = params.get('c');
  if (c && state.collections.some((x) => x.id === c)) state.collection = c;
  const q = params.get('q');
  if (q) { state.query = q; $('#q').value = q; }
}

function showError(err) {
  console.error(err);
  $('.result-count').textContent = '';
  $('.collections').replaceChildren(h('p', { class: 'nojs' },
    'The catalogue could not be loaded. ',
    h('a', { href: `${REPO}/tree/main/designs`, text: 'See the designs on GitHub' }), '.'));
}

async function main() {
  bindCopy();
  radio = setupRadio();
  // Fetched alongside the catalogue; the section waits for both.
  const listing = fetchPlaylists();
  listing.catch(() => {});
  try {
    await loadCatalogue();
  } catch (err) {
    showError(err);
    return;
  }
  const example = EXAMPLES.find((t) => state.byTemplate.has(t)) || state.designs[0]?.template;
  if (example) $$('[data-example]').forEach((n) => { n.textContent = example; });

  renderLibrary();
  readUrl();
  applyFilter({ syncUrl: false });
  bindLibrary();
  const toolbar = $('.toolbar');
  new ResizeObserver(() => {
    document.documentElement.style.setProperty('--tb-h', `${toolbar.offsetHeight}px`);
  }).observe(toolbar);
  bindDetail();
  showcase.init();
  bindMotion();
  playlists = setupPlaylists({ h, pics, radio, lazyImg, announce, plural, baseTitle, listing });
  const listed = playlists.init();

  radio.setDesigns(state.designs.map((d) => ({ template: d.template, title: d.title })));
  radio.on((s) => {
    showcase.follow(s.playing && s.mode !== 'track' ? s.design : null);
    if (dialog.open) renderTune();
  });
  setupEggs({
    radio,
    designs: () => state.designs,
    openDesign: (template) => { location.hash = `#${encodeURIComponent(template)}`; },
  });

  const footer = $('.footer');
  new IntersectionObserver(([entry]) => footer.classList.toggle('is-onscreen', entry.isIntersecting)).observe(footer);

  // Only a #playlists/<id> link waits for the playlists.
  if (location.hash.startsWith('#playlists/')) await listed;
  route({ initial: true });
}

main();
