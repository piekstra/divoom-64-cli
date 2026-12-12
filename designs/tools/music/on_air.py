"""on-air: On Air, Music I: Late Night Radio's late-night radio show.

A radio studio after midnight, seen from the host's chair, looking out through its big
window over a sleeping city. In the top-left corner a red ON AIR light box glows on the side
wall of acoustic foam (our own plain lettering, ON over AIR, white on red), its light warming
the foam under it. A broadcast microphone of no make stands in front of the
window on a sprung arm: a fat chrome cylinder with a mesh grille, a bright band and a dark
body, the ON AIR light faint on its near edge and the night's glow on its far one, held in a
yoke at the end of the arm, whose riser stands against the foam and whose upper arm reaches
down across the window's post to it. The mixing desk runs along the front: a meter bridge of
LED ladders in pairs and two warm-lit VU meters in the master section, a row of knobs, a row
of small faders with cream caps and two red masters, and a padded rest along its edge. On
the desk at the left a mustard mug of coffee steams.

Beyond the glass the city is asleep: dark buildings in two rows, a few windows still warm
(one cool with a television), a tower with a single light high up, the night's violet glow
low over the rooftops, and on a hill at the right a lattice radio mast with a red light at
its tip. A crescent moon and a few stars sit in the top-right corner. On the face the sky
through the window is the series' calm dark behind the clock, running off the top and right
edges.

The loop is one bar of the tune (20 frames of 143 ms, 2.86 s at 84 bpm, a beat every five
frames). Two rings a loop leave the mast's tip and spread out either side of it as soft red
arcs, fading as they go (on the face they stay below row 28 except right of x 54); the
mast's light breathes with them, brightest as each leaves it. The LED meters bob on every
beat, alternate pairs taking turns to jump up and fall back smoothly over two beats, and
the VU needles sway; the tower's high window goes dark (frames 8-9) and comes on again
slowly (frames 17-19); a wisp of steam climbs from the mug. The ON AIR light breathes
slowly, once a loop: its glass and letters brighten and dim smoothly, the glass to
ON_AIR_LOW of full and the letters to a dimmer pink, never near off, and its light on the
foam breathes with it (brightest at frame 0, dimmest at frame 10). No pixel changes faster than twice a second, none goes on, off and on again in under half a
second, and nothing changes beside the clock.

The art version fills the sky: stars twinkling slowly, two long thin clouds lit from above
by the moon, and the rings rising higher, out to 24 px from the mast.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import music_kit as mk  # noqa: E402
from music_kit import M, C, N, mix, smoothstep  # noqa: E402

SLUG = 'on-air'
FRAMES = 20
SPEED = 143          # 20 frames of 143 ms: 2.86 s, one bar of the tune at 84 bpm (a beat is 5 frames)
BEAT = 5
META = {"title": "On Air", "category": "creative",
        "description": "A late-night radio studio: a microphone on its arm, a mixing desk with glowing meters "
                       "and a red ON AIR light, over a sleeping city where a radio mast sends out its signal. "
                       "#radio #latenight #pixelart"}

mk.register_ramps({
    # acoustic foam on the studio's side wall: a dark charcoal plum
    'air_foam':    ['#060509', '#0B090F', '#110E16', '#18131E', '#201927', '#2A2132', '#352A3E', '#42344C',
                    '#52405C', '#644E6E', '#785E80'],
    # the mixing desk's housing: a dark blue-grey
    'air_console': ['#06070B', '#0B0D13', '#11141C', '#181C26', '#202532', '#2A3040', '#363D50', '#454E64',
                    '#576079', '#6C7690', '#8590AA'],
    # a mustard glazed mug
    'air_mug':     ['#140E06', '#22180A', '#32230E', '#443012', '#583E16', '#6E4E1C', '#866024', '#9E742E',
                    '#B68A3A', '#CCA04A', '#E0B85E'],
})

# ---- the layout

WALL_X1 = 8                  # the foam wall: x 0-8
POST = (9, 10)               # the window's left post
SILL = 47                    # the window's sill rows SILL, SILL + 1
DESK = 49                    # the desk's top from this row down
CONSOLE_X0 = 13              # the mixing desk: x 13-63
BRIDGE = (49, 54)            # its meter bridge: top row (lit lip), bottom row
PANEL = (55, 61)             # its sloping panel; the padded rest is the two rows under it


def put(v, x, y, p):
    mk.put(v, x, y, p)


def grid(x0, y0, rows):
    out = {}
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch not in '. ':
                out[(x0 + i, y0 + j)] = ch
    return out


def paint_grid(v, px, legend):
    for (x, y), ch in px.items():
        if ch in legend:
            put(v, x, y, legend[ch])


def line(a, b):
    (x0, y0), (x1, y1) = a, b
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    return [(int(round(x0 + (x1 - x0) * i / n)), int(round(y0 + (y1 - y0) * i / n))) for i in range(n + 1)]


# ---- beyond the glass: the night sky, the sleeping city, the hill and its mast

SKY = mk.SKY_NIGHT
FACE_STARS = [(56, 15), (61, 19), (58, 23), (62, 2)]
ART_STARS = [(14, 3), (22, 8), (30, 2), (37, 11), (45, 5), (51, 14), (18, 16), (27, 20), (40, 19), (47, 23),
             (33, 25), (13, 22), (24, 13)]
MOON = (58.5, 7.5, 3.6)      # its centre and radius: a crescent lit from the right

# buildings: (x0, x1, top row): the far row hazy, the near row dark with its windows
FAR = [(11, 16, 32), (19, 25, 29), (29, 33, 33), (35, 39, 31), (41, 44, 36)]
NEAR = [(11, 17, 36), (18, 22, 33), (23, 27, 38), (28, 31, 30), (32, 37, 40), (38, 41, 37), (42, 45, 42)]
HILL = [(36, 47), (44, 44), (50, 42), (56, 42), (64, 44)]
MAST = (50, 30, 42)          # its x, tip row, foot row
LIT = ['#FFC870', '#F0A850', '#D88A40']
DOUSED = (29, 33)            # the window that goes dark: high in the tower, its only light
# lit windows in the near buildings, by building (x0) and (column, floor) from its top-left
WINDOWS = {11: [(0, 0), (0, 2)], 23: [(0, 0), (1, 1)], 28: [(1, 3)], 32: [(0, 0), (1, 0)], 38: [(0, 0)],
           42: [(0, 0)]}
TV = (40, 45)                # a window lit cool by a television
UNLIT = '#17122C'


def hill_y(x):
    for (x0, y0), (x1, y1) in zip(HILL, HILL[1:]):
        if x0 <= x <= x1:
            t = (x - x0) / (x1 - x0)
            return y0 + (y1 - y0) * smoothstep(t)
    return None


def moon(v):
    """A thin crescent in the top-right corner, lit from the right."""
    cx, cy, r = MOON
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            d = math.hypot(x - cx, y - cy)
            if d <= r and math.hypot(x - cx + 1.6, y - cy + 0.9) > r - 0.5:
                v.back.put(x, y, C(mix('#F6E8C8', '#C8B08C', max(0, (cx + r - x)) / (2 * r))))
    mk.halo(v, cx, cy, 8, '#4A3A6A', strength=0.4)


def city(v):
    """The hill with the mast behind the city, the far buildings hazy, the near ones dark with
    their windows, most of them dark and a few still warm, and the glow the city puts on the
    sky low down."""
    for y in range(28, SILL):
        g = 0.45 * smoothstep((y - 28) / (SILL - 28))
        for x in range(POST[1] + 1, N):
            p = v.back.get(x, y)
            if p:
                v.back.put(x, y, C(mix(p[1], '#4E2C5E', g)))
    for x in range(36, N):
        t = hill_y(x)
        top = int(math.ceil(t))
        for y in range(top, SILL):
            put(v, x, y, C(mix('#1A1236', '#100A20', smoothstep((y - t) / 5))))
        put(v, x, top, C('#33285A'))
    for (x0, x1, top) in FAR:
        for x in range(x0, x1 + 1):
            for y in range(top, SILL):
                put(v, x, y, C('#1A1336'))
            put(v, x, top, C('#2C2252'))
    rnd = random.Random(3)
    for (x0, x1, top) in FAR:
        for y in range(top + 2, SILL - 2, 2):
            for x in range(x0 + 1, x1, 2):
                if rnd.random() < 0.3:
                    put(v, x, y, C('#9A7058' if rnd.random() < 0.5 else '#7A5A50'))
    for (x0, x1, top) in NEAR:
        for x in range(x0, x1 + 1):
            for y in range(top, SILL):
                put(v, x, y, C('#0D0919' if x > x0 else '#171128'))
            put(v, x, top, C('#251C42'))
        lit = WINDOWS.get(x0, [])
        for j, y in enumerate(range(top + 3, SILL - 1, 3)):
            for i, x in enumerate(range(x0 + 1, x1, 2)):
                if (i, j) in lit:
                    put(v, x, y, C(LIT[(i + 2 * j + x0) % 3]))
                else:
                    put(v, x, y, C(UNLIT))
    put(v, *DOUSED, C(LIT[0]))
    put(v, *TV, C('#8AA8D8'))


def mast(v):
    """A lattice mast on the hill's crest: two legs closing to the top, braced across, with a
    cross-arm near the top; lit along its right side by the city's glow."""
    x, tip, foot = MAST
    for y in range(tip + 1, foot + 1):
        w = (y - tip) / (foot - tip) * 2.0
        lo, hi = int(round(x - w)), int(round(x + w))
        for xx in range(lo, hi + 1):
            leg = xx in (lo, hi)
            brace = (y + xx) % 3 == 0
            if leg or brace or hi - lo < 2:
                put(v, xx, y, C('#4A3C74' if (leg and xx == hi and xx != lo) else '#0A0716'))
    for dx in (-2, -1, 1, 2):
        put(v, x + dx, tip + 3, C('#3A2E62'))


