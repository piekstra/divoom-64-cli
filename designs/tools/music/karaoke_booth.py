"""karaoke-booth: Karaoke Booth, Music I: Late Night Radio's karaoke night.

A small private karaoke room late at night, cosy and a little worn, with nobody in it. On the
back wall hangs the screen, a slim black set showing a video of our own: a sun setting into a
calm violet sea, its road of light broken on the water, soft out-of-focus discs of light
floating in the sky, and over the sea the lyrics as two lines of squiggles (wavy dashes, never
letters), the line being sung filling with cyan from left to right while the next waits under
it in white. Its glow lies rose on the wall round it and on everything in front of it.

Beside the screen at the right a cordless microphone of no make stands in its stand, leaning
toward the screen: a ball of chrome mesh, a brass band and a silver-edged body in a clip on a
chrome pole. In front, seen from just behind the bench, the low table's dark gloss mirrors the
screen; on it two tall glasses with bent striped straws (a pink drink and an amber one), a
bowl of crackers, the songbook closed in a plain blue cover, and a tambourine lying flat, its
cream head in a red frame set with brass jingles. Across the foot runs the back of a curved
red velvet bench, its rolled top lit, with a denim jacket someone left over it at the left.
Felt acoustic panels hang on the wall at the left; a small speaker sits high in the top-right
corner, and in the top-left corner a small LED light on the ceiling, a dark dome studded with
coloured lenses, throws slow coloured spots across the room. On the face the room's dark
upper wall (the kit's calm dark) fills x 12-52, y 4-24 and runs off the top and sides, and
nothing moves within a pixel of it.

The loop is 20 frames of 200 ms, 4 s, two lyric lines, half a loop each:
  frame 0     the line waits in white just under the horizon;
  frames 1-5  it fills with cyan from left to right, a squiggle or so a frame, while the next
              line fades in under it (frames 2-3) and waits;
  frame 6     the whole line sung, held;
  frames 7-8  it rises a pixel and fades away;
  frames 9-10 the next line rises into its place: frames 10-19 sing it the same way, and
              the first line comes round again at frame 0.
Five soft coloured spots (magenta, cyan, amber, violet, pink) drift slowly right, about nine
pixels a loop, each brightening and fading once, over the panels, the wall by the
microphone, the jacket, the bench and the tambourine; the discs of light on the screen float
round small ellipses once a loop; a glint runs up the microphone's lit side (frames 2-9) and
its mesh head flares as the glint arrives (frames 10-12). No pixel changes faster than twice
a second.

The art version fills the wall: the screen larger and higher, its sky with long thin clouds
lit rose from below, the ceiling light hanging over its middle, a speaker in each top corner
and felt acoustic panels down both side walls, the spots drifting over all of it.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import music_kit as mk  # noqa: E402
from music_kit import M, C, N, near_calm, mix, smoothstep  # noqa: E402

SLUG = 'karaoke-booth'
FRAMES = 20
SPEED = 200          # 20 frames of 200 ms: 4 s, a lyric line every 2 s
HALF = FRAMES // 2   # frames a lyric line
META = {"title": "Karaoke Booth", "category": "creative",
        "description": "A small karaoke room late at night: lyrics fill with colour on the screen, a microphone "
                       "waits in its stand and coloured lights drift over the walls. #karaoke #latenight #pixelart"}

mk.register_ramps({
    # the low table's top: a dark glossy walnut
    'kara_table': ['#070405', '#0D080A', '#140C0E', '#1C1113', '#251719', '#301E1F', '#3D2627', '#4C3030',
                   '#5E3B3A', '#744A46', '#8C5A54'],
    # the songbook's plain cover: a royal blue binder
    'kara_cover': ['#05060E', '#090B18', '#0E1124', '#131830', '#1A203E', '#22294E', '#2C3460', '#384274',
                   '#46528A', '#5664A0', '#6878B8'],
    # a denim jacket left on the bench
    'kara_denim': ['#05070C', '#090C14', '#0E121E', '#141A2A', '#1A2236', '#222C44', '#2C3854', '#384666',
                   '#46567A', '#566890', '#687CA6'],
    # the tambourine's red frame
    'kara_frame': ['#100406', '#1C070A', '#2A0A0E', '#3A0E13', '#4C1218', '#60171E', '#781E26', '#922630',
                   '#AC3038', '#C63E44', '#DE5252'],
})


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
            mk.put(v, x, y, legend[ch])


# ---- the layout

# the screen's glass, inclusive (x0, y0, x1, y1): on the face under the date, in the art version
# larger and higher; its black bezel is two pixels round it
SCREEN = {False: (14, 28, 49, 45), True: (10, 10, 53, 45)}
TABLE_TOP = 48       # the low table's far edge


# ---- the screen's video: an abstract sunset of our own, with bokeh and the lyric squiggles

SKY = [(0.0, '#2A1456'), (0.45, '#7A2478'), (0.75, '#D8467E'), (0.92, '#FF8C6C'), (1.0, '#FFC47C')]
WATER = [(0.0, '#6A2C6E'), (0.25, '#3A1C56'), (1.0, '#120A2C')]
SUN = ['#FFF4B8', '#FFD86A', '#FFA44C']


def screen_geom(v):
    """The screen's glass and its video's horizon row."""
    x0, y0, x1, y1 = SCREEN[v.art]
    hy = y0 + int(round((y1 - y0) * (0.47 if not v.art else 0.6)))
    return x0, y0, x1, y1, hy


def grade(stops, t):
    """The colour a share t (0..1) down a list of (share, colour) stops."""
    return mk.stops_colour([(s * 1000, c) for s, c in stops], t * 1000)


CLOUDS = {False: [], True: [(11, 30, 21), (33, 52, 25)]}
BOKEH = {False: [(19.5, 30.5, 1.9, '#FFD8EC', 0.0), (44.0, 31.0, 1.7, '#FFE4B4', 0.35), (38.5, 29.0, 1.3, '#E8D0FF', 0.7)],
         True: [(17.0, 15.0, 2.0, '#FFD8EC', 0.0), (46.0, 14.0, 1.8, '#FFE4B4', 0.35), (39.0, 20.5, 1.4, '#E8D0FF', 0.7),
                (22.0, 24.0, 1.3, '#FFE4B4', 0.55)]}


def video(v, k):
    """The video's picture in frame k, without the lyrics: {(x, y): colour}. A sun sets into a
    calm sea under a violet sky; soft discs of out-of-focus light float over it, each round a
    small ellipse once a loop."""
    x0, y0, x1, y1, hy = screen_geom(v)
    cx = (x0 + x1) / 2
    R = 4.6 if not v.art else 7.5
    out = {}
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if y < hy:
                c = grade(SKY, (y - y0) / max(1, hy - 1 - y0))
                d = math.hypot(x - cx, (y - hy + 0.5) * 1.1)
                if d < R:
                    c = mix(SUN[2], SUN[0], smoothstep(1 - (y - (hy - R)) / R * 0.9))
                elif d < R + 5:
                    c = mix(c, '#FFB070', 0.45 * (1 - (d - R) / 5) ** 1.5)
            elif y == hy:
                c = '#FFB68A'
            else:
                t = (y - hy) / max(1, y1 - hy)
                c = grade(WATER, t)
                # the sun's road on the water: broken dashes narrowing as they come nearer
                w = (R - 1) * (1 - 0.8 * t)
                if abs(x - cx) < w and (y - hy) % 2 == 1 and y < y1 - 7:
                    c = mix(c, '#FF9C6A', 0.6 * (1 - t) ** 1.2)
            out[(x, y)] = c
    # long thin clouds across the sky, lit rose from below (the art version's larger screen)
    for (ca, cb, cy) in CLOUDS[v.art]:
        for x in range(ca, cb + 1):
            u = (x - ca) / max(1, cb - ca)
            body = smoothstep(min(u, 1 - u) / 0.3)
            for dy, col, a in ((0, '#7A3478', 0.7), (1, '#E86A8A', 0.55)):
                if (x, cy + dy) in out:
                    out[(x, cy + dy)] = mix(out[(x, cy + dy)], col, a * body)
    for (bx, by, br, col, ph) in BOKEH[v.art]:
        a = 2 * math.pi * (k / FRAMES + ph)
        ox, oy = bx + 1.2 * math.cos(a), by + 0.6 * math.sin(a)
        for y in range(int(oy - br - 2), int(oy + br + 3)):
            for x in range(int(ox - br - 2), int(ox + br + 3)):
                if (x, y) in out and y < hy:
                    d = math.hypot(x - ox, y - oy)
                    s = 0.42 * (1 - smoothstep((d - br + 0.8) / 1.4))
                    if s > 0.02:
                        out[(x, y)] = mix(out[(x, y)], col, s)
    return out


# ---- the lyrics: lines of squiggles, never letters

# each line: the lengths of its squiggles (wavy dashes), left to right
LINES = {False: [[6, 4, 8, 5], [5, 7, 3, 6]], True: [[6, 4, 7, 4, 4], [5, 6, 3, 5, 6]]}
GAP = 2
WAVE = [0, -1, -1, 0, 1, 1]
INK = '#FFF6EE'        # a line not yet sung
SUNG = '#36E6FF'       # sung
SHADOW = '#070312'


def line_px(words):
    """A line's pixels from its left end at x 0, centre row 0: [(dx, dy)]."""
    out = []
    x = 0
    for n in words:
        for i in range(n):
            out.append((x + i, WAVE[i % len(WAVE)]))
        x += n + GAP
    return out, x - GAP


