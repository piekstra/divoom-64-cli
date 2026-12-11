"""mardi-gras-parade: a parade float rolls at night along a street of the old quarter on Mardi
Gras, under lacy wrought-iron balconies hung with purple, green and gold.

The float is our own: a giant smiling sun in papier-mache, gold with orange rays, its eyes
closed in a smile, rosy cheeks, bulbs at the tips of its long rays, standing on a purple
dais on a purple bed trimmed in gold, with a green garland swagged along its side, gold
rosettes, a row of chasing lights along its rail, rounded ends and a gold fringe hiding its
wheels. Behind it a row of townhouses, dusty rose and teal stucco, tall French doors lit
warm (and, next door, shut behind green louvred shutters), a cast-iron gallery across the
street on slender posts (a railing of small iron rings between a lit top rail and a bottom
rail, a frieze over it) with a swag of purple, green and gold bunting under its eaves; an
arched doorway and a lit shop window on the ground floor and a gas lamp on each post. In
front, at the bottom, a small brass band marches with the float, seen from the street from
the shoulders up: a sousaphone with its big bell high over the player's head, a bass drum,
a trombone and a trumpet, players in dark band caps and jackets over white collars.

The story, 20 frames at 170 ms: the camera rolls with the float, so the float and the band
keep their places while the street slides past behind them a pixel a frame (one house of
each colour a loop, so the street repeats every 20 px and the loop is seamless). A glow runs
round the sun's long rays once a loop, its ray-tip bulbs lighting in turn; the lights along
the bed's rail chase toward its front, each lit one frame in four; the fringe sways; the band
steps every five frames, alternate players dipping a pixel, the bass drum struck on the step,
the trombone's slide going out and back and the trumpet tipping up. Twice a loop a strand of
beads is tossed from the float's deck: a purple one arcs up to the left onto the rose house's
gallery, a green one up to the right onto the teal house's; each stays caught on the railing
where it landed and rides away with its house, so the galleries the float has passed carry
beads and those ahead are bare. On the face the houses rise only to the gallery, under the
date, the beads arc below it, and a thin new moon hangs in the top left corner (Mardi Gras
2027 falls three days after the new moon). In the art version the rose house has a third
storey and a second gallery and the teal house a parapet under the sky, stars over them, the
moon top right, and the purple strand flies high to the upper gallery.

Nothing flashes faster than twice a second at any pixel: the street's details are laid on a
4 px rhythm (the lace's rings, the shop's goods), a caught strand lies only where the lace is
already lit, and the strands' flights were chosen (choose_tosses(), MG_TOSS_SKIP) so that none
crosses the street faster than that either.

Helpers of its own a kit could use: Tile and scroll_frames() (a periodic picture slid along
rows of the panel, coloured by the version's lights each frame, so a street can roll past),
moving_lights() (world lights that move with it), Toss, flying_beads() and hanging_beads()
(a thrown strand's arc and where it stays), choose_tosses() (the throws that flash no pixel
too fast over a scrolling street), comfort() and flash_map() (the fastest any one pixel
flashes and where, after Firecracker Gate's) and tile_comfort() (the same, read straight off
a scrolling tile)."""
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
SPEED = 170
PERIOD = 20          # the street repeats every PERIOD px and slides a pixel a frame
META = {"title": "Mardi Gras", "category": "holiday",
        "description": "A float with a giant smiling sun rolls at night under lacy iron balconies hung with "
                       "purple, green and gold, beads flying up to the rails and a brass band marching in "
                       "front. #mardigras #parade #pixelart"}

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


# ---- the street: a tile PERIOD px wide, painted once per version, slid past a pixel a frame

class Tile:
    """A periodic strip of the street: tile[(wx, y)] = a material or fixed colour, wx in
    0..period-1; anything not set shows the sky."""

    def __init__(self, period=PERIOD):
        self.period = period
        self.px = {}

    def put(self, x, y, p):
        if p is not None and 0 <= y < N:
            self.px[(x % self.period, y)] = p

    def rect(self, x0, x1, y0, y1, p):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, p)

    def get(self, x, y):
        return self.px.get((x % self.period, y))


