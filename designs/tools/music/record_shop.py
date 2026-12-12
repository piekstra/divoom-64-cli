"""record-shop: Record Shop, Music I: Late Night Radio's crate-digging night.

A small independent record shop late at night, seen from inside near the door. At the left
the shop window shows the night street (a lamp post up the road, the pavement), and in it
hangs a neon sign of our own plain tube letters, OPEN over LATE, OPEN in pink and LATE in
cyan. It faces the street, so from inside it reads backwards, each word and each letter
mirrored, as the back of a window sign does through the glass (MIRROR_SIGN = False draws it
the right way round, as a sign hung to face the room).
Its pink light falls on the window's frame, the wall beside it, the crates under it and in
a pool on the floorboards in front of them.

Three wooden crates of records stand along the front, two slats each, their records'
spines a row of muted colours above the rims and a sleeve faced out in each: a mustard
sleeve with a record peeking from it, a red one with a cream band, a teal one with a rust
sun (plain shapes, never real album art). Behind them the counter runs to the right: a
grey tabby cat asleep at its left end, curled with her tail wrapped round and its tip
hanging over the edge, a walnut turntable
with a black record and a red label turning in the middle, the tonearm's headshell on its
edge, and a small teal desk lamp at the right end whose warm light falls on the record.
Above the counter two posters of plain shapes hang on the wall; a third, a gig poster with
a black disc, hangs in the top-left corner beside the clock. At the right edge stands the
listening booth: a wooden cabinet with a glass door lit warm from a shaded bulb inside, a
pair of dark headphones on a hook seen three-quarter with a cord hanging, and a stool, with
a speaker on its roof in the top-right corner. A stack of records lies on the floor in
front of the counter. On the face the shop's dark upper wall (the kit's calm dark) runs off
the top edge behind the clock.

The loop is one bar of the tune (16 frames at 156 ms, 96 bpm). The record turns, its glint
going round once (so each groove lights once a loop); the two neon words hum slowly, out
of step, each breathing once a loop and never going dim, and their light on the room
breathes with them; the red sleeve in the middle crate tips forward over the rim as if
just flicked through (frame 5), lies there (frames 6-10) and rises again (frames 11-12);
the cat flicks the tip of her tail once (frames 7-12). No pixel changes faster than twice a
second, and nothing changes within three pixels of the clock's space.

The art version fills the wall over the window and the counter: a ceiling beam, two long
shelves of records running up to it (spines, a gap here and there, four sleeves faced
out), and a lamp with a teal shade hanging on a long cord over the turntable, its light
on the lower shelf, the posters and the counter.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import music_kit as mk  # noqa: E402
from music_kit import M, C, N, in_calm, mix, smoothstep  # noqa: E402

SLUG = 'record-shop'
FRAMES = 16
SPEED = 156          # a frame is a sixteenth at the tune's 96 bpm: the loop is one bar
META = {"title": "Record Shop", "category": "creative",
        "description": "A small record shop late at night: crates of vinyl, a record turning on the counter, "
                       "a lit listening booth and OPEN LATE in neon in the window. #vinyl #recordshop #pixelart"}
MIRROR_SIGN = True   # the sign faces the street, so from inside it reads backwards

mk.register_ramps({
    # the shop's back wall under the calm dark: its step 3 is the kit's dark at row 26
    'shop_wall':    ['#07050E', '#0D0918', '#130D22', '#1A1230', '#22183C', '#2C1F48', '#382852', '#46325C',
                     '#563E66', '#684C70', '#7C5C7A'],
    # sleeves' muted colours
    'shop_mustard': ['#120D04', '#1E1607', '#2C200A', '#3C2C0E', '#4E3A12', '#624A16', '#785C1C', '#8E6E24',
                     '#A6822E', '#BE973C', '#D6AE50'],
    'shop_teal':    ['#041010', '#071A1A', '#0B2424', '#103030', '#163C3C', '#1E4A48', '#285A56', '#346A64',
                     '#427C74', '#548E84', '#68A296'],
    'shop_rust':    ['#120605', '#1E0B08', '#2C110C', '#3C1810', '#4E2014', '#622A18', '#78341E', '#8E4024',
                     '#A44E2C', '#BA5E36', '#D07040'],
    'shop_olive':   ['#0C0C05', '#151508', '#1F1F0C', '#2A2A10', '#363614', '#44441A', '#545320', '#646228',
                     '#767430', '#8A863A', '#9E9846'],
    'shop_slate':   ['#08090E', '#0E1018', '#141822', '#1C202E', '#24293A', '#2E3446', '#3A4054', '#484E62',
                     '#585E72', '#6A7084', '#7E8498'],
    'shop_plum':    ['#0E060C', '#180A14', '#240F1E', '#301428', '#3E1A34', '#4C2140', '#5C2A4E', '#6C345C',
                     '#7E406C', '#924E7E', '#A65E90'],
    # the cat: a grey tabby
    'shop_tabby':   ['#0A0A0C', '#141417', '#1F1F23', '#2B2B30', '#38383E', '#47474E', '#58585F', '#6B6B73',
                     '#808089', '#9898A0', '#B2B2BA'],
})

# ---- the layout

WIN = (0, 27, 25, 46)          # the shop window: x0, y0 (its header), x1 (its jamb), y1 (its sill's front)
GLASS = (0, 29, 23, 44)
COUNTER = (26, 54, 41)         # x0, x1, the row of its top's back edge
BOOTH = (55, 14, 63, 60)       # x0, y0 (its cornice), x1, y1 (its foot)
RIM = 55                       # the crates' front rim
FLOOR = 61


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


# ---- the back wall and the posters on it

def back_wall(v):
    """The wall under the calm dark, as a material, so the lights fall on it."""
    for y in range(26, N):
        for x in range(N):
            if not v.art and in_calm(x, y):
                continue
            put(v, x, y, M('shop_wall', 3.0 + 0.5 * smoothstep((y - 26) / 20.0), 0.45))


POSTER_CORNER = [          # a gig poster: a black disc on mustard, a band where its type would be
    "mmmmmm",
    "mmKKmm",
    "mKKKKm",
    "mKKrKm",
    "mKKKKm",
    "mmKKmm",
    "mmmmmm",
    "mmmmmm",
    "pppppp",
    "mmmmmm",
    "mcccmm",
    "mmmmmm",
]
POSTER_SUN = [             # a pink sun on teal over a cream band
    "tttttt",
    "ttpptt",
    "tppppt",
    "tppppt",
    "ttpptt",
    "tttttt",
    "cccccc",
]
POSTER_SPLIT = [           # mustard and plum split on the diagonal
    "mmmmmP",
    "mmmmPP",
    "mmmPPP",
    "mmPPPP",
    "mPPPPP",
    "PPPPPP",
]
POSTER_INK = {'m': M('shop_mustard', 4.0, 0.7), 'K': M('vinyl', 1.4, 0.5), 'r': M('lacquer', 5.0, 0.7),
              'p': M('shop_rust', 4.6, 0.7), 'c': M('ivory', 5.0, 0.7), 't': M('shop_teal', 3.6, 0.7),
              'P': M('shop_plum', 4.0, 0.7)}


def posters(v):
    """The gig poster in the top-left corner and two over the counter, each with its shadow."""
    for (x0, y0, rows) in ((2, 5, POSTER_CORNER), (28, 27, POSTER_SUN), (35, 28, POSTER_SPLIT)):
        paint_grid(v, grid(x0, y0, rows), POSTER_INK)
        for i in range(len(rows[0])):
            put(v, x0 + i, y0 + len(rows), M('shop_wall', 1.4, 0.3))     # its shadow on the wall


# ---- the window, the street beyond it and the neon sign

def street(v):
    """The night street through the glass: a navy sky, the building across, a street lamp's
    glow at the left, the pavement and a kerb."""
    x0, y0, x1, y1 = GLASS
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            c = mix('#0A0E2A', '#141A3E', (y - y0) / (y1 - y0))
            if y >= 32:
                c = mix('#0E0B20', '#151028', (y - 32) / 10.0)
            if y >= 43:
                c = '#24223A' if y == 43 else '#17152A'
            put(v, x, y, C(c))
    for y in range(31, 44):
        put(v, 1, y, C('#1E1A30'))                                       # a lamp post across the street
    put(v, 1, 30, C('#FFE2A0'))
    put(v, 2, 30, C('#C89A58'))
    mk.halo(v, 1.5, 30, 5, '#8A6A48', strength=0.5, plane=v.base)
    for (x, y) in ((21, 29), (20, 30), (22, 29), (23, 30), (22, 31)):  # the glass catching the room's light
        p = v.base.get(x, y)
        if p and p[0] == 'c':
            put(v, x, y, C(mix(p[1], '#8C7CA8', 0.35)))


def frame(v):
    """The window's header, its jamb at the right and its sill (the window runs on past the
    panel's left edge)."""
    x0, y0, x1, y1 = WIN
    for x in range(x0, x1 + 1):
        put(v, x, y0, M('wood', 2.8, 0.5))
        put(v, x, y0 + 1, M('wood', 1.4, 0.4))
        put(v, x, y1 - 1, M('wood', 4.4, 1.0))
        put(v, x, y1, M('wood', 2.2, 0.6))
    for y in range(y0, y1 - 1):
        put(v, x1 - 1, y, M('wood', 3.2, 0.9))
        put(v, x1, y, M('wood', 1.6, 0.5))