def lyric_frames(v):
    """The lyric lines over the video, each frame: {(x, y): (colour, alpha)}. Half a loop a
    line: it waits (t 0), fills with colour left to right (t 1-5), holds (t 6), rises a pixel
    a frame and fades away (t 7-8), and the next line, waiting under it, rises into its place
    (t 9) while the line after that fades in below (t 2-3), a frame after the rise lands
    so no pixel goes on, off and on again in under half a second."""
    x0, y0, x1, y1, hy = screen_geom(v)
    cx = (x0 + x1) / 2
    slot0, slot1 = y1 - 6, y1 - 2
    out = []
    for k in range(FRAMES):
        h, t = divmod(k, HALF)
        cur, nxt = LINES[v.art][h % 2], LINES[v.art][(h + 1) % 2]
        f = {}

        def draw(words, cy, alpha, fill):
            px, w = line_px(words)
            lx = int(round(cx - w / 2))
            for (dx, dy) in px:
                x, y = lx + dx, cy + dy
                if not (x0 <= x <= x1 and y0 <= y <= y1):
                    continue
                s = max(0.0, min(1.0, fill * (w + 1) - dx))
                f[(x, y)] = (mix(INK, SUNG, s), alpha)
            for (dx, dy) in px:
                x, y = lx + dx, cy + dy + 1
                if (x, y) not in f and x0 <= x <= x1 and y0 <= y <= y1:
                    f[(x, y)] = (SHADOW, 0.5 * alpha)

        if t <= 6:
            draw(cur, slot0, 1.0, min(1.0, t / 5.0))
        elif t == 7:
            draw(cur, slot0 - 1, 0.45, 1.0)
        if t == 2:
            draw(nxt, slot1, 0.5, 0.0)
        elif 3 <= t <= 8:
            draw(nxt, slot1, 1.0, 0.0)
        elif t == 9:
            draw(nxt, slot1 - 2, 1.0, 0.0)
        out.append(f)
    return out