# Two townhouses to a tile, sharing one cast-iron gallery: posts at the party walls (x 0 and
# x 10), a tall French door in each storey between green shutters, lit or shuttered. Rows
# of the face; in the art version the rose house has a third storey with its own gallery
# (UPPER) and the teal house stops under the sky.
POSTS = (0, 10)
HOUSES = [dict(x0=1, x1=9, wall='mg_plaster', step=5.4, door=3, swag=('mg_purple', 'gilt', 'mg_green'),
               top_art=5, upper='lit', lower='lit', ground='arch'),
          dict(x0=11, x1=19, wall='mg_teal', step=5.6, door=13, swag=('mg_green', 'gilt', 'mg_purple'),
               top_art=23, upper=None, lower='shut', ground='shop')]
DOOR_W = 5
MG_CRACK = '#6A3C1C'
MG_STILE = ('#C47230', '#9E5A26')
LAMP_X = 10           # a gas lamp hangs on this post, on the ground floor
# a gallery: its roof's lit edge (the lace frieze hangs under it over the doors' glass),
# the railing's top, the deck's edge
LOWER = dict(roof=27, rail=37, deck=42)
UPPER = dict(roof=9, rail=22, deck=27)      # art only: its deck is the lower gallery's roof
GROUND = 44           # the ground floor's first row, under the swags
SIDEWALK = 55         # the sidewalk; the kerb's lit edge is SIDEWALK + 1, the gutter + 2
POST_INK = 3.4        # the posts' iron, as dark as the frieze's brackets beside them


def lace_rail(t, y, x0=0, x1=PERIOD - 1):
    """A gallery's railing, its top rail on row y: a lit top rail, three rows of small iron
    rings (a ring every 4 px, so no pixel the street slides past changes faster than the
    comfort limit), a bottom rail."""
    ring = ['.kk.', 'k..k', '.kk.']
    for x in range(x0, x1 + 1):
        t.put(x, y, M('paving', 7.6, 0.9))
        for j, row in enumerate(ring):
            if row[x % 4] == 'k':
                t.put(x, y + 1 + j, M('ink', 3.4 if j == 1 else 2.8, 0.9))
        t.put(x, y + 4, M('ink', 4.8, 0.8))


def frieze(t, y, x0=0, x1=PERIOD - 1, posts=POSTS):
    """A gallery's roof and the lace frieze under it, over the top of the doors' glass:
    row y the roof's lit edge, a dark beam, a row of pierced lace with a drop under every
    other ring, and a small arched bracket each side of every post."""
    for x in range(x0, x1 + 1):
        t.put(x, y, M('paving', 6.6, 0.9))
        t.put(x, y + 1, M('ink', 2.4, 0.6))
        if x % 4 != 2:
            t.put(x, y + 2, M('ink', 3.0, 0.8))
        if x % 4 == 0:
            t.put(x, y + 3, M('ink', 2.8, 0.8))
    for px in posts:
        for (dx, dy) in ((1, 3), (2, 2), (1, 4), (-1, 3), (-2, 2), (-1, 4)):
            t.put(px + dx, y + dy, M('ink', POST_INK, 0.8))


def deck(t, y):
    """A gallery's deck seen from below its edge (row y lit, its underside under it) and a
    swag of bunting hung under it between each pair of posts."""
    for x in range(PERIOD):
        t.put(x, y, M('paving', 6.0, 0.9))
        t.put(x, y + 1, M('ink', 2.0, 0.5))
    for h in HOUSES:
        x0, x1 = h['x0'], h['x1']
        for j, ramp in enumerate(h['swag']):
            for x in range(x0 + j, x1 - j + 1):
                mid = 1 - abs((x - (x0 + x1) / 2) / max(1, (x1 - x0) / 2))
                t.put(x, y + 2 + j, M(ramp, 5.6 + 1.4 * mid - 0.2 * j, 0.9))


def rail_bunting(t, h, y):
    """Bunting draped over a railing's front: a swag in three bands from the top rail down
    over the rings."""
    x0, x1 = h['x0'], h['x1']
    for j, ramp in enumerate(h['swag']):
        for x in range(x0 + j, x1 - j + 1):
            mid = 1 - abs((x - (x0 + x1) / 2) / max(1, (x1 - x0) / 2))
            t.put(x, y + 1 + j, M(ramp, 5.6 + 1.4 * mid - 0.2 * j, 0.9))


