"""mardi-gras-parade: a parade float creeps at night along a street of the old quarter on
Mardi Gras, under the lacy wrought-iron balconies of two townhouses hung with purple, green
and gold.

The float is our own: a giant smiling sun in papier-mache, gold with orange rays, its eyes
closed in a smile, rosy cheeks, bulbs at the tips of its long rays, standing on a purple
dais on a purple bed trimmed in gold, with a green garland swagged along its side, gold
rosettes, a row of chasing lights along its rail, rounded ends and a gold fringe hiding its
wheels. Behind it two old-quarter townhouses stand still, a dusty rose one on the left and a
teal one on the right, each with few, large parts and calm stucco between them: a tall
French door lit warm between green shutters folded back, a cast-iron balcony across it (a
pale top rail and lace of slender balusters and lit diamonds over the dark wall and the lit
glass behind), a lit door on the ground floor and a gas lamp on a curled bracket. Fans of
bunting hang under the rose house's balcony and a fern in a basket from the teal house's
eaves; strands of beads hang on both railings. At the bottom four players of a brass band
march ahead of the float, seen from behind and dark against its light: band caps, the backs
of their heads, white collars, the float's gold along the caps and shoulders, and their
brass raised and shining: a sousaphone's big bell over one player's head and its tube round
him, a bass drum with a cymbal, a trombone's slide, a trumpet.

The story, 20 frames at 200 ms: the street keeps still and the float holds its place. The sun
nods a pixel down and back once a loop; a glow runs round its long rays, each ray's bulb
lighting in turn; the bulbs along the bed's rail chase toward its front, each lit one frame
in four; the fringe sways every five frames. The band steps every five frames, alternate
players dipping a pixel, the bass drum's mallet coming down on the step, the trombone's slide
going out and back, the trumpet tipping up. At frame 2 a purple strand is thrown from the
bed's left end and arcs up onto the rose house's railing, landing at frame 9 on the purple
strand already caught there; at frame 12 a green one arcs up to the right onto the teal
house's, landing at frame 19. A landing swings the caught strand's foot a pixel and back and
glints on the rail, so the loop ends as it began. On the face the houses rise only to a
cornice under the date, the beads arc below it, and a thin new moon hangs in the top left
corner (Mardi Gras 2027 falls three days after the new moon). In the art version each house
has a top storey with a second balcony, the sky with its stars and the moon shows between
them over the float, and the strands fly high to the top balconies.

No pixel flashes faster than COMFORT_HZ (1.7 a second); the fastest, the chasing bulbs, flash
1.25 times a second.

Helpers of its own a kit could use: french_door(), balcony() (cast-iron lace that reads at
1x), bunting(), fern(), Toss with flying_beads() and hanging_beads() (thrown strands that land
on strands already caught, so a loop closes), band_frames() with stamp() (players seen from
behind), comfort() and flash_map() (the fastest any one pixel flashes and where, after
Firecracker Gate's), calm_margin(), moments(), crop() and strip20() (zooms to look with)."""
import json
import math
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lanterns_kit as lk  # noqa: E402
from lanterns_kit import M, C, N  # noqa: E402

SLUG = 'mardi-gras-parade'
FRAMES = 20
SPEED = 200
COMFORT_HZ = 1.7     # no pixel flashes faster than this (the series allows lk.MAX_HZ)
META = {"title": "Mardi Gras", "category": "holiday",
        "description": "A float with a giant smiling sun creeps at night under the lacy iron balconies of "
                       "two old townhouses, beads flying up to their rails and a brass band marching ahead. "
                       "#mardigras #parade #pixelart"}

lk.register_ramps({
    # Mardi Gras purple: bunting, the float's bed, beads
    'mg_purple': ['#10061A', '#1A0A2A', '#28103E', '#381654', '#4A1E6C', '#5E2886', '#74329E', '#8A40B4',
                  '#A052C8', '#B86ADA', '#D08CEA'],
    # Mardi Gras green: bunting, the float's garland, beads
    'mg_green':  ['#041006', '#06190A', '#0A2610', '#0F3616', '#15481C', '#1C5C22', '#25722A', '#308834',
                  '#3E9E3C', '#52B448', '#6CCA5C'],
    # dusty rose plaster: the first house's walls
    'mg_plaster': ['#140A0E', '#1E1015', '#2A161C', '#381D24', '#47252D', '#572E37', '#693842', '#7C434D',
                   '#904F59', '#A45D66', '#B86C74'],
    # sea-green plaster: the second house's walls
    'mg_teal':   ['#061010', '#0A1817', '#0F2220', '#152D2A', '#1C3A36', '#244743', '#2D5651', '#37655F',
                  '#42766F', '#4F877F', '#5D9A91'],
    # warm brown skin: the band's faces and hands
    'mg_skin':   ['#1A0E0A', '#28160F', '#3A2015', '#4C2B1C', '#603724', '#74442D', '#8A5236', '#A06242',
                  '#B6744F', '#C8885E'],
})

# fixed colours that give light: bulbs on the float, a bead's glint
BULB = ['#FFFBE8', '#FFE7A0', '#FFC45A', '#C98A3A', '#7A4A22']      # lit .. off
BEAD_GLINT = {'purple': '#F0D8FF', 'green': '#DCFFC8', 'gold': '#FFFBE0'}
BEAD = {'purple': ('mg_purple', 9.6, 7.0), 'green': ('mg_green', 9.4, 7.0), 'gold': ('gilt', 8.4, 6.0)}


# ---- the street: two old-quarter townhouses, standing still behind the float

