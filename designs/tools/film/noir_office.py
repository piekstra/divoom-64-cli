"""noir-office: The Detective's Office, the first picture of Film I: After Dark.

A private eye's office at night with the lights off, seen from the doorway end of the
room. The window fills the left wall, its venetian blinds hanging crooked so a wedge of
wet glass shows under them, and through that wedge a red neon BAR sign blinks on the
building across the street. Its light comes through the slats as hard red stripes that
slant up the back wall, run over a trench coat on the coat rack in the corner and a bottle
and a glass on the filing cabinet, cross the desk top and bend down over its front edge.
On the desk: a black rotary telephone, a green banker's lamp glowing low over a manila
folder, a fedora on the near corner and an ashtray with a cigarette, its smoke rising in a
thin curl. A door with frosted glass and the lettering on it seen from behind (blank
strokes) stands at the back. Rain runs down the glass in streaks, and the wet sill shines
when the sign is lit. The sign stays on, stutters off, flickers half on and comes back
within the loop, and every stripe in the room switches with it. The wall above the desk
stays dark for the clock; the art version hangs the licence there in a gilt frame, a
calendar by the corner, and a ceiling fan turning slowly overhead.

The light is cast in 3D: the room, the desk and the cabinet are boxes in decimetres, the
sign a point light outside the window, the blinds an aperture whose slats stop the light
(film_kit.PointLight); props take the stripes on their own fronts (cover_on).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film_kit as fk  # noqa: E402
from film_kit import M, C, mix, ramp_colour  # noqa: E402

SLUG = 'noir-office'
FRAMES = 16
SPEED = 150
META = {"title": "The Detective's Office", "category": "film",
        "description": "Neon through the blinds stripes a detective's desk at night. #noir #rain #pixelart"}

NEON = 'red'
LEVELS = fk.blink(FRAMES, '########.+...###')

fk.RAMPS['frosted'] = ['#141214', '#1E1B1C', '#2A2626', '#383230', '#4A423C', '#5E544A',
                       '#746858', '#8C7E68', '#A8987E', '#C4B496', '#E0D2B2']

# The room in decimetres: X from the left wall, Y up from the floor, Z out from the back wall.
W, H, D = 60, 36, 80
CAM = fk.Camera(eye=(18, 19, 50), vp=(48, 27), f=61)
WZ0, WZ1, WY0, WY1 = 4.5, 30, 6, 18.5          # the window in the left wall
BLIND_TOP, SLAT_P, SLAT_W = 18.5, 1.6, 0.55
RAIL_FAR, RAIL_NEAR = 9.6, 13.6       # the blinds' bottom rail hangs crooked: higher at the near end
SIGN_AT = (-18, 23, 30)
SHADE = 1.0
STEPS = 8.0
DESK = (12, 29, 0, 7.5, 14, 24)
DTOP = DESK[3]
CAB = (6.5, 11.5, 0, 9.0, 0.2, 4.8)
DOOR = (22.5, 29.5, 20)          # x0, x1, top on the back wall
RACK = (1.6, 1.6)                 # the coat rack's foot: X, Z

# Things on the desk: where each stands (X, Z on the desk top).
AT = {'lamp': (23.0, 15.6), 'phone': (19.0, 19.4), 'hat': (13.0, 22.4), 'ashtray': (13.6, 15.8)}
ON_CAB = {'bottle': (8.6, 2.4), 'glass': (10.4, 3.2)}      # on the filing cabinet


def boxes():
    """Solid things the sign's light stops at, besides the room: the desk, the cabinet
    and the coat. (The small props cast none: their shadows ate the stripes they stand in.)"""
    rx, rz = RACK
    return (fk.box('desk', *DESK) + fk.box('cab', *CAB) +
            fk.box('coat', rx - 1.6, rx + 1.6, 6.5, 17.0, rz - 0.5, rz + 0.5))


def make():
    """The room's surfaces as the camera sees them, and how much of the sign's light
    falls on each pixel of them."""
    global SCENE, RECTS, SURF, LIGHT, COVER
    RECTS = fk.room(W, H, D) + fk.box('desk', *DESK) + fk.box('cab', *CAB)
    SCENE = fk.Scene3D(CAM, RECTS)
    SURF = SCENE.surfaces()
    LIGHT = fk.PointLight(SIGN_AT, [fk.Aperture('x', 0, (WY0, WZ0), (WY1, WZ1), blinds)], boxes())
    COVER = LIGHT.cover(SCENE, shade=SHADE)


def P(X, Y, Z):
    x, y = CAM.project(X, Y, Z)
    return int(math.floor(x)), int(math.floor(y))


# ---- the room

def walls(v):
    """The back wall, the left wall, the ceiling and the floor into the backdrop: plaster
    above a chair rail, dark panelling below it, floorboards running toward us."""
    for (x, y), (name, p) in SURF.items():
        X, Y, Z = p
        if name in ('back', 'left'):
            if name == 'left' and in_window(p, pad=0.8):
                continue
            u = Z if name == 'left' else X
            if Y < 0.9:
                pm = M('panelling', 2.6 if Y > 0.6 else 1.6, 0.9)          # skirting
            elif Y < 8.6:
                seam = (u % 3.0) < 0.22
                pm = M('panelling', 1.3 if seam else 2.1, 0.9)
            elif Y < 9.4:
                pm = M('panelling', 3.2 if Y > 9.05 else 2.4, 0.9)         # the chair rail
            elif Y > H - 0.8:
                pm = M('plaster', 1.2, 0.5)                                 # the cornice's shadow
            else:
                pm = M('plaster', 2.0 if name == 'back' else 1.5, 1.0)
            v.back.put(x, y, pm)
        elif name == 'floor':
            seam = (X % 1.6) < 0.18
            joint = ((Z + 7 * int(X / 1.6)) % 9.0) < 0.3
            v.back.put(x, y, M('oak', 1.0 if seam or joint else 1.7, 0.9))
        elif name == 'ceiling':
            v.back.put(x, y, M('plaster', 1.4, 0.3))
        elif name == 'right':
            v.back.put(x, y, M('plaster', 1.2, 0.5))


def in_window(p, pad=0.0):
    return p[0] < 0.01 and WZ0 - pad <= p[2] <= WZ1 + pad and WY0 - pad <= p[1] <= WY1 + pad


def rail(Z):
    """The height of the blinds' bottom rail at Z along the window."""
    return RAIL_FAR + (RAIL_NEAR - RAIL_FAR) * (Z - WZ0) / (WZ1 - WZ0)