# ---- the studio: the foam wall, the window's frame, the desk

FOAM = ["Lmm", "mmd", "mdd"]          # a pyramid of foam: lit at its top-left, shadowed bottom-right
FOAM_STEP = {'L': 3.6, 'm': 2.6, 'd': 1.8}


def wall(v):
    """Acoustic foam on the side wall: rows of small pyramids."""
    for y in range(0, DESK):
        for x in range(0, WALL_X1 + 1):
            ch = FOAM[y % 3][x % 3]
            put(v, x, y, M('air_foam', FOAM_STEP[ch], 0.6))


def frame(v):
    """The window's left post and its sill."""
    for y in range(0, SILL + 2):
        put(v, POST[0], y, M('air_console', 4.0, 0.9))
        put(v, POST[1], y, M('air_console', 1.6, 0.6))
    for x in range(POST[0], N):
        put(v, x, SILL, M('air_console', 4.6, 1.0))
        put(v, x, SILL + 1, M('air_console', 2.0, 0.6))


def desk(v):
    """The desk's walnut top under the mixing desk and the mug, its back edge catching the light."""
    for y in range(DESK, N):
        for x in range(N):
            put(v, x, y, M('wood', 4.4 if y == DESK else 2.8 - 0.08 * (y - DESK), 0.8))