def screen_frames(v):
    """The screen's glass each frame: the video with the lyrics over it."""
    lyr = lyric_frames(v)
    out = []
    for k in range(FRAMES):
        f = video(v, k)
        for (x, y), (c, a) in lyr[k].items():
            if c == SHADOW:
                f[(x, y)] = mix(f[(x, y)], SHADOW, a)
        for (x, y), (c, a) in lyr[k].items():
            if c != SHADOW:
                f[(x, y)] = mix(f[(x, y)], c, a)
        out.append(f)
    return out


def bezel(v):
    """The screen's slim black bezel, its top edge catching the light."""
    x0, y0, x1, y1 = SCREEN[v.art]
    for y in range(y0 - 2, y1 + 3):
        for x in range(x0 - 2, x1 + 3):
            if x0 <= x <= x1 and y0 <= y <= y1:
                continue
            edge = y == y0 - 2 or x == x0 - 2 or x == x1 + 2 or y == y1 + 2
            p = M('vinyl', 3.4, 0.6) if edge else M('vinyl', 1.4, 0.4)
            if y == y0 - 2:
                p = M('vinyl', 5.0, 0.8)
            mk.put(v, x, y, p)


# ---- the room

PROJ = {False: (-1, 0), True: (26, 0)}     # the ceiling light's top-left corner
SPEAKERS = {False: [(55, 2)], True: [(0, 2), (56, 2)]}