def on_slat(Y, Z):
    return Y >= rail(Z) and (BLIND_TOP - Y) % SLAT_P < SLAT_W


def blinds(q):
    """What stops the sign's light at the window: the slats, and (a cheat, so the room
    holds stripes and not a flat red patch) the clear glass under the blinds as well."""
    return q[1] < rail(q[2]) or on_slat(q[1], q[2])


def window(v):
    """The window in the left wall: its casing, the blinds hanging from the head down to
    a bottom rail (raised off the sill), the glass and the sill. Returns the pixels of
    (slats, glass, sill)."""
    slats, glass = set(), set()
    for (x, y), (name, p) in SURF.items():
        if name != 'left' or not in_window(p, pad=0.8):
            continue
        X, Y, Z = p
        if not in_window(p):
            lit = Y > WY1 or Z < WZ0
            v.base.put(x, y, M('panelling', 3.4 if lit else 2.6, 0.8))     # casing
            continue
        hits = 0
        for i in (0.25, 0.75):
            for j in (0.25, 0.75):
                q = CAM.on(x + i, y + j, 'x', 0.0)
                if q and on_slat(q[1], q[2]):
                    hits += 1
        if rail(Z) - 0.5 <= Y < rail(Z):
            v.base.put(x, y, M('paper', 2.4, 0.6))      # the bottom rail
            slats.add((x, y))
        elif hits >= 2:
            v.base.put(x, y, M('paper', 1.8, 0.6))
            slats.add((x, y))
        else:
            glass.add((x, y))
    # the sill: a ledge along the foot of the window, lit on top and wet
    sill = set()
    for i in range(int((WZ1 - WZ0 + 1.6) / 0.2) + 1):
        x, y = P(0.6, WY0 - 0.1, WZ0 - 0.8 + i * 0.2)
        v.base.put(x, y, M('panelling', 3.8, 0.8))
        sill.add((x, y))
    return slats, glass, sill