# ---- the ON AIR light box, top-left

LETTERS = {
    'O': ["###", "#.#", "#.#", "#.#", "###"],
    'N': ["#..#", "##.#", "#.##", "#..#", "#..#"],
    'A': [".#.", "#.#", "###", "#.#", "#.#"],
    'I': ["#", "#", "#", "#", "#"],
    'R': ["##.", "#.#", "##.", "#.#", "#.#"],
}
SIGN = (0, 3, 10, 17)        # the box: x0, y0, x1, y1
ON_AIR_LOW = 0.62            # the red glass's brightness at the bottom of its breath, of full
LETTERS_LOW = '#D8A09C'      # the white letters at the bottom of its breath: dimmer, and pinker
ON_AIR_LIGHT_LOW = 0.6       # its light on the foam at the bottom of its breath, of full


def breath(k):
    """The ON AIR light's breath at frame k: 1 at its brightest (frame 0), 0 at its dimmest
    (frame 10), a smooth cosine once a loop (0.35 Hz), so no pixel of it ever blinks."""
    return 0.5 + 0.5 * math.cos(2 * math.pi * k / FRAMES)


def dimmed(c, f):
    """Colour c with its light scaled by f."""
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    return '#%02X%02X%02X' % tuple(int(round(ch * f)) for ch in (r, g, b))


def word(text, x0, y0):
    """The pixels of a word in LETTERS, its top-left at (x0, y0), a column between letters."""
    px = set()
    x = x0
    for ch in text:
        g = LETTERS[ch]
        for j, row in enumerate(g):
            for i, c in enumerate(row):
                if c == '#':
                    px.add((x + i, y0 + j))
        x += len(g[0]) + 1
    return px