def doors(t, h, glass, bottom, kind):
    """A tall French door between its shutters, from row glass to row bottom. 'lit': open
    on a lit room, a fanlight, a transom bar, two leaves of panes (a dark mullion down the
    middle, a bar across), dimmer behind the railing; 'shut': the green louvred shutters
    closed over it, light in the crack between them and under the fanlight."""
    d = h['door']
    for y in range(glass, bottom + 1):
        for i in range(DOOR_W):
            if kind == 'lit':
                if y == glass:
                    c = C(lk.WINDOW[3])
                elif y == glass + 1:
                    c = M('teak', 3.4, 0.6)
                elif i == 2:
                    # the leaves' meeting stiles, a soft line in the glow (a dark one would
                    # make the panes either side flash as the street slides past)
                    c = C(MG_STILE[0] if y < glass + 6 else MG_STILE[1])
                else:
                    c = C(lk.WINDOW[4] if y < glass + 6 else lk.WINDOW[5])
            else:
                if y == glass:
                    c = C(lk.WINDOW[3])
                elif i == 2:
                    c = C(MG_CRACK)     # the warm crack between the shut leaves, kept faint
                else:
                    c = M('jade', 4.6 if (y - glass) % 2 else 3.6, 0.8)
            t.put(d + i, y, c)
        if kind == 'lit':
            t.put(d - 1, y, M('jade', 5.0, 0.8))
            t.put(d + DOOR_W, y, M('jade', 4.4, 0.8))


def ground_floor(t, h):
    """The ground floor: an arched doorway open on a warm room, its leaves folded back
    ('arch'), or a shop's lit window with a door beside it ('shop')."""
    d = h['door']
    if h['ground'] == 'arch':
        t.rect(d + 1, d + 3, GROUND + 2, GROUND + 2, M(h['wall'], h['step'] - 1.4, 0.6))
        for y in range(GROUND + 3, SIDEWALK):
            for i in range(DOOR_W):
                if i in (0, DOOR_W - 1):
                    if y > GROUND + 3:
                        t.put(d + i, y, M('teak', 3.0, 0.7))
                else:
                    glow = 2 if (i == 2 and y < GROUND + 6) else 3 if y < GROUND + 8 else 4
                    t.put(d + i, y, C(lk.WINDOW[glow]))
    else:
        # a shop window across the whole front between the posts, lit, a shelf across it
        # and goods hung in its top half (two lit panes to each pair of goods, so the
        # street sliding past changes no pixel faster than the comfort limit)
        x0, x1 = h['x0'], h['x1']
        for y in range(GROUND + 3, SIDEWALK - 2):
            for x in range(x0, x1 + 1):
                if y == GROUND + 6:
                    t.put(x, y, M('teak', 3.6, 0.6))
                elif y in (GROUND + 4, GROUND + 5) and (x - x0) % 4 in (1, 2):
                    t.put(x, y, M('silk', 6.4 if y == GROUND + 4 else 5.4, 0.8))
                else:
                    t.put(x, y, C(lk.WINDOW[3 if y < GROUND + 6 else 4]))
        t.rect(x0, x1, SIDEWALK - 2, SIDEWALK - 2, M(h['wall'], h['step'] - 1.6, 0.6))


def gas_lamp(t):
    """A gas lamp on the post between the houses: a small copper lantern, its flame behind
    glass (its light is a moving Light)."""
    x, y = LAMP_X, GROUND + 3
    t.rect(x - 1, x + 1, y, y, M('brass', 3.4, 0.6))
    t.put(x - 1, y + 1, C(lk.FLAME[3]))
    t.put(x, y + 1, C(lk.FLAME[1]))
    t.put(x + 1, y + 1, C(lk.FLAME[3]))
    t.put(x - 1, y + 2, C(lk.FLAME[4]))
    t.put(x, y + 2, C(lk.FLAME[2]))
    t.put(x + 1, y + 2, C(lk.FLAME[4]))
    t.put(x, y + 3, M('brass', 3.0, 0.6))