SIGN_XY = (2, 45)


def sign_tubes():
    """The sign's tubes: BAR in 3x5 letters, in the clear wedge under the blinds."""
    return fk.lettering('BAR', *SIGN_XY)


def outside(v, glass):
    """The street through the glass: the dark face of the building across the road,
    courses of brick picked out faintly, a red neon BAR sign on it whose light spills on
    the wet brick around it."""
    for (x, y) in glass:
        course = (y + int(0.55 * x)) % 3 == 0        # brick courses run toward the vanishing point
        v.base.put(x, y, M('brick', 0.8 if course else 1.3, 0.6))
    sx, sy = SIGN_XY
    g = fk.glow(sx + 5, sy + 2, 15, 4.0)
    out = set(glass)
    v.lights.append(lambda x, y, k: g(x, y, k) * (LEVELS[k] if k is not None else 1) if (x, y) in out else 0.0)
    v.tints.append((lambda x, y, k: (0.1 * g(x, y, k) * (LEVELS[k] if k is not None else 1)) if (x, y) in out
                    else 0.0, fk.GLOW[NEON]))


def desk(v):
    """The desk: an oak top with a rounded front edge, two pedestals of drawers with brass
    pulls, the kneehole between them in shadow."""
    x0, x1, _, top, z0, z1 = DESK
    for (x, y), (name, p) in SURF.items():
        if not name.startswith('desk') or not v.free(x, y):
            continue
        X, Y, Z = p
        face = name.split(':')[1]
        if face == 'top':
            edge = Z > z1 - 0.7
            v.base.put(x, y, M('oak', 3.6 if edge else 2.5, 1.0))
        elif face == 'front':
            if Y > top - 0.6:
                st = 2.8                      # the top's thickness
            elif x0 + 5.0 < X < x1 - 5.0 and Y < top - 1.5:
                st = 0.7                      # the kneehole
            elif x0 + 5.0 < X < x1 - 5.0:
                st = 2.2                      # the middle drawer
            else:
                dr = (Y - 0.4) % 2.3
                st = 1.4 if dr < 0.3 or abs(X - x0) < 0.3 or abs(X - x1) < 0.3 else 2.3
                if Y < 0.4:
                    st = 1.1
            v.base.put(x, y, M('oak', st, 0.9))
    for cx in (x0 + 2.5, x1 - 2.5):
        for Y in (1.6, 3.9, 6.2):
            px, py = P(cx, Y, z1)
            if v.free(px, py):
                v.base.put(px, py, M('brass', 3.0, 0.9))
                v.base.put(px + 1, py, M('brass', 4.0, 0.9))


def cabinet(v):
    """A low steel filing cabinet against the back wall: three drawers, each with a pull
    and a card holder, a lip round its top."""
    x0, x1, _, top, z0, z1 = CAB
    per = top / 3
    for (x, y), (name, p) in SURF.items():
        if not name.startswith('cab') or not v.free(x, y):
            continue
        X, Y, Z = p
        face = name.split(':')[1]
        if face == 'top':
            v.base.put(x, y, M('steel', 3.2, 1.0))
        elif face in ('left', 'right'):
            v.base.put(x, y, M('steel', 1.4, 0.6))
        elif face == 'front':
            dr = Y % per
            st = 1.2 if dr < 0.3 else 2.6 + (0.5 if Y > top - 0.4 else 0)
            v.base.put(x, y, M('steel', st, 0.9))
    for i in range(3):
        Y = per * i + per * 0.62
        px, py = P((x0 + x1) / 2, Y, z1)
        if v.free(px, py):
            v.base.put(px - 1, py, M('chrome', 3.4, 0.9))
            v.base.put(px, py, M('chrome', 4.4, 0.9))
            v.base.put(px, py - 1, M('paper', 3.8, 0.9))


