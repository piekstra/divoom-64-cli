"""spy-rooftop: Rooftop Rendezvous, the spy still of Film I: After Dark.

A wet city rooftop at night. Two men in overcoats and hats face each other in the middle,
before a low parapet and a skyline of dark buildings with chimney stacks and a few lit
windows. A wooden water tower stands on its legs at the left; at the right the next building
rises past the roof, with the back of a neon sign on top and, in front of it, a searchlight
that turns all the way round once a loop. The roof's puddles hold the sky and the beam.

The searchlight is the one strong light, and its turn is the loop. It comes round from the
far side, reaches out across the city, swings down behind the two men (they stand black
against it, their edges facing the lamp lit white), falls across the roof, flares as it
looks straight at us, and is gone for a moment. While it passes over them the left man hands
the right one a briefcase: it comes out from behind his coat and goes away behind the
other's, so the hand-off can come round again. As the light reaches them, the one lit window
in the next building goes out. The loop opens (START) on the light behind the men and the
case between them.

On the face the beam keeps below the clock: it reaches out level, under the date. The art
version lifts it, so it sweeps down through the whole sky.

The beam is worked flat on the panel: a wedge from the lens in three nested bands, each
fading along its length (wedge()), behind the men; what stands on the roof takes it as a
lit edge (edges()), and the roof and parapet as a pool of light with the men's shadows in
it (shadowed()).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film_kit as fk  # noqa: E402
from film_kit import C, N, mix  # noqa: E402

SLUG = 'spy-rooftop'
FRAMES = 20
SPEED = 200
START = 9                  # the frame of the turn the loop opens on: the light on the men, the case between them
META = {"title": "Rooftop Rendezvous", "category": "creative",
        "description": "Two spies trade a briefcase on a city rooftop at night as a searchlight sweeps over them. "
                       "#spy #noir #pixelart"}

# ---- layout, in panel pixels

LENS = (56.0, 30.5)        # the searchlight's lens, where the beam starts
PARAPET_Y = 46             # the parapet's coping; its brick runs down to ROOF_Y - 1
ROOF_Y = 50                # the roof, from here down
HAT_Y = 33                 # the top of the men's hats
A_X, B_X = 14, 38          # the left column of each man's sprite
WALL_X = 56                # the next building, from here right
WALL_Y = 35                # its roof

# ---- colours: the night in steel blue, the light a cold white, two warm things (the
# briefcase and the window)

SKY = [(0, '#05060C'), (14, '#080C1C'), (26, '#0E1634'), (36, '#203064'), (46, '#425A9C')]
FAR, FAR_TOP = '#18244C', '#22305E'          # the far skyline, in haze
NEAR, NEAR_TOP = '#0B1024', '#1A2444'        # the nearer blocks
WARM, WARM_DIM, COOL = '#F2A450', '#8A5A34', '#7F96CC'      # lit windows
COPING, BRICK, BRICK_DARK = '#6C7CAC', '#3C2A3C', '#2A1E30'
TAR = [(50, '#2C3860'), (56, '#1C2542'), (63, '#0C101E')]
POOL = '#2E3F72'           # standing water, with the sky in it
BEAM, BEAM_CORE = '#A9BEF2', '#F4F8FF'
EDGE_LIT, EDGE_HALF, EDGE_DIM = '#F2F6FF', '#93A8DE', '#2F3D68'


def rect(x0, y0, x1, y1):
    return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}


# ---- the searchlight's turn

def opened(seq):
    """A sequence over the loop, begun at START."""
    return seq[START:] + seq[:START]


# Which way it points, frame by frame: degrees round from pointing left (0) towards us (90),
# right (180) and away (270, or -90). It lingers over the city, whips past us and round the back.
TURN = [-48, -37, -27, -18, -11, -5, 0, 4, 8, 12, 17, 23, 31, 42, 60, 90, 140, 200, 248, 298]

TURN = opened(TURN)


def pointing(k, art):
    """The beam in frame k: (degrees below level on the panel, its reach in px, its strength
    0..1), or None when it points off to the right."""
    t = TURN[k] if TURN[k] < 180 else TURN[k] - 360
    if t >= 80 or t < -100:
        return None
    if t >= 0:
        down = math.degrees(math.atan2(math.sin(math.radians(t)) * 1.15, math.cos(math.radians(t))))
        ang = down - 9 * max(0.0, 1 - t / 14) if art else 1.5 + down * 0.98
        return ang, 78.0, 1.0
    if art:
        return -9 + t * 0.86, 78.0, 1.0 if t > -50 else 0.85
    return 1.5, max(14.0, 74.0 * math.cos(math.radians(t)) ** 0.8), 0.75 + 0.25 * math.cos(math.radians(t))


# The wedge's three bands: (how far out from its middle, its strength).
NEST = ((0.30, 0.95), (0.66, 0.56), (1.0, 0.26))


def wedge(ang, reach, strength, w0=1.6, spread=0.105):
    """{(x, y): 0..1}: a wedge of light from the lens pointing left, ang degrees below level,
    in nested bands that fade along its length; the steeper it comes down, the nearer us and
    so the wider."""
    spread += 0.34 * max(0.0, (ang - 22) / 60)
    th = math.radians(ang)
    dx, dy = -math.cos(th), math.sin(th)
    out = {}
    for y in range(N):
        for x in range(N):
            px, py = x + 0.5 - LENS[0], y + 0.5 - LENS[1]
            along = px * dx + py * dy
            if along <= 0:
                continue
            off = abs(-px * dy + py * dx) / (w0 + along * spread)
            for edge, s in NEST:
                if off < edge:
                    fade = max(0.0, 1 - along / reach) ** 0.7
                    out[(x, y)] = strength * s * fade
                    break
    return out


# ---- the city

# The skyline: (x0, x1, top row), far blocks in haze and nearer dark ones over them. It is
# low between the men, where the briefcase passes.
FAR_BLOCKS = [(0, 5, 34), (6, 11, 39), (12, 15, 36), (16, 22, 41), (23, 27, 38), (28, 33, 42),
              (34, 38, 40), (39, 44, 37), (45, 49, 34), (50, 55, 38)]
NEAR_BLOCKS = [(0, 12, 44), (13, 20, 44), (21, 25, 42), (36, 42, 43), (43, 50, 41), (51, 55, 43)]
WINDOWS = {(11, 43): WARM, (11, 45): WARM_DIM, (13, 38): WARM_DIM,
           (25, 40): WARM_DIM, (23, 44): WARM, (38, 45): WARM, (47, 36): WARM_DIM, (47, 38): WARM_DIM,
           (49, 43): WARM, (51, 40): COOL, (53, 45): WARM, (51, 45): WARM_DIM}


def city(v):
    """The skyline beyond the parapet."""
    for blocks, body, top_c in ((FAR_BLOCKS, FAR, FAR_TOP), (NEAR_BLOCKS, NEAR, NEAR_TOP)):
        for (x0, x1, top) in blocks:
            for (x, y) in rect(x0, top, x1, PARAPET_Y - 1):
                v.base.put(x, y, C(top_c if y == top else body))
    # chimney stacks on the nearer roofs
    for (x, top, foot) in ((22, 39, 41), (24, 40, 41), (45, 38, 40), (46, 38, 40)):
        for y in range(top, foot + 1):
            v.base.put(x, y, C(NEAR))
    for (x, y), c in WINDOWS.items():
        v.base.put(x, y, C(c))


def parapet(v):
    """The low brick wall along the back of the roof, a pale coping on it. Returns
    (coping, brick) pixels."""
    coping, brick = rect(0, PARAPET_Y, WALL_X - 1, PARAPET_Y), rect(0, PARAPET_Y + 1, WALL_X - 1, ROOF_Y - 1)
    for p in coping:
        v.base.put(*p, C(COPING))
    for (x, y) in brick:
        v.base.put(x, y, C(BRICK_DARK if y in (PARAPET_Y + 1, ROOF_Y - 1) else BRICK))
    return coping, brick


def roof(v):
    """The roof: tar, wet, paler toward the parapet. Returns its pixels."""
    px = rect(0, ROOF_Y, WALL_X - 1, N - 1)
    for (x, y) in px:
        v.base.put(x, y, C(fk.stops_colour(TAR, y)))
    return px


# ---- the water tower

def water_tower(v):
    """A wooden tank under a cone, iron hoops round it, on braced legs. Returns its pixels."""
    x0, x1, y0, y1 = 0, 9, 14, 28
    px = {}
    for i, y in enumerate(range(y0 - 6, y0)):            # the cone
        for x in range(x0, x1 + 1):
            if abs(x - 4.5) <= 0.6 + i * 0.95:
                px[(x, y)] = '#2A3350' if x - 4.5 > i * 0.95 - 1.2 else '#141A2E'
    shade = ['#1C1213', '#241715', '#2C1C18', '#33211B', '#38251D', '#38251D', '#33211B', '#2C1C18', '#241715', '#34303E']
    for y in range(y0, y1 + 1):                          # the staves and hoops
        for x in range(x0, x1 + 1):
            px[(x, y)] = '#110C12' if (y - y0) % 5 == 1 else shade[x - x0] if x % 3 else mix(shade[x - x0], '#0A0608', 0.4)
    for x in range(x0, x1 + 2):                          # the deck
        px[(x, y1 + 1)] = '#10131F'
        px[(x, y1 + 2)] = '#0A0C16'
    for i in range(12):                                  # a brace across them
        for x in (1 + i * 7 / 11, 8 - i * 7 / 11):
            px[(int(round(x)), 33 + i)] = '#070A14'
    for y in range(y1 + 3, ROOF_Y + 2):                  # the legs
        for x in (1, 8):
            px[(x, y)] = '#05070F'
    for p, c in px.items():
        v.base.put(*p, C(c))
    return set(px)


# ---- the next building and its searchlight

WINDOW = (58, 40, 62, 45)         # the lit window, and when it is lit
LIT = opened([not 9 <= k <= 17 for k in range(FRAMES)])


def next_building(v):
    """The next building's wall, its cornice and the searchlight's stand. Returns the pixels."""
    px = rect(WALL_X, WALL_Y, N - 1, N - 1)
    for (x, y) in px:
        c = '#0D101C' if x > WALL_X else '#1B2238'
        if y == WALL_Y:
            c = '#3A4568'
        elif y == WALL_Y + 1:
            c = '#080A12'
        elif y > WALL_Y + 2 and (y - WALL_Y) % 4 == 0 and x > WALL_X:
            c = '#121626'
        v.base.put(x, y, C(c))
    for p in rect(58, 51, 62, 56):
        v.base.put(*p, C('#070911'))
    for x in (58, 59, 60, 61):
        v.base.put(x, 34, C('#252D48'))
    for (x, y) in ((57, 33), (57, 32), (62, 33), (62, 32)):
        v.base.put(x, y, C('#1A2138'))
        px.add((x, y))
    px |= rect(58, 34, 61, 34)
    return px


def sign(v):
    """A neon sign on the next building's roof, seen from behind: a steel lattice, black
    against the red its tubes throw on the air on the far side."""
    x0, x1, y0, y1 = 57, 62, 4, 26
    for y in range(0, 28):
        for x in range(54, N):
            d = math.hypot(max(x0 - x, 0, x - x1), max(y0 + 2 - y, 0, y - 20))
            if d < 4:
                v.back.put(x, y, C(mix(fk.stops_colour(SKY, y), '#C4142E', 0.5 * (1 - d / 4) ** 1.4)))
    for y in range(y0, y1 + 1):
        for x in (x0, x1):
            v.base.put(x, y, C('#07070D'))
    for y in range(y0, y0 + 21, 5):                      # rails, a diagonal in each bay
        for x in range(x0, x1 + 1):
            v.base.put(x, y, C('#07070D'))
        for i in range(1, 5) if y < y0 + 20 else ():
            v.base.put(x0 + i if (y - y0) % 10 else x1 - i, y + i, C('#07070D'))


def lamp_frame(k):
    """The searchlight's drum and lens in frame k: the lens a sliver at the left while the
    beam points left, a full disc as it looks at us, gone while it points away."""
    cx, cy, r = 59.5, 30.0, 3.4
    f = {}
    for y in range(26, 34):
        for x in range(56, 64):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if d <= r + 0.3:
                f[(x, y)] = '#3C4868' if y <= 27 else '#262E48' if y <= 29 else '#171C30'
    a = math.radians(TURN[k])
    face, off = math.sin(a), -math.cos(a) * r * 0.9
    hw = max(0.55 if abs(off) > 2.6 and math.cos(a) > 0 else 0.0, face * r * 0.85)
    if face > -0.75 and math.cos(a) > -0.6 and hw > 0:
        for y in range(27, 33):
            for x in range(55, 64):
                if ((x + 0.5 - cx - off) / (hw + 0.5)) ** 2 + ((y + 0.5 - cy) / 2.9) ** 2 <= 1:
                    f[(x, y)] = '#FFFFFF' if abs(y + 0.5 - cy) < 2 or face > 0.7 else '#C9D8FF'
    if face > 0.8:                                       # looking at us: a flare
        for d in range(1, 8):
            c = mix('#FFFFFF', '#33477E', d / 8)
            for q in ((cx - 0.5 - d, 30), (cx - 0.5 + d, 30), (cx - 0.5, 30 - d), (cx - 0.5, 30 + d)):
                q = (int(q[0]), int(q[1]))
                f[q] = c
    return f


# ---- the two men

# A man in profile, facing right; the other is this mirrored. h hat, b its band, c turned-up
# collar, f face in shadow, s coat, d its darker folds and sleeve, l its lapel and front
# edge, B belt, p trousers and shoes.
MAN = ["...hhhh....",
       "..hhhhhh...",
       "..bbbbbb...",
       ".hhhhhhhhh.",
       "...cfff....",
       "..ccffff...",
       "..cccfff...",
       "..ccccl....",
       "..sssssl...",
       ".sssssssl..",
       ".sdssssdl..",
       "ssdssssdl..",
       "ssdssssdl..",
       "ssdssssdl..",
       ".sBBBBBBB..",
       ".sdssssdl..",
       ".ssddddsl..",
       ".sssssssl..",
       ".ssssssssl.",
       "sssssssssl.",
       "sssssssssl.",
       "ssssssssss.",
       "..pp..pp...",
       "..pp..pp...",
       "..ppp.ppp.."]
TONES = {
    'A': {'h': '#0B0B12', 'b': '#2A2C3E', 'c': '#222434', 'f': '#2A1D20', 's': '#141622', 'd': '#0B0C14',
          'l': '#262A3E', 'B': '#07070C', 'p': '#08080E', 'H': '#A87458', 'a': '#262B42'},
    'B': {'h': '#100C0E', 'b': '#32282C', 'c': '#2C2428', 'f': '#2A1D20', 's': '#1C1719', 'd': '#100C0E',
          'l': '#322A2C', 'B': '#0A0708', 'p': '#0B090B', 'H': '#A87458', 'a': '#362C30'},
}
SLEEVE = {'A': '#4A5A8C', 'B': '#64504E'}          # the top of a reaching sleeve
CASE = ["...kk...",
        "tttttttt",
        "wywwwwyw",
        "wwwwwwww",
        "wwwwwwww",
        "qqqqqqqq"]
CASE_TONES = {'k': '#3A2014', 't': '#C08048', 'w': '#7E4A28', 'y': '#F0C868', 'q': '#4A2816'}
CASE_LIT = {'k': '#5A3420', 't': '#FFDCA4', 'w': '#A4663A', 'y': '#FFF0B8', 'q': '#5E361E'}

# The briefcase's handle, frame by frame: behind the left man, out to the middle, held by both,
# behind the right man. None: out of sight.
CASE_AT = [None, None, (20, 47), (22, 47), (25, 46), (27, 45), (29, 44), (30, 43), (31, 43), (31, 43),
           (31, 43), (31, 43), (32, 43), (33, 44), (35, 45), (37, 46), (40, 47), (43, 47), None, None]
# Each man's reaching hand, frame by frame (None: at his side).
HAND_A = [None, None, None, (22, 47), (25, 46), (27, 45), (28, 44), (29, 43), (30, 43), (30, 43),
          (30, 43), (30, 43), (28, 44), (26, 45), (24, 46), None, None, None, None, None]
HAND_B = [None, None, None, None, None, None, (38, 46), (36, 45), (34, 44), (33, 43),
          (32, 43), (32, 43), (33, 43), (34, 44), (36, 45), (38, 46), (40, 47), None, None, None]

CASE_AT, HAND_A, HAND_B = opened(CASE_AT), opened(HAND_A), opened(HAND_B)


def line(a, b):
    (x0, y0), (x1, y1) = a, b
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    return [(int(round(x0 + (x1 - x0) * t / n)), int(round(y0 + (y1 - y0) * t / n))) for t in range(n + 1)]


def men(k):
    """The men and the briefcase in frame k: {(x, y): (whose, letter)}, whose 'A', 'B' or 'case'."""
    w = len(MAN[0])
    px = {}
    if CASE_AT[k]:
        hx, hy = CASE_AT[k]
        for j, row in enumerate(CASE):
            for i, ch in enumerate(row):
                if ch != '.':
                    px[(hx - 3 + i, hy + j)] = ('case', ch)
    for who, hand, root in (('A', HAND_A[k], (A_X + 7, 44)), ('B', HAND_B[k], (B_X + w - 8, 44))):
        if hand:
            for (x, y) in line(root, hand):
                for dy in (-1, 0):
                    px[(x, y + dy)] = (who, 'a')
            px[hand] = (who, 'H')
    for who, x0, flip in (('A', A_X, False), ('B', B_X, True)):
        for j, row in enumerate(MAN):
            for i, ch in enumerate(row):
                if ch != '.':
                    px[(x0 + (w - 1 - i if flip else i), HAT_Y + j)] = (who, ch)
    return px


# ---- the light on things

def edges(px):
    """The pixels of a shape that face the lamp: bare to the right, or above and up to the right."""
    return {(x, y) for (x, y) in px if (x + 1, y) not in px
            or not any((x + i, y - 1) in px for i in range(4))}


def shadowed(p, solid):
    """Does anything solid stand between p and the lamp?"""
    x, y = p[0] + 0.5, p[1] + 0.5
    dx, dy = LENS[0] - x, LENS[1] - y
    n = int(max(abs(dx), abs(dy)) * 1.5)
    return any((int(x + dx * t / n), int(y + dy * t / n)) in solid for t in range(2, n))


PUDDLES = [(31.5, 60.2, 11.5, 2.6), (6, 57.2, 7, 1.7)]     # centre x, y, half width, half height


def puddles():
    """The standing water on the roof: its pixels."""
    return {(x, y) for (x, y) in rect(0, ROOF_Y, WALL_X - 1, N - 1) for (cx, cy, hw, hh) in PUDDLES
            if ((x + 0.5 - cx) / hw) ** 2 + ((y + 0.5 - cy) / hh) ** 2 <= 1}


def mirrored(p, beam):
    """What a puddle shows at p: the sky, and the beam in it."""
    x, y = p
    a = max(beam.get((x, 47 - 2 * (y - 57)), 0.0), beam.get(p, 0.0))
    return mix(POOL, BEAM, min(0.85, 1.1 * a))


# ---- the picture

def paint(v):
    n = v.n
    fk.backdrop(v, SKY)
    city(v)
    coping, brick = parapet(v)
    roof_px = roof(v)
    tower = water_tower(v)
    sign(v)
    wall = next_building(v)
    near = coping | brick | roof_px | tower | wall
    figs = [men(k) for k in range(n)]
    beams = []
    for k in range(n):
        at = pointing(k, v.art)
        b = wedge(*at) if at else {}
        beams.append({p: a for p, a in b.items() if a >= 0.03 and (v.art or not fk.near_calm(*p))})
    water = puddles()

    def under(p):
        q = v.base.get(*p) or v.back.get(*p)
        return q[1]

    light = []
    for k in range(n):
        f = {}
        solid = set(figs[k])
        # the beam in the air, over the sky and the city
        for p, a in beams[k].items():
            if p not in near:
                f[p] = mix(under(p), mix(BEAM, BEAM_CORE, max(0.0, min(1.0, (a - 0.25) / 0.5))), min(0.95, a))
        # on the roof and the parapet, with the men's shadows in it
        for p in roof_px | coping | brick:
            a = beams[k].get(p, 0.0)
            if p in water:
                f[p] = mirrored(p, beams[k])
            elif a > 0 and not shadowed(p, solid):
                f[p] = mix(under(p), BEAM, a * (0.95 if p in coping else 0.6))
        # the water tower's edges
        for p in {q for q in edges(tower) if q[1] <= 30}:
            a = beams[k].get(p, 0.0)
            if a > 0.08 and (v.art or not fk.near_calm(*p)):
                f[p] = mix(under(p), EDGE_HALF, min(1.0, 0.35 + a))
        f.update({p: c for p, c in lamp_frame(k).items() if v.art or not fk.near_calm(*p)})
        # the window that goes out
        on = LIT[k]
        x0, y0, x1, y1 = WINDOW
        for (x, y) in rect(x0, y0, x1, y1):
            bar = x == 60 or y == 43
            f[(x, y)] = ('#8A5A2C' if bar else '#F0B45C' if y < 43 else '#D08A40') if on else '#161C30' if bar else '#090C16'
        light.append(f)
    v.anim('light', light, role='light', lit=False)

    frames = []
    for k in range(n):
        f = {}
        for who in ('A', 'B', 'case'):
            mine = {p for p, (o, _) in figs[k].items() if o == who}
            rim = edges(mine)
            for p in mine:
                ch = figs[k][p][1]
                a = beams[k].get(p, 0.0)
                if who == 'case':
                    c = CASE_LIT[ch] if a > 0.2 else CASE_TONES[ch]
                else:
                    c = TONES[who][ch]
                    if ch == 'a':
                        if (p[0], p[1] - 1) not in mine:
                            c = EDGE_HALF if a > 0.12 else SLEEVE[who]
                    elif p in rim and ch not in 'pH' and (p[0] + 1, p[1]) not in mine:
                        c = EDGE_LIT if a > 0.3 else EDGE_HALF if a > 0.1 else EDGE_DIM
                    elif p in rim and ch == 'h' and (p[0], p[1] - 1) not in mine and a > 0.1:
                        c = EDGE_LIT if a > 0.3 else EDGE_HALF
                f[p] = c
        frames.append(f)
    v.anim('men', frames, lit=False)


if __name__ == '__main__':
    fk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
