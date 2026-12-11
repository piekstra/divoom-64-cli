"""mad-lab: The Laboratory, the eighth picture of Film I: After Dark.

A mad scientist's laboratory under a low stone vault at night, nobody in it. Two big
Tesla coils (copper windings, brass balls) stand left and right at the back of a long
bench, and the violet arc that leaps between them is the picture's one strong light. On
the bench, in front of it: a round-bottomed flask of glowing green over a burner's blue
flame, a twisting glass tube dripping teal into a beaker, a conical flask of amber, two
fat books and a pair of brass goggles. On the left stands a slate switchboard with a lit
meter and a knife switch with a red grip; on the right a white coat hangs on a hook.

The loop tells one small story (ROOM, LEVER, NEEDLE and CLIMB are its clock). The room
rests in the glow of the liquids; the switch throws itself; rings of light climb the
coils while the needle swings over and lightning shows in the window; the balls put out
streamers; the arc leaps across for five frames, a new shape in each, spitting at the
flasks, and the room rises to violet with hard shadows and sinks again in steps; the
switch springs back, and a puff of green smoke pops out of the round flask.

The near vault's dark arch runs across the top of the face and off its edges, behind the
clock; it hides the arc's light from everything beside the clock, and a narrow window in
its right corner shows the storm. The art version opens the vault: a tall skylight on the
storm with a lightning rod hanging down through it, which the arc leaps up to, and a shelf
of bottles and one of books either side.

Hard light: a `facing` map says how squarely each pixel faces the arc, so the coils are
lit on their inner sides only and what stands on the bench shows its dark side, and
shadows() leaves what stands on the bench its shadow on the wood.
"""
import json
import math
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film_kit as fk  # noqa: E402
from film_kit import M, C, mix  # noqa: E402
from lib import render_frames  # noqa: E402

SLUG = 'mad-lab'
FRAMES = 20
SPEED = 150
META = {"title": "The Laboratory", "category": "creative",
        "description": "Two Tesla coils charge up and throw a violet arc across a mad scientist's lab, "
                       "over a bench of bubbling flasks. #laboratory #science #pixelart"}

fk.paint_kit.register_ramps({
    'vault':  ['#07060C', '#0D0B15', '#13101E', '#191527', '#201B31', '#2C2543',
               '#3A3157', '#4A3F6C', '#63558A', '#8172AA', '#A394CB'],
    'copper': ['#120705', '#230F0A', '#361810', '#4C2315', '#69321C', '#8A4424',
               '#AC5A30', '#CC7642', '#E4985E', '#F4BE8A', '#FFE2C0'],
    'slate':  ['#07080E', '#0C0F18', '#121722', '#18202E', '#1F2A3A', '#2B394E',
               '#3A4B64', '#4C607C', '#667C9A', '#8699B6', '#AABAD2'],
    'linen':  ['#0C0B12', '#17161F', '#23222E', '#31303F', '#424254', '#5A5B72',
               '#757792', '#9294B0', '#B3B6CE', '#D5D8E8', '#F6F8FF'],
})

# ---- the story, frame by frame
# 0-2 quiet; 3 the switch closes; 4-7 light climbs the coils; 8-9 the streamers; 10-14 the
# arc; 15 it breaks; 15-19 the green puff, its last wisps gone by 2

# how brightly the arc lights the room, up and down in steps
ROOM = [0, 0, 0, 0.04, 0.06, 0.08, 0.12, 0.18, 0.28, 0.5, 0.78, 1.0, 1.0, 1.0, 0.8, 0.5, 0.24, 0.08, 0, 0]
# the knife switch, and the meter's needle in degrees from upright
LEVER = ['up', 'up', 'mid', 'down', 'down', 'down', 'down', 'down', 'down', 'down',
         'down', 'down', 'down', 'down', 'down', 'mid', 'up', 'up', 'up', 'up']
NEEDLE = [-60, -60, -60, -52, -44, -34, -22, -8, 10, 30, 48, 60, 52, 62, 50, 20, -15, -40, -56, -60]
CLIMB = {4: 49, 5: 46, 6: 43, 7: 40}      # the ring of light on the windings: frame -> row

VIOLET = ['#F8F2FF', '#D2B0FF', '#9A5CFF', '#5A24C8']
TINT = '#4A20A4'

# the liquids, dark .. bright
GREEN = ['#0E5A2C', '#1C9A48', '#3CE074', '#8CFFA6', '#E0FFE2']
TEAL = ['#0A4A54', '#128C92', '#2ED6D2', '#8CFFF4', '#E4FFFC']
AMBER = ['#5A2A08', '#AE5C10', '#F2A02A', '#FFD274', '#FFF2C8']

# ---- the layout

COILS = (17, 47)                  # their centre columns
BALL_Y = 33
BENCH = 53                        # the bench's back edge
TOP = 28                          # the face's first row below the clock's space that may change


ARCH = (26, 102)                  # the face's near arch: its crown's row and its radius


def arch(x):
    """The row of the near arch's underside at x."""
    top, r = ARCH
    return top + r - math.sqrt(r * r - (x - 31.5) ** 2)