def wall(v):
    """The room's wall, the kit's calm dark at the top, and the screen's rose glow round it."""
    mk.backdrop(v, mk.WALL)
    x0, y0, x1, y1 = SCREEN[v.art]
    mk.halo(v, (x0 + x1) / 2, (y0 + y1) / 2 + 2, (x1 - x0) * 0.75, '#8A3A6E', 0.32, squash=1.5)


PROJECTOR = [
    ".....mm.....",
    "..pppppppp..",
    ".dDDDDDDDDd.",
    "daDbDcDeDfDd",
    "dDcDfDaDbDed",
    ".ddDeDaDcdd.",
    "...dddddd...",
]
LENS = {'a': '#FF4CD2', 'b': '#36E6FF', 'c': '#FFB83C', 'e': '#A874FF', 'f': '#FF7AAE'}


def projector(v):
    """A small LED light on the ceiling: a dark dome studded with coloured lenses."""
    x0, y0 = PROJ[v.art]
    legend = {'m': M('chrome', 2.5, 0.5), 'p': M('chrome', 4.0, 0.6), 'd': M('vinyl', 2.0, 0.6),
              'D': M('vinyl', 3.4, 0.6)}
    legend.update({ch: C(c) for ch, c in LENS.items()})
    px = grid(x0, y0, PROJECTOR)
    for (x, y), ch in px.items():
        if ch in LENS:
            mk.halo(v, x, y, 3.0, LENS[ch], 0.3)
    paint_grid(v, px, legend)


PANELS = {False: [(0, 29, 9, 37), (0, 39, 9, 47)],
          True: [(0, 15, 6, 24), (0, 26, 6, 35), (0, 37, 6, 47), (57, 15, 63, 24), (57, 26, 63, 35), (57, 37, 63, 47)]}


def panels(v):
    """Felt acoustic panels on the wall: plum squares, lit along the top, a shadow under them."""
    for (x0, y0, x1, y1) in PANELS[v.art]:
        for y in range(y0, y1 + 2):
            for x in range(x0, x1 + 1):
                if y == y1 + 1:
                    p = M('wall', 0.6, 0.3)
                elif y == y0:
                    p = M('wall', 5.2, 0.9)
                elif x == x1 or y == y1:
                    p = M('wall', 2.0, 0.6)
                else:
                    p = M('wall', 3.6 - 0.9 * (y - y0) / max(1, y1 - y0), 0.7)
                mk.put(v, x, y, p)


SPEAKER = [
    ".kkkkkk.",
    "kvvvvvvk",
    "kvvttvvk",
    "kvvvvvvk",
    "kvoooovk",
    "koocccok",
    "koccccok",
    "koocccok",
    "kvoooovk",
    "kvvvvvvl",
    ".llllll.",
]


def speaker(v):
    """A small speaker high on the wall, its lower edge catching the screen's glow."""
    legend = {'k': M('vinyl', 3.0, 0.6), 'v': M('vinyl', 1.6, 0.5), 't': M('chrome', 4.5, 0.8),
              'o': M('vinyl', 3.6, 0.7), 'c': M('vinyl', 1.2, 0.4), 'l': M('vinyl', 4.6, 0.9)}
    for (x0, y0) in SPEAKERS[v.art]:
        paint_grid(v, grid(x0, y0, SPEAKER), legend)


def table(v):
    """The low table: a dark glossy top seen from above, behind the bench, the screen's
    glow mirrored in it."""
    x0, y0, x1, y1 = SCREEN[v.art]
    for y in range(TABLE_TOP, 61):
        t = (y - TABLE_TOP) / 12.0
        a, b = 5 - 4 * t, 58 + 4 * t
        for x in range(int(round(a)), int(round(b)) + 1):
            p = M('kara_table', 2.2 + 1.0 * t, 0.8)
            if y == TABLE_TOP:
                p = M('kara_table', 4.6, 1.0)
            elif x0 + 1 <= x <= x1 - 1 and y <= TABLE_TOP + 4:
                p = C(mix('#26121F', '#C25A80', 0.6 * (1 - (y - TABLE_TOP - 1) / 4) ** 1.2))
            mk.put(v, x, y, p)