# tube letters, 5 rows: '#' a tube
LETTERS = {
    'O': [".##.", "#..#", "#..#", "#..#", ".##."],
    'P': ["###.", "#..#", "###.", "#...", "#..."],
    'E': ["####", "#...", "###.", "#...", "####"],
    'N': ["#..#", "##.#", "#.##", "#..#", "#..#"],
    'L': ["#..", "#..", "#..", "#..", "###"],
    'A': [".##.", "#..#", "####", "#..#", "#..#"],
    'T': ["###", ".#.", ".#.", ".#.", ".#."],
}
SIGN_ROWS = (31, 38)           # OPEN's top row, LATE's


def word(text, x0, y0, mirror=False):
    """The tube pixels of a word, its top-left at (x0, y0); mirrored, as seen from behind."""
    glyphs = [LETTERS[ch] for ch in text]
    width = sum(len(g[0]) for g in glyphs) + len(glyphs) - 1
    px = set()
    x = 0
    for g in glyphs:
        for j, row in enumerate(g):
            for i, ch in enumerate(row):
                if ch == '#':
                    px.add((x + i, j))
        x += len(g[0]) + 1
    if mirror:
        px = {(width - 1 - i, j) for (i, j) in px}
    return {(x0 + i, y0 + j) for (i, j) in px}, width