def door(v):
    """The office door in the back wall: a frame, a dark panelled leaf, and frosted glass
    lit dimly from the hall, the lettering on it seen from behind as blank strokes."""
    dx0, dx1, dtop = DOOR
    for (x, y), (name, p) in SURF.items():
        if name != 'back':
            continue
        X, Y, Z = p
        if not (dx0 - 0.7 <= X <= dx1 + 0.7 and Y <= dtop + 0.7):
            continue
        if X < dx0 or X > dx1 or Y > dtop:
            v.back.put(x, y, M('panelling', 3.0, 0.9))
        elif dx0 + 0.9 <= X <= dx1 - 0.9 and 10.6 <= Y <= dtop - 1.0:
            t = (Y - 10.6) / (dtop - 11.6)
            v.back.put(x, y, M('frosted', 3.6 + 1.0 * t, 0.7))
        else:
            v.back.put(x, y, M('panelling', 2.2 if X > dx0 + 0.4 else 1.5, 0.9))
    # blank strokes of lettering, reversed: a long line and a shorter one under it
    for (row, a, b) in ((17.4, 0.16, 0.84), (15.8, 0.28, 0.72)):
        xa, ya = P(dx0 + (dx1 - dx0) * a, row, 0)
        xb, _ = P(dx0 + (dx1 - dx0) * b, row, 0)
        for x in range(xa, xb + 1):
            if (x - xa) % 4 != 3:
                v.back.put(x, ya, M('frosted', 1.6, 0.7))
    kx, ky = P(dx0 + 1.0, 9.4, 0)
    v.back.put(kx, ky, M('brass', 4.0, 0.9))


COAT = ["...C...",
        "..CcC..",
        ".CCLCC.",
        "sCCLCCs",
        "sCCLCCs",
        "sCCLCCs",
        "sbbBbbs",
        "sCCLCCs",
        "cCCLCCc",
        ".CCLCC.",
        ".CCLCC.",
        ".CCLCC.",
        "CCCLCCC",
        "CCC.CCC"]


def coat_rack(v):
    """A coat rack in the corner by the window with a trench coat hung on it by the
    collar: the shoulders slumped, sleeves hanging at its sides, the belt tied, the skirt
    split at the back, the rack's pole and feet below it. Returns the coat's pixels."""
    rx, rz = RACK
    fx, fy = P(rx, 0, rz)
    tx, ty = P(rx, 18.0, rz)
    pl = v.base
    for y in range(ty - 1, fy + 1):
        pl.put(fx, y, M('panelling', 2.8, 0.8))
    for dx in (-2, -1, 1, 2):
        pl.put(fx + dx, fy, M('panelling', 2.4, 0.8))
    pl.put(fx, ty - 2, M('panelling', 3.6, 0.8))
    for dx in (-2, 2):
        pl.put(fx + dx, ty - 1, M('panelling', 3.2, 0.8))
    legend = {'c': M('gabardine', 4.4, 0.9), 'C': M('gabardine', 3.4, 0.9), 'L': M('gabardine', 2.2, 0.8),
              's': M('gabardine', 2.6, 0.7), 'b': M('gabardine', 1.8, 0.9), 'B': M('brass', 3.6, 0.9)}
    px = set()
    for j, row in enumerate(COAT):
        for i, ch in enumerate(row):
            if ch in legend:
                st = legend[ch]
                if ch in 'Cc' and i < 3:
                    st = M('gabardine', st[2] + 0.8, st[3])       # the side toward the window
                pl.put(fx - 3 + i, ty + j, st)
                px.add((fx - 3 + i, ty + j))
    return px


# ---- on the desk

PHONE = ["HHHH......HHHr",
         "HHHHHHHHHHHHHr",
         ".hhh......hhh.",
         "....cbbbbc....",
         "...bbbbbbbb...",
         "..bbbDDDDbbb..",
         ".bbbDdodoDbbr.",
         ".bbbDodooDbbr.",
         ".bbbbDDDDbbbr.",
         "bbbbbbbbbbbbbr",
         "kkkkkkkkkkkkkk"]
LAMP = ["...gGGGGGg...",
        "..gGHHHHHGg..",
        ".gGGGGGGGGGg.",
        "gGGGGGGGGGGGg",
        "ggggggggggggg",
        "..yYYYYYYYy..",
        "......s..c...",
        "......s..c...",
        "......s..o...",
        ".....sSs.....",
        "...bBBBBBb...",
        "..bbbbbbbbb.."]
BOTTLE = [".ccc.",
          "..n..",
          "..n..",
          ".nnn.",
          "Aaaaa",
          "ALLLa",
          "ALLLa",
          "ALLLa",
          "Aaaaa",
          "Aaaaa",
          "Aaaaa",
          "Aaaaa"]