def sign(v):
    """The ON AIR light box: a dark frame, red glass brightest across its middle, the words in
    white; it breathes slowly and lights the foam round it, the light breathing with it.
    Returns its glass and letters each frame, for a `light` layer."""
    x0, y0, x1, y1 = SIGN
    letters = word('ON', 1, y0 + 2) | word('AIR', 1, y0 + 8)
    lit = {}
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if y in (y0, y1) or x in (x0, x1):
                put(v, x, y, M('air_console', 2.6, 0.7))
            elif (x, y) in letters:
                lit[(x, y)] = ('#FFE8E0', LETTERS_LOW)
            else:
                c = mix('#C4142A', '#E02838', 1 - abs(y - (y0 + y1) / 2) / 7)
                lit[(x, y)] = (c, dimmed(c, ON_AIR_LOW))
    for (x, y), (c, _) in lit.items():
        put(v, x, y, C(c))
    for x in range(x0 + 1, x1):
        put(v, x, y1 + 1, M('air_foam', 0.6, 0.2))       # its shadow on the foam
    mk.light(v, 5, 12, 18, 2.2, tint='red', tint_share=0.35,
             levels=[ON_AIR_LIGHT_LOW + (1 - ON_AIR_LIGHT_LOW) * breath(k) for k in range(FRAMES)])
    return [{p: mix(low, full, breath(k)) for p, (full, low) in lit.items()} for k in range(FRAMES)]


# ---- the microphone on its arm

MIC_X, MIC_TOP, MIC_W = 15, 28, 8          # its left column, top row, width
GRILLE_TO, BAND, BODY_TO = 36, 37, 46      # the grille's last row, the band, the body's last row
YOKE = 40                                  # the row the yoke holds it at


def cyl(u):
    """How a cylinder lit from the front-left takes the light across it, u 0 (left) .. 1."""
    return max(0.0, math.cos((u - 0.35) * 2.4))


def mic(v):
    """A broadcast microphone, a fat cylinder: a rounded mesh grille, a bright band, a dark
    body tapering to its connector, in a yoke with a knob either side."""
    for y in range(MIC_TOP, BODY_TO + 2):
        for i in range(MIC_W):
            x = MIC_X + i
            u = (i + 0.5) / MIC_W
            s = cyl(u)
            if y == MIC_TOP and i in (0, 1, MIC_W - 2, MIC_W - 1):
                continue
            if y == MIC_TOP + 1 and i in (0, MIC_W - 1):
                continue
            if y >= BODY_TO and i in (0, MIC_W - 1):
                continue
            if y == BODY_TO + 1 and i not in (3, 4):
                continue
            if y <= GRILLE_TO:
                mesh = -0.7 if (x + y) % 2 else 0.0
                p = M('chrome', 3.2 + 4.0 * s + mesh, 0.8)
                if i == 0:
                    p = C('#8A6A86')                      # the ON AIR light on its near edge
                elif i == MIC_W - 1:
                    p = M('glass', 6.0, 0.8)              # the night's glow round its far edge
            elif y == BAND:
                p = M('chrome', 4.6 + 4.4 * s, 1.0)
            else:
                p = M('vinyl', 2.2 + 3.6 * s, 0.7)
                if i == 0:
                    p = C('#4A2E3E')
                elif i == MIC_W - 1:
                    p = M('glass', 3.6, 0.6)
            put(v, x, y, p)
    # the yoke: a bar either side and a knob where the arm meets it
    for y in range(YOKE - 2, YOKE + 3):
        put(v, MIC_X - 1, y, M('chrome', 3.6, 0.8))
        put(v, MIC_X + MIC_W, y, M('chrome', 2.6, 0.6))
    put(v, MIC_X - 1, YOKE, M('chrome', 7.0, 1.0))
    put(v, MIC_X + MIC_W, YOKE, M('chrome', 5.0, 1.0))
    for i in range(-1, MIC_W + 1):
        put(v, MIC_X + i, YOKE + 3, M('chrome', 3.0, 0.7))


ARM = [(2, 48), (2, 22), (14, YOKE)]     # the clamp's riser top, the elbow, the yoke's knob


