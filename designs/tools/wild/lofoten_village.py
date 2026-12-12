"""lofoten-village: Fishing Village, in Wild Places (2027-04-17).

The picture. Red wooden fishermen's cabins with white trim stand on stilts over a still,
clear inlet, straight under steep, sharp peaks, in the long low sun of an Arctic April. The
near cabin is large, on the right: a turf roof with a chimney, a gable with its door and a
window, two more windows glowing along its side, a little porch with a railing, a ladder down
to the water and a rowing boat tied below. A second cabin stands at the left edge and two
small ones on the far shore. In the near left corner a timber drying frame stands on the
rocks, an open A of sloping timbers with a fringe of dried cod hanging by the tail from each of
its two poles. The peaks are dark rock with snow in gullies that fan down from each summit; the
sun, low on the left, turns their tops gold.

The loop, 48 frames at 200 ms (9.6 s), one story. The inlet is quiet. A small wooden fishing
boat with a lantern at its masthead comes out from behind the left cabin, crosses the inlet a
whole pixel at a time, held 200 ms at each, trailing a soft V of wake, and goes in behind the
near cabin. As it comes near, the gable window warms from dusk-blue glass to gold, and eases
back once the boat is in. Then it is quiet again. Meanwhile the reflections sway by under a
pixel once a loop, and a thin line of smoke rises from the chimney. The art version adds one
gull gliding on the light.

Flicker. The boat moves a pixel a frame, so along any of its rows two neighbouring features
must be three pixels wide together or of one brightness: the wheelhouse window is as bright as
its wall, and the lantern sits alone above the mast.

The face. The clock and date sit on open sky over x 12-52, y 4-24: the peaks climb the side
columns and dip between them. The art version has the peaks up to the top of the panel and a
larger near cabin.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wild_kit as wk  # noqa: E402
from wild_kit import N, mix, noise, vnoise, smoothstep  # noqa: E402

SLUG = 'lofoten-village'
FRAMES = 48
SPEED = 200
META = {"title": "Fishing Village", "category": "nature",
        "description": "Red cabins on stilts stand over a still inlet under sharp snowy peaks, cod drying "
                       "on the racks, as a little fishing boat comes home. #fjord #village #pixelart"}

# ---- colour

STOPS = [(0, '#7FACDC'), (12, '#96BDE2'), (22, '#B4CEE2'), (30, '#DCD6CC'), (38, '#FAD8A2'), (63, '#FFE0A8')]
SUN_GLOW = (6, 36, 34, '#FFE2A0')           # the low sun's warmth, behind the peaks on the left

RED_LIT = '#D2402C'
RED = '#A82A28'
RED_DARK = '#6E1A22'
WHITE = '#FBEFD8'                           # trim in the sun
WHITE_SHADE = '#C2C6D2'                     # trim out of it
GOLD = '#FFD468'
GOLD_HOT = '#FFEFB0'
AMBER = '#F09A34'
GLASS = '#4A5E78'                           # an unlit pane, holding the sky
WOOD_LIT = '#C89A66'
WOOD = '#86603F'
WOOD_DARK = '#4A3430'
DOOR = '#23505A'
WATER = [(0.0, '#4F9C94'), (0.22, '#2C7E7C'), (0.6, '#15595F'), (1.0, '#0C3F4A')]
FOAM = '#BFE2D8'
SMOKE = '#E6E9F0'

# ---- the two layouts

FACE = dict(
    # peaks, back to front: apex x, row, slope left, slope right (rows a pixel), seed, haze
    peaks=[(40, 26.5, 1.1, 1.2, 12, 0.40), (29.0, 25.0, 1.15, 1.0, 13, 0.30),
           (18.0, 27.0, 1.0, 1.25, 11, 0.20),
           (2.5, 7.0, 3.0, 2.15, 14, 0.06), (61.0, 4.0, 2.65, 3.0, 31, 0.06)],
    gold=12.0,
    far_wl=40, far_cabins=[(15, 'a'), (23, 'b')],
    mid=dict(x0=0, x1=10, apex=26, eave=32, base=40, deck_x1=12, pane=(4, 35, 6, 37), wl=46),
    near=dict(x0=33, x1=47, apex=26, eave=34, base=45, side=68, deck_x0=30, wl=53,
              door=(35, 39, 37), windows=[(41, 46, 37, 42)], side_windows=[(49, 53, 37, 42), (56, 60, 37, 42)],
              chimney=(56, 22), attic=None, stilts=(32, 39, 47, 55, 62), ladder=34),
    boat=dict(x0=1, x1=34, bottom=45, start=5),
    rowboat=(41, 54),
    rack=dict(cx=14, top=43, lean=0.66),
    rock_top=59,
    gull=None,
)
ART = dict(
    peaks=[(33.5, 13.0, 1.3, 1.5, 11, 0.36), (61, 8.0, 1.5, 1.6, 12, 0.36),
           (21.5, 9.0, 1.9, 1.5, 13, 0.20), (47.5, 1.0, 1.75, 2.2, 16, 0.12),
           (5.0, 1.0, 2.6, 1.9, 14, 0.04)],
    gold=15.0,
    far_wl=38, far_cabins=[(13, 'a'), (21, 'b')],
    mid=dict(x0=0, x1=10, apex=23, eave=29, base=38, deck_x1=12, pane=(4, 32, 6, 35), wl=44),
    near=dict(x0=29, x1=47, apex=17, eave=27, base=43, side=70, deck_x0=26, wl=52,
              door=(31, 36, 33), windows=[(39, 45, 32, 38)], side_windows=[(50, 55, 32, 38), (58, 63, 32, 38)],
              chimney=(56, 12), attic=(37, 39, 23, 25), stilts=(28, 36, 45, 54, 62), ladder=30),
    boat=dict(x0=1, x1=30, bottom=43, start=5),
    rowboat=(40, 53),
    rack=dict(cx=14, top=43, lean=0.66),
    rock_top=59,
    gull=dict(c=(16.0, 5.5), r=(3.2, 0.5)),
)


def water_colour(L, x, y):
    """The inlet: light where it meets the far shore, deep teal green toward us."""
    t = (y - L['far_wl']) / (N - 1 - L['far_wl'])
    for (a, ca), (b, cb) in zip(WATER, WATER[1:]):
        if t <= b:
            return mix(ca, cb, max(0.0, (t - a) / (b - a)))
    return WATER[-1][1]


# ---- the peaks

def mountain(f, L, peak):
    """One sharp peak: a ridge runs down from its summit, parting the sunlit left face from the
    shaded right one, and gullies of snow fan out from the summit down both."""
    ax, ay, sl, sr, seed, haze = peak
    for x in range(N):
        dx = x + 0.5 - ax
        jag = 1.5 * (noise(x, 1, seed) - 0.5) * min(1.0, abs(dx) / 2) + 1.6 * (vnoise(x, 0, 3.0, seed) - 0.5)
        top = ay + abs(dx) * (sl if dx < 0 else sr) + (jag if abs(dx) > 1 else 0)
        for y in range(max(0, int(round(top))), L['far_wl']):
            d = y - ay
            ridge = ax + 0.14 * d + 1.1 * math.sin(d * 0.42 + seed)
            lit = x + 0.5 < ridge
            # where this pixel lies in the fan from the summit: -1 the left edge .. 1 the right
            fan = (x + 0.5 - ridge) / (d / (sl if lit else sr) + 1.6)
            g = vnoise(fan * 7.0 + 20, d * 0.10, 1.0, seed + 40)
            snow = g > 0.56 + 0.10 * smoothstep((y - ay) / 34.0) and y - top >= 1
            sun = smoothstep(1.15 - d / min(L['gold'], 0.5 * (L['far_wl'] - ay))) if lit else 0.0
            if snow:
                c = mix('#B4C6E0', '#FFE6AC', sun) if lit else '#7189B4'
            else:
                fold = 0.5 * (vnoise(fan * 5.0 + 9, d * 0.2, 1.0, seed + 50) - 0.5)
                c = mix(mix('#5A6480', '#E09A50', sun), '#2E3A58', 0.25 + fold) if lit else \
                    mix('#34405F', '#222C48', 0.5 + fold)
            if y - top < 1 and lit:
                c = mix(c, '#FFD890', 0.65 * max(sun, 0.25))            # the edge the sun catches
            foot = smoothstep((y - (L['far_wl'] - 12)) / 14.0)
            c = mix(c, '#9FB2C8', min(0.75, haze + 0.22 * foot))
            f[(x, y)] = c


FAR = {
    'a': ["..rrrr.",
          ".rrrrrr",
          "rrrrrrR",
          "wddddDw",
          "wdgddDw",
          "ppppppp"],
    'b': [".rrrr..",
          "rrrrrr.",
          "Rrrrrrr",
          "wddddDw",
          "wddgdDw",
          "ppppppp"],
}
FAR_COLOURS = {'r': '#37405A', 'R': '#2C344C', 'd': '#BC3C30', 'D': '#8E2A2A', 'w': '#E6DCCB', 'g': '#FFD060',
               'p': '#8A7058'}


def far_shore(f, L):
    """The far shore: a low strip of rock and winter grass with two small cabins on short stilts."""
    wl = L['far_wl']
    for x in range(N):
        h = 2 + int(2.2 * vnoise(x, 0, 4.0, 81))
        for y in range(wl - h, wl):
            top = y == wl - h
            f[(x, y)] = '#9A8A58' if top else '#57584E' if noise(x // 2, y, 82) > 0.4 else '#454B50'
        f[(x, wl - 1)] = '#333E48'
    for (x0, kind) in L['far_cabins']:
        rows = FAR[kind]
        wk.sprite(f, x0, wl - 1 - len(rows), rows, FAR_COLOURS)
        for x in (x0, x0 + 3, x0 + 6):
            f[(x, wl - 1)] = '#A88862'


# ---- cabins

def glow_pane(x, y, x0, x1, y0, y1, warm):
    """A pane's colour: lamplight hottest low in the middle, amber at its edges; dusk glass at warm 0."""
    u = abs(x - (x0 + x1) / 2) / max(1.0, (x1 - x0) / 2)
    v = (y - y0) / max(1, y1 - y0)
    lit = mix(mix(GOLD_HOT, GOLD, 0.35 + 0.5 * u), AMBER, 0.45 * (1 - v))
    dim = mix(GLASS, '#7C93AC', 0.5 * (1 - v))
    ember = '#B8783C'                                                    # through a low ember, never grey
    return mix(dim, ember, warm / 0.45) if warm < 0.45 else mix(ember, lit, (warm - 0.45) / 0.55)