TUMBLER = ["t..t", "t..t", "tWWt", "tWWt", "tttt"]
HAT = ["....kkkK....",
       "...kkkkkKK..",
       "..kkkkkkkKK.",
       "..bbbbbbbbb.",
       "rrrrrrrrrrrR",
       ".RRRRRRRRRR."]
ASHTRAY = ["...ccE", "aAAAAa", ".aaaa."]


def sprite(v, x0, y0, rows, legend):
    """Rows of letters into the base, each letter a material from legend. Returns its pixels."""
    out = set()
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in legend:
                v.base.put(x0 + i, y0 + j, legend[ch])
                out.add((x0 + i, y0 + j))
    return out


def stand(name, rows):
    """Where a sprite goes so it stands on the desk (or the filing cabinet) at its place
    in AT (ON_CAB): its foot centred there."""
    X, Z = AT[name] if name in AT else ON_CAB[name]
    x, y = P(X, DTOP if name in AT else CAB[3], Z)
    return x - len(rows[0]) // 2, y - len(rows) + 1


def props(v):
    """The things on the desk (the banker's lamp over a manila folder of papers, the
    telephone, the ashtray, the hat on the near corner) and on the filing cabinet (a
    bottle and a glass). Returns {name: pixels}."""
    placed = {}
    # papers spilled from a manila folder by the lamp
    fx, fy = P(20.4, DTOP, 23.0)
    folder = set()
    for j in range(3):
        for i in range(13):
            folder.add((fx + i - j, fy + j))
            v.base.put(fx + i - j, fy + j, M('manila', 4.0 - 0.4 * j, 1.0))
        for i in range(3, 11):
            if j < 2:
                v.base.put(fx + i - j, fy + j, M('paper', 5.2 - 0.5 * j, 1.0))
    placed['folder'] = folder
    placed['bottle'] = sprite(v, *stand('bottle', BOTTLE), BOTTLE,
                              {'c': M('leather', 4.4, 0.9), 'n': M('amber', 3.0, 0.9), 'A': M('amber', 4.6, 0.9),
                               'a': M('amber', 3.4, 0.9), 'L': M('paper', 4.2, 0.9)})
    placed['glass'] = sprite(v, *stand('glass', TUMBLER), TUMBLER,
                             {'t': M('glass', 4.6, 0.9), 'W': M('amber', 5.0, 0.9)})
    placed['lamp'] = sprite(v, *stand('lamp', LAMP), LAMP,
                            {'G': C('#2C8C5A'), 'g': C('#1A5A3A'), 'H': C('#5CC48E'), 'y': C(fk.LAMP[3]),
                             'Y': C(fk.LAMP[2]), 's': M('brass', 3.4, 0.9), 'S': M('brass', 4.4, 0.9),
                             'B': M('brass', 4.4, 0.9), 'b': M('brass', 3.0, 0.9), 'c': M('brass', 2.6, 0.9),
                             'o': M('brass', 4.0, 0.9)})
    placed['phone'] = sprite(v, *stand('phone', PHONE), PHONE,
                             {'H': M('bakelite', 4.8, 0.9), 'h': M('bakelite', 2.6, 0.8), 'c': M('bakelite', 3.6, 0.9),
                              'b': M('bakelite', 2.2, 0.9), 'D': M('chrome', 4.2, 0.9), 'o': M('bakelite', 0.8, 0.9),
                              'd': M('paper', 4.6, 0.9), 'k': M('bakelite', 1.2, 0.9),
                              'r': M('bakelite', 6.6, 0.9)})
    placed['ashtray'] = sprite(v, *stand('ashtray', ASHTRAY), ASHTRAY,
                               {'c': M('paper', 6.0, 0.9), 'E': C('#FF7A2C'), 'A': M('glass', 4.8, 0.9),
                                'a': M('glass', 3.4, 0.9)})
    placed['hat'] = sprite(v, *stand('hat', HAT), HAT,
                           {'k': M('felt', 5.6, 0.9), 'K': M('felt', 7.2, 0.9), 'b': M('felt', 1.0, 0.9),
                            'r': M('felt', 6.2, 0.9), 'R': M('felt', 2.6, 0.9)})
    return placed


