// A few secrets, as old games had them. None changes anything that lasts
// beyond this browser: the bonus track stays unlocked in localStorage.
//
//   ↑ ↑ ↓ ↓ ← → ← → B A   cheat mode: a CRT screen and the Bonus Stage track
//   click the sun 5 times   the sun sets; 5 more and it rises
//   the coin slot           the "designs · free · open source" badge takes
//                           coins; three start a random design
//   type "hearth"           the Holiday Hearth, with its tune
//   the console             says hello

const CODE = ['ArrowUp', 'ArrowUp', 'ArrowDown', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'ArrowLeft', 'ArrowRight', 'b', 'a'];
const WORD = 'hearth';

const sfx = (name) => { try { window.Chip?.sfx?.(name); } catch { /* no sound, no matter */ } };

let toastTimer = 0;
function toast(text) {
  const el = document.querySelector('.toast');
  if (!el) return;
  el.textContent = text;
  el.hidden = false;
  el.classList.remove('is-out');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    el.classList.add('is-out');
    toastTimer = setTimeout(() => { el.hidden = true; }, 400);
  }, 3600);
}

function typing(e) {
  const t = e.target;
  return t instanceof HTMLElement && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName));
}

export function setupEggs({ radio, openDesign, designs }) {
  // The console.
  console.log(
    '%c PIXOO %c design library \n%cPsst: the sun has a secret, the badge is a coin slot, and an old code still works. ↑ ↑ ↓ ↓ ← → ← → B A',
    'font: 900 20px monospace; color: #0d0221; background: linear-gradient(90deg,#2de2e6,#ff2bd6); padding: 4px 8px;',
    'font: 700 14px monospace; color: #ff2bd6;',
    'font: 12px monospace; color: #a592c9;',
  );

  // The code everyone knew.
  let pos = 0;
  let typed = '';
  document.addEventListener('keydown', (e) => {
    if (typing(e) || e.metaKey || e.ctrlKey || e.altKey) return;
    const key = e.key.length === 1 ? e.key.toLowerCase() : e.key;
    pos = key === CODE[pos] ? pos + 1 : (key === CODE[0] ? 1 : 0);
    if (pos === CODE.length) {
      pos = 0;
      const on = document.documentElement.classList.toggle('cheat');
      sfx(on ? 'oneup' : 'down');
      if (on) {
        const fresh = radio.unlock('bonus-stage');
        toast(fresh ? '★ CHEAT ACTIVATED · Bonus Stage unlocked on the radio' : '★ CHEAT ACTIVATED');
      } else {
        toast('Cheat off. Back to normal.');
      }
    }
    if (key.length === 1 && /[a-z]/.test(key)) {
      typed = (typed + key).slice(-WORD.length);
      if (typed === WORD) {
        typed = '';
        if (designs().some((d) => d.template === 'fireplace')) {
          sfx('start');
          openDesign('fireplace');
          radio.playDesign('fireplace');
          toast('🔥 The hearth heard you.');
        }
      }
    }
  });

  // The sun sets. The hero's text sits above the sun, so a click anywhere on
  // the hero counts when it lands inside the sun's disc and on nothing that
  // does something else.
  const sun = document.querySelector('.sun');
  const hero = document.querySelector('.hero');
  if (sun && hero) {
    let clicks = 0;
    let reset = 0;
    const onSun = (e) => {
      if (e.target.closest('a, button, input, select, textarea, label, .showcase, .bezel')) return false;
      const r = sun.getBoundingClientRect();
      const dx = e.clientX - (r.left + r.width / 2);
      const dy = e.clientY - (r.top + r.height / 2);
      return r.width > 0 && Math.hypot(dx, dy) <= r.width / 2;
    };
    hero.addEventListener('click', (e) => {
      if (!onSun(e)) return;
      clicks += 1;
      clearTimeout(reset);
      reset = setTimeout(() => { clicks = 0; }, 2500);
      if (clicks < 5) { sfx('blip'); return; }
      clicks = 0;
      const night = document.documentElement.classList.toggle('sunset');
      sfx(night ? 'down' : 'start');
      toast(night ? '🌙 Night shift. Five more clicks on the sun bring it back.' : '☀ Good morning.');
    });
  }

  // The coin slot.
  const badge = document.querySelector('.kicker');
  if (badge) {
    let credits = 0;
    badge.classList.add('coin-slot');
    badge.addEventListener('click', () => {
      credits += 1;
      sfx('coin');
      badge.dataset.credit = `CREDIT ${credits}`;
      badge.classList.remove('is-credit');
      void badge.offsetWidth;
      badge.classList.add('is-credit');
      if (credits >= 3) {
        credits = 0;
        const all = designs();
        const pick = all[Math.floor(Math.random() * all.length)];
        if (pick) {
          toast(`PLAYER 1 START · ${pick.title}`);
          sfx('start');
          openDesign(pick.template);
          radio.playDesign(pick.template);
        }
      }
    });
  }
}