def window(f, box, warm, trim, mullion=True):
    """A window: a white frame round two panes side by side, parted by one slim upright."""
    x0, x1, y0, y1 = box
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            edge = x in (x0, x1) or y in (y0, y1)
            f[(x, y)] = trim if edge else glow_pane(x, y, x0 + 1, x1 - 1, y0 + 1, y1 - 1, warm)
    if mullion:
        cols = [(x0 + x1) // 2] if (x1 - x0) % 2 == 0 else []
        for x in cols:
            for y in range(y0 + 1, y1):
                f[(x, y)] = mix(f[(x, y)], WOOD, 0.62)


def gable(f, x0, x1, apex, eave, base, roof_lit, lit=True):
    """A cabin's gable end: upright red boards under a white bargeboard, white corner boards."""
    ax = (x0 + x1) / 2
    half = (x1 - x0) / 2
    for x in range(x0 - 1, x1 + 2):
        edge = int(round(apex + abs(x - ax) * (eave - apex) / half))
        if 0 <= x < N:
            f[(x, edge - 1)] = roof_lit if x <= ax else mix(roof_lit, '#22304A', 0.35)
            f[(x, edge)] = WHITE if x <= ax else mix(WHITE, WHITE_SHADE, 0.6)
            if abs(x - ax) > 1 and x0 <= x <= x1:
                f[(x, edge + 1)] = mix(WHITE, WHITE_SHADE, 0.5) if eave - apex > 8 else RED_DARK
        if x < x0 or x > x1:
            continue
        for y in range(edge + (2 if abs(x - ax) > 1 else 1), base + 1):
            c = mix(RED_LIT, RED, 0.15 + 0.5 * (y - apex) / (base - apex))
            if (x - x0) % 3 == 2:
                c = mix(c, RED_DARK, 0.28)                              # the gap between boards
            if y - edge <= 2:
                c = mix(c, RED_DARK, 0.45)                              # shade under the bargeboard
            if x in (x0, x1):
                c = WHITE if x == x0 else mix(WHITE, WHITE_SHADE, 0.4)
            f[(x, y)] = c


def near_cabin(L, warm):
    """The near cabin above its deck, with its story window lit by `warm`: {(x, y): colour}."""
    f = {}
    c_ = L['near']
    x0, x1, apex, eave, base, side = (c_[q] for q in ('x0', 'x1', 'apex', 'eave', 'base', 'side'))
    ax = (x0 + x1) / 2
    half = (x1 - x0) / 2
    ln = side - x1
    # the chimney, behind the ridge
    cx, cy = c_['chimney']
    for y in range(cy, apex + 2):
        for x in range(cx, cx + 4):
            f[(x, y)] = ('#D08A64', '#AE6850', '#844E4C', '#683F4A')[x - cx]
    for x in range(cx - 1, cx + 5):
        f[(x, cy)] = '#F2E2C8' if x < cx + 2 else '#B4B2BE'
    # the long wall, turned from the sun: deeper red
    for y in range(eave + 1, base + 1):
        for x in range(x1 + 1, side + 1):
            c = mix(RED, RED_DARK, 0.18 + 0.25 * (y - eave) / (base - eave))
            if (x - x1) % 3 == 0:
                c = mix(c, RED_DARK, 0.4)
            if y == eave + 1:
                c = mix(RED_DARK, '#2A1020', 0.4)
            f[(x, y)] = WHITE_SHADE if x == side else c
    # the turf roof: winter grass, gold along the ridge where the sun skims it
    for y in range(apex - 1, eave + 1):
        xl = ax + (y - apex) * half / (eave - apex)
        for x in range(int(math.ceil(xl)), int(math.floor(xl + ln)) + 2):
            t = (y - apex) / (eave - apex)
            tuft = vnoise(x + 0.5 * y, y * 1.6, 1.9, 91)
            c = mix('#A99B48', '#5E7040', smoothstep(0.15 + 1.1 * t))
            c = mix(c, '#33483A', 0.75 * max(0.0, tuft - 0.42) / 0.58 + 0.25 * t)
            if y <= apex:
                c = mix('#E2C468', '#A99B48', tuft)
            f[(x, y)] = c
    for x in range(int(ax), int(ax + ln) + 1):
        if noise(x, 3, 92) > 0.62 and not cx - 1 <= x <= cx + 4:
            f[(x, apex - 2)] = '#B9A552'                                # a tuft standing above the ridge
    for x in range(x1 + 1, side + 2):
        f[(x, eave)] = mix(WHITE, WHITE_SHADE, 0.75)                   # the eaves board
    gable(f, x0, x1, apex, eave, base, '#CDB45A')
    # the door, with its white frame and a small pane
    dx0, dx1, dy = c_['door']
    for y in range(dy, base + 1):
        for x in range(dx0, dx1 + 1):
            frame = x in (dx0, dx1) or y == dy
            f[(x, y)] = WHITE if frame else mix(DOOR, '#3A7478', 0.6 if x == dx0 + 1 else 0.1)
    f[(dx1 - 1, (dy + base) // 2 + 1)] = GOLD                          # its handle
    for b in c_['windows']:
        window(f, b, warm, WHITE)
    for b in c_['side_windows']:
        window(f, b, 1.0, WHITE_SHADE)
    if c_['attic']:
        window(f, (c_['attic'][0] - 1, c_['attic'][1] + 1, c_['attic'][2] - 1, c_['attic'][3] + 1), 0.0, WHITE, False)
    return {q: c for q, c in f.items() if 0 <= q[0] < N and 0 <= q[1] < N}


def rock(f, x, y, above, seed, cool=0.0):
    """One pixel of shore rock: dark blue-grey in broad facets, its top edge in the sun."""
    g = vnoise(x + 0.6 * y, y * 1.5, 2.6, seed)
    c = '#4C5468' if g > 0.6 else '#394258' if g > 0.36 else '#2A3248'
    if above:
        c = '#A8947C' if g > 0.4 else '#7E7876'
    f[(x, y)] = mix(c, '#12343E', cool)


def under_deck(f, x0, x1, deck, wl, stilts, seed, rock_from):
    """What stands under a cabin: the deck's lit edge, the shaded rock behind, and the stilts."""
    for x in range(x0, x1 + 1):
        f[(x, deck)] = WOOD_LIT if (x - x0) % 4 else WOOD
        f[(x, deck + 1)] = WOOD_DARK
    for x in range(rock_from, x1 + 1):
        edge = wl - 1 + (1 if vnoise(x, 2, 2.0, seed) > 0.6 else 0)
        top = deck + 2 + max(0, 3 - (x - rock_from))
        for y in range(top, edge):
            rock(f, x, y, False, seed, 0.35)
    for x in stilts:
        for y in range(deck + 1, wl + 1):
            f[(x, y)] = mix(WOOD_LIT, WOOD, 0.3 + 0.1 * (y - deck))
            if 0 <= x + 1 <= x1 and y < wl:
                f[(x + 1, y)] = WOOD_DARK


def near_base(L):
    """The near cabin's deck, stilts, railing and ladder."""
    f = {}
    c_ = L['near']
    deck, x0, wl = c_['base'] + 1, c_['deck_x0'], c_['wl']
    under_deck(f, x0, N - 1, deck, wl, c_['stilts'], 101, c_['x0'] + 5)
    # the porch's railing, at the deck's open end
    for y in range(deck - 4, deck):
        f[(x0, y)] = WOOD_LIT
    for x in range(x0, c_['x0']):
        f[(x, deck - 4)] = '#E2B47C'
        f[(x, deck - 2)] = WOOD
    # the ladder down to the water
    lx = c_['ladder']
    for y in range(deck, wl + 2):
        f[(lx, y)] = f[(lx + 3, y)] = WOOD_LIT
        if (y - deck) % 2 == 1:
            f[(lx + 1, y)] = f[(lx + 2, y)] = WOOD
    return {q: c for q, c in f.items() if 0 <= q[0] < N and 0 <= q[1] < N}


def mid_cabin(L):
    """The cabin at the left edge, gable on, with a dark slate roof and one glowing pane."""
    f = {}
    m = L['mid']
    gable(f, m['x0'], m['x1'], m['apex'], m['eave'], m['base'], '#4C5670')
    px0, py0, px1, py1 = m['pane']
    window(f, (px0 - 1, px1 + 1, py0 - 1, py1 + 1), 0.9, WHITE, False)
    g = {}
    deck = m['base'] + 1
    under_deck(g, 0, m['deck_x1'], deck, m['wl'], (1, 6, 11), 111, 0)
    g.update(f)
    return {q: c for q, c in g.items() if 0 <= q[0] < N and 0 <= q[1] < N}, \
           {q: c for q, c in f.items() if 0 <= q[0] < N}


# ---- the drying rack

# dried cod hung by the tail, slim and headless: a small tail at the pole, a narrow wrist, a
# body two pixels wide, a taper to a point. Two lengths, 'a' the lit side and 'b' the shaded.
FISH = {5: ["ab", ".b", "aa", "ab", "a."],
        6: ["ab", ".b", "aa", "ab", "ab", "a."]}
# dry straw and grey-tan, each with a cooler shadow side, all well below the white trim
FISH_TONES = [('#BCA680', '#988468'), ('#A0968A', '#7C7A80'), ('#B09A76', '#887A6A'), ('#8E8E92', '#6E7080')]
# the two poles: rows below the apex, reach either side, and each fish's length and tone
POLES = [(3, 4, [(5, 1), (6, 0)]),
         (10, 9, [(5, 0), (5, 3), (6, 2), (5, 1), (6, 0)])]


def rack(L, rocks):
    """The open timber drying frame on the near rocks: two sloping timbers leaning together in
    an A, its far pair in shade a pixel behind, and two poles across it with a fringe of cod."""
    f = {}
    cx, top = L['rack']['cx'], L['rack']['top']

    def timber(x0, side, c):
        for d in range(0, N - top):
            q = (x0 + side * int(round(d * L['rack']['lean'])), top + d)
            if q in rocks:
                break
            f[q] = c
    timber(cx + 1, -1, WOOD_DARK)
    timber(cx + 1, 1, WOOD_DARK)
    for (down, reach, catch) in POLES:
        for x in range(cx - reach, cx + reach + 1):
            f[(x, top + down)] = WOOD
        for i, (length, tone) in enumerate(catch):
            a, b = FISH_TONES[tone]
            x = cx - (3 * len(catch) - 1) // 2 + 3 * i
            wk.sprite(f, x, top + down + 1, FISH[length], {'a': a, 'b': b})
    timber(cx, -1, '#E0B57C')
    timber(cx, 1, WOOD_LIT)
    return {q: c for q, c in f.items() if 0 <= q[0] < N and 0 <= q[1] < N}


def near_rocks(L):
    """The smooth rocks in the near left corner that the drying rack stands on."""
    f = {}
    top = L['rock_top']
    for x in range(0, 30):
        y0 = top + 0.9 * (vnoise(x, 0, 3.5, 121) - 0.5) * 2 + max(0.0, (x - 19) / 2.6) ** 1.35
        for y in range(int(round(y0)), N):
            rock(f, x, y, y == int(round(y0)), 122)
    return f


# ---- boats

BOAT = [".......LL..",
        ".......LL..",
        ".RRRR..m...",
        ".cccg..m...",
        ".cccg..m...",
        "ttttttttttt",
        ".bbbbbbbbb.",
        "..ddddddd.."]
BOAT_COLOURS = {'L': '#FFE07C', 'R': '#8C3A30', 'c': '#EBD9BC', 'g': '#FFD884', 'm': '#4A3430', 't': '#E2AE6C',
                'b': '#95592F', 'd': '#5C3426'}

ROWBOAT = ["o..........oo",
           "ooiiiiiiiiooo",
           ".hhhHhhhHhhh.",
           "..kkkkkkkkk.."]
ROWBOAT_COLOURS = {'o': '#F0C88C', 'i': '#6A4430', 'h': '#C07C44', 'H': '#A86636', 'k': '#6C4028'}


def boat_place(L, k):
    """Where the boat's stern is at frame k, or None while it is out of sight."""
    b = L['boat']
    s = k - b['start']
    return b['x0'] + s if 0 <= s <= b['x1'] - b['x0'] else None


def lay_boat(f, L, k, water_at):
    """The fishing boat, its broken reflection and its wake, on one frame (behind the cabins)."""
    b = L['boat']
    s = k - b['start']
    if s < 0:
        return
    wl = b['bottom'] + 1
    stern = b['x0'] + min(s, b['x1'] - b['x0'])
    late = max(0, s - (b['x1'] - b['x0']))
    x_now = b['x0'] + s
    shore_x = L['mid']['deck_x1']               # nothing of it shows on the water under the left cabin
    # the wake: a soft V opening astern, thinning as it goes, gone soon after the boat is in
    ease = max(0.0, 1 - late / 6.0)
    for d in range(0, 13):
        x = x_now - d
        a = 0.62 * (1 - d / 13.0) * ease
        for y in {wl + d // 4, wl - 1 - d // 4}:
            if (x, y) in f and shore_x < x < N and y >= L['far_wl'] + 1 and a > 0.03:
                f[(x, y)] = mix(f[(x, y)], FOAM, a)
    if late:
        return
    # the reflection: the hull's shade, and the lantern's gold let down the water
    for j, (i0, i1, a) in enumerate(((1, 9, 0.6), (2, 8, 0.38))):
        for i in range(i0, i1 + 1):
            q = (stern + i, wl + j)
            if q in f and q[0] > shore_x:
                f[q] = mix(f[q], '#4A3028', a)
    for j, a in enumerate((0.65, 0.5, 0.6, 0.35, 0.3)):
        for i in (7, 8):
            q = (stern + i, wl + j)
            if q in f and q[0] > shore_x:
                f[q] = mix(f[q], '#FFC85C', a)
    wk.sprite(f, stern, b['bottom'] - len(BOAT) + 1, BOAT, BOAT_COLOURS)


# ---- the water's reflections

def mirrored(src, wl, squash, k, x, y, amp, wave, foot=None):
    """What the water at (x, y) mirrors of src at frame k, as (colour, cover), swaying sideways
    by under a pixel once a loop; squash shortens the mirror. foot: the row below the source's
    lowest, where a cabin on stilts begins (its mirror starts at the water's edge)."""
    j = y - wl
    sy = int(round((foot or wl) - 1 - j / squash))
    # still at the water's edge; in fifths of a pixel, so the palette holds every step of it
    sway = amp * min(1.0, j / 3.0) * math.sin(2 * math.pi * (k / FRAMES + j / wave))
    fx = x + round(sway * 5) / 5
    x0 = math.floor(fx)
    t = fx - x0
    a, b = src.get((x0, sy)), src.get((x0 + 1, sy))
    if a is None and b is None:
        return None, 0.0
    if a is None:
        return b, t
    if b is None:
        return a, 1 - t
    return mix(a, b, t), 1.0


def broken(x, y, seed):
    """How much of a reflection this row keeps: calm water broken by flat dashes of clear teal."""
    if y % 3 == 0:
        return 0.25 if vnoise(x, y * 3, 3.0, seed) > 0.42 else 0.8
    return 1.0


def water(L, k, land, cabins, rooms):
    """The inlet at frame k: the far shore and peaks faintly, the cabins' red and gold clearly."""
    f = {}
    wl = L['far_wl']
    for y in range(wl, N):
        for x in range(N):
            c = water_colour(L, x, y)
            m, cov = mirrored(land, wl, 0.75, k, x, y, 0.4, 9.0)
            if m:
                c = mix(c, m, 0.5 * cov * max(0.0, 1 - (y - wl) / 17.0) * broken(x, y, 131))
            for src, w0, foot, squash, s, fade in (
                    (cabins, L['mid']['wl'], L['mid']['base'] + 1, 0.8, 0.32, 6.0),
                    (rooms, L['near']['wl'], L['near']['base'] + 1, 0.72, 0.8, 34.0)):
                if y < w0:
                    continue
                m, cov = mirrored(src, w0, squash, k, x, y, 0.75, 7.0, foot)
                if m:
                    if min(wk.rgb(m)) > 150:
                        m = mix(m, '#7FA09E', 0.6)                  # white trim comes back softly
                    c = mix(c, m, s * cov * max(0.0, 1 - (y - w0) / fade) * broken(x, y, 132))
            if noise(x // 4, y, 133) > 0.86 and y % 2:
                c = mix(c, '#8CC4B8', 0.16)                             # a still glint of sky
            f[(x, y)] = c
    return f


# ---- the light in the window

def window_warm(L, k):
    """The story window: it warms over eight frames as the boat draws near, stays lit while it
    goes in, and eases back before the loop ends."""
    b = L['boat']
    near = b['start'] + (b['x1'] - b['x0']) - 17
    return round(smoothstep((k - near) / 8.0) * (1 - smoothstep((k - 38) / 8.0)), 3)


GULL = ["w.....w",
        ".ww.ww.",
        "...g..."]


def paint(v):
    L = ART if v.art else FACE
    n = v.n
    wk.sky(v, STOPS, glow_at=SUN_GLOW)

    def sky(x, y):
        return wk.sky_at(STOPS, x, y, SUN_GLOW)

    land = {}
    for p in L['peaks']:
        mountain(land, L, p)
    far_shore(land, L)

    mid, mid_up = mid_cabin(L)
    base = near_base(L)
    rocks = near_rocks(L)
    drying = rack(L, rocks)

    # the chimney's smoke: a thin line that leans as it climbs, each pixel rising and fading once
    cx, cy = L['near']['chimney']
    cells = {}
    for i in range(0, 19):
        y = cy - 1 - i
        x = cx + 1.5 + 0.12 * i + 0.9 * math.sin(i * 0.45)
        if y >= 0:
            for q, w in (((int(x), y), 1.0 - (x % 1) * 0.5), ((int(x) + 1, y), 0.3 + (x % 1) * 0.6)):
                cells[q] = w * (1 - i / 20.0) * 0.95
    smoke = wk.veil_alpha(n, list(cells), lambda x, y: cells[(x, y)], lambda x, y: -(y - cy) / 26.0, 0.72)

    bird = None
    if L['gull']:
        g = L['gull']
        path = wk.orbit(n, g['c'][0], g['c'][1], g['r'][0], g['r'][1])
        bird = wk.glider(n, GULL, path, {'w': '#FBF6EA', 'g': '#8E98AC'},
                         lambda x, y: land.get((x, y)) or sky(x, y))

    out = []
    for k in range(n):
        warm = window_warm(L, k)
        house = near_cabin(L, warm)
        f = dict(land)
        f.update(water(L, k, land, mid_up, house))
        if bird:
            f.update(bird[k])
        lay_boat(f, L, k, water_colour)
        f.update(mid)
        f.update(base)
        f.update(house)
        # lamplight from the gable window on the porch boards below it
        for b in L['near']['windows']:
            for x in range(b[0], b[1] + 1):
                q = (x, L['near']['base'] + 1)
                f[q] = mix(f[q], GOLD, 0.45 * warm)
        rx, ry = L['rowboat']
        wk.sprite(f, rx, ry, ROWBOAT, ROWBOAT_COLOURS)
        for (x, y) in wk.line(rx - 1, ry, L['near']['ladder'] + 4, ry - 2):
            f[(x, y)] = '#D8C49A'                                       # its painter, to the ladder
        f.update(rocks)
        f.update(drying)
        wisp = {q: round(a * 7) / 7 for q, a in smoke[k].items()}        # few steps, for the palette
        f = wk.lay_veil(f, wisp, SMOKE, behind=sky)
        if not v.art:
            f = {q: c for q, c in f.items() if v.free(*q)}
        out.append({q: c for q, c in f.items() if 0 <= q[0] < N and 0 <= q[1] < N})
    wk.press(v, out, 'inlet', role='anim')


if __name__ == '__main__':
    _, problems, code = wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    wk.review(SLUG, face_keys=(0, 16, 26, 36), art_keys=(0, 16, 26, 36))
    wk.crop_view(SLUG, (8, 34, 48, 54), (8, 14, 20, 26, 32, 38), 'face', scale=8, name='crop-boat.png')
    wk.crop_view(SLUG, (0, 42, 25, 63), (0, 24), 'art', scale=16, name='crop-rack.png')
    wk.finish(problems, code)