def rod(v, a, b, lit, shade, steep):
    """A rod of the arm from a to b: its lit edge and its shadowed edge beside it."""
    for (x, y) in line(a, b):
        put(v, x, y, M('chrome', lit, 1.0))
        if steep:
            put(v, x + 1, y, M('chrome', shade, 0.7))
        else:
            put(v, x, y + 1, M('chrome', shade, 0.7))


def arm(v):
    """A broadcast arm: a clamp on the desk's edge, the lower arm rising to the elbow by the
    wall, the upper arm reaching down to the microphone's yoke, a knob at each joint."""
    (ax, ay), (ex, ey), (mx, my) = ARM
    rod(v, (ax, ay), (ex, ey), 6.6, 3.4, True)
    rod(v, (ex, ey), (mx, my), 6.0, 3.2, False)
    for (dx, dy, st) in ((0, -1, 6.4), (-1, 0, 5.0), (0, 0, 7.6), (1, 0, 4.0), (0, 1, 3.2)):
        put(v, ex + dx, ey + dy, M('chrome', st, 1.0))
    for y in range(ay, DESK + 2):
        put(v, ax, y, M('chrome', 4.6, 0.9))
        put(v, ax + 1, y, M('chrome', 3.0, 0.7))
    for x in range(ax - 1, ax + 3):
        put(v, x, DESK + 1, M('vinyl', 3.0, 0.7))
        put(v, x, DESK + 2, M('vinyl', 1.6, 0.5))


# ---- the mixing desk

STRIPS = list(range(CONSOLE_X0 + 1, 44, 4))      # each channel strip's left column
FADER_AT = [3, 1, 2, 0, 2, 1, 3, 2]              # each fader cap's rows down from the slot's top
LADDERS = [x for s in STRIPS for x in (s + 1, s + 2)]
VU = [(46, 50, 7, 4), (55, 50, 7, 4)]           # the two big meters: x0, y0, w, h


def console(v):
    """The mixing desk: a meter bridge along the back, a sloping panel of knobs and faders,
    a padded rest along the front; a master section at the right with two big meters."""
    b0, b1 = BRIDGE
    p0, p1 = PANEL
    for x in range(CONSOLE_X0, N):
        put(v, x, b0, M('air_console', 5.6, 1.0))
        for y in range(b0 + 1, b1 + 1):
            put(v, x, y, M('air_console', 2.6, 0.6))
        put(v, x, b1, M('air_console', 1.4, 0.4))
        for y in range(p0, p1 + 1):
            put(v, x, y, M('air_console', 3.6 + 0.15 * (y - p0), 0.8))
        put(v, x, p1 + 1, M('leather', 4.8, 1.0))
        put(v, x, p1 + 2, M('leather', 2.6, 0.6))
    for y in range(b0, p1 + 3):
        put(v, CONSOLE_X0, y, M('air_console', 1.6, 0.5))
    # the meters' dark windows
    for x in range(CONSOLE_X0 + 1, 44):
        for y in range(b0 + 1, b1):
            put(v, x, y, C('#08090E'))
    # channel strips: a knob and a fader each
    for i, sx in enumerate(STRIPS):
        put(v, sx + 1, p0 + 1, M('chrome', 6.4, 1.0))
        put(v, sx, p0 + 1, M('chrome', 3.6, 0.8))
        put(v, sx + 1, p0 + 2, M('vinyl', 1.0, 0.3))
        for y in range(p0 + 3, p1 + 1):
            put(v, sx + 1, y, M('vinyl', 0.6, 0.2))
        cy = p0 + 3 + FADER_AT[i]
        put(v, sx, cy, M('ivory', 5.6, 1.0))
        put(v, sx + 1, cy, M('ivory', 7.6, 1.0))
        put(v, sx + 2, cy, M('ivory', 4.6, 1.0))
    # master section: two warm-lit VU meters and a red-capped fader pair
    for (vx, vy, w, h) in VU:
        for y in range(vy, vy + h):
            for x in range(vx, vx + w):
                put(v, x, y, C(mix('#FFD088', '#D08A38', (y - vy) / (h - 1))))
        for i in range(1, w - 1):                                  # the scale along its top
            put(v, vx + i, vy, C('#B86A2A' if i < w - 3 else '#C0302A'))
    for sx in (48, 56):
        for y in range(p0 + 1, p1 + 1):
            put(v, sx + 1, y, M('vinyl', 0.6, 0.2))
        put(v, sx, p0 + 4, M('lacquer', 6.0, 1.0))
        put(v, sx + 1, p0 + 4, M('lacquer', 7.6, 1.0))
        put(v, sx + 2, p0 + 4, M('lacquer', 5.0, 1.0))


