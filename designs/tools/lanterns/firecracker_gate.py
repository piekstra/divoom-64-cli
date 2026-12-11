"""firecracker-gate: a courtyard gate at night on the Lunar New Year, a string of firecrackers
crackling under its eaves.

The gate of our own, seen straight on: a roof of blue-grey glazed tiles with a ridge whose
ends curl up into small forks and eaves whose corners turn up in short solid tips; under the
eaves a beam painted green with gold dots and a grey brick wall, and in it red lacquered double
doors in a dark frame, each leaf with rows of brass studs, a ring knocker on a round brass
plate by the seam, and a square of red paper turned on its point with a gold mark (never a
character). Red couplet strips with gold marks hang on the wall either side of the frame and
a short strip over the lintel; a small stone drum stands at the foot of each post. A red
silk lantern hangs under the eaves on each side and lights the doors, the wall and the stone
step warm. A long string of red firecrackers hangs from the right eave's tip down the wall,
its lower end burnt to a stub, and red paper from it lies on the paving and the step.

The story, 20 frames at 150 ms: the string crackles from the bottom up. A pop every frame,
each a small burst a few pixels across (a hot core and rays that die to embers on the same
pixels, its light flaring on the wall), and the pops run up the lower part of the string,
alternate sides, a run every eight frames, so the crackle climbs again and again and the
string is never used up; no pixel flashes again within four frames (600 ms). A plume of
smoke rises off the crackle in slow billows, and some pops throw a shred of red paper that
flutters down to the paving or the step. The lanterns sway a pixel each way once a loop in
the stirred air, their light moving with them. On the face the roof sits low, its ridge
and the forks at its ends under the date, the sky behind the clock running clear to both
edges, and the smoke gathers under the eave; in the art version the roof stands tall with
its full ridge and a band of pierced tiles against a starry sky (a new moon: the New Year
begins at the dark of the moon), and the smoke rises past the eave's tip into it.

Helpers of its own a kit could use: the comfort() check (the fastest any one pixel flashes,
and how much the total brightness moves frame to frame), the pop scheduler (SLOTS and
ORDER, places a burst apart, each revisited no sooner than MIN_GAP frames) and papers(),
which keeps only the falling shreds that pass that check."""
import json
import math
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lanterns_kit as lk  # noqa: E402
from lanterns_kit import M, N, mix  # noqa: E402

SLUG = 'firecracker-gate'
FRAMES = 20
SPEED = 150
META = {"title": "Firecracker Gate", "category": "holiday",
        "description": "A string of red firecrackers crackles under the eaves of a courtyard gate with red "
                       "lacquered doors and lanterns, red paper drifting down to the step. "
                       "#lunarnewyear #firecrackers #pixelart"}

# ---- the gate's plan. The doors meet between x 29 and 30, so a column x mirrors to 59 - x.
GX = 30.0            # the gate's middle, in pixel-centre coordinates (x + 0.5)
EAVE = 34            # the eaves' front edge across the middle
HW_RIDGE = 22.5      # half the ridge's length (x 7..52)
HW_EAVE = 29.0       # half the eaves' length (x 1..58)
WALL_TOP = 36        # the wall starts under the eaves' shadow
DOOR = (19, 40, 40, 56)          # x0, x1, y0, y1 of the two leaves (19..29 and 30..40)
FRAME_X = (17, 18, 41, 42)       # the dark door frame's posts
LINTEL = (38, 39)
SILL = 57
STEP = (13, 46, 58, 59)          # the stone step: x0, x1, top row, riser row
GROUND = 60
PLINTH = 54
COUPLETS = (14, 44)              # each couplet's left column (2 wide), rows 41..53
LANTERNS = (9, 50)               # where each lantern's cord hangs from the eaves

# ---- the firecracker string
FX = 57              # its fuse column
STRING_TOP = 35      # where it is tied under the eave's tip
STRING_END = 57      # its last cracker; below it the burnt stub of fuse

SPARK = ['#FFFBE8', '#FFE88E', '#FFB850', '#F27834', '#C24A26']
SMOKE = '#A497AE'
PAPER = ['#F2644A', '#9A1E24']      # a shred's lit side, its shadowed side


def mirror(x):
    return 59 - x