# Rows of the face, where the houses rise only to the cornice under the date. In the art
# version each house has a top storey and a second balcony over it, and between their tops
# the sky shows over the float.
ROOF = 26                          # the face's cornice (its lit edge)
BALC = dict(rail=36, deck=42)      # the balcony on the face's storey: its top rail, its deck
BALC_ART = dict(rail=18, deck=24)  # art only: the top storey's balcony
DOOR_UP = (29, 41)                 # the French doors behind the balcony: fanlight .. sill
GROUND = 45                        # the ground floor's first row, under the brackets
KERB = 56                          # the kerb's lit edge; the gutter and the road under it
DOOR_W = 7
MG_STILE = ('#E0A060', '#C47E44')  # the French doors' meeting stiles, a soft line in the glow
HOUSES = [
    # the rose house on the left: its door, balcony and lamp near the left edge, a plain wall
    # running in behind the float; in the art version its top storey reaches row `top_art`
    dict(name='rose', x0=0, x1=31, wall='mg_plaster', step=5.0, door=4, lamp=13, balc=(0, 16),
         top_art=4, tower=(0, 22), door_art=9, swag=('mg_purple', 'gilt', 'mg_green')),
    dict(name='teal', x0=32, x1=63, wall='mg_teal', step=5.2, door=53, lamp=50, balc=(47, 63),
         top_art=8, tower=(41, 63), door_art=12, swag=('mg_green', 'gilt', 'mg_purple')),
]
FERN = (49, 28)                    # the fern's basket hangs from the teal house's eaves here

lk.register_ramps({
    # pale cast iron: the balconies' lace, painted a pale stone grey, catching the light
    'mg_iron': ['#0E0E12', '#18181E', '#24242B', '#323239', '#424248', '#55545A', '#6A686C',
                '#807D7F', '#979392', '#AEA9A5', '#C6C0BA'],
})


def wall(v, h, top):
    """A house's stucco from row `top` down to the kerb, a little uneven, shadowed under
    its cornice and under its balconies' decks."""
    decks = [BALC['deck']] + ([BALC_ART['deck']] if v.art else [])
    for y in range(top, KERB):
        shade = -1.4 if y in (top + 1, top + 2) else 0.0
        for d in decks:
            if y in (d + 1, d + 2):
                shade = min(shade, -1.6 if y == d + 1 else -0.8)
        for x in range(h['x0'], h['x1'] + 1):
            if v.art and y < ROOF and not h['tower'][0] <= x <= h['tower'][1]:
                continue
            lk.put(v, x, y, M(h['wall'], h['step'] + shade + 0.4 * (lk.noise(x, y, 5 + h['x0']) - 0.5), 0.8))


def cornice(v, x0, x1, y, wallramp, step):
    """A cornice across a house's top: a lit moulding, a row of dentils, a shadow."""
    for x in range(x0, x1 + 1):
        lk.put(v, x, y, M(wallramp, step + 3.0, 0.9))
        lk.put(v, x, y + 1, M(wallramp, step + (1.2 if x % 2 else -1.4), 0.8))
        lk.put(v, x, y + 2, M(wallramp, step - 2.2, 0.6))