def arc_at(x, y):
    """The arc's light at (x, y) when it is full, 0..1."""
    d = math.hypot(max(0.0, abs(x - 32) - 9), y - BALL_Y)
    return max(0.0, 1 - d / 58) ** 1.6


# ---- the room

def back_wall(v):
    """The far wall's stone courses, quiet and dark until the arc lights them."""
    for y in range(64):
        for x in range(64):
            row = y // 5
            joint = y % 5 == 4 or (x + (4 if row % 2 else 0)) % 9 == 0
            v.back.put(x, y, M('vault', 1.0 if joint else 2.0, 0.75 if joint else 1.0))


def near_arch(v):
    """The face's near arch: plain shadowed stone over the whole top of the panel, lit
    only along its underside."""
    dark = set()
    for x in range(64):
        e = arch(x)
        for y in range(0, int(e) + 1):
            dark.add((x, y))
            d = e - y
            a = math.degrees(math.atan2(x - 31.5, sum(ARCH) - y))
            joint = (d < 5.5 and (a + 50) % 4 < 0.5) or 5.5 <= d < 6.5    # the arch's ring of stones
            v.back.put(x, y, M('vault', 0.0 if joint else 1.0, 0.0))
        y = int(e)
        v.back.put(x, y, M('vault', 3.0, 1.0))
    return dark


def bench(v):
    """The long bench's top, seen a little from above."""
    for y in range(BENCH, 64):
        for x in range(64):
            s = 5.0 if y == BENCH else 2.0 if y == 57 else 3.0
            if y == 62:
                s = 5.0
            if y == 63:
                s = 1
            v.base.put(x, y, M('oak', s, 1.3 if y < 62 else 0.6))


# what stands on the bench: its columns, and the row its shadow starts at
SHADOWS = [(12, 22, 59), (25, 33, 53), (36, 42, 57), (44, 51, 57), (53, 61, 56)]


def shadows():
    """The bench's pixels in the hard shadows of what stands on it, from the arc behind."""
    out = set()
    for xa, xb, y0 in SHADOWS:
        for y in range(y0, 64):
            s = 1 + (y - y0) * 0.07
            for x in range(64):
                if 32 + (xa - 32) * s <= x <= 32 + (xb - 32) * s:
                    out.add((x, y))
    return out


STORM = [(0, '#211C46'), (24, '#4A4180')]
LEAD = '#0B0914'


def pane(v, x0, x1, sill, spring, r, bars_x=(), bars_y=()):
    """A pointed window onto the storm: its glass between columns x0 and x1, from its sill
    up to where the arch springs, then two arcs of radius r meeting at the top. Returns the
    glass's pixels."""
    glass = set()
    for y in range(0, sill + 1):
        for x in range(x0, x1 + 1):
            if y < spring:
                d = spring - y
                if math.hypot(x - (x0 + r), d) > r + 0.3 or math.hypot(x - (x1 - r), d) > r + 0.3:
                    continue
            glass.add((x, y))
    for (x, y) in glass:
        for dx, dy in ((1, 0), (-1, 0), (0, -1), (0, 1), (1, -1), (-1, -1)):
            q = (x + dx, y + dy)
            if q not in glass:
                v.back.put(*q, M('vault', 4 if dy < 1 else 5))
    for (x, y) in glass:
        if x in bars_x or y in bars_y:
            v.back.put(x, y, C(LEAD))
        else:
            c = fk.stops_colour(STORM, y)
            cloud = math.sin(x * 0.42 + y * 0.2 + 1) + math.sin(y * 0.75 - x * 0.16)
            v.back.put(x, y, C(mix(c, '#0E0C20', 0.35 if cloud > 0.5 else 0.0)))
    return {p for p in glass if p[0] not in bars_x and p[1] not in bars_y}


def vault(v):
    """The art version's vault: a pair of ribs springing from the walls to a point off the
    top of the panel, dark stone above them."""
    for x in range(64):
        e = 27 - 30 * math.sqrt(max(0.0, 1 - ((x - 31.5) / 33) ** 2))
        for y in range(0, 64):
            if y < e - 1:
                v.back.put(x, y, M('vault', 0.6, 0.3))
            elif y < e + 1:
                v.back.put(x, y, M('vault', 3))


SKYLIGHT = (23, 41)               # its glass's columns on the art version
WINDOW = (56, 61)                 # the lancet's, high on the face's right
ROD = (32, 22)                    # the ball at the foot of the lightning rod


def rod(v, facing):
    """The lightning rod down through the skylight, on two porcelain insulators, to a brass ball."""
    x, yb = ROD
    for y in range(0, yb - 2):
        v.base.put(x, y, M('copper', 5 if y % 6 else 7))
    for y in (15, 17):
        for dx in (-1, 0, 1):
            v.base.put(x + dx, y, M('linen', 6 if dx < 1 else 4.4))
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            if abs(dx) + abs(dy) < 4:
                v.base.put(x + dx, yb + dy, M('brass', 4.6 - 0.8 * dy - 0.3 * dx))
                facing[(x + dx, yb + dy)] = 0.9 if dy > 0 else 0.3
    v.base.put(x - 1, yb - 1, M('brass', 8))