def sign_tubes():
    """OPEN over LATE, each centred in the glass."""
    gx0, _, gx1, _ = GLASS
    out = []
    for text, y in zip(('OPEN', 'LATE'), SIGN_ROWS):
        _, w = word(text, 0, 0)
        x0 = gx0 + (gx1 - gx0 + 1 - w + 1) // 2
        px, _ = word(text, x0, y, MIRROR_SIGN)
        out.append(px)
    return out


# ---- the crates of records along the front

SPINES = ['shop_mustard', 'shop_teal', 'shop_rust', 'ivory', 'shop_olive', 'shop_plum', 'shop_slate',
          'lacquer', 'shop_teal', 'shop_mustard', 'shop_slate', 'shop_rust', 'ivory', 'shop_plum', 'shop_olive']
CRATES = [(0, 13), (15, 28), (30, 44)]
# sleeves faced out: (x0, ground, shape, ink); the one in the middle crate tips forward
FACED = [(3, 'shop_mustard', 'disc', 'vinyl'), (36, 'shop_teal', 'sun', 'shop_rust')]
TIPPER = (18, 'lacquer', 'band', 'ivory')
SLEEVE = 7                     # a sleeve's size


def crates(v):
    """Each crate: a front of two slats between corner posts, its records' spines above the
    rim in muted colours, a dark one (a gap, a black inner sleeve) every few."""
    for ci, (x0, x1) in enumerate(CRATES):
        for x in range(x0, x1 + 1):
            r = SPINES[(x * 7 + ci * 4) % len(SPINES)]
            for y in range(RIM - 6, RIM):
                top = y == RIM - 6
                put(v, x, y, M(r, 3.8 if top else 2.8 - 0.2 * (y - (RIM - 6)), 0.9 if top else 0.6))
            if (x * 3 + ci) % 5 == 0:
                for y in range(RIM - 5, RIM):
                    put(v, x, y, M('vinyl', 0.8, 0.3))
        for x in range(x0, x1 + 1):
            post = x in (x0, x1)
            grain = 0.3 * ((x * 7 + ci) % 3 == 0)
            for y in range(RIM, FLOOR):
                if post:
                    p = M('wood', 2.6 if y > RIM else 4.0, 0.7)
                elif y in (RIM, RIM + 3):
                    p = M('wood', 5.2 - grain, 1.0)            # each slat's top edge in the light
                elif y == RIM + 2:
                    p = M('vinyl', 0.6, 0.2)                    # the gap between the slats
                else:
                    p = M('wood', 3.6 - grain, 0.8)
                put(v, x, y, p)