def bench_top(x):
    """The row of the bench's rolled top at column x: nearest us in the middle, curving away."""
    u = (x - 31.5) / 32.0
    return int(round(60.4 - 6.5 * u * u))


def bench(v):
    """The curved velvet bench's back, in front of the table: its top rolled and lit."""
    for x in range(N):
        top = bench_top(x)
        for y in range(top, N):
            seam = (x + 2) % 6 == 0
            p = M('velvet', 3.2 - 0.8 * (y - top) / 6 - (1.0 if seam else 0), 0.6)
            if y == top:
                p = M('velvet', 6.4, 1.0)
            elif y == top + 1:
                p = M('velvet', 4.8, 0.9)
            elif y == top + 2:
                p = M('velvet', 2.2, 0.5)
            mk.put(v, x, y, p)


JACKET_X = (2, 11)


def jacket(v):
    """A denim jacket left over the bench's back: its collar folded over the roll, the back
    hanging to its hem, a sleeve hanging beside it with its cuff turned up."""
    x0, x1 = JACKET_X
    for x in range(x0, x1 + 1):
        top = bench_top(x) - 1
        hem = 61 if x < x1 - 1 else 62
        for y in range(top, hem + 1):
            d = y - top
            if x == x1 - 2 and d > 1:
                p = M('kara_denim', 2.0, 0.5)            # the shadow between the back and the sleeve
            elif x >= x1 - 1 and d > 1:
                p = M('kara_denim', 6.6 if y >= hem - 1 else 4.4 - 0.08 * d, 0.8)   # the sleeve, its cuff
            elif d == 0:
                p = M('kara_denim', 7.6, 1.0)            # the collar over the roll
            elif d == 1:
                p = M('kara_denim', 5.6, 0.9)
            elif d == 2:
                p = M('kara_denim', 2.6, 0.6)            # the yoke's seam
            elif y == hem:
                p = M('kara_denim', 5.8, 0.8)            # the waistband
            else:
                fold = 0.8 if x == x0 + 3 else (-0.8 if x == x0 else 0.0)
                p = M('kara_denim', 4.2 - 0.12 * d + fold, 0.8)
            mk.put(v, x, y, p)


# ---- on the table

GLASS = [
    "r...r",
    "gLLLg",
    "gDDDg",
    "gDDDg",
    "gDDDg",
    "gDDDg",
    "gdddg",
    ".ggg.",
]
# (left, top, drink colours light .. deep), each with a bent straw
GLASSES = [(7, 45, ('#F48AA6', '#C83E6C', '#8A2448')), (13, 46, ('#FFCB6E', '#D88E2C', '#9A5E1C'))]
STRAWS = [[(3, 0), (3, -1), (3, -2), (3, -3), (4, -4)], [(1, 0), (1, -1), (1, -2), (0, -3), (-1, -3)]]


def shadow(v, pts):
    """Darken the table under a thing standing on it."""
    for (x, y) in pts:
        p = v.base.get(x, y)
        if p and p[0] == 'm' and p[1] == 'kara_table':
            v.base.put(x, y, M('kara_table', 0.8, 0.4))


def glasses(v):
    """Two tall glasses with straws, a pink drink and an amber one, the screen bright in their rims."""
    hidden = set()
    for (x0, y0, (top, body, deep)), straw in zip(GLASSES, STRAWS):
        legend = {'r': C('#F0E4F4'), 'g': M('glass', 6.0, 0.9), 'L': C(top), 'D': C(body), 'd': C(deep)}
        px = grid(x0, y0, GLASS)
        shadow(v, [(x0 + i, y0 + len(GLASS)) for i in range(5)] + [(x0 + 5, y0 + len(GLASS) - 1)])
        paint_grid(v, px, legend)
        hidden |= set(px)
        for i, (dx, dy) in enumerate(straw):
            mk.put(v, x0 + dx, y0 + dy, C('#F8F0FA' if i % 2 == 0 else '#FF7AAE'))
            hidden.add((x0 + dx, y0 + dy))
    return hidden


BOWL = [
    "...oOo....",
    ".oOooOoOo.",
    "oOoOooOoOo",
    "rrrrrrrrrr",
    ".bbbbbbbb.",
    "..bBBBBb..",
]