BOTTLES = {                       # on the art version's shelves: (drawing, colour)
    'round': ([".GGG.", "..g..", ".hvg.", "hSSSg", "gLLLg", ".ggg."], ['#4A0C44', '#A0248C', '#E04CC8', '#FF9CEC', '#FFE2F8']),
    'tall': ([".G.", ".g.", "hvg", "hvg", "hSg", "gLg", "gLg", "gLg"], GREEN),
    'jar': (["GGGG", "hvvg", "hSSg", "gLLg", "gLLg"], AMBER),
}


def shelves(v, facing):
    """The art version's two shelves: bottles on the left one, books and a brass globe on
    the right."""
    for x0, x1 in ((0, 15), (48, 63)):
        for x in range(x0, x1 + 1):
            v.base.put(x, 23, M('oak', 5))
            v.base.put(x, 24, M('oak', 2))
        for x in (x0 + 2, x1 - 2):
            v.base.put(x, 25, M('iron', 4))
            v.base.put(x, 26, M('iron', 3))
    for name, x in (('jar', 1), ('tall', 6), ('round', 10)):
        rows, col = BOTTLES[name]
        vessel(v, rows, (x, 23 - len(rows)), col, (x + len(rows[0]) // 2, 21, 1.2))
    for x, w, top, ramp, st in ((62, 2, 14, 'leather', 5), (60, 2, 16, 'slate', 5), (58, 2, 15, 'banker', 4), (56, 2, 17, 'manila', 4)):
        for y in range(top, 23):
            for dx in range(w):
                v.base.put(x + dx, y, M('brass' if y == top + 2 else ramp, st - dx))
                facing[(x + dx, y)] = 0.3
    gx, gy = 51, 18
    for y in range(gy - 3, gy + 4):
        for x in range(gx - 3, gx + 4):
            d = math.hypot(x - gx, y - gy)
            if d <= 2.6:
                v.base.put(x, y, M('slate', 6 - 0.9 * (x - gx + y - gy)))
            elif d <= 3.4:
                v.base.put(x, y, M('brass', 6))
    v.base.put(gx, gy + 4, M('brass', 5))


# ---- the coils

def coil(v, cx, side, facing):
    """A Tesla coil: a brass ball, a flange, a copper winding on a wide foot. side: +1 if
    the arc is to its right, which is the side it lights, hard."""
    for y in range(BALL_Y - 4, BALL_Y + 5):
        for x in range(cx - 4, cx + 5):
            dx, dy = (x - cx) * side, y - BALL_Y
            if dx * dx + dy * dy > 19:
                continue
            n = 0.45 * dx / 4.4 - 0.75 * dy / 4.4
            v.base.put(x, y, M('brass', 3.4 + 2.4 * n))
            facing[(x, y)] = max(0.0, min(1.0, (dx + 0.5) / 3.0)) if dx >= 0 else 0.0
    for (dx, dy, b) in ((1, -3, 8), (2, -3, 6.6), (1, -2, 6.6)):
        v.base.put(cx + dx * side, BALL_Y + dy, M('brass', b))
    y = BALL_Y + 5
    for dx in range(-4, 5):
        v.base.put(cx + dx, y, M('brass', 5 if abs(dx) < 4 else 3))
        facing[(cx + dx, y)] = 0.8 if dx * side > 0 else 0.0
    prof = [1.6, 3.2, 4.8, 5.6, 4.6, 3.2, 2.0]
    for y in range(BALL_Y + 6, BENCH - 2):
        turn = (y - BALL_Y) % 2 == 0
        for dx in range(-3, 4):
            v.base.put(cx + dx, y, M('copper', prof[dx * side + 3] - (0 if turn else 2.4)))
            facing[(cx + dx, y)] = (0, 0, 0, 0.1, 0.5, 0.8, 0.7)[dx * side + 3]
    for i, y in enumerate((BENCH - 2, BENCH - 1)):
        for dx in range(-4 - i, 5 + i):
            v.base.put(cx + dx, y, M('brass', 3 - i))
            facing[(cx + dx, y)] = 0.5 if dx * side > 0 else 0.0


# ---- the switchboard

PANEL = (0, 35, 11, 63)


def switchboard(v, facing):
    """The slate switchboard: a brass frame, a lit meter, and the knife switch's hinges and
    clips. Its needle, lamps and switch are drawn by needle(), lamps() and lever()."""
    x0, y0, x1, y1 = PANEL
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            facing[(x, y)] = 0.15
            if y == y0 or x == x1:
                v.base.put(x, y, M('brass', 4 if y == y0 else 3))
                facing[(x, y)] = 0.9 if x == x1 else 0.5
            else:
                v.base.put(x, y, M('slate', 2))
    for x in (3, 8):
        for dx in (-1, 0, 1):
            v.base.put(x + dx, 54, M('brass', 6))            # the hinges
            v.base.put(x + dx, 55, M('brass', 3))
        for y in (50, 59):                                   # the clips the blades close into
            v.base.put(x - 1, y, M('copper', 4))
            v.base.put(x + 1, y, M('copper', 4))


METER = (5.5, 42.5)


def meter(v):
    """The meter's lit face. Returns the pixels its needle may draw on."""
    cx, cy = METER
    face = set()
    for y in range(37, 43):
        for x in range(1, 11):
            d = math.hypot(x + 0.5 - cx - 0.5, (y + 0.5 - cy) * 0.95)
            if d <= 5.0:
                face.add((x, y))
    for (x, y) in face:
        edge = any(p not in face for p in ((x - 1, y), (x + 1, y), (x, y - 1)))
        red = x >= 8 and edge
        v.base.put(x, y, C('#E0442E' if red else '#B88A4A' if edge else '#F2D8A0'))
    for x in range(1, 11):
        v.base.put(x, 43, M('brass', 4, 0.5))
    return face


def needle(face):
    """The meter's needle, over as the charge builds."""
    cx, cy = METER
    out = []
    for k in range(FRAMES):
        a = math.radians(NEEDLE[k])
        f = {}
        for t in range(0, 10):
            r = t * 0.5
            x, y = cx + r * math.sin(a), cy - r * math.cos(a) - 0.5
            p = (int(round(x)), int(round(y)))
            if p in face:
                f[p] = '#3A120C'
        out.append(f)
    return out


GRIP = ['#FF7A5C', '#E23A2C', '#8E1A1C']
BLADE = '#F0B080'


def lever(pose, k):
    """The knife switch, thrown up, half way (the grip toward the viewer) or down: two
    copper blades on their hinges, joined by a bar with a red grip."""
    f = {}

    def rect(x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                f[(x, y)] = c

    if pose == 'mid':
        for x in (3, 8):
            rect(x, 53, x, 55, BLADE)
        rect(2, 54, 9, 55, '#5A4636')
        rect(4, 52, 7, 56, GRIP[1])
        rect(4, 52, 7, 52, GRIP[0])
        rect(4, 56, 7, 56, GRIP[2])
        return f
    up = pose == 'up'
    for x in (3, 8):
        rect(x, 49 if up else 55, x, 53 if up else 59, BLADE)
    y = 48 if up else 60
    rect(2, y, 9, y, '#7A5A40')
    y0, y1 = (45, 47) if up else (61, 63)
    rect(5, y0, 5, y1, GRIP[0])
    rect(6, y0, 6, y1, GRIP[1])
    rect(4, y0 if up else y1, 7, y0 if up else y1, GRIP[1])
    if not up and k == 3:                                    # it closes with a snap
        for x in (2, 4, 7, 9):
            f[(x, 58)] = VIOLET[1]
        for x in (1, 5, 6, 10):
            f[(x, 57)] = VIOLET[2]
    return f


def lamps(k):
    """The pilot lamps: green while it rests, red while the charge is up."""
    hot = ROOM[k] >= 0.1
    return {(2, 46): '#1C4A2C' if hot else '#5CF08A', (9, 46): '#FF5A48' if hot else '#4A1A1C'}


# ---- the bench's still life

FLASK_AT = (24, 39)
FLASK = ["...GGGGG...",
         "....h.g....",
         "....h.g....",
         "...hvvvg...",
         "..hvvvvvg..",
         ".hvvvvvvvg.",
         "hvvvvvvvvvg",
         "hSSSSSSSSSg",
         "gLLLLLLLLLg",
         "gLLLLLLLLLg",
         "gLLLLLLLLLg",
         ".gLLLLLLLg.",
         "..gLLLLLg..",
         "...ggggg..."]
CONE_AT = (53, 47)
CONE = ["..GGGGG..",
        "...h.g...",
        "...h.g...",
        "...hvg...",
        "..hvvvg..",
        "..hvvvg..",
        ".hvvvvvg.",
        ".hSSSSSg.",
        "hLLLLLLLg",
        "gLLLLLLLg",
        "gLLLLLLLg",
        ".ggggggg."]
BEAKER_AT = (36, 55)
BEAKER = ["G.....G",
          "g.....g",
          "hSSSSSg",
          "gLLLLLg",
          "gLLLLLg",
          ".ggggg."]
GLASS = {'g': M('glass', 5), 'G': M('glass', 6), 'h': C('#A8D4D0')}


def vessel(v, rows, at, liquid, heart):
    """A glass vessel from its drawing: g glass (tinted by what it holds, below the
    surface), G its lip, h a highlight, v the vapour over the liquid, S the liquid's
    surface, L the liquid, brightest round `heart` (x, y, radius)."""
    x0, y0 = at
    top = next(j for j, row in enumerate(rows) if 'S' in row)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            x, y = x0 + i, y0 + j
            if ch == 'g' and j > top:
                v.base.put(x, y, C(mix(liquid[0], '#7A94A0', 0.25)))
            elif ch in GLASS:
                v.base.put(x, y, GLASS[ch])
            elif ch == 'v':
                v.base.put(x, y, C(mix('#0C0B14', liquid[0], 0.35 + 0.4 * j / top)))
            elif ch == 'S':
                v.base.put(x, y, C(liquid[3]))
            elif ch == 'L':
                d = math.hypot(x - heart[0], (y - heart[1]) * 1.2)
                v.base.put(x, y, C(liquid[2] if d < heart[2] else liquid[1]))


def burner(v):
    """The tripod the round flask stands on and the burner under it."""
    for x in range(23, 36):
        v.base.put(x, 53, C('#343A46' if 24 < x < 34 else '#232833'))
    for y in range(54, 61):
        for x in ((24, 34) if y < 57 else (23, 35)):
            v.base.put(x, y, C('#10121A'))
    for y in (57, 58, 59):
        for x in (28, 29, 30):
            v.base.put(x, y, M('brass', (3, 5, 2)[x - 28]))
    for x in range(27, 32):
        v.base.put(x, 60, M('brass', 2.6))


def flame():
    """The burner's blue flame, three shapes taking turns."""
    shapes = [[".c.", "bcb", "bwb"], ["c..", "bcb", "bwb"], [".c.", "ccb", "bwb"], ["..c", "bcc", "bwb"]]
    col = {'b': '#2A62F0', 'c': '#6CB8FF', 'w': '#E6F8FF'}
    out = []
    for k in range(FRAMES):
        f = {}
        for j, row in enumerate(shapes[(k // 2) % len(shapes)] if k % 5 else shapes[0]):
            for i, ch in enumerate(row):
                if ch in col:
                    f[(28 + i, 54 + j)] = col[ch]
        out.append(f)
    return out


HELIX_X, HELIX_Y = 36, 39
HELIX = [".GGGGG.",
         "..g.g..",
         ".gSSSg.",
         ".gLLLg.",
         "..gLg.."]
TURNS = 3


def tube_path():
    """The twisting tube's pixels in the order the liquid runs: [(x, y, in front?)]. Each turn
    crosses in front from left to right, then behind from right to left."""
    x0, y0 = HELIX_X, HELIX_Y + 4
    out = [(x0 + 3, y0, True), (x0 + 2, y0 + 1, True), (x0 + 1, y0 + 1, True)]
    for t in range(TURNS):
        y = y0 + 1 + 4 * t
        out += [(x0, y, True), (x0 + 1, y + (t > 0), True)] if t else [(x0, y + 1, True)]
        out += [(x0 + 1, y + 1, True), (x0 + 2, y + 1, True), (x0 + 3, y + 1, True), (x0 + 4, y + 2, True),
                (x0 + 5, y + 2, True), (x0 + 6, y + 3, True)]
        if t < TURNS - 1:
            out += [(x0 + 5, y + 3, False), (x0 + 4, y + 3, False), (x0 + 2, y + 3, False), (x0 + 1, y + 4, False)]
    x, y, _ = out[-1]
    out += [(x - 1, y + 1, True), (x - 2, y + 1, True), (x - 3, y + 2, True)]
    seen, path = set(), []
    for p in out:
        if p[:2] not in seen:
            seen.add(p[:2])
            path.append(p)
    return path


def helix(v):
    """The still: a bulb of teal, a glass tube twisting down under it, and the beaker it
    drips in."""
    for j, row in enumerate(HELIX):
        for i, ch in enumerate(row):
            x, y = HELIX_X + i, HELIX_Y + j
            if ch in GLASS:
                v.base.put(x, y, GLASS[ch])
            elif ch != '.':
                v.base.put(x, y, C(TEAL[2]))
    for (x, y, front) in tube_path():
        v.base.put(x, y, C(TEAL[2] if front else TEAL[0]))


def flow():
    """Bright beads of liquid running down the tube."""
    path = tube_path()
    n = len(path)
    out = []
    for k in range(FRAMES):
        f = {}
        for j in range(3):
            head = (k / FRAMES + j) * n / 3
            for t in range(3):
                i = int(head) - t
                if 0 <= i < n and path[i][2]:
                    f[path[i][:2]] = TEAL[4 if t == 0 else 3]
        out.append(f)
    return out


BOOKS = [(58, 60, 12, 22, 'leather', 6), (55, 57, 13, 21, 'slate', 5)]


def books(v, facing):
    """Two fat books lying on the bench."""
    for (y0, y1, x0, x1, ramp, s) in BOOKS:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if x >= x1 - 2 and y0 < y < y1:
                    v.base.put(x, y, M('paper', 6))
                else:
                    band = x in (x0 + 2, x0 + 3)
                    v.base.put(x, y, M('brass' if band else ramp, 4 if band else s - (1 if y == y1 else 0)))
                facing[(x, y)] = 0.8 if y == y0 else 0.1


GOGGLES_AT = (44, 56)
GOGGLES = [".bb..bb.",
           "bghbbghb",
           "bggbbggb",
           ".bb..bb."]


def goggles(v, facing):
    """A pair of brass goggles left on the bench."""
    x0, y0 = GOGGLES_AT
    for j, row in enumerate(GOGGLES):
        for i, ch in enumerate(row):
            if ch != '.':
                v.base.put(x0 + i, y0 + j, {'b': M('brass', 4.4), 'g': C('#1C5A68'), 'h': C('#8CF0F0')}[ch])
                facing[(x0 + i, y0 + j)] = 0.9 if j == 0 else 0.2


COAT_AT = (55, 30)
COAT = ["....#....",
        "...ccc...",
        "..wcdcw..",
        ".wwcdcww.",
        "wwwwdwwww",
        "wwwwdwwws",
        "wswwdwwss",
        "wswwdwwss",
        "wswwdwwss",
        "wsppdwwss",
        "wsppdwwss",
        "wswwdwwss",
        "dswwdwwsd",
        "..wwdwws.",
        "..wwdwws.",
        "..wwdwws."]


def coat(v, facing):
    """A white lab coat on a hook."""
    x0, y0 = COAT_AT
    lg = {'#': M('brass', 6), 'w': M('linen', 4.6), 'c': M('linen', 5.6), 'd': M('linen', 1.6),
          's': M('linen', 3), 'p': M('linen', 3.6)}
    sh = {'#': 1, 'w': 0.9, 'c': 1.0, 'd': 0.2, 's': 0.45, 'p': 0.6}
    for j, row in enumerate(COAT):
        for i, ch in enumerate(row):
            if ch in lg:
                v.base.put(x0 + i, y0 + j, lg[ch])
                facing[(x0 + i, y0 + j)] = sh[ch]


# ---- moving things

def line(pts):
    """The pixels of straight runs between points, in order."""
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            p = (int(round(x0 + (x1 - x0) * i / n)), int(round(y0 + (y1 - y0) * i / n)))
            if not out or out[-1] != p:
                out.append(p)
    return out


def corners(path):
    """The pixels that square off a path's diagonal steps, to give a bolt weight."""
    return [(x1, y0) for (x0, y0), (x1, y1) in zip(path, path[1:]) if x0 != x1 and y0 != y1]


def electric(v, core, k, level, halo=2, branch=()):
    """A bolt's pixels with its violet halo, over the picture as it is at frame k."""
    lo = 0 if v.art else TOP       # on the face it keeps under the clock
    core = [p for p in core if p[1] >= lo]
    cs = set(core)
    f = {}
    near = {}
    for (x, y) in list(core) + list(branch):
        for dx in range(-halo, halo + 1):
            for dy in range(-halo, halo + 1):
                d = math.hypot(dx, dy)
                if 0 < d <= halo + 0.3:
                    p = (x + dx, y + dy)
                    a = (0.62 if d < 1.2 else 0.28 if d < 1.6 else 0.14) * level
                    near[p] = max(near.get(p, 0), a)
    for (x, y), a in near.items():
        if y < lo or not (0 <= x < 64 and y < 64):
            continue
        p = v.base.get(x, y) or v.back.get(x, y)
        under = v.colour(p, x, y, k) if p else '#000000'
        f[(x, y)] = mix(under, VIOLET[2], a)
    for p in branch:
        if p[1] >= lo and p not in cs:
            f[p] = mix(VIOLET[2], VIOLET[1], level)
    for p in cs:
        f[p] = mix(VIOLET[1], VIOLET[0], max(0, level * 1.6 - 0.6))
    return f


# frame -> (its jagged runs, their forks, how bright): streamers feeling their way out of the
# balls, the arc across in five shapes, its last shreds
ARCS = {
    8: ([[(22, 34), (24, 36), (26, 35)], [(42, 32), (40, 30), (38, 31)]], [], 0.6),
    9: ([[(22, 32), (25, 30), (27, 33), (29, 32)], [(42, 34), (39, 36), (37, 33), (35, 34)]], [], 0.75),
    10: ([[(21, 32), (24, 30), (27, 33), (29, 31), (33, 35), (37, 31), (39, 34), (43, 33)]], [], 0.85),
    11: ([[(21, 34), (23, 36), (28, 29), (30, 32), (32, 31), (36, 37), (39, 31), (43, 33)]],
         [[(28, 29), (25, 29)], [(36, 37), (38, 38)]], 1.0),
    12: ([[(21, 31), (25, 34), (27, 30), (31, 36), (34, 33), (36, 29), (39, 35), (43, 32)]],
         [[(31, 36), (29, 38)], [(36, 29), (38, 29)]], 1.0),
    13: ([[(21, 33), (24, 29), (28, 33), (30, 31), (34, 37), (38, 30), (40, 33), (43, 31)]],
         [[(28, 33), (26, 36)], [(34, 37), (32, 38)]], 1.0),
    14: ([[(21, 32), (25, 35), (29, 30), (33, 34), (35, 32), (39, 35), (43, 33)]], [[(29, 30), (31, 29)]], 0.85),
    15: ([[(22, 33), (25, 31), (27, 33)], [(42, 32), (39, 34), (37, 32)]], [], 0.55),
}


def mirrored(run):
    return [(64 - x, y) for x, y in run]


LEAPS = {                         # the art version's: each ball's leap to the rod, the left one's
    'a': [(20, 30), (23, 26), (25, 29), (28, 23), (30, 24)],
    'b': [(20, 31), (24, 29), (23, 26), (28, 26), (30, 23)],
    'c': [(19, 29), (22, 29), (25, 24), (27, 27), (30, 24)],
    'd': [(20, 31), (22, 28), (26, 30), (27, 25), (30, 24)],
}
ARCS_ART = {
    8: ([[(21, 30), (23, 28), (24, 29)], [(43, 30), (41, 28), (40, 29)]], [], 0.6),
    9: ([[(20, 30), (23, 27), (26, 28)], [(44, 30), (41, 28), (39, 29)], [(31, 25), (30, 27)], [(33, 25), (34, 28)]], [], 0.75),
    10: ([LEAPS['a'], mirrored(LEAPS['c'])], [], 0.85),
    11: ([LEAPS['b'], mirrored(LEAPS['a'])], [[(28, 26), (29, 30)], [(39, 29), (36, 31)]], 1.0),
    12: ([LEAPS['c'], mirrored(LEAPS['d'])], [[(27, 27), (28, 31)], [(38, 30), (36, 32)]], 1.0),
    13: ([LEAPS['d'], mirrored(LEAPS['b'])], [[(26, 30), (28, 32)], [(36, 26), (35, 30)]], 1.0),
    14: ([LEAPS['a'], mirrored(LEAPS['c'])], [[(25, 29), (27, 31)]], 0.85),
    15: ([[(20, 30), (23, 28), (25, 29)], [(44, 30), (42, 27), (40, 28)]], [], 0.55),
}


def arcs(v):
    """Frame by frame: sparks climbing the coils, the streamers, the arc, its last shreds."""
    out = [dict() for _ in range(FRAMES)]
    for k, y in CLIMB.items():
        for cx in COILS:
            for dx in range(-4, 5):
                out[k][(cx + dx, y)] = VIOLET[2] if abs(dx) == 4 else VIOLET[1] if abs(dx) > 1 else VIOLET[0]
            for dx in (-3, 3):
                out[k][(cx + dx, y + 3)] = VIOLET[3]
    for k, (runs, forks, lv) in (ARCS_ART if v.art else ARCS).items():
        core = [p for r in runs for p in line(r)]
        twigs = [p for r in forks for p in line(r)] + [p for r in runs for p in corners(line(r))]
        out[k].update(electric(v, core, k, lv, halo=2 if lv >= 0.8 else 1, branch=twigs))
    return out


def bubbles(v):
    """Bubbles rising through the green and the amber, each winking out at the surface."""
    out = [dict() for _ in range(FRAMES)]
    sets = [([(27, 51, 47), (30, 51, 47), (32, 49, 47), (28, 50, 47)], GREEN, [0, 5, 9, 14], 1),
            ([(55, 57, 54), (58, 57, 54)], AMBER, [2, 12], 2)]
    for pts, col, ph, hold in sets:
        for (x, y0, y1), p in zip(pts, ph):
            for rep in (0, 10):
                for i in range((y0 - y1 + 1) * hold):
                    k = (p + rep + i) % FRAMES
                    out[k][(x + (i // hold) % 2, y0 - i // hold)] = col[4] if i % 2 else col[3]
    return out


def drip():
    """A teal drop falling from the tube into the beaker, twice a loop."""
    out = [dict() for _ in range(FRAMES)]
    x = HELIX_X + 2
    for p in (1, 11):
        for i, y in enumerate((55, 56)):
            out[(p + i) % FRAMES][(x, y)] = TEAL[3]
        for dx in (-1, 0, 1):
            out[(p + 2) % FRAMES][(x + dx, 57)] = TEAL[4]
    return out


# the puff, frame by frame: its lobes as (x from the flask's neck, y, radius), and how solid it is
PUFF = {15: ([(0, 37.5, 1.5)], 1.0),
        16: ([(0, 35, 2.7), (-2, 36, 2), (2.2, 35.8, 2.1)], 1.0),
        17: ([(0, 33.5, 3.4), (-3, 34.6, 2.4), (3, 34.4, 2.6), (0, 38, 1.1)], 1.0),
        18: ([(0, 32.4, 3.5), (-3.6, 33.6, 2.5), (3.7, 33.4, 2.7), (1, 37, 1.1)], 0.8),
        19: ([(-0.5, 31.5, 2.6), (-4.4, 32.6, 1.9), (4.2, 32.2, 2.2)], 0.6),
        0: ([(-1, 30.6, 1.6), (-5, 31.6, 1.1), (4.6, 31, 1.5)], 0.45),
        1: ([(-1, 29.6, 0.9), (4.8, 30, 0.8)], 0.35)}


def puff(v):
    """The green puff out of the round flask's neck as the arc lets go."""
    out = [dict() for _ in range(FRAMES)]
    for k, (lobes, a) in PUFF.items():
        lobes = [(29 + dx, y, r) for dx, y, r in lobes]
        for y in range(TOP, 41):
            for x in range(14, 46):
                here = [(x - lx) * -0.5 + (y - ly) * -0.8 - lr * 0.35 for lx, ly, lr in lobes
                        if math.hypot(x - lx, y - ly) <= lr]
                if here:
                    sh = max(here)
                    c = ('#D4FFC8' if a > 0.9 else '#9CF4A4') if sh > 0 else '#6EDC82' if sh > -2 else '#2E9A56'
                    p = v.base.get(x, y) or v.back.get(x, y)
                    out[k][(x, y)] = mix(v.colour(p, x, y, k), c, a)
    return out


def storm(v, glass, strikes):
    """The storm in a window: where it strikes the sky lights up softly and a bolt shows.
    strikes: {frame: (how bright the sky, the bolt's points or None)}."""
    out = [dict() for _ in range(FRAMES)]
    for k, (lv, bolt) in strikes.items():
        for p in glass:
            c = v.back.get(*p)[1]
            out[k][p] = mix(c, '#8E80D8', lv)
        if bolt:
            for p in line(bolt):
                if p in glass:
                    out[k][p] = VIOLET[0] if lv > 0.3 else VIOLET[1]
    return out


# ---- the picture

def paint(v):
    """The laboratory, its light and its moving things, into v (the face or the art version)."""
    facing = {}                   # how squarely each pixel faces the arc, 0..1 (1 where not given)
    back_wall(v)
    if v.art:
        dark = set()
        vault(v)
        glass = pane(v, *SKYLIGHT, 24, 13, 14, bars_x=(27, 32, 37), bars_y=(6, 13, 20))
        rod(v, facing)
        shelves(v, facing)
        glass -= set(v.base.px)
        fork = [(31, 0), (29, 5), (31, 8), (25, 16), (28, 17), (24, 24)]
    else:
        dark = near_arch(v)
        glass = pane(v, *WINDOW, 20, 9, 6, bars_x=(58,), bars_y=(8, 14))
        fork = [(60, 5), (60, 7), (61, 10), (59, 12), (57, 15), (57, 18)]
    strikes = {5: (0.12, None), 6: (0.3, fork), 7: (0.42, fork), 8: (0.25, None), 9: (0.1, None)}
    bench(v)
    for cx, side in zip(COILS, (1, -1)):
        coil(v, cx, side, facing)
    coat(v, facing)
    switchboard(v, facing)
    face = meter(v)
    burner(v)
    vessel(v, FLASK, FLASK_AT, GREEN, (29, 48, 3.6))
    helix(v)
    vessel(v, BEAKER, BEAKER_AT, TEAL, (39, 59, 2))
    vessel(v, CONE, CONE_AT, AMBER, (57, 56, 2.5))
    books(v, facing)
    goggles(v, facing)
    sh = shadows()
    edge = {(x, int(arch(x))) for x in range(64)}

    def arclight(x, y, k):
        if k is None or not ROOM[k]:
            return 0.0
        if (x, y) in dark and (x, y) not in edge:
            return 0.0
        if y >= BENCH and (x, y) in sh and (x, y) not in facing:
            return 0.0
        return ROOM[k] * arc_at(x, y) * facing.get((x, y), 1.0)

    v.lights.append(lambda x, y, k: 4.6 * arclight(x, y, k))
    v.tints.append((lambda x, y, k: 0.5 * arclight(x, y, k), TINT))
    for (gx, gy, r, s, tint) in ((29, 52, 13, 2.0, '#066A3C'), (57, 57, 11, 1.8, '#7A3E08'), (39, 56, 9, 1.8, '#0A5A60')):
        g = fk.glow(gx, gy, r, s)
        v.lights.append(lambda x, y, k, g=g: g(x, y, None))
        v.tints.append((lambda x, y, k, g=g, s=s: 0.6 * g(x, y, None) / s, tint))

    v.anim('storm', storm(v, glass, strikes), role='light', lit=False)
    v.anim('lamps', [lamps(k) for k in range(FRAMES)], role='light', lit=False)
    v.anim('lever', [lever(LEVER[k], k) for k in range(FRAMES)], role='light', lit=False)
    v.anim('needle', needle(face), role='light', lit=False)
    v.anim('flame', flame(), role='light', lit=False)
    v.anim('bubbles', bubbles(v), role='light', lit=False)
    v.anim('flow', flow(), role='light', lit=False)
    v.anim('drip', drip(), role='light', lit=False)
    v.anim('arc', arcs(v), role='light', lit=False)
    v.anim('puff', puff(v), lit=False)


def sheet(frames=(0, 6, 11, 13, 17, 19), scale=8, cols=3):
    """story.png and story-art.png: the frames that tell the story, side by side (the kit's
    zoom shows frames 0 and N/2 only)."""
    for sub, name in (('', 'story.png'), ('art', 'story-art.png')):
        with open(os.path.join(fk.DESIGNS, SLUG, sub, 'scene.json')) as f:
            fr = render_frames(json.load(f))
        w = 64 * scale
        im = Image.new('RGB', (cols * (w + 8) - 8, math.ceil(len(frames) / cols) * (w + 8) - 8), (60, 60, 60))
        for i, k in enumerate(frames):
            t = Image.fromarray(fr[k].astype('uint8')).resize((w, w), Image.NEAREST)
            im.paste(t, ((i % cols) * (w + 8), (i // cols) * (w + 8)))
        im.save(os.path.join(fk.DESIGNS, SLUG, name))


if __name__ == '__main__':
    fk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
    sheet()