def sleeve_px(x0, y0, w, h, ground, shape, ink):
    """A sleeve's face, w x h from (x0, y0): {(x, y): material}, plain shapes only (a record
    peeking out, a sun, a band)."""
    out = {}
    for j in range(h):
        for i in range(w):
            u, t = (i + 0.5) / w, (j + 0.5) / h
            p = M(ground, 4.0, 0.8)
            if shape == 'disc' and math.hypot(u - 0.62, t - 0.5) < 0.36:
                p = M(ink, 1.6, 0.6) if math.hypot(u - 0.62, t - 0.5) > 0.1 else M('lacquer', 5.0, 0.8)
            elif shape == 'sun' and math.hypot(u - 0.5, t - 0.7) < 0.34 and t < 0.72:
                p = M(ink, 5.0, 0.8)
            elif shape == 'band' and j in (1, 2):
                p = M(ink, 5.0 if j == 1 else 4.0, 0.8)
            out[(x0 + i, y0 + j)] = p
    return out


def faced(v):
    for (x0, ground, shape, ink) in FACED:
        for (x, y), p in sleeve_px(x0, RIM - SLEEVE, SLEEVE, SLEEVE, ground, shape, ink).items():
            put(v, x, y, p)


# the tipping sleeve's poses (rows of it showing, how far below the rim its foot is, its face's
# step and how squarely it faces the light): it leans out over the crate's front, its top
# toward us and down, its face turning away from the light and its top edge catching it.
# Half-tipped, its face keeps the upright sleeve's colour, so no pixel dips dark on its way
# between the upright face and the lit edge: each changes in one step each way.
TIP_POSES = {0: (SLEEVE, 0, 4.0, 0.8), 1: (5, 0, 4.0, 0.8), 2: (4, 1, 2.2, 0.5)}
TIP = [0, 0, 0, 0, 0, 1, 2, 2, 2, 2, 2, 1, 1, 0, 0, 0]


def tipper_frames(v):
    """The red sleeve in the middle crate each frame: upright, then tipped toward us. It keeps
    the light of the loop's first frame and does not breathe with the sign's hum: the hum can
    tip one of its pixels over a palette step for a single frame, a flicker on top of its own
    change."""
    x0, ground, shape, ink = TIPPER
    out = []
    for k in range(FRAMES):
        h, drop, step, recv = TIP_POSES[TIP[k]]
        f = {}
        if TIP[k] == 0:
            px = sleeve_px(x0, RIM - h, SLEEVE, h, ground, shape, ink)
        else:
            px = {(x0 + i, RIM - h + drop + j): (M(ground, 6.4, 1.0) if j == 0 else M(ground, step, recv))
                  for i in range(SLEEVE) for j in range(h)}
        for (x, y), p in px.items():
            f[(x, y)] = v.colour(p, x, y, 0)
        out.append(f)
    return out