def street_tile(v):
    """The street's tile for this version: the two houses behind their gallery (in the art
    version the rose house's third storey and gallery over it, the teal house's parapet
    under the sky), the posts, the ground floor, the sidewalk and kerb."""
    t = Tile()
    for h in HOUSES:
        top = h['top_art'] if v.art else LOWER['roof'] + 1
        x0, x1 = h['x0'], h['x1']
        roof = UPPER['roof'] if (v.art and h['upper']) else LOWER['roof']
        for y in range(top, SIDEWALK):
            shade = -1.6 if y in (roof + 1, roof + 2) else -0.8 if y == roof + 3 else 0.0
            for x in range(x0, x1 + 1):
                t.put(x, y, M(h['wall'], h['step'] + shade + 0.3 * (lk.noise(x, y, 3 + x0) - 0.5), 0.8))
        if v.art:
            # the house's top: a cornice lit along its top
            t.rect(x0 - 1, x1 + 1, top, top, M(h['wall'], h['step'] + 2.4, 0.9))
            t.rect(x0 - 1, x1 + 1, top + 1, top + 1, M(h['wall'], h['step'] - 2.0, 0.5))
            if h['upper']:
                d = h['door']
                t.rect(d + 1, d + 3, top + 3, UPPER['roof'] - 2, M('teak', 2.4, 0.6))
                doors(t, h, UPPER['roof'] + 2, UPPER['deck'] - 1, h['upper'])
        doors(t, h, LOWER['roof'] + 2, LOWER['deck'] - 1, h['lower'])
        ground_floor(t, h)
        t.rect(x0, x1, SIDEWALK - 1, SIDEWALK - 1, M(h['wall'], h['step'] - 1.8, 0.6))
    if v.art:
        a = HOUSES[0]
        frieze(t, UPPER['roof'], a['x0'] - 1, a['x1'] + 1, posts=(0, 10))
        lace_rail(t, UPPER['rail'], a['x0'] - 1, a['x1'] + 1)
        rail_bunting(t, a, UPPER['rail'])
        for x in range(a['x0'] - 1, a['x1'] + 2):
            t.put(x, UPPER['deck'] - 1 + 1, M('paving', 6.0, 0.9))
        # a chimney on the rose house
        t.rect(6, 7, 1, a['top_art'] - 1, M('greybrick', 3.6, 0.7))
        t.rect(5, 8, 1, 1, M('greybrick', 5.4, 0.8))
    frieze(t, LOWER['roof'])
    lace_rail(t, LOWER['rail'])
    deck(t, LOWER['deck'])
    # the posts, slender, from the gallery's roof to the sidewalk
    for px in POSTS:
        top = UPPER['roof'] if v.art else LOWER['roof']
        for y in range(top + 1, SIDEWALK):
            t.put(px, y, M('ink', POST_INK, 0.8))
    gas_lamp(t)
    for x in range(PERIOD):
        t.put(x, SIDEWALK, M('paving', 3.6, 0.9))
        t.put(x, SIDEWALK + 1, M('paving', 5.6, 0.9))
        t.put(x, SIDEWALK + 2, M('paving', 1.4, 0.6))
    return t


def road_tile():
    """The road, nearer than the houses, so it slides two pixels a frame: dark paving in
    long courses, the joints faint."""
    t = Tile(PERIOD * 2)
    for y in range(SIDEWALK + 3, N):
        for x in range(PERIOD * 2):
            joint = (x + 7 * (y % 2)) % 20 == 0
            t.put(x, y, M('paving', 2.0 + 0.25 * ((y - SIDEWALK) % 2) - (0.6 if joint else 0), 0.9))
    return t


def moving_lights(n):
    """The lights the houses carry, which move with them: each gas lamp (breathing
    slowly) and each lit doorway, one Light for each copy of the tile on or near the
    panel, at its place in each frame."""
    out = []
    for m in range(-1, N // PERIOD + 2):
        def xs(w):
            return [w + PERIOD * m - k for k in range(n)]
        out.append(lk.Light(xs(LAMP_X + 0.5), GROUND + 4.5, 9.0, 1.6,
                            lk.breath(n, 0.08, 1, phase=0.3 * m, speed_ms=SPEED),
                            tint=0.9, colour=lk.CANDLE_TINT))
        for h in HOUSES:
            out.append(lk.Light(xs(h['door'] + DOOR_W / 2), SIDEWALK - 1.0, 6.0, 1.0, None, tint=0.6,
                                colour=lk.WINDOW_TINT))
    return out


def scroll_frames(v, tile, rows, speed=1):
    """n frames of the tile slid left `speed` px a frame over the given rows, each pixel
    coloured with the version's lights in that frame."""
    out = []
    for k in range(v.n):
        f = {}
        for y in rows:
            for x in range(N):
                p = tile.get(x + speed * k, y)
                if p is None or not v.free(x, y):
                    continue
                f[(x, y)] = v.colour(p, x, y, k)
        out.append(f)
    return out


# ---- the beads: tossed from the float's deck, they arc up and land on a gallery rail

class Toss:
    """A strand tossed from the float: its colour, the frame it leaves the deck, frames in
    the air, where it leaves (x, y), the world x on the rail it lands on, where on the panel
    it should land (about), how high its arc rises over the straight line, and on the art
    version whether it goes to the upper gallery."""

    def __init__(self, colour, k0, T, start, w, want, rise, upper_in_art=True):
        self.colour, self.k0, self.T, self.start = colour, k0, T, start
        self.w, self.want, self.rise, self.upper_in_art = w, want, rise, upper_in_art

    def landing(self, art):
        """(frame, screen x, rail row) of its landing."""
        k1 = (self.k0 + self.T) % FRAMES
        xs = [self.w - k1 + PERIOD * m for m in range(-2, 6)]
        x1 = min(xs, key=lambda s: abs(s - self.want))
        rail = UPPER['rail'] if (art and self.upper_in_art) else LOWER['rail']
        return k1, x1, rail


# a strand caught on a railing, from where it landed (a street x where x % 4 == 1): two beads
# wide over the top rail and down through the lace, its end curling over the bottom rail.
# Those two columns are where the lace's rings and the gaps between them line up, so the
# strand only joins runs of light the street already slides past and adds no flash.
HANG = [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2), (1, 2), (0, 3), (1, 3), (1, 4), (0, 5)]