def dist(x):
    """How far column x's centre is from the gate's middle."""
    return abs(x + 0.5 - GX)


# ---- the roof

def ridge_row(v):
    return 19 if v.art else 26


# The roof's corners, column by column from the outermost (x 0, mirrored to x 59) in to the
# last column before the ridge's end (x 6): the row of the hip's lit top edge, then the row
# of the eaves' front. The front turns up 3 px at the face's corners and 4 px at the tall
# roof's; the hip comes down from the ridge's end to meet it, so each corner is one solid
# upturned tip as thick as the roof's edge, its top lit by the sky.
CORNER = {False: ((28, 29, 30, 29, 29, 28, 28), (31, 32, 33, 34, 34, 34, 34)),
          True: ((26, 27, 28, 27, 26, 24, 22), (30, 31, 32, 33, 34, 34, 34))}


def corner(x):
    """Column x's place among the corner columns counted in from the nearer end, or None."""
    c = min(x, mirror(x))
    return c if 0 <= c < 7 else None


def eave_row(v, x):
    """The row of the eaves' front edge at column x: level across the middle, turned up at
    the tips."""
    c = corner(x)
    return EAVE if c is None else CORNER[v.art][1][c]


def half_width(v, y):
    """Half the roof's width at row y between the ridge and the eaves: steep near the ridge,
    flaring toward the eaves."""
    r0 = ridge_row(v) + ridge_rows(v)
    t = max(0.0, min(1.0, (y - r0) / max(1, EAVE - 1 - r0)))
    return HW_RIDGE + (HW_EAVE - 0.6 - HW_RIDGE) * t ** 1.7


def ridge_rows(v):
    return 3 if v.art else 2


def tile(d, y, R):
    """The roof's glazed tiles at distance d from the middle, row y: rolls of tile running
    down it, each lit along its crown, a dark gutter between, the glaze a little brighter
    toward the ridge where it catches the sky, and the end of each course a touch lighter.
    They face the sky, so the lanterns hung under the eaves do not light them."""
    t = (y - R) / max(1, EAVE - R)
    ph = int(math.floor(d)) % 3
    sheen = 0.9 * (1 - t)
    course = 0.35 if (y - R) % 3 == 0 and ph == 0 else 0.0
    if ph == 0:
        return M('tile', 4.4 + sheen + course, 0.0)       # a roll's lit crown
    if ph == 1:
        return M('tile', 3.3 + sheen, 0.0)
    return M('tile', 1.9 + 0.5 * sheen, 0.0)              # the gutter


def roof(v):
    """The roof, column by column: tiles from the ridge (or, at the corners, from the hip's
    edge) down to a row of round tile ends at the eaves' front."""
    R = ridge_row(v)
    rr = ridge_rows(v)
    for x in range(N):
        d = dist(x)
        if d > HW_EAVE + 0.6:
            continue
        c = corner(x)
        bottom = eave_row(v, x)
        top = R + rr if c is None else CORNER[v.art][0][c]
        # at a corner, the column's top and any of its side the sky meets (above the next
        # column out) is the hip's lit edge, and the tile under the top its shadow
        out = CORNER[v.art][0][c - 1] if c else top
        for y in range(top, bottom):
            p = tile(d, y, R)
            if c is not None and (y == top or y < out):
                p = M('tile', 6.0, 0.0)
            elif c is not None and y == top + 1:
                p = M('tile', 2.0, 0.0)
            lk.put(v, x, y, p)
        # the eaves' front: a row of round tile ends
        cap = int(math.floor(d)) % 3 == 0
        lk.put(v, x, bottom, M('tile', 6.6 if cap else 4.2, 0.9))
        # the eave's underside, in shadow, down to the wall, and along the wall's top a
        # beam painted green with gold dots, as gates' beams are
        for yy in range(bottom + 1, WALL_TOP):
            if yy == WALL_TOP - 1 and d <= HW_EAVE - 2.5:
                dot = int(math.floor(d)) % 4 == 2
                lk.put(v, x, yy, M('gilt', 4.8, 0.6) if dot else M('jade', 3.2, 0.7))
            else:
                lk.put(v, x, yy, M('teak', 0.8, 0.5))
    # the ridge, its top lit by the sky; on the tall roof a band of pierced tiles along it
    for x in range(N):
        d = dist(x)
        if d > HW_RIDGE:
            continue
        lk.put(v, x, R, M('tile', 6.0, 0.8))
        if rr == 3:
            pierced = int(math.floor(d)) % 4 == 1
            lk.put(v, x, R + 1, M('tile', 6.4 if pierced else 3.4, 0.8))
        lk.put(v, x, R + rr - 1, M('tile', 2.4, 0.6))
    ridge_ends(v, R, rr)