# ---- the counter, the turntable, the lamp and the cat

def counter(v):
    """The counter: its top's back edge, its lit front edge, the lip's shadow and a front of
    plain panels down to the floor."""
    x0, x1, top = COUNTER
    for x in range(x0, x1 + 1):
        put(v, x, top, M('wood', 3.6, 0.8))
        put(v, x, top + 1, M('wood', 5.0, 1.0))
        put(v, x, top + 2, M('wood', 2.6, 0.6))
        put(v, x, top + 3, M('wood', 1.0, 0.3))
        for y in range(top + 4, FLOOR):
            panel = (x - x0) % 7 in (0, 6) or y in (top + 4, FLOOR - 1)
            put(v, x, y, M('wood', 1.6 if panel else 2.6, 0.5))


PLINTH = (37, 51, 33, 40)      # x0, x1, its top face's back row, its front's last row
RECORD = (43.2, 36.0, 5.3, 2.75)


def turntable(v):
    """A walnut turntable seen from a little above: its top face, a lit front edge, the
    tonearm from a pivot at the back right, its feet on the counter."""
    x0, x1, y0, y1 = PLINTH
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            if y == y1:
                p = M('wood', 2.0, 0.5)
            elif y == y1 - 1:
                p = M('wood', 5.6, 1.0)
            else:
                p = M('wood', 3.4 + 0.25 * (y - y0), 0.8)
            put(v, x, y, p)
    for (x, y), p in TONEARM.items():
        put(v, x, y, p)


# the tonearm: its pivot at the back right, the arm, and the headshell on the record's edge
TONEARM = {(50, 33): M('chrome', 7.0, 0.5), (50, 34): M('chrome', 3.6, 0.4), (49, 33): M('chrome', 4.0, 0.4),
           (49, 35): M('chrome', 5.4, 0.4), (48, 36): M('chrome', 5.4, 0.4), (47, 37): M('chrome', 6.6, 0.5)}


def record_frames(v):
    """The record each frame: grooves, a red label, and a glint going round once a loop."""
    cx, cy, rx, ry = RECORD
    out = []
    for k in range(FRAMES):
        f = {}
        phi = 2 * math.pi * k / FRAMES
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                u, w = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
                r = math.hypot(u, w)
                if r > 1.0 or (x, y) in TONEARM:
                    continue
                th = math.atan2(w, u)
                if r < 0.3:
                    c = '#D04830'
                else:
                    groove = 0.5 + 0.5 * math.cos(r * 16)
                    c = mix('#08080C', '#1A1A24', groove)
                    if r > 0.86:
                        c = mix(c, '#2A2A36', 0.6)
                    g = max(0.0, math.cos(th - phi)) ** 8 * smoothstep((r - 0.35) / 0.3)
                    c = mix(c, '#E6E6F4', 0.95 * g)
                f[(x, y)] = c
        out.append(f)
    return out


LAMP_AT = (52, 31)


def lamp(v):
    """A small desk lamp at the counter's right end, its shade bent toward the turntable."""
    rows = [
        ".SSS",
        "SSSs",
        "Bb.a",
        "...a",
        "...a",
        "...a",
        "...a",
        "...a",
        "..aa",
        ".AAA",
    ]
    paint_grid(v, grid(LAMP_AT[0] - 1, LAMP_AT[1], rows),
               {'S': M('shop_teal', 5.0, 1.0), 's': M('shop_teal', 3.0, 0.5),
                'B': C(mk.LAMP[0]), 'b': C(mk.LAMP[2]), 'a': M('brass', 3.4, 0.8), 'A': M('brass', 4.6, 1.0)})