def bead_colour(colour, glint=False, shade=False):
    ramp, hi, lo = BEAD[colour]
    return BEAD_GLINT[colour] if glint else lk.ramp_colour(ramp, lo if shade else hi)


def flying_beads(v, tosses):
    """n frames of the strands in the air: a short unbroken chain of beads along each arc,
    its last bead catching the light."""
    frames = [dict() for _ in range(v.n)]
    for toss in tosses:
        k1, x1, rail = toss.landing(v.art)
        x0, y0 = toss.start
        y1 = rail - 1
        h = toss.rise * (1.9 if v.art and toss.upper_in_art else 1.0)
        for j in range(toss.T):
            k = (toss.k0 + j) % v.n
            t = (j + 0.7) / toss.T

            def at(tt):
                tt = max(0.0, tt)
                return (x0 + (x1 - x0) * tt, y0 + (y1 - y0) * tt - 4 * h * tt * (1 - tt))
            pts = []
            for i in range(8):
                px_, py_ = at(t - i * 0.035)
                p = (int(math.floor(px_)), int(math.floor(py_)))
                if pts and p == pts[-1]:
                    continue
                if pts and (abs(p[0] - pts[-1][0]) > 1 or abs(p[1] - pts[-1][1]) > 1):
                    pts.append(((p[0] + pts[-1][0]) // 2, (p[1] + pts[-1][1]) // 2))
                pts.append(p)
            pts = pts[:6]
            # each bead lit on top, its round underside a step darker under it
            for p in pts:
                q = (p[0], p[1] + 1)
                if q not in pts and v.free(*q) and 0 <= q[0] < N and 0 <= q[1] < N:
                    frames[k][q] = bead_colour(toss.colour, shade=True)
            for i, p in enumerate(pts):
                if v.free(*p) and 0 <= p[0] < N and 0 <= p[1] < N:
                    frames[k][p] = bead_colour(toss.colour, glint=(i == len(pts) - 1))
    return frames


def hanging_beads(v, tile_frames, tosses):
    """Strands hanging where they landed: every copy of a toss's rail point that has come
    past its landing place (to the left of it) carries the strand, so the balconies the
    float has passed carry beads and those ahead are bare."""
    for toss in tosses:
        k1, x1, rail = toss.landing(v.art)
        for k in range(v.n):
            for m in range(-2, 6):
                s = toss.w - k + PERIOD * m
                if s > x1:
                    continue
                for i, (dx, dy) in enumerate(HANG):
                    p = (s + dx, rail + dy)
                    if 0 <= p[0] < N:
                        tile_frames[k][p] = bead_colour(toss.colour, glint=(i == 0))


# ---- the float: a giant smiling sun on a purple dais, on a purple bed

SUN = (32.0, 36.5)     # the sun's middle (between columns 31 and 32)
SUN_R = 5.8
RAY_LONG, RAY_SHORT = 9.9, 7.9
BED = (16, 48)         # the bed's ends
DECK = 44              # the deck rail's row


def _in_tri(px, py, a, b, c):
    def s(p1, p2, p3):
        return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])
    d1, d2, d3 = s((px, py), a, b), s((px, py), b, c), s((px, py), c, a)
    neg = d1 < 0 or d2 < 0 or d3 < 0
    pos = d1 > 0 or d2 > 0 or d3 > 0
    return not (neg and pos)