# The ridge's ends: the ridge runs one column on and curls up into a small fork, the left one
# as (x, y from the ridge's top row, step), H lit by the sky. The face's rises 2 px above the
# ridge, so the sky behind the clock runs clear to both edges; the tall roof's 3 px.
FLICK = [(6, 0, 6.2), (6, 1, 2.4), (5, -1, 6.2), (6, -1, 4.0), (4, -2, 6.2), (6, -2, 6.2)]
FLICK_ART = [(5, 0, 6.2), (6, 0, 6.2), (6, 1, 4.0), (6, 2, 2.4), (4, -1, 6.2), (5, -1, 4.0),
             (6, -1, 4.0), (3, -2, 6.2), (4, -2, 4.0), (6, -2, 6.2)]


def ridge_ends(v, R, rr):
    for (x, dy, st) in (FLICK_ART if v.art else FLICK):
        p = M('tile', st, 0.0)
        lk.put(v, x, R + dy, p)
        lk.put(v, mirror(x), R + dy, p)


# ---- the wall, the doorway and the step

def brick(x, y, step=2.2):
    """Grey brick in courses of two rows over a mortar row, joints staggered."""
    r = (y - WALL_TOP) % 3
    course = (y - WALL_TOP) // 3
    if r == 2:
        return M('greybrick', step - 0.9, 0.8)
    off = 3 if course % 2 else 0
    if (x + off) % 6 == 5:
        return M('greybrick', step - 0.7, 0.8)
    n = lk.noise((x + off) // 6, course, 5)
    return M('greybrick', step + 0.6 * (n - 0.5) + (0.25 if r == 0 else 0.0), 0.9)


def plinth(x, y):
    """The wall's stone base: long blocks."""
    r = y - PLINTH
    if r == 0:
        return M('paving', 4.0, 0.9)                  # its lit top edge
    off = 4 if r >= 3 else 0
    if (x + off) % 9 == 8 or r == 3:
        return M('paving', 1.6, 0.8)
    return M('paving', 2.8 + 0.4 * (lk.noise((x + off) // 9, r // 3, 8) - 0.5), 0.9)


def wall(v):
    for y in range(WALL_TOP, GROUND):
        for x in range(N):
            p = plinth(x, y) if y >= PLINTH else brick(x, y)
            lk.put(v, x, y, p)
    # beyond the gate's eave on the right the courtyard wall runs on, capped with tiles
    for x in range(N):
        if dist(x) > HW_EAVE + 0.6:
            lk.put(v, x, WALL_TOP - 1, M('tile', 5.4, 0.8))
            lk.put(v, x, WALL_TOP, M('tile', 2.6, 0.6))


def couplet(v, x, y0, y1, seed=0):
    """A couplet strip two pixels wide on the wall: red paper, its gold marks (lettering(),
    never a character) a little softer than the kit's so the strip reads red."""
    for y in range(y0, y1 + 1):
        for i in range(2):
            lk.put(v, x + i, y, M('silk', 4.2 + (0.4 if i == 0 else 0) - 0.4 * (y - y0) / max(1, y1 - y0), 0.8))
    for (i, j), val in lk.lettering(2, y1 - y0 - 1, seed, True).items():
        lk.put(v, x + i, y0 + 1 + j, M('gilt', 5.6 if val == 2 else 4.0, 0.35))


def couplets(v):
    for i, x in enumerate(COUPLETS):
        couplet(v, x, 41, 51, seed=3 + 4 * i)
    # the short strip over the lintel
    x0, x1, y0, y1 = 22, 37, 36, 37
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            lk.put(v, x, y, M('silk', 5.0 - 0.3 * (y - y0), 0.8))
    for (i, j), val in lk.lettering(x1 - x0 - 1, 2, seed=9, vertical=False).items():
        lk.put(v, x0 + 1 + i, y0 + j, M('gilt', 6.2 if val == 2 else 4.6, 0.35))


STUD_ROWS = (42, 45, 48, 51, 54)
STUD_COLS = (2, 5, 8)
DIAMOND = (5, 44, 3)                 # the paper's centre (column in the leaf, row) and radius
MARK = lk._MARKS_3x3[0]              # its gold mark: the kit's brushed blob, not a character


def leaf(v, left):
    """One leaf of the doors: c counts columns from its outer edge, 0..10."""
    x0, x1, y0, y1 = DOOR
    for y in range(y0, y1 + 1):
        for c in range(11):
            x = x0 + c if left else x1 - c
            if y == y0:
                p = M('lacquer', 1.8, 0.6)                    # in the lintel's shadow
            elif c == 0:
                p = M('lacquer', 2.6, 0.7)                    # the outer stile
            elif c == 10:
                p = M('lacquer', 1.4 if left else 2.0, 0.5)   # the seam
            else:
                p = M('lacquer', 3.6 + 0.3 * (c in (1, 9)), 0.9)
            lk.put(v, x, y, p)
    # brass studs in rows, where the paper and the knocker leave room
    dc, dy, dr = DIAMOND
    for y in STUD_ROWS:
        for c in STUD_COLS:
            if abs(c - dc) + abs(y - dy) <= dr + 1:
                continue
            if c == 8 and 46 <= y <= 51:
                continue
            x = x0 + c if left else x1 - c
            lk.put(v, x, y, M('brass', 5.2, 0.9))
    # the square of red paper turned on its point, a gold border and a gold mark
    for j in range(-dr, dr + 1):
        for i in range(-dr, dr + 1):
            if abs(i) + abs(j) > dr:
                continue
            c = dc + i if left else dc - i
            x = x0 + c if left else x1 - c
            edge = abs(i) + abs(j) == dr
            lk.put(v, x, dy + j, M('silk', 6.0, 0.6) if edge else M('silk', 4.8, 0.6))
    for j, row in enumerate(MARK):
        for i, ch in enumerate(row):
            if ch == '.':
                continue
            c = dc - 1 + i if left else dc + 1 - i
            x = x0 + c if left else x1 - c
            lk.put(v, x, dy - 1 + j, M('gilt', 6.0 if ch == '2' else 4.4, 0.35))
    # the ring knocker by the seam: a brass plate and a ring hanging from it
    kc = 8
    kx = x0 + kc if left else x1 - kc
    for (dx, dy_, st) in ((0, 46, 4.6), (-1, 47, 4.2), (0, 47, 6.4), (1, 47, 4.2)):
        lk.put(v, kx + dx, dy_, M('brass', st, 0.8))             # the round plate
    for (dx, dy_, st) in ((-1, 49, 5.6), (1, 49, 4.0), (0, 50, 4.6)):
        lk.put(v, kx + dx, dy_, M('brass', st, 0.8))             # the ring hanging from it


# A stone drum on a block at each side of the doorway, the left one: o outline, D face,
# H its highlight toward the lantern, b the block.
DRUM = ['.oo.',
        'oHDo',
        'oDDo',
        '.oo.',
        'bbbb']
DRUM_STEP = {'o': 1.4, 'D': 5.0, 'H': 7.0, 'b': 3.6}


def drums(v):
    for j, row in enumerate(DRUM):
        for i, ch in enumerate(row):
            if ch == '.':
                continue
            x, y = 13 + i, SILL - len(DRUM) + 1 + j
            st = DRUM_STEP[ch]
            lk.put(v, x, y, M('paving', st, 0.9))
            lk.put(v, mirror(x), y, M('paving', st, 0.9))


def doorway(v):
    fx = FRAME_X
    for y in range(LINTEL[0], SILL + 1):
        for x in fx:
            outer = x in (fx[0], fx[3])
            lk.put(v, x, y, M('teak', 3.0 if outer else 1.8, 0.7))
    for y in LINTEL:
        for x in range(fx[0], fx[3] + 1):
            lk.put(v, x, y, M('teak', 3.2 if y == LINTEL[0] else 2.0, 0.7))
    leaf(v, True)
    leaf(v, False)
    for x in range(DOOR[0], DOOR[1] + 1):
        lk.put(v, x, SILL, M('teak', 3.4, 0.8))           # the raised threshold


def step_and_ground(v):
    x0, x1, top, riser = STEP
    for x in range(x0, x1 + 1):
        lk.put(v, x, top, M('paving', 4.4 + 0.4 * (lk.noise(x // 5, 1, 2) - 0.5), 1.0))
        lk.put(v, x, riser, M('paving', 2.0, 0.7))
    for y in range(GROUND, N):
        for x in range(N):
            r = y - GROUND
            off = 3 if r % 2 else 0
            joint = (x + off) % 7 == 6
            lk.put(v, x, y, M('paving', (1.4 if joint else 2.8) - 0.15 * r
                               + 0.4 * (lk.noise((x + off) // 7, r, 4) - 0.5), 0.9))


# The roof's top faces the sky, not the lanterns hung under it: their tint stays off it.
ROOF_TOP = (0, 0, N - 1, EAVE - 1)


def lanterns(v):
    """The two lanterns under the eaves, swaying a pixel each way once a loop in the air the
    crackle stirs (the right one a moment after the left), their light moving with them on
    the wall, the doors and the step. Returns their n frames."""
    n = v.n
    frames = [dict() for _ in range(n)]
    lights = []
    for x, ph in zip(LANTERNS, (0.0, 0.9)):
        fr, centres = lk.swinging_lantern(n, x, 35, 'M', cord=1, amp=1.0, cycles=1, phase=ph, lag=0.08,
                                          speed_ms=SPEED)
        for k in range(n):
            frames[k].update(fr[k])
        lights.append(lk.lantern_light(centres, 17.0, 1.7, tint=0.8, box=ROOF_TOP))
    # both lanterns' light together in the doorway and on the step
    lights.append(lk.Light(GX, 46.0, 16.0, 0.8, None, tint=0.25, colour=lk.LANTERN_TINT, box=ROOF_TOP))
    lights.append(lk.Light(GX, 59.0, 26.0, 1.6, None, tint=0.6, colour=lk.LANTERN_TINT, squash=2.4))
    for li in lights:
        li.apply(v)
    return frames


# ---- the firecrackers

def string_still(v):
    """The string in the still picture: a red knot under the eave's tip, then a braid of red
    crackers, two on each row, the long one swapping sides row by row (so the long ones of
    the left side sit on even rows), and the burnt stub of fuse below the last."""
    lk.put(v, FX, STRING_TOP - 1, M('ink', 4.0, 0.5))
    lk.put(v, FX, STRING_TOP, M('silk', 6.0, 0.8))
    for y in range(STRING_TOP + 1, STRING_END + 1):
        s = -1 if y % 2 == 0 else 1
        lk.put(v, FX, y, M('silk', 3.0, 0.3))             # the braid, in its own shadow
        lk.put(v, FX + s, y, M('silk', 6.8, 0.35))
        lk.put(v, FX + 2 * s, y, M('silk', 5.2, 0.35))
        lk.put(v, FX - s, y, M('silk', 4.6, 0.35))
    lk.put(v, FX, STRING_END + 1, M('teak', 2.4, 0.5))
    lk.put(v, FX, STRING_END + 2, M('teak', 1.4, 0.5))


# Where pops go off, bottom to top: (row, side). A pop's burst covers its row and the rows
# either side, from the cracker's inner end to three pixels beyond its outer end, so on each
# side the places four rows apart never share a pixel, and the two sides never meet.
SLOTS = [(57, 1), (56, -1), (53, 1), (52, -1), (49, 1), (48, -1), (45, 1), (44, -1)]
# Which place pops in each frame: a run up the string, another with neighbours swapped, and
# the first half of a third. A place pops again four frames after it last did at the soonest
# (600 ms), the seam included.
ORDER = [0, 1, 2, 3, 4, 5, 6, 7, 0, 2, 1, 3, 4, 6, 5, 7, 0, 1, 2, 3]
MIN_GAP = 4          # frames between two flashes at any one pixel


def pops():
    """Every pop of the loop: (frame, x, y, side), one a frame."""
    out = []
    for k, i in enumerate(ORDER):
        y, s = SLOTS[i]
        out.append((k, FX + 2 * s, y, s))
    return out


def burst(x, y, s, age):
    """A pop's pixels `age` frames after it goes off: {(x, y): colour}, its sparks thrown
    outward (side s). It flashes once and dies down on the same pixels, so no pixel of it
    brightens twice."""
    if age == 0:
        return {(x, y): SPARK[0], (x + s, y): SPARK[1], (x - s, y): SPARK[2],
                (x, y - 1): SPARK[1], (x, y + 1): SPARK[2],
                (x + 2 * s, y - 1): SPARK[2], (x + 2 * s, y + 1): SPARK[3], (x + 3 * s, y): SPARK[3]}
    if age == 1:
        return {(x, y): SPARK[3], (x + s, y): SPARK[4], (x + 2 * s, y - 1): SPARK[4], (x + 3 * s, y): SPARK[4]}
    return {}


def crackle_light(plist):
    """The crackle's flash on the wall round the string, following the pops up it. Kept soft
    (strength 0.75) so the wall beside the string, which brightens as each run passes,
    rises under 8 L* between runs and never reads as a blink."""
    ys = [0.0] * FRAMES
    top = None
    for (k, x, y, s) in plist:
        top = y if top is None or y > top + 6 else min(top, y)     # a new run starts low
        ys[k] = float(top)
    return lk.Light([float(FX)] * FRAMES, ys, 6.5, 0.75, None, tint=0.45, colour='#7A3A10')


def under(v, x, y, k, cache={}):
    """The still picture's colour at (x, y) in frame k (its light included)."""
    key = (id(v), x, y, k)
    if key not in cache:
        p = v.base.get(x, y) or v.back.get(x, y)
        cache[key] = v.colour(p, x, y, k) if p else '#000000'
    return cache[key]


def smoke_alpha(v, plist):
    """The smoke: a plume rising off the crackle, wavering and thinning as it climbs, in
    billows that drift up through it (a pattern moving up a whole number of its lengths each
    loop, so the loop has no seam and no pixel of it changes quickly), and a small puff
    where each pop has just gone off. On the face it gathers under the eave; in the art
    version it rises past the eave's tip into the sky. Returns n frames of {(x, y): alpha}."""
    n = v.n
    rise = 0.75 if v.art else 0.5                    # px a frame: 15 or 10 px a loop
    shift = rise * n
    p1, p2 = shift, shift / 2.0                      # its waver and its billows
    top = 10 if v.art else 34
    peak = 0.5 if v.art else 0.4
    base = 50.0                                      # where it is thickest
    acc = [dict() for _ in range(n)]
    for k in range(n):
        for y in range(top, 59):
            u = y + rise * k
            if y >= base:
                dens = max(0.0, (58 - y) / (58 - base))
                w = 1.6
            else:
                dens = math.exp(-(base - y) / (22.0 if v.art else 8.0))
                w = 1.6 + 0.17 * (base - y)
            if y < top + 3:
                dens *= (y - top + 1) / 4.0
            cx = FX + (0.16 if v.art else 0.08) * max(0.0, base - y) + 0.7 * math.sin(2 * math.pi * u / p1)
            bill = 0.62 + 0.38 * math.sin(2 * math.pi * u / p2 + 1.3)
            for x in range(int(cx - 2 * w) - 1, int(cx + 2 * w) + 2):
                a = peak * dens * bill * math.exp(-((x - cx) / w) ** 2)
                if a > 0.02:
                    acc[k][(x, y)] = a
    # each pop's own puff, on pixels its flash lit or beside them, thinning frame by frame
    # so none of them brightens again as the flash dies
    for (k0, x, y, s) in plist:
        for t, a in ((1, 0.34), (2, 0.24), (3, 0.12)):
            k = (k0 + t) % n
            pts = [(x, y - 1), (x - s, y - 1)] + ([(x, y)] if t >= 2 else [])
            for p in pts:
                prev = acc[k].get(p, 0.0)
                acc[k][p] = 1 - (1 - prev) * (1 - a)
    return acc


def land_row(x, rnd):
    """Where a shred comes to rest: the step's top in front of the doors, the paving
    elsewhere."""
    if STEP[0] <= x <= STEP[1]:
        return STEP[2]
    return GROUND + rnd.randint(0, 3)


def shred_path(rnd, x, y, s):
    """A shred of red paper thrown up and out of a pop at (x, y) (side s), fluttering down:
    its place each frame till it lands, or None when it leaves the panel or has not landed
    within the loop. A shred from the left side is thrown out over the wall; one from the
    right falls down the panel's edge."""
    px, py = x + 2 * s + 0.0, y - 2.0
    vx = rnd.uniform(-2.2, -0.5) if s < 0 else rnd.uniform(0.0, 0.4)
    vy = -rnd.uniform(0.3, 0.8)
    amp, freq, ph = rnd.uniform(0.3, 0.7), rnd.uniform(0.6, 1.0), rnd.uniform(0, 2 * math.pi)
    wind = rnd.uniform(-0.3, 0.0) if s < 0 else 0.0
    term = rnd.uniform(0.7, 1.1)
    path = []
    land = None
    for t in range(FRAMES - 2):
        X = int(round(px + amp * min(1.0, t / 4.0) * math.sin(ph + freq * t)))
        Y = int(round(py))
        if not (0 <= X < N) or Y >= N:
            return None
        if land is None and Y >= GROUND - 3:
            land = land_row(X, rnd)
        path.append((X, Y))
        if land is not None and Y >= land:
            return path
        px += vx
        py += vy
        vx = vx * 0.6 + wind * 0.4
        vy = min(term, vy + 0.3)
    return None


def _events(path, k0, n):
    """The (pixel, frame) a shred arrives at each pixel it passes (one event per stay), or
    None when it hangs on one pixel more than two frames."""
    out = []
    stay = 0
    for t, p in enumerate(path):
        if t == 0 or path[t - 1] != p:
            out.append((p, (k0 + t) % n))
            stay = 1
        else:
            stay += 1
            if stay > 2:
                return None
    return out


def shred_colours(path):
    """A shred's colour each frame: it turns over (lit side, shadowed side) every second
    pixel it moves to, never while it stays on one."""
    out, moves = [], 0
    for t, p in enumerate(path):
        if t and path[t - 1] != p:
            moves += 1
        out.append(PAPER[0] if (moves // 2) % 2 == 0 else PAPER[1])
    return out


def _clear(events, taken, n):
    for p, k in events:
        for k2 in taken.get(p, ()):
            g = (k - k2) % n
            if min(g, n - g) < MIN_GAP:
                return False
    # nor may the shred come back to a pixel it left
    seen = {}
    for p, k in events:
        if p in seen:
            g = (k - seen[p]) % n
            if min(g, n - g) < MIN_GAP:
                return False
        seen[p] = k
    return True


def papers(v, plist, want=12, seed=8):
    """Shreds of paper, one thrown by some of the pops: each kept only where no pixel it
    passes flashes again within MIN_GAP frames (a pop there, or another shred)."""
    import random
    n = v.n
    rnd = random.Random(seed)
    taken = {}
    for (k0, x, y, s) in plist:
        for p in burst(x, y, s, 0):
            taken.setdefault(p, []).append(k0)
    out = []
    order = list(range(len(plist)))
    rnd.shuffle(order)
    for i in order:
        if len(out) >= want:
            break
        k0, x, y, s = plist[i]
        for _ in range(60):
            path = shred_path(rnd, x, y, s)
            if not path:
                continue
            ev = _events(path, k0 + 1, n)
            if ev is not None and _clear(ev, taken, n):
                for p, k in ev:
                    taken.setdefault(p, []).append(k)
                out.append((k0 + 1, path))
                break
    return out


# Scraps of red paper already down, (x, y, tone): under the string and blown to the step.
SCRAPS = [(48, 61, 4.6), (50, 60, 3.8), (51, 62, 5.0), (53, 61, 4.2), (54, 63, 4.8), (55, 60, 5.2),
          (56, 62, 3.6), (58, 61, 4.8), (59, 63, 4.0), (60, 60, 4.4), (61, 62, 5.2), (62, 61, 3.8),
          (52, 63, 3.6), (57, 63, 5.0), (44, 58, 4.4), (41, 58, 3.8), (46, 61, 4.2), (36, 58, 4.0)]


def crackle(v):
    """The pops' light, and the paper that has come down: each shred lands where a scrap
    already lies, so it settles unseen."""
    plist = pops()
    crackle_light(plist).apply(v)
    for (x, y, st) in SCRAPS:
        lk.put(v, x, y, M('silk', st, 0.8))
    shreds = papers(v, plist)
    print(f"{'art' if v.art else 'face'}: {len(shreds)} shreds of paper")
    for (_, path) in shreds:
        lx, ly = path[-1]
        lk.put(v, lx, ly, M('silk', 4.4, 0.8))
    return plist, shreds


def crackle_frames(v, plist, shreds, lanterns_):
    """Everything that moves, in one layer: the lanterns, the smoke, the paper, the pops."""
    n = v.n
    smoke = smoke_alpha(v, plist)
    frames = []
    for k in range(n):
        f = dict(lanterns_[k])
        for (x, y), a in smoke[k].items():
            if 0 <= x < N and 0 <= y < N and v.free(x, y) and a > 0.05:
                f[(x, y)] = mix(under(v, x, y, k), SMOKE, a)
        for (k0, path) in shreds:
            t = (k - k0) % n
            if t < len(path) - 1:
                f[path[t]] = shred_colours(path)[t]
        for (k0, x, y, s) in plist:
            for (px, py), c in burst(x, y, s, (k - k0) % n).items():
                if 0 <= px < N and 0 <= py < N:
                    f[(px, py)] = c
        frames.append(f)
    return frames


def paint(v):
    stops = lk.night_sky(horizon=40)
    lk.sky(v, stops, stars=14 if v.art else 4, star_y=24 if v.art else 20, seed=21)
    wall(v)
    roof(v)
    couplets(v)
    doorway(v)
    drums(v)
    step_and_ground(v)
    string_still(v)
    lanterns_ = lanterns(v)
    plist, shreds = crackle(v)
    v.anim('moving', crackle_frames(v, plist, shreds, lanterns_), lit=False)


# ---- looking at it

def _frames(sub=''):
    from lib import render_frames
    sc = json.loads(pathlib.Path(os.path.join(lk.DESIGNS, SLUG, sub, 'scene.json')).read_text())
    return sc, render_frames(sc), render_frames(dict(sc, device_text=[]))


def moments(frames=(0, 1, 2, 3, 4, 8, 12, 16), name='zoom-moments'):
    """8x zooms of frames of the loop, face and art, in rows of four."""
    from PIL import Image
    for sub, suffix in (('', ''), ('art', '-art')):
        _, fr, _ = _frames(sub)
        cols = 4
        rows = (len(frames) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * 520 - 8, rows * 520 - 8), (40, 40, 40))
        for i, k in enumerate(frames):
            im = Image.fromarray(fr[k].astype('uint8')).resize((512, 512), Image.NEAREST)
            sheet.paste(im, ((i % cols) * 520, (i // cols) * 520))
        out = os.path.join(lk.DESIGNS, SLUG, name + suffix + '.png')
        sheet.save(out)
        print('wrote', out)


def crop(box=(44, 30, 63, 63), frames=tuple(range(8)), scale=12, name='crop-string.png', sub=''):
    """Frames of the face (or with sub='art' the art version) cut to box, side by side."""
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


def _lstar(fr):
    import numpy as np
    a = np.array(fr).astype(float) / 255.0
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    Y = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    L = np.where(Y > 0.008856, 116 * np.cbrt(Y) - 16, 903.3 * Y)
    return Y, L


def _flashes(series, thr):
    """The frames a pixel flashes in: a rise of thr L* from the lowest it fell to since
    its last flash, going once round the loop from its darkest frame."""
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
    and of 10, a faint one), and how much the picture's total brightness changes frame to
    frame. Returns what breaks the series' limit (lk.MAX_HZ), if anything."""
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
    print(f'{name}: total brightness {tot.mean():.4f}, range {(tot.max() - tot.min()) / tot.mean() * 100:.2f}%, '
          f'largest frame-to-frame change {max(steps):.2f}%')
    return problems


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
    print('comfort:', comfort() + comfort('art') or 'clean')
    moments()
    crop()