# ---- the mug

MUG = (4, 53)
MUG_ROWS = [
    ".kHCCCc.",
    ".cCCCCc.",
    "hcCCCCc.",
    "h.cCCCc.",
    "h.cCCCc.",
    "hcCCCCc.",
    ".cCCCCc.",
    "..cccc..",
]


def mug(v):
    """A mustard mug of coffee on the desk, its handle toward the wall."""
    paint_grid(v, grid(MUG[0], MUG[1], MUG_ROWS),
               {'C': M('air_mug', 6.2, 0.8), 'c': M('air_mug', 4.2, 0.6), 'H': M('air_mug', 8.6, 1.0),
                'h': M('air_mug', 5.0, 0.7), 'k': M('air_mug', 4.2, 0.6)})
    for x in range(MUG[0] + 2, MUG[0] + 6):
        put(v, x, MUG[1], C('#2A1A10'))      # the coffee inside


# ---- what moves

def sky_px(v):
    """The pixels of open sky in the window."""
    return [(x, y) for y in range(SILL) for x in range(POST[1] + 1, N)
            if v.base.get(x, y) is None and v.back.get(x, y) is not None]


RING_C = '#FF7A7A'
RINGS = 2
R0 = 1.0
R1 = {False: 15.0, True: 24.0}
ARC = 52.0                   # the arcs reach this far (degrees) above and below level


def ring_mask(v, x, y):
    if v.art or x >= 55:
        return 1.0
    return smoothstep((y - 27.5) / 2.5)


def rings(v):
    """Rings that leave the mast's tip, expand and fade: RINGS a loop, each living a loop."""
    cx, cy, _ = MAST
    pts = sky_px(v)
    out = []
    r1 = R1[v.art]
    for k in range(FRAMES):
        f = {}
        for (x, y) in pts:
            m = ring_mask(v, x, y)
            if m <= 0:
                continue
            d = math.hypot(x - cx, y - cy)
            side = smoothstep((ARC - math.degrees(math.atan2(abs(y - cy), abs(x - cx) + 1e-6))) / 22.0)
            if side <= 0:
                continue
            s = 0.0
            for i in range(RINGS):
                ph = (k / FRAMES + i / RINGS) % 1.0
                r = R0 + (r1 - R0) * ph
                a = (1 - ph) ** 1.1 * smoothstep(ph / 0.36)
                s += a * max(0.0, 1 - abs(d - r) / 1.2)
            if s > 0.03:
                f[(x, y)] = mix(mk.under(v, x, y), RING_C, min(1.0, 0.9 * s * m * side))
        out.append(f)
    return out


def mast_light(v):
    """The mast's red light breathing, brightest as each ring leaves it."""
    mx, tip, _ = MAST
    out = []
    for k in range(FRAMES):
        w = 0.5 + 0.5 * math.cos(2 * math.pi * RINGS * k / FRAMES)
        f = {(mx, tip): mix('#8A1020', '#FF6A5A', w)}
        for (dx, dy) in ((-1, 0), (1, 0), (0, -1)):
            p = (mx + dx, tip + dy)
            f[p] = mix(mk.under(v, *p), '#FF3040', 0.06 + 0.24 * w)
        out.append(f)
    return out


def doused(v):
    """One window in the city goes dark (frames 8-9) and comes on again (frames 17-19)."""
    lv = [1, 1, 1, 1, 1, 1, 1, 1, 0.55, 0.15, 0, 0, 0, 0, 0, 0, 0, 0.3, 0.6, 0.85]
    off = UNLIT
    return [{DOUSED: mix(off, LIT[0], lv[k])} for k in range(FRAMES)]


LED = ['#3C9A5A', '#74AC58', '#D4A84A', '#CC4A3E']     # bottom .. top
LED_OFF = '#101418'
# a meter's level over two beats: up on its beat, falling back over the two. Alternate pairs
# jump on alternate beats, so the bridge bobs on every beat while each segment lights at most
# once in two (a segment that lit, went out and lit again within a beat would flicker).
BOB = [1.0, 0.85, 0.66, 0.5, 0.38, 0.3, 0.24, 0.2, 0.17, 0.15]