CAT_AT = (26, 35)
CAT = [                    # a grey tabby curled asleep: pointed ears, her head tucked at the left,
    ".E..E......",         # stripes across her back, the lamp's light along its top, and her
    ".EEEErrr...",         # tail wrapped round the front
    "EEEEEGsGrr.",
    "EEEEgGsGsGr",
    ".EEgGGsGsGg",
    "..gGGGGGGGg",
    ".ttutttuttg",
]
CAT_LEGEND = {'E': M('shop_tabby', 6.2, 1.0), 'G': M('shop_tabby', 5.0, 0.8), 'g': M('shop_tabby', 3.2, 0.5),
              's': M('shop_tabby', 2.4, 0.6), 'r': C('#E6C89C'), 't': M('shop_tabby', 5.8, 0.9),
              'u': M('shop_tabby', 2.8, 0.6)}
# her tail, hanging over the counter's edge: its pixels in each pose (resting, lifting, curled)
TAIL = {0: [(27, 42), (27, 43), (27, 44), (27, 45), (28, 46)],
        1: [(27, 42), (27, 43), (27, 44), (28, 45), (29, 45)],
        2: [(27, 42), (27, 43), (28, 44), (29, 44), (30, 43)]}
TAIL_POSE = [0, 0, 0, 0, 0, 0, 0, 1, 2, 2, 2, 2, 1, 0, 0, 0]


def cat(v):
    """The cat asleep at the counter's left end (her tail is its own moving layer)."""
    paint_grid(v, grid(CAT_AT[0], CAT_AT[1], CAT), CAT_LEGEND)


def tail_frames(v):
    """Her tail's tip each frame: it hangs, lifts and curls, and hangs again."""
    out = []
    for k in range(FRAMES):
        f = {}
        for i, (x, y) in enumerate(TAIL[TAIL_POSE[k]]):
            f[(x, y)] = v.colour(M('shop_tabby', 5.6 if i < 3 else 3.0, 0.8), x, y, k)
        out.append(f)
    return out


# ---- the listening booth

GLASS_B = (56, 19, 62, 45)


def booth(v):
    """The listening booth at the right edge: a wooden cabinet, its glass door lit from a bulb
    inside, headphones on a hook, a stool, the door's lower panel and its handle."""
    x0, y0, x1, y1 = BOOTH
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(v, x, y, M('wood', 2.2 if x == x0 else 3.0, 0.6))
    for x in range(x0, x1 + 1):
        put(v, x, y0, M('wood', 5.0, 1.0))
        put(v, x, y0 + 1, M('wood', 3.4, 0.8))
        put(v, x, y0 + 2, M('wood', 1.2, 0.4))
    gx0, gy0, gx1, gy1 = GLASS_B
    for y in range(gy0, gy1 + 1):
        for x in range(gx0, gx1 + 1):
            d = math.hypot((x - 59.5) * 0.7, y - gy0 - 1)
            t = max(0.0, 1 - d / 28.0)
            put(v, x, y, C(mix('#3E200E', '#F4BC6C', t ** 1.1)))
    # a shaded bulb at the top, and a pair of headphones on a hook, seen three-quarter: a dark
    # band, the near cup large, the far one small behind it, a cord hanging from the near cup
    lamp_and_phones = [
        "..SSSS.",
        "..sBBs.",
        ".......",
        ".......",
        "...h...",
        "..bbb..",
        ".b...b.",
        ".b...b.",
        ".CC..c.",
        ".CC..c.",
        ".KK....",
        "..w....",
        "..w....",
        "...w...",
        "...w...",
        "....w..",
    ]
    paint_grid(v, grid(gx0, gy0, lamp_and_phones),
               {'S': C('#2A1C14'), 's': C('#4A3220'), 'B': C(mk.LAMP[0]), 'h': C('#2A1A10'),
                'b': C('#1E1410'), 'C': C('#4A1216'), 'c': C('#3A0E12'), 'K': C('#2A0A0C'),
                'w': C('#2A1A12')})
    # a stool to sit on and listen
    stool = [
        ".tTTt.",
        "..d.d.",
        "..d.d.",
        ".dd.dd",
        ".d...d",
    ]
    paint_grid(v, grid(57, 39, stool), {'T': C('#6A4022'), 't': C('#4A2C18'), 'd': C('#2E1A10')})
    # the lower panel and the handle
    for y in range(gy1 + 1, y1 + 1):
        for x in range(gx0, gx1 + 1):
            put(v, x, y, M('wood', 3.8 if y == gy1 + 1 else 2.6, 0.7))
    put(v, x0, 41, M('brass', 7.0, 1.0))          # the handle, on the door's edge
    put(v, x0, 42, M('brass', 4.0, 1.0))


