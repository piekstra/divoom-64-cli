"""Games I: Arcade Night and Games II: Quests: what their designs share, so each series reads
as one set.

Games I is an arcade after closing, then one picture for each arcade genre (a platformer, a
star shooter, a brick breaker, pinball, a maze, a fighter, a top-down racer, a claw machine, a
dance machine). Games II is games of quests and quiet work (a starting village, a dungeon, a
boss battle, a farm). Every game in them is our own. Two kinds of picture share this kit:

- A room or a machine (the arcade, the claw machine, pinball, the dance machine) is
  painted in materials (paint_kit.py), dark, and lit by what glows in it: a screen's
  light falls in the screen's own colour on the control panel under it and the carpet in
  front (spill(), pool(), shine()).
- A game picture is drawn in fixed colours straight from PAL: sprites written as strings
  (sprite(), at()), parallax stars (starfield()), a score line (hud()), small capital
  letters (text()). Crisp pixels, nothing blurred; draw better than a real 8-bit screen
  would, with two or three close tones of a colour and a lit edge (outlined(), rimmed()).

Pixels in hand are plain dicts {(x, y): '#rrggbb'}; a moving thing is a list of n of them,
for Version.anim(). merged() lays dicts over one another, clip() cuts them to a rectangle,
shifted() moves one, stamp() paints one into the still picture.

Layout every face keeps (the panel draws the time and date): the clock at y 6 and the
date at y 18, centred, so x 12-52, y 4-24 holds only the dark (a black game sky, a dark
ceiling) and nothing near it changes. Run the dark off the panel's edges: an edge round
the clock reads as a caption box. The art version paints that space too, and may carry the
score line there; on the face put hud() at the foot of the panel or leave it out.

Every design in both series:
- clock in white and date in arcade cyan (TEXT), on near-black;
- Games I: 16 frames (at most 20) at 120-200 ms; Games II: 48 frames at 200 ms, one small
  story a loop; every loop seamless;
- nothing blinking faster than 2 Hz (blink() refuses to), no flash of the whole panel;
- colours from PAL and NEON, words from text() and generic only (INSERT COIN, PLAYER 1,
  READY, 1UP, HIGH SCORE, GAME OVER, NEW RECORD).
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'landscape'))
from night_kit import NightBuilder, color_sprite, fit_palette, rgb, hexc, mix, contrast, lum  # noqa: E402,F401
from landkit import noise, DESIGNS  # noqa: E402,F401
import paint_kit  # noqa: E402
from paint_kit import (N, CALM, M, C, ramp_colour, stops_colour, Plane, glow, flicker, Version,  # noqa: E402,F401
                       finish, in_calm, near_calm, emit, spaced, register_ramps)

# Clock in white, date in arcade cyan: the same on every design in the series.
TEXT = ('#F6F8FF', '#38E4FF')

# The dark behind the clock: a game's black sky or an unlit ceiling, top to bottom.
DARK = [(0, '#05050C'), (26, '#0A0916'), (63, '#100C20')]
BACKGROUND = {"gradient": [DARK[0][1], DARK[-1][1]]}

# The series' colours, one letter each, for sprites written as strings.
PAL = {
    'k': '#05050C', 'K': '#16142C', 'S': '#383E5E', 's': '#7480A8', 'W': '#C2CCE8', 'w': '#FFFFFF',   # ink .. white
    'R': '#8A1230', 'r': '#F4324A', 'O': '#C8500E', 'o': '#FF9024', 'y': '#FFE23C', 'Y': '#FFF8B0',   # warm
    'd': '#0C5A34', 'g': '#1EB84C', 'G': '#86F44A', 't': '#0C7C8C', 'c': '#20D4FA', 'C': '#A4F6FF',   # green, cyan
    'n': '#1C2C78', 'b': '#2C64F0', 'P': '#4A1C90', 'p': '#9A4CF4', 'M': '#A8147C', 'm': '#FF3CB4',   # blue .. magenta
    'l': '#D8B0FF', 'f': '#FFCC9C', 'B': '#86481E', 'h': '#48240F',                                # lilac, skin, brown
}

# A neon tube: its hot core, the tube, its glow on what is behind it, and the dead glass.
NEON = {
    'magenta': ['#FFE0F8', '#FF46C0', '#C01C90', '#3A1232'],
    'cyan':    ['#E0FCFF', '#2CE0FF', '#0A94C4', '#0E2C3C'],
    'amber':   ['#FFF4D4', '#FFB22C', '#D07410', '#3A2410'],
    'green':   ['#EAFFE0', '#5CF45A', '#18A83C', '#10301A'],
    'violet':  ['#F0E4FF', '#A86CFF', '#6A2CD0', '#241640'],
    'red':     ['#FFE4E0', '#FF4A50', '#C81C34', '#380E18'],
}
# The colour each light adds to what it falls on, at full strength.
TINT = {'magenta': '#D01C98', 'cyan': '#0C8CC8', 'amber': '#C8680C', 'green': '#1C9C38', 'violet': '#6C30D0',
        'red': '#C01C2C', 'white': '#8890B0'}

# ---- ramps: shadow .. full light, 10 steps; a dark room's own light sits at about step 2

paint_kit.register_ramps({
    # a cabinet's laminate: black-navy, plum and rust, so three machines tell apart
    'cabinet':   ['#05050C', '#0A0A16', '#101022', '#181830', '#222340', '#2E3052', '#3E4268', '#525880', '#6C749C',
                  '#8C96BC'],
    'plum':      ['#08040E', '#10081A', '#1A0C28', '#261238', '#341A4A', '#44245E', '#583274', '#70448C', '#8C5CA8',
                  '#AC7CC4'],
    'rust':      ['#0A0508', '#14080C', '#200C10', '#301214', '#421A18', '#58241C', '#703222', '#8C442A', '#AA5C38',
                  '#C87C4C'],
    # the carpet: violet-black, and the swirls woven into it
    'carpet':    ['#07060E', '#0C0A18', '#120E24', '#1A1432', '#241C42', '#302654', '#403468', '#54467E', '#6C5C98',
                  '#8878B4'],
    'weave_pink': ['#1C0818', '#2C0C26', '#421238', '#5C1A4C', '#7A2464', '#9A307C', '#BC4296', '#DC5CB0', '#F480C8',
                   '#FFACDC'],
    'weave_teal': ['#06161E', '#08222E', '#0C3242', '#12465A', '#1A5E74', '#267A90', '#389AAC', '#54B8C6', '#7CD4DC',
                   '#ACECF0'],
    'weave_gold': ['#1A1008', '#2A1A0A', '#40280E', '#5A3812', '#784C18', '#986420', '#B8802E', '#D6A044', '#EEC066',
                   '#FFE094'],
    # metal, glass, vinyl, trim
    'trim':      ['#07080E', '#10121C', '#1A1E2C', '#282E40', '#3A4258', '#525C76', '#707C98', '#96A2BC', '#C0CAE0',
                  '#F0F6FF'],
    'crt':       ['#030308', '#06070E', '#0A0C16', '#101420', '#18202E', '#24303E', '#344452', '#4A5E6C', '#68808C',
                  '#90A8B0'],
    'vinyl':     ['#10040A', '#1E0610', '#300A18', '#460E22', '#60142C', '#7E1C38', '#A02846', '#C23C58', '#E05A72',
                  '#F88C9C'],
    'edging':    ['#140E06', '#241A08', '#3A2A0C', '#564010', '#785A16', '#9C781E', '#C09A2C', '#E0BC44', '#F8DC6C',
                  '#FFF4AC'],
})


def build(slug, paint, meta, n=16, speed_ms=150, text=TEXT, background=None, keep=()):
    """Paint the face and the art version with paint(version), then write and check both.
    keep: colours that must stay exact when the picture is fitted to its 240 colours
    (pass a game's sprite colours, e.g. colours_of(frames))."""
    return paint_kit.build(slug, paint, meta, text, background or BACKGROUND, n=n, speed_ms=speed_ms, keep=keep)


# ---- painting the still picture

def backdrop(v, stops=DARK, x0=0, x1=N - 1, y0=0, y1=N - 1):
    """Paint a gradient of (row, colour) stops into the backdrop (a black game sky, a dark wall)."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            v.back.put(x, y, C(stops_colour(stops, y)))


def put(v, x, y, p, plane=None):
    """Set pixel (x, y) of the scene (or of `plane`) to p, where the version leaves it free."""
    if v.free(x, y) and 0 <= x < N and 0 <= y < N:
        (plane or v.base).put(x, y, p)


def fill(v, x0, y0, x1, y1, p, plane=None):
    """Fill a rectangle (inclusive) with p, or with p(x, y)."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(v, x, y, p(x, y) if callable(p) else p, plane)


def art_rows(v, x0, y0, rows, legend, plane=None):
    """Paint a character grid at (x0, y0) in materials or colours: legend maps a character to
    M(...) or C(...); any other character leaves the pixel as it is."""
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                put(v, x0 + i, y0 + j, legend[ch], plane)


def stamp(v, px, plane=None):
    """Paint a dict of pixels {(x, y): colour} into the still picture."""
    for (x, y), c in px.items():
        put(v, x, y, C(c), plane)


def under(v, x, y, k=0):
    """The colour of the still picture at (x, y) in frame k (black where nothing is painted)."""
    p = v.base.get(x, y) or v.back.get(x, y)
    return v.colour(p, x, y, k) if p else '#000000'


# ---- pixel sprites

def sprite(rows, pal=None):
    """A sprite from strings, a character a pixel: PAL's letters (or pal's, which add to and
    override them); '.' and ' ' are clear. Returns {(x, y): colour} from (0, 0)."""
    legend = dict(PAL, **(pal or {}))
    return {(i, j): legend[ch] for j, row in enumerate(rows) for i, ch in enumerate(row) if ch not in '. '}


def at(px, x, y, flip=False):
    """A sprite moved to (x, y); flip: mirrored left to right."""
    w = max((i for i, _ in px), default=0)
    return {(x + (w - i if flip else i), y + j): c for (i, j), c in px.items()}


def shifted(px, dx, dy):
    """Pixels moved by (dx, dy)."""
    return {(x + dx, y + dy): c for (x, y), c in px.items()}


def merged(*layers):
    """Dicts of pixels laid over one another, the last on top."""
    out = {}
    for px in layers:
        out.update(px)
    return out


def clip(px, x0, y0, x1, y1):
    """The pixels inside a rectangle (inclusive)."""
    return {(x, y): c for (x, y), c in px.items() if x0 <= x <= x1 and y0 <= y <= y1}


def outlined(px, colour, diagonal=False):
    """A sprite with a one-pixel edge round it, to lift it off a busy background."""
    near = [(1, 0), (-1, 0), (0, 1), (0, -1)] + ([(1, 1), (1, -1), (-1, 1), (-1, -1)] if diagonal else [])
    edge = {(x + dx, y + dy): colour for (x, y) in px for dx, dy in near}
    return {**edge, **px}


def rimmed(px, colour, side=(0, -1), amount=0.7):
    """A sprite with its edge facing `side` ((0, -1): the top) lit: those pixels mixed toward colour."""
    return {(x, y): mix(c, colour, amount) if (x + side[0], y + side[1]) not in px else c
            for (x, y), c in px.items()}


def recoloured(px, change):
    """A sprite with colours swapped: change maps a colour (or a PAL letter) to another."""
    to = {PAL.get(a, a): PAL.get(b, b) for a, b in change.items()}
    return {p: to.get(c, c) for p, c in px.items()}


def colours_of(*frame_lists):
    """Every colour used in lists of frames, for build(keep=...)."""
    return {c for frames in frame_lists for f in frames for c in f.values()}


# ---- letters and the score line

# Capitals and digits five rows tall and 3 px wide; M, N and W are wider and I narrower, to read.
FONT = {
    'A': ['.#.', '#.#', '###', '#.#', '#.#'], 'B': ['##.', '#.#', '##.', '#.#', '##.'],
    'C': ['###', '#..', '#..', '#..', '###'], 'D': ['##.', '#.#', '#.#', '#.#', '##.'],
    'E': ['###', '#..', '##.', '#..', '###'], 'F': ['###', '#..', '##.', '#..', '#..'],
    'G': ['###', '#..', '#.#', '#.#', '###'], 'H': ['#.#', '#.#', '###', '#.#', '#.#'],
    'I': ['#', '#', '#', '#', '#'],           'J': ['..#', '..#', '..#', '#.#', '###'],
    'K': ['#.#', '#.#', '##.', '#.#', '#.#'], 'L': ['#..', '#..', '#..', '#..', '###'],
    'M': ['#...#', '##.##', '#.#.#', '#...#', '#...#'], 'N': ['#..#', '##.#', '#.##', '#..#', '#..#'],
    'O': ['###', '#.#', '#.#', '#.#', '###'], 'P': ['###', '#.#', '###', '#..', '#..'],
    'Q': ['###', '#.#', '#.#', '###', '..#'], 'R': ['##.', '#.#', '##.', '#.#', '#.#'],
    'S': ['###', '#..', '###', '..#', '###'], 'T': ['###', '.#.', '.#.', '.#.', '.#.'],
    'U': ['#.#', '#.#', '#.#', '#.#', '###'], 'V': ['#.#', '#.#', '#.#', '#.#', '.#.'],
    'W': ['#...#', '#...#', '#.#.#', '##.##', '#...#'], 'X': ['#.#', '#.#', '.#.', '#.#', '#.#'],
    'Y': ['#.#', '#.#', '.#.', '.#.', '.#.'], 'Z': ['###', '..#', '.#.', '#..', '###'],
    '0': ['###', '#.#', '#.#', '#.#', '###'], '1': ['.#.', '##.', '.#.', '.#.', '###'],
    '2': ['###', '..#', '###', '#..', '###'], '3': ['###', '..#', '.##', '..#', '###'],
    '4': ['#.#', '#.#', '###', '..#', '..#'], '5': ['###', '#..', '###', '..#', '###'],
    '6': ['###', '#..', '###', '#.#', '###'], '7': ['###', '..#', '.#.', '.#.', '.#.'],
    '8': ['###', '#.#', '###', '#.#', '###'], '9': ['###', '#.#', '###', '..#', '###'],
    ' ': ['..', '..', '..', '..', '..'],      '!': ['#', '#', '#', '.', '#'],
    '-': ['...', '...', '###', '...', '...'], ':': ['.', '#', '.', '#', '.'],
    '+': ['...', '.#.', '###', '.#.', '...'], '.': ['.', '.', '.', '.', '#'],
    '>': ['#..', '##.', '###', '##.', '#..'], '<': ['..#', '.##', '###', '.##', '..#'],
    '^': ['.....', '..#..', '.###.', '#####', '.....'], '_': ['.....', '.....', '#####', '.###.', '..#..'],
}


def text_width(s, gap=1):
    """How many pixels wide text(s) is."""
    return sum(len(FONT[ch][0]) for ch in s.upper()) + gap * (len(s) - 1)


def text(s, x, y, colour, shadow=None, gap=1, centre=False):
    """Words in capitals five rows tall from (x, y), or centred on column x: {(x, y): colour}. colour: one
    colour, or a list of five (a row each, for a metal gradient). shadow: a colour a pixel
    below and right. Also '>' '<' '^' '_' : arrows right, left, up and down."""
    if centre:
        x = int(round(x - text_width(s, gap) / 2 + 0.01))
    ink, cx = {}, x
    for ch in s.upper():
        rows = FONT[ch]
        for j, row in enumerate(rows):
            for i, c in enumerate(row):
                if c == '#':
                    ink[(cx + i, y + j)] = colour if isinstance(colour, str) else colour[j]
        cx += len(rows[0]) + gap
    if shadow:
        return {**{(a + 1, b + 1): shadow for (a, b) in ink}, **ink}
    return ink


HEART = ['.r.r.', 'rwrrr', '.rrr.', '..r..']


def hud(score, lives=3, y=1, x0=1, x1=N - 2, label='1UP', digits=5, colours=('r', 'w'), life=None):
    """A game's score line: `label` and the score at the left (the score in `digits` digits),
    and `lives` little icons at the right (life: a sprite up to 5 px tall; hearts by
    default). Five rows tall from row y. Returns {(x, y): colour}: stamp() it, or give it
    to Version.anim() when the score counts up. At the top of the panel it is for the art
    version; on the face use the foot of the panel."""
    out = {}
    x = x0
    if label:
        out.update(text(label, x, y, PAL[colours[0]]))
        x += text_width(label) + 2
    out.update(text(str(score).rjust(digits, '0'), x, y, PAL[colours[1]]))
    icon = sprite(life or HEART)
    w = max(i for i, _ in icon) + 1
    h = max(j for _, j in icon) + 1
    for i in range(lives):
        out.update(at(icon, x1 - w + 1 - i * (w + 1), y + (5 - h) // 2))
    return out


# ---- time

def blink(n, on, off, start=0, speed_ms=150):
    """True for `on` frames, False for `off`, from frame `start`, round the loop: n booleans.
    on + off must divide n (so the loop is seamless) and take half a second or more."""
    assert n % (on + off) == 0, f'{on}+{off} frames does not divide {n}'
    assert (on + off) * speed_ms >= 500, 'blinks faster than 2 Hz'
    return [(k - start) % (on + off) < on for k in range(n)]


def screen_levels(n, seed=1, depth=0.22):
    """An old screen's brightness per frame: a slow breath with a quicker uneven flutter, 1 at
    brightest and 1 - depth at dimmest, in five even steps (so it costs few colours); loops."""
    out = []
    for k in range(n):
        u = k / n
        slow = 0.28 * math.sin(2 * math.pi * (u + seed * 0.31))
        w = 0.5 + slow + 0.22 * math.sin(2 * math.pi * (4 * u + seed * 0.57))
        out.append(1 - depth * round(4 * (1 - max(0.0, min(1.0, w)))) / 4)
    return out


# ---- a screen's light on the room

def spill(x0, y0, x1, y1, reach=14, spread=0.45, rim=3):
    """The light falling from a lit rectangle (a screen): {(x, y): 0..1}. Below its foot it is
    strongest, spreading `spread` px a row either side and fading to nothing `reach` rows
    down; above and beside it, a `rim` px halo. For shine()."""
    out = {}
    for y in range(N):
        for x in range(N):
            if x0 <= x <= x1 and y0 <= y <= y1:
                continue
            dy = y - y1
            s = 0.0
            if 0 < dy <= reach:
                dx = max(0.0, x0 - spread * dy - x, x - (x1 + spread * dy))
                s = (1 - (dy - 1) / reach) ** 1.3 * max(0.0, 1 - dx / (1.5 + 0.35 * dy))
            d = math.hypot(max(0, x0 - x, x - x1), max(0, y0 - y, y - y1))
            if d <= rim:
                s = max(s, 0.6 * (1 - (d - 1) / rim) ** 1.2)
            if s > 0.02:
                out[(x, y)] = min(1.0, s)
    return out


def pool(cx, cy, rx, ry, core=0.25):
    """A pool of light on the floor: {(x, y): 0..1} in an ellipse, full within `core` of its
    radius and fading to its edge. For shine()."""
    out = {}
    for y in range(N):
        for x in range(N):
            d = math.hypot((x - cx) / rx, (y - cy) / ry)
            if d < 1:
                s = min(1.0, (1 - d) / (1 - core))
                out[(x, y)] = s ** 1.2
    return out


def shine(v, cover, colour, levels=None, steps=3.0, tint=0.6, only=None):
    """Light the materials under `cover` ({(x, y): 0..1}: a spill(), a pool(), or your own): up to
    `steps` ramp steps, and `tint` of the colour (a NEON name, or '#rrggbb') added on top, times
    levels[k] (screen_levels()). only: the pixels it may reach, or {pixel: share}. On the
    face it stays out of the clock's space. Fixed colours (C) are not lit."""
    hue = TINT.get(colour, colour)

    def share(x, y, k):
        if not v.art and near_calm(x, y):
            return 0.0
        s = cover.get((x, y), 0.0)
        if s and only is not None:
            s *= only.get((x, y), 0.0) if isinstance(only, dict) else float((x, y) in only)
        return s * (levels[k] if levels else 1.0)
    v.lights.append(lambda x, y, k: steps * share(x, y, k))
    v.tints.append((lambda x, y, k: tint * share(x, y, k), hue))


def wall_glow(v, x0, y0, x1, y1, colour, reach=8, strength=0.3):
    """The still glow a lit sign (the rectangle x0..x1, y0..y1) throws on the dark wall behind it:
    mixed into the backdrop, fading to nothing `reach` px off. On the face it stops short of
    the date."""
    for y in range(y0 - reach, y1 + reach + 1):
        for x in range(x0 - reach, x1 + reach + 1):
            d = math.hypot(max(0, x0 - x, x - x1), max(0, y0 - y, y - y1))
            if d > reach or not (0 <= x < N and 0 <= y < N) or (not v.art and 14 < x < 50 and y < 24):
                continue
            p = v.back.get(x, y)
            if p and p[0] == 'c':
                v.back.put(x, y, C(mix(p[1], colour, strength * (1 - d / (reach + 1)) ** 1.6)))


# ---- screens, neon and bulbs

def crt(frames, x0, y0, w, h, scan=0.16, roll=0.16, hidden=()):
    """What a screen shows, as n frames on the panel: frames of {(i, j): colour} from the screen's
    own top left, clipped to w x h and moved to (x0, y0). Every second row is `scan` darker
    (a tube's scanlines), and a faint brighter band two rows deep rolls down it once a loop.
    hidden: panel pixels something stands in front of (a joystick, a cat). An `anim` layer."""
    n = len(frames)
    out = []
    for k, f in enumerate(frames):
        band = int(k * (h + 6) / n) - 2
        d = {}
        for (i, j), c in f.items():
            if not (0 <= i < w and 0 <= j < h) or (x0 + i, y0 + j) in hidden:
                continue
            if j % 2 and scan:
                c = mix(c, '#000000', scan)
            if roll and band <= j <= band + 1:
                c = mix(c, '#FFFFFF', roll)
            d[(x0 + i, y0 + j)] = c
        out.append(d)
    return out


def neon(v, n, tubes, colour, levels=None, halo=0.5, hot=()):
    """A neon tube shape on the wall: `tubes` its pixels, lit in NEON[colour], with a one-pixel
    glow mixed `halo` strong into what is behind it; hot: pixels drawn white-hot. levels: its
    strength each frame (None: steady; below 0.3 it is off, the dead glass). Returns n
    frames for a `light` layer. On the face keep tubes out of x 11-53, y 3-25."""
    core, tube, glow_, dead = NEON[colour]
    tubes = set(tubes)
    near = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    ring = {(x + dx, y + dy) for (x, y) in tubes for dx, dy in near} - tubes
    ring = {(x, y) for (x, y) in ring if v.free(x, y) and 0 <= x < N and 0 <= y < N}
    out = []
    for k in range(n):
        lv = levels[k] if levels else 1.0
        f = {}
        for (x, y) in ring:
            if lv >= 0.3:
                f[(x, y)] = mix(under(v, x, y, 0), glow_, halo * lv)
        for p in tubes:
            f[p] = dead if lv < 0.3 else core if p in hot else mix(glow_, tube, lv)
        out.append(f)
    return out


def bulbs(v, n, points, colours=('m', 'c', 'y'), hold=5, lit=1, of=2, seed=None, dim=0.4, halo=0.3):
    """A string of little lamps: colours (PAL letters) in turn along `points`. Chasing: every `of`th
    lamp is bright, `lit` of them together, moving along one every `hold` frames (hold * of
    must divide n). seed: no chase; each breathes at its own time. dim: how bright an unlit
    lamp is; halo: how strong the glow round a lit one. Returns n frames for a `light` layer."""
    out = [dict() for _ in range(n)]
    rnd = random.Random(seed)
    if seed is None:
        assert n % (hold * of) == 0, f'a chase of {hold} x {of} frames does not divide {n}'
    for i, (x, y) in enumerate(points):
        c = PAL[colours[i % len(colours)]]
        ph = rnd.random()
        for k in range(n):
            if seed is None:
                s = 1.0 if (i - k // hold) % of < lit else dim
            else:
                w = 0.5 + 0.5 * math.cos(2 * math.pi * (k / n + ph))
                s = 1.0 if w > 0.66 else (1 + dim) / 2 if w > 0.33 else dim
            out[k][(x, y)] = mix('#000000', c, s)
            for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if halo and s > dim and v.free(*p) and p not in points and 0 <= p[0] < N and 0 <= p[1] < N:
                    out[k][p] = mix(under(v, *p), c, halo * s)
    return out


# ---- things games are full of

def starfield(n, area, counts=(10, 6, 3), speeds=(1, 2, 3), seed=5, across=False, v=None,
              colours=('#3A3F6A', '#8A94C8', '#FFFFFF')):
    """Parallax stars streaming down `area` (x0, y0, x1, y1 inclusive), or leftward with
    across: far, middle and near layers of counts[i] stars at about speeds[i] px a frame.
    Each layer's lap is rounded so the loop is seamless. Pass v on a face to keep them
    clear of the clock. Returns n frames of {(x, y): colour}."""
    rnd = random.Random(seed)
    x0, y0, x1, y1 = area
    span = (x1 - x0 + 1) if across else (y1 - y0 + 1)
    wide = (y1 - y0 + 1) if across else (x1 - x0 + 1)
    out = [dict() for _ in range(n)]
    for count, speed, c in zip(counts, speeds, colours):
        laps = max(1, round(speed * n / span))
        for i in range(count):
            a, ph = rnd.randrange(wide), rnd.randrange(span)
            for k in range(n):
                s = int(ph + k * laps * span / n) % span
                p = (x1 - s, y0 + a) if across else (x0 + a, y0 + s)
                if v is not None and not v.art and near_calm(*p):
                    continue
                out[k][p] = c
    return out


def scroll(n, px, width, speed, area=None):
    """A strip of scenery `width` px long (its pixels px) scrolling left `speed` px a frame and
    coming round again: speed * n must be a multiple of width, so the loop is seamless.
    area (x0, y0, x1, y1): the part of the panel it shows in."""
    assert speed * n % width == 0, f'{speed} px x {n} frames is not a whole number of {width} px strips'
    x0, y0, x1, y1 = area or (0, 0, N - 1, N - 1)
    out = []
    for k in range(n):
        f = {}
        for (x, y), c in px.items():
            for xx in range((x - speed * k) % width, N, width):
                f[(xx, y)] = c
        out.append(clip(f, x0, y0, x1, y1))
    return out


def burst(n, x, y, start, size=5, colours=('w', 'y', 'o', 'r'), rays=8, seed=0):
    """A small explosion at (x, y) from frame `start`: a white core, then sparks flying out
    `size` px as they cool through colours (PAL letters), gone after len(colours) frames."""
    out = [dict() for _ in range(n)]
    for i, ch in enumerate(colours):
        f = out[(start + i) % n]
        r = size * i / max(1, len(colours) - 1)
        for j in range(rays):
            a = 2 * math.pi * (j + 0.5 * (seed % 2)) / rays
            f[(int(round(x + r * math.cos(a))), int(round(y + r * math.sin(a))))] = PAL[ch]
        if i == 0:
            f.update({(x + dx, y + dy): PAL['w'] for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))})
    return out


def glint(n, x, y, start, colour='#FFFFFF', dim='#FFE890'):
    """A four-point sparkle at (x, y) over four frames from `start`, once a loop: a dot, a cross,
    a wider cross, a dot."""
    out = [dict() for _ in range(n)]
    for i, r in enumerate((0, 1, 2, 1)):
        f = out[(start + i) % n]
        f[(x, y)] = colour
        for d in range(1, r + 1):
            for dx, dy in ((d, 0), (-d, 0), (0, d), (0, -d)):
                f[(x + dx, y + dy)] = colour if d < r else dim
    return out