def meters(v):
    """The LED ladders on the bridge, bobbing with the beat: each pair jumps on every other
    beat, the pairs taking turns, each to its own height."""
    b0, b1 = BRIDGE
    rows = list(range(b1 - 1, b0, -1))         # bottom .. top
    rnd = random.Random(9)
    period = len(BOB)
    assert period == 2 * BEAT
    amps = {x: [rnd.uniform(0.45, 1.0) for _ in range(FRAMES // period)] for x in LADDERS}
    out = []
    for k in range(FRAMES):
        f = {}
        for x in LADDERS:
            first = BEAT * (((x - STRIPS[0] - 1) // 4) % 2)      # odd pairs jump a beat later
            n, t = divmod((k - first) % FRAMES, period)
            lvl = 1.0 + amps[x][n] * len(rows) * BOB[t]
            for j, y in enumerate(rows):
                on = max(0.0, min(1.0, lvl - j))
                f[(x, y)] = mix(LED_OFF, LED[j], 0.2 + 0.8 * on)
        out.append(f)
    return out


def needles(v):
    """The VU meters' needles, swaying slowly, out of step with each other."""
    out = []
    for k in range(FRAMES):
        f = {}
        for n, (vx, vy, w, h) in enumerate(VU):
            a = -0.55 + 0.45 * (0.6 + 0.4 * math.cos(2 * math.pi * (k / FRAMES + n * 0.3)))
            px, py = vx + w / 2 - 0.5, vy + h + 0.5
            cov = mk.strokes([(px, py, px + math.sin(a) * h, py - math.cos(a) * h, 0.4)])
            for (x, y), c in cov.items():
                if vx <= x < vx + w and vy <= y < vy + h:
                    f[(x, y)] = mix(mk.under(v, x, y), '#2A1408', min(1.0, 1.4 * c))
        out.append(f)
    return out


STEAM_X, STEAM_H = 8.0, 10                  # the wisp's column over the mug, how high it rises
STEAM_C = '#DCD0C8'


def steam(v):
    """A thin wisp of steam rising from the mug: a gentle S that sways as it climbs, thickest
    a little above the rim and thinning out to nothing, a puff of it climbing once a loop."""
    top = MUG[1] - 1
    out = []
    for k in range(FRAMES):
        u = k / FRAMES
        f = {}
        for j in range(STEAM_H):
            xa = STEAM_X + 0.7 * math.sin(2 * math.pi * (j / 8.0 - u))
            xb = STEAM_X + 0.7 * math.sin(2 * math.pi * ((j + 1) / 8.0 - u))
            h = (j + 0.5) / STEAM_H
            fade = smoothstep(h / 0.15) * (1 - h) ** 0.8
            puff = 0.65 + 0.35 * math.cos(2 * math.pi * (h - u))
            for (x, y), c in mk.strokes([(xa, top - j, xb, top - j - 1, 0.5)]).items():
                a = 1.1 * c * fade * puff
                if a > 0.06 and y <= top:
                    f[(x, y)] = mix(f.get((x, y), mk.under(v, x, y)), STEAM_C, min(0.8, a))
        out.append(f)
    return out


# ---- the art version's sky: more stars, twinkling, and two long thin clouds lit by the moon

CLOUDS = [(14, 40, 11), (30, 54, 20)]


def clouds(v):
    """Two long thin clouds across the art version's sky, lit along their tops by the moon."""
    for (x0, x1, y) in CLOUDS:
        for x in range(x0, x1 + 1):
            t = (x - x0) / max(1, x1 - x0)
            body = smoothstep(min(t, 1 - t) / 0.3)
            for dy, col, k in ((-1, '#5A4C7A', 0.5), (0, '#33284E', 0.7), (1, '#241A3C', 0.5)):
                if dy == -1 and body < 0.6:
                    continue
                p = v.back.get(x, y + dy)
                if p:
                    v.back.put(x, y + dy, C(mix(p[1], col, k * body)))


# ---- the picture

def paint(v):
    mk.sky(v, SKY, stars=0)
    if v.art:
        clouds(v)
    for (x, y) in FACE_STARS:
        v.back.put(x, y, C(mix(mk.stops_colour(SKY, y), '#E8DEFF', 0.5)))
    moon(v)
    city(v)
    mast(v)
    wall(v)
    frame(v)
    desk(v)
    console(v)
    arm(v)
    mic(v)
    mug(v)
    on_air = sign(v)
    mk.light(v, 30, 51, 16, 1.4, tint='amber', tint_share=0.15)
    mk.light(v, 54, 50, 14, 2.0, tint='lamp', tint_share=0.3)
    mk.light(v, 30, 30, 34, 1.2, tint='#2A2A70', tint_share=0.25)     # the window's night glow
    v.anim('on_air', on_air, role='light', lit=False)
    v.anim('rings', rings(v), role='light', lit=False)
    v.anim('mast', mast_light(v), role='light', lit=False)
    v.anim('window', doused(v), role='light', lit=False)
    v.anim('meters', meters(v), role='light', lit=False)
    v.anim('needles', needles(v), role='light', lit=False)
    v.anim('steam', steam(v), lit=False)
    if v.art:
        v.anim('stars', mk.twinkle(FRAMES, ART_STARS, seed=5, colours=('#F4EEFF', '#B8AEE0', '#6A5C98')),
               role='light', lit=False)


# ---- review sheets

OUT = os.path.join(mk.DESIGNS, SLUG)


def rendered(art=False):
    import json
    path = os.path.join(OUT, 'art', 'scene.json') if art else os.path.join(OUT, 'scene.json')
    with open(path) as fh:
        sc = json.load(fh)
    return mk.render_frames(sc)


def moments(frames=(0, 5, 10, 15), name='zoom-moments.png', art=False, scale=8, cols=None):
    """The face's (or the art version's) key frames at `scale`, side by side."""
    from PIL import Image
    fr = rendered(art)
    cols = cols or len(frames)
    rows = (len(frames) + cols - 1) // cols
    s = 64 * scale
    out = Image.new('RGB', (cols * (s + 8) - 8, rows * (s + 8) - 8), (40, 40, 40))
    for i, k in enumerate(frames):
        im = Image.fromarray(fr[k].astype('uint8')).resize((s, s), Image.NEAREST)
        out.paste(im, ((i % cols) * (s + 8), (i // cols) * (s + 8)))
    p = os.path.join(OUT, name)
    out.save(p)
    return p


def crop(box, frames=tuple(range(FRAMES)), name='zoom-crop.png', scale=12, art=False, cols=10):
    """A part of the picture, box (x0, y0, x1, y1), in each of `frames` at `scale`."""
    from PIL import Image
    fr = rendered(art)
    x0, y0, x1, y1 = box
    w, h = (x1 - x0 + 1) * scale, (y1 - y0 + 1) * scale
    rows = (len(frames) + cols - 1) // cols
    out = Image.new('RGB', (cols * (w + 6) - 6, rows * (h + 6) - 6), (60, 60, 60))
    for i, k in enumerate(frames):
        im = Image.fromarray(fr[k][y0:y1 + 1, x0:x1 + 1].astype('uint8')).resize((w, h), Image.NEAREST)
        out.paste(im, ((i % cols) * (w + 6), (i // cols) * (h + 6)))
    p = os.path.join(OUT, name)
    out.save(p)
    return p


KEEP = sorted({mk.stops_colour(mk.SKY_TOP, y).upper() for y in range(mk.SKY_TOP[-1][0] + 1)})

if __name__ == '__main__':
    mk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP)
    if '--quick' not in sys.argv:
        print(moments())
        print(moments(name='zoom-moments-art.png', art=True))
        print(crop((38, 22, 63, 44), frames=tuple(range(0, FRAMES, 2)), name='zoom-rings.png', scale=10, cols=5))
        print(crop((38, 0, 63, 44), frames=(0, 4, 8, 12, 16), name='zoom-rings-art.png', scale=8, art=True, cols=5))
        print(crop((13, 46, 63, 63), frames=tuple(range(0, FRAMES, 2)), name='zoom-console.png', scale=8, cols=2))
        print(crop((0, 18, 26, 63), frames=(0, 4, 8, 12, 16), name='zoom-mic.png', scale=10, cols=5))
        print(crop((24, 28, 36, 46), frames=(6, 7, 8, 9, 10, 16, 17, 18, 19, 0), name='zoom-window.png', scale=12,
                   cols=10))
        print(crop((0, 0, 24, 30), frames=tuple(range(0, FRAMES, 2)), name='zoom-on-air.png', scale=10, cols=5))