def speaker(v):
    """A speaker on top of the booth, its cone toward the room."""
    rows = [
        "SSSSSSS",
        "SsssssS",
        "SsKKKsS",
        "SsKkKsS",
        "SsKKKsS",
        "SsssssS",
        "SSSSSSS",
    ]
    paint_grid(v, grid(56, 7, rows), {'S': M('vinyl', 3.6, 0.7), 's': M('vinyl', 2.0, 0.5),
                                      'K': M('vinyl', 4.6, 0.9), 'k': M('chrome', 5.0, 1.0)})


STACK = [                  # a stack of records on the floor, their sleeves' edges out of line
    ".aaaaaaa",
    "bbbbbbb.",
    ".ccccccc",
    "dddddddd",
    "eeeeeee.",
]


def stack(v):
    """A stack of records lying on the floor in front of the counter."""
    legend = {'a': M('shop_mustard', 4.4, 1.0), 'b': M('shop_slate', 3.4, 0.8), 'c': M('ivory', 3.6, 0.8),
              'd': M('shop_rust', 3.2, 0.8), 'e': M('shop_teal', 2.8, 0.7)}
    paint_grid(v, grid(46, FLOOR - 5, STACK), legend)


def floor(v):
    """Floorboards along the front, their joints staggered."""
    for y in range(FLOOR, N):
        for x in range(N):
            seam = (x + 3 * (y - FLOOR)) % 9 == 0
            put(v, x, y, M('wood', 1.4 if seam else 2.4, 0.6))


# ---- the art version: shelves of records up to the ceiling, and a lamp hanging over the counter

SHELVES = (11, 21)             # each shelf board's top row
SHELF_X = (10, 53)
# sleeves faced out on the shelves: (x0, shelf, ground, shape, ink)
SHELF_FACED = [(17, 0, 'shop_plum', 'disc', 'vinyl'), (40, 0, 'shop_olive', 'sun', 'shop_mustard'),
               (28, 1, 'ivory', 'disc', 'vinyl'), (47, 1, 'shop_slate', 'sun', 'shop_rust')]
PENDANT = (44, 24)             # the shade's top middle


def ceiling(v):
    """The art version's ceiling beam along the top."""
    for x in range(N):
        put(v, x, 0, M('wood', 1.0, 0.3))
        put(v, x, 1, M('wood', 2.2, 0.5))
        put(v, x, 2, M('shop_wall', 1.6, 0.3))


def upper_shelves(v):
    """Two long shelves of records along the wall: spines in muted colours, a gap or a
    leaning record here and there, and sleeves faced out among them."""
    x0, x1 = SHELF_X
    for si, board in enumerate(SHELVES):
        for x in range(x0, x1 + 1):
            r = SPINES[(x * 5 + si * 7) % len(SPINES)]
            gap = (x * 7 + si * 3) % 17 == 0
            for y in range(board - 7, board):
                if gap:
                    continue
                top = y == board - 7
                put(v, x, y, M(r, 3.4 if top else 2.4 - 0.12 * (y - board + 7), 0.8 if top else 0.5))
            if (x * 3 + si) % 5 == 0 and not gap:
                for y in range(board - 6, board):
                    put(v, x, y, M('vinyl', 0.8, 0.3))
            put(v, x, board, M('wood', 4.6, 1.0))
            put(v, x, board + 1, M('wood', 2.0, 0.5))
            put(v, x, board + 2, M('shop_wall', 1.6, 0.3))
        for bx in (x0 + 2, x1 - 2):
            put(v, bx, board + 2, M('brass', 2.4, 0.6))        # the brackets
        for (sx, s, ground, shape, ink) in SHELF_FACED:
            if s == si:
                for (x, y), p in sleeve_px(sx, board - SLEEVE, SLEEVE, SLEEVE, ground, shape, ink).items():
                    put(v, x, y, p)