def bowl(v):
    """A bowl of crackers."""
    legend = {'o': M('brass', 5.0, 0.8), 'O': M('brass', 7.2, 1.0), 'r': M('ivory', 6.4, 0.9),
              'b': M('ivory', 3.4, 0.6), 'B': M('ivory', 2.4, 0.5)}
    shadow(v, [(x, 55) for x in range(21, 29)] + [(29, 54)])
    paint_grid(v, grid(19, 49, BOWL), legend)


BOOK = [
    ".ccccccccc",
    "sCCCCCCCCq",
    "sCCCCCCCCq",
    "sCCCCCCCCq",
    "sCCCCCCCCq",
    "sppppppppq",
    ".bbbbbbbb.",
]


def songbook(v):
    """The songbook, closed: a thick binder in a plain blue cover, its pages' edge cream."""
    legend = {'c': M('kara_cover', 6.4, 1.0), 'C': M('kara_cover', 3.8, 0.7), 'p': M('ivory', 6.0, 0.6),
              'b': M('kara_cover', 1.6, 0.4), 's': M('kara_cover', 2.0, 0.5), 'q': M('ivory', 3.6, 0.5)}
    shadow(v, [(x, 54) for x in range(31, 40)] + [(40, 53), (40, 52)])
    paint_grid(v, grid(30, 47, BOOK), legend)


TAMBOURINE = [
    "...ffjfff...",
    ".ffhhhhhhff.",
    "fhhhhhhhhhhf",
    "jhhhhhhhhhhj",
    "FhhhhhhhhhhF",
    ".FFhhhhhhFF.",
    "..dFFjFFFd..",
    "...dddddd...",
]


def tambourine(v):
    """A tambourine lying flat: a cream head in a red frame with brass jingles set in it."""
    legend = {'f': M('kara_frame', 6.0, 1.0), 'F': M('kara_frame', 4.2, 0.8), 'd': M('kara_frame', 2.0, 0.5),
              'j': M('brass', 7.4, 1.0), 'h': M('ivory', 5.4, 0.8)}
    paint_grid(v, grid(42, 50, TAMBOURINE), legend)


# ---- the microphone, standing in its stand beside the screen

# its tail, the neck under its head, the head's centre and radius; the stand's pole
MIC = {False: ((58.6, 45.0), (55.4, 36.4), (54.3, 33.2), 2.75)}
MIC[True] = MIC[False]
POLE = (58, 44, 48)


def mic_px(v):
    """The microphone's pixels: {(x, y): (part, across, along)}: part 'body', 'band' or 'head';
    across -1 .. 1 from its side away from the screen to the side facing it; along 0 (tail) .. 1."""
    (tx, ty), (nx, ny), (hcx, hcy), hr = MIC[v.art]
    ax, ay = nx - tx, ny - ty
    ln = math.hypot(ax, ay)
    ux, uy = ax / ln, ay / ln
    out = {}
    for y in range(26, 50):
        for x in range(44, 64):
            hx, hy = x - hcx, y - hcy
            if math.hypot(hx, hy) <= hr:
                out[(x, y)] = ('head', (-hx * 0.8 - hy * 0.6) / hr, 1.0)
                continue
            px, py = x - tx, y - ty
            s = px * ux + py * uy
            d = px * uy - py * ux            # signed distance from the axis: positive toward the screen
            if not (-0.3 <= s <= ln + 0.6):
                continue
            along = s / ln
            r = 0.85 + 0.8 * along
            if abs(d) <= r:
                part = 'band' if s > ln - 1.1 else 'body'
                out[(x, y)] = (part, d / r, along)
    return out