def prop_light(placed, coat):
    """The stripes on the props themselves: each takes the light on its own front."""
    out = {}
    for name, px in placed.items():
        if name == 'folder':
            continue
        z = AT[name][1] if name in AT else ON_CAB[name][1] if name in ON_CAB else 22
        out.update(LIGHT.cover_on(CAM, px, "z", z + 0.6, 1, shade=SHADE, skip=name))
    out.update(LIGHT.cover_on(CAM, coat, "z", RACK[1] + 0.5, 1, shade=SHADE, skip="coat"))
    return out


# ---- the art version's wall and ceiling, where the clock goes on the face

FAN = (15.0, 31.5, 13.0)      # the ceiling fan's hub: X, Y, Z
FAN_R = (1.0, 6.6)            # each blade runs from, to (dm from the hub)
FAN_W = (0.9, 2.0)            # and widens from its root to its tip


def certificate(v):
    """The licence framed on the wall above the desk: a gilt frame, a title and lines of
    lettering as blank strokes, a gold seal with a ribbon in its corner."""
    x0, y0 = P(11.8, 30.0, 0)
    x1, y1 = P(19.6, 23.6, 0)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if x in (x0, x1) or y in (y0, y1):
                v.base.put(x, y, M('brass', 3.4 if (y == y0 or x == x0) else 2.2, 0.8))
            else:
                v.base.put(x, y, M('paper', 3.6, 0.8))
    for x in range(x0 + 3, x1 - 2):
        v.base.put(x, y0 + 2, M('paper', 1.6, 0.8))                      # the title
    for j, (a, b) in enumerate(((2, 4), (2, 6))):
        for x in range(x0 + a, x1 - b + 1):
            if (x - x0) % 4 != 3:
                v.base.put(x, y0 + 4 + 2 * j, M('paper', 2.4, 0.8))       # the lines
    sx, sy = x1 - 3, y1 - 2
    for dx, dy, st in ((0, 0, 5.2), (1, 0, 4.2), (0, -1, 4.6), (1, -1, 3.6)):
        v.base.put(sx + dx, sy + dy, M('brass', st, 0.8))                  # the seal
    v.base.put(sx, sy + 1, M('velvet', 4.0, 0.8))
    v.base.put(sx + 1, sy + 1, M('velvet', 3.0, 0.8))
    return (x0, y0, x1, y1)