def sun(px, k):
    """The sun: 8 long pointed rays in orange, 8 short gold ones between, a gold face lit
    from the upper left, eyes closed in a smile, rosy cheeks, a wide smile. A glow runs
    round the long rays once a loop, each brightening in turn. Returns the long rays' tips,
    clockwise from the top."""
    cx, cy = SUN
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
    # a purple dais with a gold edge under the sun, hiding its lowest rays
    for y in range(int(cy) + 6, DECK):
        w = 5 + (y - int(cy) - 6)
        for x in range(32 - w, 32 + w):
            px[(x, y)] = M('gilt', 7.2, 0.8) if y == int(cy) + 6 else M('mg_purple', 4.6, 0.8)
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
    """n frames of the float, which keeps still in the picture (the camera rolls with it):
    a glow runs round the sun's long rays once a loop and their tip bulbs light with it;
    the bulbs along the bed chase toward its front (the right, the way it rolls), each lit
    one frame in four; the fringe sways a pixel every five frames."""
    out = []
    for k in range(v.n):
        px = {}
        tips = sun(px, k)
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


# ---- the band, in front, from the chest up, marching with the float

# Dressed as a street brass band: dark band caps with a brass badge, dark jackets over white
# collars, brass buttons; the float's glow behind them lights the caps' crowns and their
# shoulders, the street lamps their faces.
BAND_LEGEND = {
    'K': M('ink', 1.4, 0.4), 'k': M('ink', 5.4, 0.8), 'g': M('brass', 7.6, 0.8),
    'H': M('ink', 1.0, 0.4),
    'J': M('ink', 2.4, 0.5), 'j': M('ink', 5.6, 0.8), 'w': M('paper', 7.8, 0.9), 'y': M('gilt', 7.4, 0.8),
    'b': M('brass', 6.0, 0.9), 'B': M('brass', 8.0, 0.9), 'q': M('brass', 4.0, 0.7),
    'o': M('brass', 1.8, 0.3),
    'r': M('mg_purple', 5.4, 0.8), 'R': M('mg_purple', 7.4, 0.8), 'p': M('paper', 8.4, 0.8),
    'P': M('paper', 6.6, 0.8), 'Y': M('gilt', 7.8, 0.8),
    'm': M('paper', 9.6, 0.8), 't': M('teak', 6.0, 0.8),
}

# a player in profile facing right (the way the parade goes): the cap with its crown lit and
# its peak forward, a brass badge; dark hair at the nape, the face lit with an eye and the
# nose forward; a dark jacket over a white collar, a brass button, the shoulder lit
PLAYER = ['..kkkk..',
          '.KKKKgKK',
          '..Hfff..',
          '..Hfeff.',
          '..HfFf..',
          '...FF...',
          '.jJwwJJ.',
          'jJJJJyJJ',
          'JJJJJJJJ']

# instruments, as rows drawn over the player at (dx, dy) from its top left
# the sousaphone's bell high over the player's head, opening forward: its mouth's rim lit,
# dark inside; its tube down behind the head and round the body
SOUSA_BELL = ['.......BB.',
              '.....BBboB',
              '..qbbbboob',
              '..q.bbbooB',
              '..q....bB.',
              '..q.......',
              '.q........']
SOUSA_WRAP = ['bBbq....',
              '..qbBb..',
              '.....bq.']
DRUM = ['..RRrRR..',
        '.rppppPr.',
        'rppppPPPr',
        'YpppPPPPY']
TROMBONE = [['......B',
             'bbbbbbB',
             '......B',
             'qqqqqqqqB'],
            ['......B',
             'bbbbbbB',
             '......B',
             'qqqqqqqqqqqB']]
TRUMPET = [['....B',
            'bbbbB',
            '....B'],
           ['...BB',
            'bbbbB',
            '...BB']]

BAND = [  # (instrument, x of the player's left edge, skin step)
    ('sousa', 2, 6.0), ('drum', 18, 6.6), ('trombone', 33, 5.6), ('trumpet', 51, 6.4)]
BAND_TOP = 55


def stamp(px, x0, y0, rows, legend):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                px[(x0 + i, y0 + j)] = legend[ch]