def pendant(v):
    """A lamp on a long cord, its shade a dome over the counter; its bulb is a fixed light."""
    px, py = PENDANT
    for y in range(3, py):
        put(v, px, y, M('vinyl', 2.0, 0.5))
    rows = [
        "..k..",
        ".SSS.",
        "SSSSS",
        "sbBbs",
    ]
    paint_grid(v, grid(px - 2, py, rows), {'k': M('brass', 3.0, 0.8), 'S': M('shop_teal', 4.4, 1.0),
                                           's': M('shop_teal', 2.6, 0.6), 'b': C(mk.LAMP[2]), 'B': C(mk.LAMP[0])})


# ---- the picture

def paint(v):
    mk.backdrop(v, mk.WALL)
    back_wall(v)
    posters(v)
    floor(v)
    street(v)
    frame(v)
    booth(v)
    speaker(v)
    counter(v)
    turntable(v)
    lamp(v)
    cat(v)
    crates(v)
    faced(v)
    stack(v)
    if v.art:
        ceiling(v)
        upper_shelves(v)
        pendant(v)
        mk.light(v, PENDANT[0], PENDANT[1] + 5, 20, 3.0, tint='lamp', tint_share=0.2)
    open_hum = mk.hum(FRAMES, depth=0.18, cycles=1, seed=1, speed_ms=SPEED)
    late_hum = mk.hum(FRAMES, depth=0.18, cycles=1, seed=4, speed_ms=SPEED)
    mk.light(v, 11, 33, 30, 2.4, tint='pink', tint_share=0.3, levels=open_hum)
    mk.light(v, 11, 40, 24, 1.6, tint='cyan', tint_share=0.2, levels=late_hum)
    mk.light(v, 12, 63, 18, 2.6, tint='pink', tint_share=0.45, levels=open_hum, squash=2.2)   # on the floor
    mk.light(v, 47, 35, 15, 3.4, tint='lamp', tint_share=0.25)
    mk.light(v, 59, 44, 12, 2.0, tint='lamp', tint_share=0.2)
    t_open, t_late = sign_tubes()
    v.anim('neon_open', mk.neon(v, FRAMES, t_open, 'pink', levels=open_hum), role='light', lit=False)
    v.anim('neon_late', mk.neon(v, FRAMES, t_late, 'cyan', levels=late_hum), role='light', lit=False)
    v.anim('record', record_frames(v), lit=False)
    v.anim('tail', tail_frames(v), lit=False)
    v.anim('sleeve', tipper_frames(v), lit=False)


# ---- review sheets

OUT = os.path.join(mk.DESIGNS, SLUG)
MOMENTS = (0, 4, 8, 12)


def rendered(art=False):
    import json
    path = os.path.join(OUT, 'art', 'scene.json') if art else os.path.join(OUT, 'scene.json')
    with open(path) as fh:
        sc = json.load(fh)
    return mk.render_frames(sc)


def moments(frames=MOMENTS, name='zoom-moments.png', art=False, scale=8, cols=None):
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


def crop(box, frames=tuple(range(FRAMES)), name='zoom-crop.png', scale=12, art=False, cols=8):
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
    if '--unmirrored' in sys.argv:      # the sign as one hung to face the room
        MIRROR_SIGN = False
    mk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=KEEP)
    if '--quick' not in sys.argv:
        print(moments())
        print(moments(name='zoom-moments-art.png', art=True))
        print(crop((34, 30, 54, 44), name='zoom-turntable.png'))
        print(crop((14, 46, 30, 60), frames=(0, 4, 5, 6, 10, 11, 12, 13), name='zoom-sleeve.png', scale=12))
        print(crop((22, 34, 34, 47), frames=(0, 6, 7, 8, 11, 12, 13, 15), name='zoom-tail.png', scale=12))
        print(crop((50, 4, 63, 61), frames=(0,), name='zoom-booth.png', scale=8, cols=1))