def mic(v):
    """A cordless microphone of no make in a stand: a ball of chrome mesh, a brass band, a
    black body, held in a clip at the top of a chrome pole that rises from behind the table."""
    x, y0, y1 = POLE
    for y in range(y0, y1 + 1):
        mk.put(v, x, y, M('chrome', 4.6, 0.9))
        mk.put(v, x + 1, y, M('chrome', 2.2, 0.5))
    hidden = set()
    for (x, y), (part, across, along) in mic_px(v).items():
        hidden.add((x, y))
        if part == 'head':
            mesh = -1.1 if (x + y) % 2 else 0.0
            p = M('chrome', 5.0 + 3.4 * max(0.0, across) + mesh, 0.9)
        elif part == 'band':
            p = M('brass', 4.6 + 3.0 * max(0.0, across), 1.0)
        else:
            p = M('chrome', 1.6 + 5.4 * max(0.0, across) ** 1.6, 0.8)
        mk.put(v, x, y, p)
    # the clip that holds it
    for (cx, cy) in ((57, 42), (58, 42), (58, 43), (59, 43)):
        mk.put(v, cx, cy, M('vinyl', 3.2, 0.6))
        hidden.add((cx, cy))
    for y in range(y0, y1 + 1):
        hidden |= {(x, y), (x + 1, y)}
    return hidden


def mic_glint(v):
    """A glint running up the microphone's lit side, tail to head, once a loop (frames 2-9),
    and the head's mesh flaring as it arrives (frames 10-12)."""
    best = {}
    for (x, y), (part, across, along) in mic_px(v).items():
        if part != 'head':
            if y not in best or across > best[y][1]:
                best[y] = (x, across)
    path = [(best[y][0], y) for y in sorted(best, reverse=True)]
    out = [dict() for _ in range(FRAMES)]
    start, steps = 2, 8
    for i in range(steps):
        k = start + i
        pos = (len(path) - 1) * i / (steps - 1)
        for j, (x, y) in enumerate(path):
            a = max(0.0, 1 - abs(j - pos) / 1.5)
            if a > 0:
                out[k][(x, y)] = 0.85 * a
    hcx, hcy = MIC[v.art][2]
    hx, hy = int(round(hcx - 1)), int(round(hcy - 1))
    for k, a in ((start + steps, 0.9), (start + steps + 1, 0.55), (start + steps + 2, 0.25)):
        out[k][(hx, hy)] = a
        for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            out[k][(hx + dx, hy + dy)] = max(out[k].get((hx + dx, hy + dy), 0), 0.35 * a)
    return out


# ---- the coloured spots the ceiling light throws, drifting slowly across the room

SPOT_R = 2.7
DRIFT = (0.45, 0.12)        # px a frame: the light turns slowly, so its spots all drift right
MAGENTA, CYAN, AMBER, VIOLET, PINK = '#FF3CC8', '#20D8FF', '#FFA830', '#9C60FF', '#FF6AA8'
# each spot: where it starts (x, y), the frame it starts in, its colour; it drifts for a whole
# loop, brightening and fading, so the next time round it starts again where it began
SPOTS = {
    False: [(-1.0, 31.0, 0, MAGENTA), (2.0, 55.0, 10, CYAN), (23.0, 57.5, 5, AMBER), (45.0, 55.5, 15, VIOLET),
            (55.5, 36.0, 12, PINK)],
    True: [(-2.0, 20.0, 0, MAGENTA), (10.0, 3.0, 7, CYAN), (55.0, 29.0, 3, AMBER), (44.0, 56.5, 13, VIOLET),
           (3.0, 57.0, 9, PINK)],
}


def spot_light(v, spots):
    """Each frame's spots: {(x, y): (colour, strength)}."""
    out = [dict() for _ in range(FRAMES)]
    for (x0, y0, ph, col) in spots:
        for t in range(FRAMES):
            k = (ph + t) % FRAMES
            env = math.sin(math.pi * (t + 0.5) / FRAMES) ** 1.3
            cx, cy = x0 + DRIFT[0] * t, y0 + DRIFT[1] * t
            for y in range(int(cy - SPOT_R - 1), int(cy + SPOT_R + 2)):
                for x in range(int(cx - SPOT_R - 1), int(cx + SPOT_R + 2)):
                    d = math.hypot(x - cx, y - cy)
                    a = env * (1 - smoothstep((d - SPOT_R + 2.0) / 2.6)) ** 1.2
                    if a > 0.04 and 0 <= x < N and 0 <= y < N and (v.art or not near_calm(x, y)):
                        out[k][(x, y)] = (col, a)
    return out


def add_light(c, col, a):
    """A colour with a coloured light added on top, a of it."""
    r0, r1 = mk.rgb(c), mk.rgb(col)
    return mk.hexc([min(255, r0[i] + r1[i] * a) for i in range(3)])