def band_frames(v):
    """n frames of the band: the players step every five frames, each dipping a pixel on
    alternate steps (the strut), the bass drum's mallet striking on the step, the
    trombone's slide going out and back, the trumpet tipping up."""
    out = []
    for k in range(v.n):
        px = {}
        half = (k // 5) % 2
        for idx, (kind, x, skin) in enumerate(BAND):
            dy = 1 if (k // 5 + idx) % 2 else 0
            y = BAND_TOP + dy
            legend = dict(BAND_LEGEND, f=M('mg_skin', skin, 0.9), F=M('mg_skin', skin - 1.8, 0.8),
                          e=M('mg_skin', skin - 4.6, 0.5))
            if kind == 'sousa':
                stamp(px, x - 1, y - 7, SOUSA_BELL, legend)
            stamp(px, x, y, PLAYER, legend)
            if kind == 'drum':
                stamp(px, x, y + 5, DRUM, legend)
                if k % 5 in (0, 1):
                    px[(x + 9, y + 6)] = BAND_LEGEND['m']
                    px[(x + 10, y + 5)] = BAND_LEGEND['t']
                else:
                    px[(x + 9, y + 3)] = BAND_LEGEND['m']
                    px[(x + 9, y + 4)] = BAND_LEGEND['t']
            elif kind == 'sousa':
                stamp(px, x, y + 6, SOUSA_WRAP, legend)
            elif kind == 'trombone':
                stamp(px, x + 6, y + 2, TROMBONE[half], legend)
            elif kind == 'trumpet':
                stamp(px, x + 6, y + 2, TRUMPET[half], legend)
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

# The strands each version throws: (colour, frame it leaves, frames in the air, where it
# leaves, the street's x it lands on, where on the panel about, how high its arc rises).
# Found with choose_tosses (MG_TOSS_SKIP, below) and kept only once the built loop's flash
# map is clean: no pixel the strands cross flashes faster than the comfort limit.
TOSSES = {
    'face': [('purple', 10, 7, (21, 43), 5, 6, 9.0, True), ('green', 0, 7, (43, 43), 13, 56, 9.0, False)],
    'art': [('purple', 5, 8, (21, 43), 5, 6, 7.0, True), ('green', 15, 8, (43, 43), 13, 56, 7.0, False)],
}

# the tosses the search tries, in order: the purple strand to the rose house's gallery
# (upstairs in the art version, flying high), the green to the teal house's
TOSS_SETS = [[Toss('purple', k0, T, (21, 43), 5, w1, rise),
              Toss('green', (k0 + 10) % FRAMES, T, (43, 43), 13, w2, rise, False)]
             for (w1, w2) in ((6, 56), (4, 54), (8, 58), (10, 52))
             for T in (7, 6, 8) for rise in (9.0, 11.0, 7.0)
             for k0 in range(FRAMES)]


def _series_flash_gap(L, n, thrs=(10, 20)):
    """The fewest frames between two flashes of one pixel, counting faint flashes (a rise
    of 10 L*) and strong ones (20) as comfort() does."""
    gap = n
    for thr in thrs:
        fl = _flashes(L, thr)
        if len(fl) >= 2:
            gap = min(gap, min((fl[(i + 1) % len(fl)] - fl[i]) % n or n for i in range(len(fl))))
    return gap


def choose_tosses(v, street, under, over, skip=0):
    """The set of TOSS_SETS whose strands (hanging in the street, flying between the float
    `under` and the band `over`) make no pixel flash faster than the comfort limit, passing
    over the first `skip` such sets (or, if none does, the set with the fewest that do).
    Returns (tosses, how many pixels flash too fast)."""
    import numpy as np
    from night_kit import rgb
    n = v.n
    back = [v.compose(v.back, k) for k in range(n)]
    lim = 1000.0 / (lk.MAX_HZ * SPEED)
    best = None
    for tosses in TOSS_SETS:
        hang = [dict() for _ in range(n)]
        hanging_beads(v, hang, tosses)
        fly = flying_beads(v, tosses)
        touched = set().union(*(set(f) for f in hang), *(set(f) for f in fly))
        bad = 0
        for p in touched:
            cols = []
            for k in range(n):
                c = back[k].get(p, '#000000')
                for layer in (street, hang, under, fly, over):
                    c = layer[k].get(p, c)
                cols.append(rgb(c))
            _, L = _lstar(np.array([cols]))
            # judged at thresholds either side of comfort()'s, so the palette fitted
            # afterwards cannot tip a pixel at the edge of a threshold over the limit
            if _series_flash_gap(L[0], n, (9.0, 10, 11.0, 19.0, 20, 21.0)) < lim:
                bad += 1
        if bad == 0:
            if skip == 0:
                return tosses, 0
            skip -= 1
        elif best is None or bad < best[1]:
            best = (tosses, bad)
    return best


def paint(v):
    n = v.n
    stops = lk.night_sky()
    lk.sky(v, stops, stars=12 if v.art else 6, star_y=26 if not v.art else 8, seed=21)
    moon(v)
    # the float's own glow on what is near it (it rolls with the camera, so it keeps still)
    lk.Light(32, 46, 22.0, 1.0, None, tint=0.45, colour=lk.WINDOW_TINT).apply(v)
    for li in moving_lights(n):
        li.apply(v)
    tile = street_tile(v)
    street = scroll_frames(v, tile, range(0, SIDEWALK + 3), 1)
    road = scroll_frames(v, road_tile(), range(SIDEWALK + 3, N), 2)
    for k in range(n):
        street[k].update(road[k])
    fl = float_frames(v)
    band = band_frames(v)
    name = 'art' if v.art else 'face'
    if os.environ.get('MG_TOSS_SKIP'):
        # searching: python mardi_gras_parade.py with MG_TOSS_SKIP=face:0,art:0 and up
        skip = dict(kv.split(':') for kv in os.environ['MG_TOSS_SKIP'].split(','))
        tosses, bad = choose_tosses(v, street, fl, band, int(skip.get(name, 0)))
        found = [(t.colour, t.k0, t.T, t.start, t.w, t.want, t.rise, t.upper_in_art) for t in tosses]
        print(f'{name}: tosses {found}, '
              f'{bad} bead pixels over the comfort limit before the palette is fitted')
    else:
        tosses = [Toss(*a) for a in TOSSES[name]]
    hanging_beads(v, street, tosses)
    beads = flying_beads(v, tosses)
    parade = [dict() for _ in range(n)]
    for k in range(n):
        parade[k].update(fl[k])
        parade[k].update(beads[k])
        parade[k].update(band[k])
    v.anim('street', street, role='bg', lit=False)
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


def comfort(sub=''):
    """How hard the loop is on the eye: the fastest any one pixel flashes (a rise of 20 L*,
    and of 10, a faint one), and how much the total brightness changes frame to frame.
    Returns what breaks the series' limit (lk.MAX_HZ)."""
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
        if hz > lk.MAX_HZ + 1e-9:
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
            if 1000.0 / (g * ms) > lk.MAX_HZ + 1e-9:
                img[yy, xx] = (255, 0, 255)
                bad.append((xx, yy, g))
    Image.fromarray(img).resize((512, 512), Image.NEAREST).save(os.path.join(lk.DESIGNS, SLUG, name))
    print(f'flash map ({sub or "face"}): {len(bad)} pixels over the limit', bad[:12])


def tile_comfort(v, tile, rows, speed=1, thr=8.0, need=3):
    """Read straight off a scrolling tile which rows would flash too fast: along each row
    (round the tile, coloured as frame 0 has it), runs of pixels brighter and darker than
    their neighbours by thr L* alternate, and a pixel the tile slides past flashes once per
    bright run, so a bright run and the dark run after it must together be at least `need`
    frames of sliding wide. Returns {row: [(x, width)]} of the runs too narrow."""
    import numpy as np
    from night_kit import rgb
    out = {}
    for y in rows:
        cols = []
        for x in range(tile.period):
            p = tile.get(x, y)
            if p is None:
                c = lk.stops_colour(lk.night_sky(), y)
            else:
                c = v.colour(p, x, y, 0)
            cols.append(rgb(c))
        _, L = _lstar(np.array([[cols]]))
        L = list(L[0][0])
        n = len(L)
        # where the brightness rises by thr from the lowest since it last fell by thr
        start = int(min(range(n), key=lambda i: L[i]))
        low, lo, hi = True, L[start], L[start]
        rises = []
        for i in range(1, n + 1):
            x = (start + i) % n
            if low:
                lo = min(lo, L[x])
                if L[x] - lo >= thr:
                    rises.append(x)
                    low, hi = False, L[x]
            else:
                hi = max(hi, L[x])
                if hi - L[x] >= thr:
                    low, lo = True, L[x]
        bad = []
        for i in range(len(rises)):
            gap = (rises[(i + 1) % len(rises)] - rises[i]) % n or n
            if gap < need * speed:
                bad.append((rises[i], gap))
        if bad and len(rises) > 1:
            out[y] = bad
    return out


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
        crop((14, 24, 50, 52), (0, 10), scale=12, name='crop-float.png')
        crop((0, 40, 63, 63), (0, 5), scale=12, name='crop-band.png')
        flash_map()
        flash_map('art', name='flash-map-art.png')
    if problems:
        sys.exit(1)