def calendar(v):
    """A wall calendar by the corner: a dark red heading and a page of blank weeks."""
    x0, y0 = P(2.6, 27.6, 0)
    x1, y1 = P(7.0, 21.6, 0)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if y <= y0 + 1:
                v.base.put(x, y, M('velvet', 2.6 if y == y0 else 2.0, 0.8))
            elif (y - y0) % 2 == 1 and x0 < x < x1:
                v.base.put(x, y, M('paper', 2.4, 0.8))
            else:
                v.base.put(x, y, M('paper', 3.8 if x > x0 else 3.0, 0.8))
    v.base.put((x0 + x1) // 2, y0 - 1, M('chrome', 3.0, 0.8))                # the nail


def fan_frames(n):
    """The ceiling fan turning slowly: its four blades seen from below, a quarter turn
    over the loop, with the hub and its pull chain over them."""
    hx, hy, hz = FAN
    blade_c = (ramp_colour('oak', 5.0), ramp_colour('oak', 3.6))
    frames = []
    for k in range(n):
        th0 = (math.pi / 2) * k / n
        f = {}
        for y in range(0, 20):
            for x in range(14, 60):
                hit = 0
                for sy in (0.17, 0.5, 0.83):
                    for sx in (0.17, 0.5, 0.83):
                        q = CAM.on(x + sx, y + sy, 'y', hy)
                        if q is None:
                            continue
                        dx, dz = q[0] - hx, q[2] - hz
                        for b in range(4):
                            t = th0 + b * math.pi / 2
                            along = dx * math.cos(t) + dz * math.sin(t)
                            across = -dx * math.sin(t) + dz * math.cos(t)
                            if FAN_R[0] < along < FAN_R[1]:
                                u = (along - FAN_R[0]) / (FAN_R[1] - FAN_R[0])
                                if abs(across) < (FAN_W[0] + (FAN_W[1] - FAN_W[0]) * u) / 2:
                                    hit += 1
                                    break
                if hit >= 5:
                    f[(x, y)] = blade_c[0] if hit >= 8 else blade_c[1]
        cx, cy = P(hx, hy + 0.4, hz)
        for dx in (-1, 0, 1):
            f[(cx + dx, cy)] = ramp_colour('brass', 4.6 if dx < 1 else 3.2)
            f[(cx + dx, cy + 1)] = ramp_colour('frosted', 4.4 if dx < 1 else 3.2)     # the glass bowl
        f[(cx, cy - 1)] = ramp_colour('brass', 5.2)
        f[(cx, cy + 2)] = ramp_colour('frosted', 3.6)
        f[(cx + 1, cy + 2)] = ramp_colour('brass', 2.6)                                # the pull chain
        f[(cx + 1, cy + 3)] = ramp_colour('brass', 3.6)
        frames.append(f)
    return frames


def fan_rod(v):
    """The fan's canopy on the ceiling and its downrod."""
    hx, hy, hz = FAN
    cx, top = P(hx, H, hz)
    _, bot = P(hx, hy + 0.8, hz)
    for y in range(max(0, top), bot):
        v.base.put(cx, y, M('brass', 2.2, 0.8))
    if top >= 0:
        v.base.put(cx - 1, top, M('brass', 1.8, 0.8))
        v.base.put(cx + 1, top, M('brass', 1.8, 0.8))


def paint(v):
    """The office, its light and its moving things, into v (the face or the art version)."""
    walls(v)
    door(v)
    slats, glass, sill = window(v)
    outside(v, glass)
    cabinet(v)
    coat = coat_rack(v)
    desk(v)
    placed = props(v)
    cover = dict(COVER)
    for name, px in list(placed.items()) + [('coat', coat)]:
        for p in px:
            cover.pop(p, None)
    cover.update(prop_light(placed, coat))
    fk.projected(v, cover, STEPS, fk.GLOW[NEON], LEVELS)
    # the slats catch the sign's light at their edges
    v.lights.append(lambda x, y, k: 2.2 * LEVELS[k] if (k is not None and (x, y) in slats) else 0.0)
    v.tints.append((lambda x, y, k: 0.35 * LEVELS[k] if (k is not None and (x, y) in slats) else 0.0,
                    fk.GLOW[NEON]))
    # the wet sill shines with the sign
    v.tints.append((lambda x, y, k: 0.5 * LEVELS[k] if (k is not None and (x, y) in sill) else 0.0,
                    fk.NEON[NEON][1]))
    # the banker's lamp: a low warm pool on the desk
    lx, ly = stand('lamp', LAMP)
    lamp = fk.glow(lx + 5, ly + 8, 11, 2.4, squash=1.8)
    v.lights.append(lambda x, y, k: lamp(x, y, k))
    v.tints.append((lambda x, y, k: 0.12 * lamp(x, y, k), fk.GLOW['lamp']))
    # the neon BAR sign, seen through the clear glass under the blinds
    tubes = sign_tubes()
    v.anim('neon', fk.neon(v, FRAMES, tubes, NEON, LEVELS, shown=glass), role='light', lit=False)
    # rain on the glass
    drops = fk.rain_on_glass(FRAMES, glass, 18, seed=3, speed=2, trail=3)
    near = {(x + dx, y + dy) for (x, y) in tubes for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2)}
    drops = [{p: a for p, a in f.items() if p not in near} for f in drops]
    v.anim('rain', fk.over(v, drops, lambda k, x, y: mix('#A8B4CC', '#FF9AA8', 0.5 * LEVELS[k])), lit=False)
    # smoke from the cigarette
    ax, ay = stand('ashtray', ASHTRAY)
    sm = fk.smoke(FRAMES, ax + 4, ay - 1, 15, drift=0.12, sway=2.0, gap=5, gap_len=2)
    sm = [{p: a * 0.7 for p, a in f.items()} for f in sm]
    v.anim('smoke', fk.over(v, sm, '#C8C4CC'), lit=False)
    if v.art:
        certificate(v)
        calendar(v)
        fan_rod(v)
        v.anim('fan', fan_frames(FRAMES), lit=False)


make()


if __name__ == '__main__':
    fk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED)