# ---- the picture

def compose(v, k, anims):
    """The whole picture in frame k: the backdrop, the still scene lit, then the given layers."""
    out = v.compose(v.back, k)
    out.update(v.compose(v.base, k))
    for f in anims:
        out.update(f[k])
    return out


def paint(v):
    """Paint one version: the room, the screen's frames, the glint and the spots."""
    wall(v)
    panels(v)
    projector(v)
    speaker(v)
    bezel(v)
    table(v)
    hidden = glasses(v)
    bowl(v)
    songbook(v)
    tambourine(v)
    hidden |= mic(v)
    bench(v)
    jacket(v)
    x0, y0, x1, y1 = SCREEN[v.art]
    # the screen's glow on what stands in front of it
    mk.light(v, (x0 + x1) / 2, y1 + 2, 30, 2.4, tint='#C0487A', tint_share=0.3, squash=1.8)
    # the screen's glass: what never changes goes in the still picture, the rest is a light layer
    frames = screen_frames(v)
    frames = [{p: c for p, c in f.items() if p not in hidden} for f in frames]
    still, moving = mk.still_and_moving(frames)
    for (x, y), c in still.items():
        v.base.put(x, y, C(c))
    glint = mic_glint(v)
    glint_frames = []
    for k in range(FRAMES):
        g = {}
        for (x, y), a in glint[k].items():
            g[(x, y)] = mix(mk.under(v, x, y, k), '#FFF4FA', a)
        glint_frames.append(g)
    # the spots light everything but the screen's glass, over whatever is under them that frame
    glass = {(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)} - hidden
    light = spot_light(v, SPOTS[v.art])
    sp = []
    for k in range(FRAMES):
        under = compose(v, k, [moving, glint_frames])
        f = {}
        for (x, y), (col, a) in light[k].items():
            if (x, y) in glass:
                continue
            f[(x, y)] = add_light(under[(x, y)], col, 0.75 * a)
        sp.append(f)
    v.anim('screen', moving, role='light', lit=False)
    v.anim('glint', glint_frames, role='light', lit=False)
    v.anim('spots', sp, role='light', lit=False)


# ---- review sheets

OUT = os.path.join(mk.DESIGNS, SLUG)


def rendered(art=False):
    """The built face's (or art version's) frames, as the panel draws them."""
    import json
    path = os.path.join(OUT, 'art', 'scene.json') if art else os.path.join(OUT, 'scene.json')
    with open(path) as fh:
        sc = json.load(fh)
    return mk.render_frames(sc)


def moments(frames=(0, 3, 6, 9), name='zoom-moments.png', art=False, scale=8, cols=None):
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


def small(name='zoom-small.png'):
    """The face (top) and the art version (bottom) at 3x, frames 0, 5, 10 and 15: about how
    they look on the panel from across a room."""
    from PIL import Image
    out = Image.new('RGB', (4 * 200 - 8, 2 * 200 - 8), (40, 40, 40))
    for row, art in enumerate((False, True)):
        fr = rendered(art)
        for i, k in enumerate((0, 5, 10, 15)):
            out.paste(Image.fromarray(fr[k].astype('uint8')).resize((192, 192), Image.NEAREST), (i * 200, row * 200))
    p = os.path.join(OUT, name)
    out.save(p)
    return p


# the calm dark behind the clock stays exact when the colours are fitted to the palette
KEEP = sorted({mk.stops_colour(mk.SKY_TOP, y).upper() for y in range(mk.SKY_TOP[-1][0] + 1)})

if __name__ == '__main__':
    mk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP)
    if '--quick' not in sys.argv:
        print(moments())                                                    # waits, fills, sung, rises
        print(moments(name='zoom-moments-art.png', art=True))
        print(moments(frames=(18, 19, 0, 1), name='zoom-seam.png'))           # round the loop's seam
        print(crop((12, 26, 51, 47), name='zoom-screen.png', scale=6, cols=5))  # the screen, every frame
        print(crop((44, 26, 63, 50), frames=(1, 2, 4, 6, 8, 9, 10, 11, 12, 13), name='zoom-mic.png', scale=8))
        print(crop((0, 40, 63, 63), frames=(0, 5, 10, 15), name='zoom-table.png', scale=8, cols=2))
        print(small())