def french_door(v, x0, top, bottom, behind_rail=None, shutters=True):
    """A tall French door open on a lit room, framed in dark wood between two green
    louvred shutters folded back against the wall: an arched fanlight, a transom, two
    leaves of panes with glazing bars, brighter at the top; the panes behind a railing are
    a step dimmer."""
    rows = bottom - top + 1
    for j in range(rows):
        y = top + j
        for i in range(DOOR_W):
            x = x0 + i
            edge = i in (0, DOOR_W - 1)
            if j == 0:
                p = None if edge else M('teak', 2.6, 0.6)
            elif j == 1:
                p = M('teak', 2.6, 0.6) if edge else C(lk.WINDOW[1 if i == 3 else 2])
            elif j == 2 or j == rows - 1:
                p = M('teak', 3.0, 0.6)
            elif edge:
                p = M('teak', 2.4, 0.6)
            elif i == 3:
                p = C(MG_STILE[0 if j < rows // 2 else 1])
            elif (j - 2) % 4 == 0:
                p = C(MG_STILE[1])                       # a glazing bar
            else:
                dim = behind_rail is not None and y >= behind_rail
                p = C(lk.WINDOW[(2 if j < 6 else 3) + (1 if dim else 0)])
            if p:
                lk.put(v, x, y, p)
        if shutters and 1 <= j < rows - 1:
            for s, x in ((0, x0 - 2), (1, x0 - 1), (1, x0 + DOOR_W), (0, x0 + DOOR_W + 1)):
                lk.put(v, x, y, M('jade', (4.6 if j % 2 else 3.6) - 0.6 * s, 0.8))
    lk.put(v, x0 + 3, top - 1, M('mg_iron', 7.0, 0.8))     # a keystone over the arch


def balcony(v, x0, x1, rail, deck):
    """A cast-iron balcony: a pale top rail, three rows of lace (a slender baluster every
    4 px, a lit diamond and its drop between), a bottom rail, the deck's lit edge and its
    shadowed underside, a scrolled bracket under each end."""
    for x in range(x0, x1 + 1):
        lk.put(v, x, rail, M('mg_iron', 9.0, 0.9))
        u = (x - x0) % 4
        for j in range(4):
            y = rail + 1 + j
            if u == 0:
                c = M('mg_iron', 6.6, 0.8)
            elif u == 2 and j in (0, 2):
                c = M('mg_iron', 8.2 if j == 0 else 7.0, 0.9)
            elif u in (1, 3) and j == 1:
                c = M('mg_iron', 7.6, 0.9)
            elif u == 2 and j == 3:
                c = M('mg_iron', 5.6, 0.8)
            else:
                continue
            lk.put(v, x, y, c)
        lk.put(v, x, rail + 5, M('mg_iron', 6.0, 0.8))
        lk.put(v, x, deck, M('mg_iron', 7.8, 0.9))
        lk.put(v, x, deck + 1, M('ink', 2.2, 0.5))
    for bx, side in ((x0 + 1, 1), (x1 - 1, -1)):
        for (dx, dy) in ((0, 2), (0, 3), (side, 3), (side, 4), (2 * side, 4)):
            lk.put(v, bx + dx, deck + dy, M('mg_iron', 5.0, 0.7))


def bunting(v, x0, x1, y, ramps):
    """Fans of bunting hung under a balcony's deck, each 7 px wide: purple, gold and green
    bands, pleated."""
    for f0 in range(x0, x1 - 5, 8):
        for j, (ramp, w) in enumerate(zip(ramps, (7, 5, 3))):
            for i in range(w):
                x = f0 + (7 - w) // 2 + i
                lk.put(v, x, y + j, M(ramp, (6.4 if (x + j) % 2 else 5.4) - 0.3 * j, 0.9))
        lk.put(v, f0 + 3, y + 3, M('gilt', 7.6, 0.9))                 # a gold tassel


def fern(v, x, y):
    """A Boston fern in a basket on a chain from the eaves, its fronds spilling down."""
    for j in range(3):
        lk.put(v, x, y + j, M('ink', 4.4, 0.6))
    basket = y + 5
    for i in range(-2, 3):
        lk.put(v, x + i, basket, M('teak', 5.0 if i < 1 else 3.8, 0.8))
        lk.put(v, x + i, basket + 1, M('teak', 3.4, 0.6))
    fronds = [(-1, 3), (0, 3), (1, 3), (-2, 4), (-1, 4), (0, 4), (1, 4), (2, 4), (-3, 5), (3, 5),
              (-3, 6), (3, 6), (-4, 7), (-2, 7), (2, 7), (4, 7), (-4, 8), (4, 8), (-3, 9), (3, 9)]
    for (dx, dy) in fronds:
        lk.put(v, x + dx, y + dy, M('mg_green', 7.6 - 0.3 * dy + (0.8 if dx < 0 else 0), 0.8))


def ground_floor(v, h):
    """The ground floor: tall lit doors under a fanlight like the ones upstairs, and a gas
    lamp on a curled bracket from the wall."""
    d = h['door']
    french_door(v, d, GROUND + 2, KERB - 1, shutters=False)
    lx = h['lamp']
    side = 1 if lx > d else -1
    wallx = lx - side * 2
    lk.put(v, wallx, GROUND + 1, M('mg_iron', 4.0, 0.7))
    lk.put(v, wallx + side, GROUND, M('mg_iron', 4.0, 0.7))
    lk.put(v, lx, GROUND, M('ink', 3.0, 0.6))
    for (dx, dy, c) in ((0, 1, M('ink', 3.6, 0.6)), (-1, 2, M('ink', 3.0, 0.6)), (1, 2, M('ink', 3.0, 0.6)),
                        (0, 2, C(lk.FLAME[1])), (-1, 3, C(lk.FLAME[3])), (0, 3, C(lk.FLAME[0])),
                        (1, 3, C(lk.FLAME[3])), (0, 4, M('ink', 3.2, 0.6))):
        lk.put(v, lx + dx, GROUND + dy, c)


def street(v):
    """Paint the houses, the kerb and the road into the version's scene."""
    for h in HOUSES:
        top = h['top_art'] if v.art else ROOF
        wall(v, h, top + 1 if v.art else ROOF)
        t0, t1 = h['tower'] if v.art else (h['x0'], h['x1'])
        if v.art:
            cornice(v, t0, t1, top, h['wall'], h['step'])
            french_door(v, h['door'], h['door_art'], BALC_ART['deck'] - 1, behind_rail=BALC_ART['rail'])
            balcony(v, h['balc'][0], h['balc'][1], BALC_ART['rail'], BALC_ART['deck'])
            # the lower part between the two tall fronts keeps the face's cornice
            inner = [x for x in range(h['x0'], h['x1'] + 1) if not t0 <= x <= t1]
            cornice(v, min(inner), max(inner), ROOF, h['wall'], h['step'])
        else:
            cornice(v, h['x0'], h['x1'], ROOF, h['wall'], h['step'])
        french_door(v, h['door'], DOOR_UP[0], DOOR_UP[1], behind_rail=BALC['rail'])
        balcony(v, h['balc'][0], h['balc'][1], BALC['rail'], BALC['deck'])
        ground_floor(v, h)
    a, b = HOUSES
    bunting(v, a['balc'][0] + 1, a['balc'][1], BALC['deck'] + 2, a['swag'])
    fern(v, FERN[0], FERN[1])
    # the party wall between them, a shadowed line
    for y in range((ROOF if not v.art else min(a['top_art'], b['top_art'])) + 1, KERB):
        if v.art and y < ROOF:
            continue
        lk.put(v, 31, y, M(a['wall'], a['step'] - 1.8, 0.6))
    for x in range(N):
        lk.put(v, x, KERB, M('paving', 6.6, 0.9))
        lk.put(v, x, KERB + 1, M('paving', 1.6, 0.6))
        for y in range(KERB + 2, N):
            lk.put(v, x, y, M('paving', 2.4 + 0.9 * ((x // 2 + y) % 2) + 0.3 * lk.noise(x, y, 9), 0.7))


def street_lights(v):
    """The lights the houses give: each French door's room light on its balcony and the
    wall round it, the ground floor's doors on the sidewalk, each gas lamp breathing very
    slowly (once a loop)."""
    for i, h in enumerate(HOUSES):
        cx = h['door'] + DOOR_W / 2
        doors = [(DOOR_UP[0] + DOOR_UP[1]) / 2, (GROUND + KERB) / 2 + 2]
        if v.art:
            doors.append((h['door_art'] + BALC_ART['deck']) / 2)
        for cy in doors:
            lk.Light(cx, cy, 9.0, 0.9, None, tint=0.35, colour=lk.WINDOW_TINT,
                     box=(h['door'], cy - 7, h['door'] + DOOR_W - 1, cy + 7)).apply(v)
        lk.Light(h['lamp'], GROUND + 3, 9.0, 1.3,
                 lk.breath(v.n, 0.05, 1, phase=0.4 * i, speed_ms=SPEED),
                 tint=0.7, colour=lk.CANDLE_TINT).apply(v)


# ---- the beads: thrown from the float's deck, they arc up and land on a balcony's rail

class Toss:
    """A strand thrown from the float: its colour, the frame it leaves the deck, frames in
    the air, where it leaves (x, y), where it lands (the left of a hanging strand on a top
    rail: x, rail row), how high its arc rises over the straight line."""

    def __init__(self, colour, k0, T, start, land, rise):
        self.colour, self.k0, self.T, self.start, self.land, self.rise = colour, k0, T, start, land, rise


# A strand caught on a railing, from its left end on the top rail: over the rail and down
# the lace's front in a loop, a bead (a pixel) at a time.
HANG = [(0, 0), (1, 0), (2, 0), (0, 1), (2, 1), (0, 2), (2, 2), (1, 3)]
# The strands hanging at frame 0, each (colour, x, rail row): every throw lands on one of
# them (the same colour), so the loop ends where it began.
STRANDS = {
    'face': [('purple', 2, 36), ('gold', 12, 36), ('gold', 49, 36), ('green', 58, 36)],
    'art': [('purple', 6, 18), ('gold', 12, 36), ('purple', 2, 36), ('green', 57, 18), ('gold', 49, 36),
            ('green', 58, 36)],
}
TOSSES = {
    'face': [Toss('purple', 2, 7, (20, 43), (2, 36), 7.0), Toss('green', 12, 7, (44, 43), (58, 36), 7.0)],
    'art': [Toss('purple', 2, 8, (20, 43), (6, 18), 9.0), Toss('green', 12, 8, (44, 43), (57, 18), 9.0)],
}
SWING = {0: 1, 1: 1, 2: -1, 3: 0}     # frames after a landing: how far the loop's foot swings


def bead_colour(colour, glint=False, shade=False):
    ramp, hi, lo = BEAD[colour]
    return BEAD_GLINT[colour] if glint else lk.ramp_colour(ramp, lo if shade else hi)


def flying_beads(v, tosses):
    """n frames of the strands in the air: a short unbroken chain of beads along each arc,
    its leading bead catching the light, each bead's underside a step darker."""
    frames = [dict() for _ in range(v.n)]
    for toss in tosses:
        x0, y0 = toss.start
        x1, y1 = toss.land[0] + 1, toss.land[1] - 1
        h = toss.rise
        for j in range(toss.T):
            k = (toss.k0 + j) % v.n
            t = (j + 0.8) / toss.T

            def at(tt):
                tt = max(0.0, tt)
                return (x0 + (x1 - x0) * tt, y0 + (y1 - y0) * tt - 4 * h * tt * (1 - tt))
            pts = []
            for i in range(8):
                px_, py_ = at(t - i * 0.04)
                p = (int(math.floor(px_)), int(math.floor(py_)))
                if pts and p == pts[-1]:
                    continue
                if pts and (abs(p[0] - pts[-1][0]) > 1 or abs(p[1] - pts[-1][1]) > 1):
                    pts.append(((p[0] + pts[-1][0]) // 2, (p[1] + pts[-1][1]) // 2))
                pts.append(p)
            pts = pts[:6]
            for p in pts:
                q = (p[0], p[1] + 1)
                if q not in pts and v.free(*q) and 0 <= q[0] < N and 0 <= q[1] < N:
                    frames[k][q] = bead_colour(toss.colour, shade=True)
            for i, p in enumerate(pts):
                if v.free(*p) and 0 <= p[0] < N and 0 <= p[1] < N:
                    frames[k][p] = bead_colour(toss.colour, glint=(i == 0))
    return frames


def hanging_beads(v, strands, tosses):
    """n frames of the strands caught on the rails: still, but the one a throw lands on
    swings its foot a pixel and back, and the new strand's glint shows on the rail."""
    frames = [dict() for _ in range(v.n)]
    for colour, sx, rail in strands:
        hit = [t for t in tosses if t.land == (sx, rail)]
        for k in range(v.n):
            sw, glint = 0, False
            for t in hit:
                after = (k - (t.k0 + t.T)) % v.n
                sw = SWING.get(after, sw)
                glint = glint or after in (0, 1)
            for i, (dx, dy) in enumerate(HANG):
                x = sx + dx + (sw if dy >= 2 else 0)
                shade = (dx + dy) % 2 == 1
                frames[k][(x, rail + dy)] = bead_colour(colour, glint=(glint and i == 1), shade=shade)
            frames[k][(sx + 1 + sw, rail + 4)] = BEAD_GLINT['gold']      # a gold medallion
    return frames


# ---- the float: a giant smiling sun on a purple dais, on a purple bed

SUN = (32.0, 36.5)     # the sun's middle (between columns 31 and 32)
SUN_R = 5.8
RAY_LONG, RAY_SHORT = 9.9, 7.9
BED = (16, 48)         # the bed's ends
DECK = 44              # the deck rail's row


def BOB(k):
    """How far the sun has nodded down in frame k: a pixel for half the loop, between the
    band's steps."""
    return 1 if 7 <= k < 17 else 0


def _in_tri(px, py, a, b, c):
    def s(p1, p2, p3):
        return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])
    d1, d2, d3 = s((px, py), a, b), s((px, py), b, c), s((px, py), c, a)
    neg = d1 < 0 or d2 < 0 or d3 < 0
    pos = d1 > 0 or d2 > 0 or d3 > 0
    return not (neg and pos)


def sun(px, k, dy=0):
    """The sun, `dy` px lower than SUN: 8 long pointed rays in orange, 8 short gold ones
    between, a gold face lit from the upper left, eyes closed in a smile, rosy cheeks, a wide
    smile. A glow runs round the long rays once a loop, each brightening in turn. Returns the
    long rays' tips, clockwise from the top."""
    cx, cy = SUN[0], SUN[1] + dy
    tips = []
    lit_ray = (k * 8) // FRAMES          # the long ray the glow is on (0 the top, clockwise)
    for i in range(16):
        ang = -math.pi / 2 + i * math.pi / 8
        long_ = i % 2 == 0
        r1 = RAY_LONG if long_ else RAY_SHORT
        half = 0.30 if long_ else 0.24
        a = (cx + SUN_R * 0.92 * math.cos(ang - half), cy + SUN_R * 0.92 * math.sin(ang - half))
        b = (cx + SUN_R * 0.92 * math.cos(ang + half), cy + SUN_R * 0.92 * math.sin(ang + half))
        tip = (cx + r1 * math.cos(ang), cy + r1 * math.sin(ang))
        lit = math.cos(ang + math.pi * 0.75) > 0.1        # the upper left side catches the light
        glow = long_ and i // 2 == lit_ray
        for y in range(int(cy - 11), int(cy + 12)):
            for x in range(int(cx - 11), int(cx + 12)):
                if _in_tri(x + 0.5, y + 0.5, a, b, tip):
                    if long_:
                        px[(x, y)] = C('#FFD070' if glow else '#FFB040' if lit else '#EC7C2C')
                    else:
                        px[(x, y)] = M('gilt', 7.8 if lit else 6.6, 0.6)
        if long_:
            tips.append((int(math.floor(tip[0] - 0.6 * math.cos(ang))),
                         int(math.floor(tip[1] - 0.6 * math.sin(ang)))))
    for y in range(int(cy - 8), int(cy + 8)):
        for x in range(int(cx - 8), int(cx + 8)):
            dxp, dyp = x + 0.5 - cx, y + 0.5 - cy
            d = math.hypot(dxp, dyp)
            if d <= SUN_R:
                light = (-dxp - dyp) / (SUN_R * 1.414)
                step = 7.6 + 1.3 * light - (1.3 if d > SUN_R - 0.9 else 0)
                px[(x, y)] = M('gilt', step, 0.4)
    ey = int(math.floor(cy))
    eye = M('gilt', 2.2, 0.2)
    for x0 in (28, 33):                                # eyes closed in a smile: two small arches
        px[(x0, ey - 1)] = eye
        px[(x0 + 1, ey - 2)] = eye
        px[(x0 + 2, ey - 1)] = eye
    px[(27, ey + 1)] = M('rose', 7.4, 0.3)             # cheeks
    px[(36, ey + 1)] = M('rose', 7.4, 0.3)
    mouth = M('lacquer', 3.0, 0.2)
    for (x, y) in ((29, 2), (30, 3), (31, 3), (32, 3), (33, 3), (34, 2)):
        px[(x, ey + y)] = mouth
    return tips


def bed(px, k):
    """The float's bed: a gold deck rail, a row of chasing lights on a purple band, a gold
    trim, a purple panel with a green garland swagged along it and gold rosettes, a gold
    fringe swaying over the wheels, its ends rounded with a rosette on each. Returns the
    bulbs' places."""
    x0, x1 = BED
    top = DECK
    # a purple dais with a gold edge that the sun stands on, hiding its lowest rays
    d0 = int(SUN[1]) + 6
    for y in range(d0, DECK):
        w = 5 + (y - d0)
        for x in range(32 - w, 32 + w):
            px[(x, y)] = M('gilt', 7.2, 0.8) if y == d0 else M('mg_purple', 4.6, 0.8)
    for x in range(x0 + 1, x1):
        px[(x, top)] = M('gilt', 7.6, 0.8)
    bulbs = []
    for x in range(x0, x1 + 1):
        px[(x, top + 1)] = M('mg_purple', 3.6, 0.7)
        px[(x, top + 2)] = M('gilt', 6.4, 0.8)
        for y in range(top + 3, top + 7):
            px[(x, y)] = M('mg_purple', 5.6 - 0.4 * (y - top - 3), 0.8)
        px[(x, top + 7)] = M('gilt', 6.8, 0.8)
        u = (x - x0) % 6
        gy = top + 3 + {0: 0, 1: 1, 2: 2, 3: 2, 4: 1, 5: 0}[u]
        px[(x, gy)] = M('mg_green', 6.8, 0.8)
        if u in (2, 3):
            px[(x, gy + 1)] = M('mg_green', 5.0, 0.8)
        if u == 0:
            px[(x, top + 3)] = M('gilt', 8.4, 0.8)
        if (x - x0) % 3 == 1:
            bulbs.append((x, top + 1))
    sway = (k // 5) % 2
    for x in range(x0, x1 + 1):
        ln = 2 if (x + sway) % 2 else 3
        for j in range(ln):
            px[(x, top + 8 + j)] = M('gilt', (6.4 if (x + sway) % 2 else 5.2) - 1.0 * j, 0.7)
    # the bed's ends rounded, a gold rosette on each
    for (bx, side) in ((x1, 1), (x0, -1)):
        for y in (top + 1, top + 7):
            px.pop((bx, y), None)
        px[(bx, top + 4)] = M('gilt', 8.6, 0.8)
        px[(bx - side, top + 3)] = M('gilt', 7.0, 0.8)
        px[(bx - side, top + 5)] = M('gilt', 7.0, 0.8)
    return bulbs


def float_frames(v):
    """n frames of the float, creeping so slowly it keeps its place under the balconies: the
    sun nods a pixel and back once a loop; a glow runs round its long rays once a loop and
    their tip bulbs light with it;
    the bulbs along the bed chase toward its front (the right, the way it rolls), each lit
    one frame in four; the fringe sways a pixel every five frames."""
    out = []
    for k in range(v.n):
        px = {}
        tips = sun(px, k, BOB(k))
        bulbs = bed(px, k)
        f = {p: (c[1] if c[0] == 'c' else v.colour(c, p[0], p[1], k)) for p, c in px.items()}
        for i, (x, y) in enumerate(bulbs):
            f[(x, y)] = BULB[{0: 0, 1: 2, 2: 3, 3: 3}[(i - k) % 4]]
        lit_ray = (k * 8) // FRAMES
        for i, (x, y) in enumerate(tips):
            if (x, y) in f:
                f[(x, y)] = BULB[0 if i == lit_ray else 1 if i % 2 == 0 else 2]
        out.append(f)
    return out


# ---- the band: four players marching ahead of the float, seen from behind

# Their backs to us, they are dark against the float's light: white band caps lit along the
# crown, dark hair, a white collar, dark jackets whose shoulders catch the float's gold, and
# their brass raised and shining: a sousaphone's big bell over one player's head, its tube
# wrapped round him, a bass drum and its cymbal, a trombone's slide, a trumpet.
BAND_LEGEND = {
    'K': M('ink', 1.8, 0.3), 'H': M('ink', 0.8, 0.3), 'n': M('mg_skin', 3.6, 0.5),
    'w': M('paper', 8.0, 0.5), 'J': M('ink', 1.6, 0.3), 'j': M('ink', 3.0, 0.5),
    'r': M('brass', 5.6, 0.6), 'R': M('mg_purple', 5.4, 0.8),
    'B': M('brass', 8.2, 0.8), 'b': M('brass', 6.6, 0.8), 'q': M('brass', 4.8, 0.7), 'o': M('brass', 3.0, 0.5),
    'p': M('paper', 8.6, 0.6), 'P': M('paper', 6.8, 0.6),
    'Y': M('gilt', 8.4, 0.8), 'y': M('gilt', 6.4, 0.8), 'm': M('paper', 9.6, 0.6), 't': M('teak', 6.4, 0.8),
}

# a player from behind, 9 x 13, dark against the float: a band cap, its crown's edge and the
# shoulders' tops catching the float's gold, the back of the head, a white collar
PLAYER = ['..rrrrr..',
          '.KKKKKKK.',
          '..KKKKK..',
          '..HHHHH..',
          '..HHHHH..',
          '...HHH...',
          '...wnw...',
          '.rrJJJrr.',
          'rJJJJJJJr',
          'jJJJJJJJj',
          'jJJJJJJJj',
          'JJJJJJJJJ',
          'JJJJJJJJJ']

# instruments, each drawn at (dx, dy) from the player's top left
SOUSA_BELL = ['...BBBBB...',     # the bell, high over the head: its rim lit, the flare
              '.BBbbbbbBB.',     # darkening to its throat
              'BbbqqqqqbbB',
              'BbqqoooqqbB',
              '.bbqqoqqbb.',
              '..bbqqqbb..',
              '....bqb....',
              '....qb.....']
SOUSA_WRAP = [(0, 6), (1, 6), (1, 7), (2, 7), (3, 8), (4, 8), (5, 9), (6, 9), (7, 10), (8, 10)]
DRUM = ['.yYYYy.',              # the cymbal on top, the drum's head toward us at his side
        '.RRRRR.',
        'RpppPPR',
        'RppPPPR',
        'RppPPPR',
        'RpPPPPR',
        '.RRRRR.']
TROMBONE_BELL = ['.bB',
                 'bqB',
                 '.bB']


def stamp(px, x0, y0, rows, legend):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                px[(x0 + i, y0 + j)] = legend[ch]


BAND = [('sousa', 3), ('drum', 17), ('trombone', 31), ('trumpet', 45)]   # (instrument, x)
BAND_TOP = 51


def band_frames(v):
    """n frames of the band: every five frames they step, alternate players dipping a pixel,
    the bass drum's mallet coming down on the step, the trombone's slide going out and
    back, the trumpet tipping up."""
    out = []
    for k in range(v.n):
        px = {}
        step = (k // 5) % 2
        for idx, (kind, x) in enumerate(BAND):
            y = BAND_TOP + ((k // 5 + idx) % 2)
            if kind == 'sousa':
                stamp(px, x - 3, y - 7, SOUSA_BELL, BAND_LEGEND)
            stamp(px, x, y, PLAYER, BAND_LEGEND)
            if kind == 'sousa':
                for i, (dx, dy) in enumerate(SOUSA_WRAP):
                    px[(x + dx, y + dy + 2)] = BAND_LEGEND['B' if i % 3 == 0 else 'b']
            elif kind == 'drum':
                stamp(px, x + 6, y + 5, DRUM, BAND_LEGEND)
                if k % 5 in (0, 1):                      # the mallet down on the drum
                    px[(x + 13, y + 8)] = BAND_LEGEND['m']
                    px[(x + 12, y + 7)] = BAND_LEGEND['t']
                else:                                    # raised over the shoulder
                    px[(x + 10, y + 2)] = BAND_LEGEND['m']
                    px[(x + 10, y + 3)] = BAND_LEGEND['t']
                    px[(x + 9, y + 4)] = BAND_LEGEND['t']
            elif kind == 'trombone':
                stamp(px, x - 1, y + 2, TROMBONE_BELL, BAND_LEGEND)
                top = y - (5 if step else 3)             # the slide out, then in (under the bulbs)
                for yy in range(top + 1, y + 4):
                    px[(x + 7, yy)] = BAND_LEGEND['b']
                px[(x + 7, top)] = BAND_LEGEND['B']
                px[(x + 8, top)] = BAND_LEGEND['B']
                px[(x + 8, top + 1)] = BAND_LEGEND['q']
            elif kind == 'trumpet':
                if step:
                    pts = [(6, 3), (7, 2), (7, 1), (8, 0), (8, -1), (9, -1)]
                else:
                    pts = [(6, 3), (7, 2), (8, 1), (9, 0), (9, -1), (10, -1)]
                for i, (dx, dy) in enumerate(pts):
                    px[(x + dx, y + dy)] = BAND_LEGEND['B' if i >= len(pts) - 2 else 'b']
        out.append({p: v.colour(c, p[0], p[1], k) for p, c in px.items() if 0 <= p[0] < N and 0 <= p[1] < N})
    return out


# ---- the sky's corner: a thin new moon (Mardi Gras 2027 falls three days after the new moon)

def moon(v):
    cx, cy = (54, 2) if v.art else (5, 4)
    rows = ['.mM.',
            'm...',
            'm...',
            '.m..']
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != '.':
                v.back.put(cx + i - 1, cy + j - 1, C('#FFF1C8' if ch == 'M' else '#E8D6A8'))


# ---- painting a version

def paint(v):
    n = v.n
    name = 'art' if v.art else 'face'
    stops = lk.night_sky()
    lk.sky(v, stops, stars=12 if v.art else 6, star_y=26 if not v.art else 8, seed=21)
    moon(v)
    # the float's own glow on the houses round it
    lk.Light(32, 46, 22.0, 1.0, None, tint=0.45, colour=lk.WINDOW_TINT).apply(v)
    street_lights(v)
    street(v)
    tosses = TOSSES[name]
    fl = float_frames(v)
    hang = hanging_beads(v, STRANDS[name], tosses)
    beads = flying_beads(v, tosses)
    band = band_frames(v)
    parade = [dict() for _ in range(n)]
    for k in range(n):
        for layer in (hang, fl, beads, band):
            parade[k].update(layer[k])
    v.anim('parade', parade, lit=False)


# ---- looking at it

def _frames(sub=''):
    from lib import render_frames
    path = os.path.join(lk.DESIGNS, SLUG, sub, 'scene.json')
    sc = json.loads(pathlib.Path(path).read_text())
    return sc, path, render_frames(dict(sc, device_text=[]) if not sub else sc)


def moments(frames=(0, 3, 6, 10, 13, 16), name='zoom-moments'):
    """8x zooms of the loop's key frames, face (with the clock) and art, three to a row."""
    from PIL import Image
    from lib import render_frames
    for sub, suffix in (('', ''), ('art', '-art')):
        sc = json.loads(pathlib.Path(os.path.join(lk.DESIGNS, SLUG, sub, 'scene.json')).read_text())
        fr = render_frames(sc)
        cols = 3
        rows = (len(frames) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * 520 - 8, rows * 520 - 8), (40, 40, 40))
        for i, k in enumerate(frames):
            im = Image.fromarray(fr[k].astype('uint8')).resize((512, 512), Image.NEAREST)
            sheet.paste(im, ((i % cols) * 520, (i // cols) * 520))
        out = os.path.join(lk.DESIGNS, SLUG, name + suffix + '.png')
        sheet.save(out)
        print('wrote', out)


def crop(box, frames, scale=10, name='crop.png', sub=''):
    """Frames of the face (or the art version) cut to box (x0, y0, x1, y1), side by side."""
    from PIL import Image
    _, _, fr = _frames(sub)
    x0, y0, x1, y1 = box
    w, h = (x1 - x0 + 1) * scale, (y1 - y0 + 1) * scale
    sheet = Image.new('RGB', (len(frames) * (w + 6) - 6, h), (60, 60, 60))
    for i, k in enumerate(frames):
        im = Image.fromarray(fr[k][y0:y1 + 1, x0:x1 + 1].astype('uint8')).resize((w, h), Image.NEAREST)
        sheet.paste(im, (i * (w + 6), 0))
    out = os.path.join(lk.DESIGNS, SLUG, name)
    sheet.save(out)
    print('wrote', out)


def strip20(scale=3):
    """Every frame of the loop, face and art, five to a row (the kit's strip shows 16)."""
    from PIL import Image
    from lib import render_frames
    for sub, suffix in (('', ''), ('art', '-art')):
        sc = json.loads(pathlib.Path(os.path.join(lk.DESIGNS, SLUG, sub, 'scene.json')).read_text())
        fr = render_frames(sc)
        w = 64 * scale
        sheet = Image.new('RGB', (5 * (w + 4) - 4, 4 * (w + 4) - 4), (40, 40, 40))
        for k, f in enumerate(fr):
            im = Image.fromarray(f.astype('uint8')).resize((w, w), Image.NEAREST)
            sheet.paste(im, ((k % 5) * (w + 4), (k // 5) * (w + 4)))
        out = os.path.join(lk.DESIGNS, SLUG, 'strip20' + suffix + '.png')
        sheet.save(out)
        print('wrote', out)


def _lstar(fr):
    import numpy as np
    a = np.array(fr).astype(float) / 255.0
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    Y = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    L = np.where(Y > 0.008856, 116 * np.cbrt(Y) - 16, 903.3 * Y)
    return Y, L


def _flashes(series, thr):
    """The frames a pixel flashes in: a rise of thr L* from the lowest it fell to since its
    last flash, going once round the loop from its darkest frame."""
    n = len(series)
    start = int(min(range(n), key=lambda k: series[k]))
    low, lo, hi = True, series[start], series[start]
    out = []
    for i in range(1, n + 1):
        k = (start + i) % n
        val = series[k]
        if low:
            lo = min(lo, val)
            if val - lo >= thr:
                out.append(k)
                low, hi = False, val
        else:
            hi = max(hi, val)
            if hi - val >= thr:
                low, lo = True, val
    return out


def _series_flash_gap(L, n, thrs=(10, 20)):
    """The fewest frames between two flashes of one pixel, counting faint flashes (a rise
    of 10 L*) and strong ones (20) as comfort() does."""
    gap = n
    for thr in thrs:
        fl = _flashes(L, thr)
        if len(fl) >= 2:
            gap = min(gap, min((fl[(i + 1) % len(fl)] - fl[i]) % n or n for i in range(len(fl))))
    return gap


def comfort(sub=''):
    """How hard the loop is on the eye: the fastest any one pixel flashes (a rise of 20 L*,
    and of 10, a faint one), and how much the total brightness changes frame to frame.
    Returns what breaks this design's limit (COMFORT_HZ, under the series' lk.MAX_HZ)."""
    sc, _, fr = _frames(sub)
    n = len(fr)
    ms = sc['speed_ms']
    name = sub or 'face'
    Y, L = _lstar(fr)
    problems = []
    for thr in (20, 10):
        best = (n, None)
        for yy in range(N):
            for xx in range(N):
                fl = _flashes(L[:, yy, xx], thr)
                if len(fl) < 2:
                    continue
                g = min((fl[(i + 1) % len(fl)] - fl[i]) % n or n for i in range(len(fl)))
                if g < best[0]:
                    best = (g, (xx, yy, len(fl)))
        g, where = best
        hz = 1000.0 / (g * ms)
        print(f'{name}: fastest flash at one pixel (rise {thr} L*): every {g} frames = {hz:.2f} Hz'
              + (f' at {where[:2]}, {where[2]} flashes a loop' if where else ''))
        if hz > COMFORT_HZ + 1e-9:
            problems.append(f'{name}: a pixel flashes at {hz:.2f} Hz (rise {thr} L*) at {where[:2]}')
    tot = Y.reshape(n, -1).mean(axis=1)
    steps = [abs(tot[(k + 1) % n] - tot[k]) / tot.mean() * 100 for k in range(n)]
    print(f'{name}: total brightness range {(tot.max() - tot.min()) / tot.mean() * 100:.2f}%, '
          f'largest frame-to-frame change {max(steps):.2f}%')
    return problems


def flash_map(sub='', name='flash-map.png'):
    """Where pixels flash faster than the limit (faint flashes or strong): the version's
    frame 0 with those pixels marked."""
    import numpy as np
    from PIL import Image
    sc, _, fr = _frames(sub)
    n = len(fr)
    ms = sc['speed_ms']
    _, L = _lstar(fr)
    img = np.array(fr[0]).astype('uint8').copy()
    bad = []
    for yy in range(N):
        for xx in range(N):
            g = _series_flash_gap(L[:, yy, xx], n)
            if 1000.0 / (g * ms) > COMFORT_HZ + 1e-9:
                img[yy, xx] = (255, 0, 255)
                bad.append((xx, yy, g))
    Image.fromarray(img).resize((512, 512), Image.NEAREST).save(os.path.join(lk.DESIGNS, SLUG, name))
    print(f'flash map ({sub or "face"}): {len(bad)} pixels over the limit', bad[:12])


def calm_margin():
    """How near anything that changes on the face comes to the clock's space."""
    import numpy as np
    _, _, fr = _frames()
    fr = np.array(fr).astype(int)
    moving = np.any(fr != fr[0], axis=(0, 3))
    ys, xs = np.nonzero(moving)
    x0, y0, x1, y1 = lk.CALM
    d = [max(x0 - x, x - x1, 0, y0 - y, y - y1) for x, y in zip(xs, ys)]
    i = int(np.argmin(d))
    print(f'face calm: nearest change {d[i]} px from the clock space, at ({xs[i]}, {ys[i]}); '
          f'highest change on the face at row {ys.min()}')


if __name__ == '__main__':
    lk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    calm_margin()
    problems = comfort() + comfort('art')
    print('comfort:', problems or 'clean')
    if '--look' in sys.argv:
        moments()
        strip20()
        crop((14, 24, 50, 56), (0, 12), scale=12, name='crop-float.png')
        crop((0, 42, 63, 63), (0, 5), scale=12, name='crop-band.png')
        crop((0, 24, 31, 57), (0, 9, 11), scale=12, name='crop-rose.png')
        crop((32, 24, 63, 57), (0, 19, 1), scale=12, name='crop-teal.png')
        flash_map()
        flash_map('art', name='flash-map-art.png')
    if problems:
        sys.exit(1)
