"""street-brawler: Neon Brawl, a street fighting game of our own. Night on a city street: two
fighters square off on the asphalt in a pool of light, their health bars overhead, a crowd
behind a chain-link fence waving coloured lights. Rook, on the left, is stocky, in a teal cap
worn backwards, an orange tee and red gloves, lit cyan along his back by a neon arrow on the
building behind him; Sky, on the right, is tall, with a gold ponytail, a pink vest, violet track
pants and cyan gloves, lit magenta by a neon bolt. Rook steps in and lands a straight punch: a
white star, Sky's bar loses a chunk (white, then red, draining away) and she rocks back, her
ponytail flying. She answers with a knee and a side kick to his middle, and his bar drops in
turn. Then they step in and bump gloves: a sparkle, the crowd cheers, both bars fill again, and
they bounce back to their guard. A sporting bout, cartoon hits, no harm done. On the face the
sky stays dark above the bars, the signs on the buildings at either side; in the art version
the bars run along the top, a full moon rises over the rooftops and party lights strung across
the street light in turn."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import games_kit as gk  # noqa: E402
from games_kit import C, N, mix, clip, merged, outlined  # noqa: E402

SLUG = 'street-brawler'
FRAMES = 20
SPEED = 150
META = {"title": "Neon Brawl", "category": "creative",
        "description": "Two friendly fighters trade a punch and a kick on a neon street at night, then bump gloves "
                       "while the crowd cheers behind the fence. #fightinggame #retro #pixelart"}

INK = '#0A0614'
NEAR4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


# ---- shapes

def along(a, b, x, y):
    """How far along a..b the point nearest (x, y) is (0..1), and how far off it is."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / ((dx * dx + dy * dy) or 1)))
    return t, math.hypot(x - a[0] - dx * t, y - a[1] - dy * t)


def capsule(a, b, r0, r1=None):
    """The pixels within r of the segment a..b (r going from r0 to r1 along it): {(x, y): (nx, ny)},
    n the pixel's offset from the axis over the radius."""
    r1 = r0 if r1 is None else r1
    rr = max(r0, r1)
    out = {}
    for y in range(int(math.floor(min(a[1], b[1]) - rr)) - 1, int(math.ceil(max(a[1], b[1]) + rr)) + 2):
        for x in range(int(math.floor(min(a[0], b[0]) - rr)) - 1, int(math.ceil(max(a[0], b[0]) + rr)) + 2):
            t, d = along(a, b, x, y)
            r = r0 + (r1 - r0) * t
            if d <= r:
                qx, qy = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                out[(x, y)] = ((x - qx) / r, (y - qy) / r)
    return out


def blob(cx, cy, rx, ry=None):
    """An ellipse's pixels: {(x, y): (nx, ny)}."""
    ry = rx if ry is None else ry
    out = {}
    for y in range(int(math.floor(cy - ry)) - 1, int(math.ceil(cy + ry)) + 2):
        for x in range(int(math.floor(cx - rx)) - 1, int(math.ceil(cx + rx)) + 2):
            nx, ny = (x - cx) / rx, (y - cy) / ry
            if nx * nx + ny * ny <= 1.0:
                out[(x, y)] = (nx, ny)
    return out


def lit(n, facing):
    """How squarely a surface with offset n faces the street lamp, above and in front of the fighter."""
    nx, ny = n
    z = math.sqrt(max(0.0, 1 - nx * nx - ny * ny))
    lx, ly, lz = 0.42 * facing, -0.78, 0.46
    return nx * lx + ny * ly + z * lz


def tone(n, facing, ramp, cut=(0.70, 0.22)):
    """A colour from a ramp (light, mid, shade) for a surface offset n."""
    s = lit(n, facing)
    return ramp[0] if s > cut[0] else ramp[1] if s > cut[1] else ramp[2]


def shaded(ramp, facing, cut=(0.70, 0.22)):
    return lambda n: tone(n, facing, ramp, cut)


# ---- the fighters

class Look:
    """A fighter's build and colours: each material's light, mid and shade, its rim light."""

    def __init__(self, **kw):
        self.__dict__.update(kw)


ROOK = Look(  # the left fighter: stocky, a cap on backwards, an orange tee, red gloves
    name='rook', skin=('#F4C08E', '#CC8A58', '#945636'), cap=('#8CF4F4', '#22B4C4', '#0E5C70'), hair='#2A140C',
    top=('#FFC460', '#FF8A1E', '#C24E0E'), legs=('#5A78E8', '#30429E', '#1A225E'),
    glove=('#FFA4AC', '#F4324A', '#9A1434'), shoe=('#FFFFFF', '#C2CCE8', '#5A6488'),
    eye='#14080C', mouth='#5A1C14', rim='#38E4FF', tall=1.0, band='#E8ECFF',
    sleeve=('#FFC460', '#FF8A1E', '#C24E0E'),
    torso=(3.7, 3.2), thigh=(2.1, 1.7), shin=(1.7, 1.4), upper=1.5, fore=1.2, fist=2.5, head_r=4.4)
SKY = Look(  # the right fighter: tall, a gold ponytail, a pink vest, violet track pants, cyan gloves
    name='sky', skin=('#FFE6CC', '#FFC49A', '#D88C66'), hair=('#FFF4A8', '#FFC83C', '#C8800E'),
    top=('#FFA8E0', '#FF3CB4', '#A8147C'), legs=('#B48CFF', '#7C3CE8', '#44208C'),
    glove=('#D4FCFF', '#22C8FA', '#0E5AA8'), shoe=('#FFFFFF', '#C2CCE8', '#5A6488'),
    eye='#1A0A1C', mouth='#8A1C40', rim='#FF46C0', tie='#38E4FF', tall=1.08, band='#FFE23C',
    sleeve=None,
    torso=(3.1, 2.8), thigh=(1.9, 1.5), shin=(1.5, 1.25), upper=1.2, fore=1.1, fist=2.3, head_r=4.2)


def put_part(px, part, colour_of, line=None):
    """Lay a part over a fighter's pixels: colour_of(n) for each of its pixels; where its edge lies
    over parts already drawn, the line colour (if any) separates it from them."""
    for p, n in part.items():
        edge = any((p[0] + dx, p[1] + dy) not in part for dx, dy in NEAR4)
        if edge and line and p in px:
            px[p] = line
        else:
            px[p] = colour_of(n)


# Each pose: where the joints are, facing right, from the middle between the feet on the ground
# (y up is negative). n: the near side (toward us), f: the far side. A taller fighter's are stretched.
POSES = {
    'guard': dict(foot_f=(5, -1), knee_f=(4.8, -6.4), hip_f=(1.6, -10.6), foot_n=(-5, -1), knee_n=(-3.8, -6.2),
                  hip_n=(-0.8, -10.6), neck=(1.0, -16.6), head=(1.8, -20.6), sh_n=(-0.6, -15.6), sh_f=(2.6, -16.0),
                  elbow_f=(5.8, -13.2), glove_f=(9.0, -16.2), elbow_n=(0.6, -11.4), glove_n=(5.4, -13.6)),
    'step': dict(foot_f=(6, -1), knee_f=(6.2, -6.6), hip_f=(2.6, -10.4), foot_n=(-4, -1), knee_n=(-2.6, -6.0),
                 hip_n=(0.2, -10.4), neck=(2.6, -16.2), head=(3.6, -20.2), sh_n=(0.6, -15.2), sh_f=(4.0, -15.6),
                 elbow_f=(6.8, -12.2), glove_f=(9.8, -14.4), elbow_n=(-1.4, -12.6), glove_n=(1.4, -14.2)),
    'punch': dict(foot_f=(7, -1), knee_f=(7.6, -6.4), hip_f=(3.2, -10.6), foot_n=(-5, -1), knee_n=(-2.2, -5.6),
                  hip_n=(0.8, -10.4), neck=(3.4, -16.4), head=(4.4, -20.2), sh_n=(2.2, -15.6), sh_f=(5.0, -15.8),
                  elbow_f=(6.2, -13.0), glove_f=(6.6, -17.0), elbow_n=(7.6, -15.0), glove_n=(13.4, -14.6)),
    'hurt': dict(foot_f=(4, -1), knee_f=(3.0, -6.4), hip_f=(0.2, -10.6), foot_n=(-5, -1), knee_n=(-4.6, -6.0),
                 hip_n=(-2.2, -10.4), neck=(-1.2, -16.4), head=(-2.2, -20.2), sh_n=(-2.8, -15.4), sh_f=(0.2, -15.8),
                 elbow_f=(2.2, -14.4), glove_f=(3.0, -18.6), elbow_n=(-4.4, -12.4), glove_n=(-6.6, -14.6)),
    'reach': dict(foot_f=(5, -1), knee_f=(4.6, -6.0), hip_f=(1.8, -10.8), foot_n=(-4, -1), knee_n=(-2.8, -5.8),
                  hip_n=(-0.4, -10.8), neck=(1.6, -16.8), head=(2.4, -20.8), sh_n=(0.6, -15.8), sh_f=(3.0, -16.0),
                  elbow_f=(4.0, -12.6), glove_f=(5.0, -14.8), elbow_n=(5.0, -15.4), glove_n=(8.8, -16.4)),
    'chamber': dict(foot_f=(0, -1), knee_f=(0.4, -6.0), hip_f=(0.2, -10.8), foot_n=(3.4, -8.4), knee_n=(5.4, -14.2),
                    hip_n=(-0.6, -11.0), neck=(-0.6, -16.8), head=(-0.4, -21.0), sh_n=(-2.2, -15.8), sh_f=(1.0, -16.2),
                    elbow_f=(4.0, -12.8), glove_f=(6.4, -15.6), elbow_n=(0.6, -12.4), glove_n=(3.0, -17.0)),
    'kick': dict(foot_f=(-1, -1), knee_f=(-0.8, -6.0), hip_f=(-0.4, -10.6), foot_n=(11.4, -12.4), knee_n=(5.4, -11.6),
                 hip_n=(0.2, -10.8), neck=(-2.4, -16.2), head=(-3.2, -20.2), sh_n=(-3.6, -15.2), sh_f=(-1.0, -15.8),
                 elbow_f=(0.4, -13.2), glove_f=(2.0, -16.8), elbow_n=(-5.4, -13.0), glove_n=(-7.8, -11.4)),
}


def joints(look, pose, x0, y0, facing, bob):
    return {k: (x0 + facing * v[0], y0 + v[1] * look.tall + (0 if k.startswith(('foot', 'knee')) else bob))
            for k, v in POSES[pose].items()}


def arm(px, look, sh, elbow, glove, facing, line):
    sleeve = look.sleeve or look.skin
    put_part(px, capsule(sh, elbow, look.upper, look.upper * 0.9), shaded(sleeve, facing), line and sleeve[2])
    put_part(px, capsule(elbow, glove, look.fore, look.fore), shaded(look.skin, facing), line and look.skin[2])
    put_part(px, blob(*glove, look.fist, look.fist * 0.92), shaded(look.glove, facing, (0.62, 0.15)),
             line and look.glove[2])


def leg(px, look, hip, knee, foot, facing, line):
    put_part(px, capsule(hip, knee, *look.thigh), shaded(look.legs, facing), line)
    put_part(px, capsule(knee, foot, *look.shin), shaded(look.legs, facing), line)
    shoe(px, look, foot, facing, line)


def shoe(px, look, foot, facing, line):
    x, y = foot
    part = capsule((x - 1.0 * facing, y - 0.7), (x + 1.8 * facing, y - 0.5), 1.1)
    put_part(px, part, lambda n: look.shoe[2] if n[1] > 0.5 else look.shoe[0] if n[1] < -0.3 else look.shoe[1], line)


def fighter(look, pose, x0, y0, facing=1, face='calm', bob=0, sway=0.0):
    """A fighter in a pose, standing at (x0, y0) (the middle between the feet, on the ground):
    {(x, y): colour}, outlined, its back edge lit by the neon behind it."""
    j = joints(look, pose, x0, y0, facing, bob)
    px = {}
    hipc = ((j['hip_f'][0] + j['hip_n'][0]) / 2, (j['hip_f'][1] + j['hip_n'][1]) / 2)
    seam = mix(look.legs[2], INK, 0.5)
    leg(px, look, j['hip_f'], j['knee_f'], j['foot_f'], facing, None)
    arm(px, look, j['sh_f'], j['elbow_f'], j['glove_f'], facing, None)
    waist = hipc[1] + 0.2
    shirt, pants = shaded(look.top, facing, (0.66, 0.12)), shaded(look.legs, facing)
    body = capsule(hipc, j['neck'], look.torso[1], look.torso[0])
    for p, n in body.items():
        y = p[1]
        px[p] = look.band if abs(y - waist) < 0.5 else pants(n) if y > waist else shirt(n)
    leg(px, look, j['hip_n'], j['knee_n'], j['foot_n'], facing, seam)
    head(px, look, j['head'], facing, face, sway)
    arm(px, look, j['sh_n'], j['elbow_n'], j['glove_n'], facing, True)
    px = tidy(px, look)
    px = gk.rimmed(px, look.rim, side=(-facing, 0), amount=0.4)
    return outlined(px, INK)


def tidy(px, look):
    """Clear lone pixels: one whose four neighbours are three or four of another tone of its own
    material takes that tone, so the shading reads as clean areas, not speckle."""
    family = {}
    for ramp in (look.skin, look.top, look.legs, look.glove, look.shoe, getattr(look, 'cap', ()), look.hair):
        if isinstance(ramp, tuple):
            for c in ramp:
                family[c] = ramp
    out = dict(px)
    for p, c in px.items():
        if c not in family:
            continue
        near = [px.get((p[0] + dx, p[1] + dy)) for dx, dy in NEAR4]
        if c in near:
            continue
        for other in set(near):
            if other in family and family[other] is family[c] and near.count(other) >= 3:
                out[p] = other
    return out


def head(px, look, c, facing, face, sway):
    cx, cy = c
    r = look.head_r
    disc = blob(cx, cy, r, r * 0.96)
    if look is ROOK:
        def colour(p, n):
            if p[1] < cy - 0.8:
                return tone(n, facing, look.cap)
            if (p[0] - cx) * facing < -2.0 and p[1] < cy + 1.6:
                return look.hair
            return tone(n, facing, look.skin, cut=(0.62, 0.0))
        for p, n in disc.items():
            px[p] = colour(p, n)
        # the bill, turned to the back
        for p, n in capsule((cx - facing * 3.4, cy - 1.3), (cx - facing * 6.0, cy - 0.7), 0.8).items():
            px[p] = look.cap[2] if n[1] > 0 else look.cap[1]
    else:
        def colour(p, n):
            back = (p[0] - cx) * facing
            if p[1] < cy - 1.4 - 0.5 * max(0.0, back) or back < -2.4:
                return tone(n, facing, look.hair)
            return tone(n, facing, look.skin, cut=(0.62, 0.0))
        for p, n in disc.items():
            px[p] = colour(p, n)
        # the ponytail, from the crown out behind and down
        tail = [(cx - facing * 2.4, cy - 3.4, 1.5), (cx - facing * 5.0, cy - 3.8 + sway * 0.3, 1.6),
                (cx - facing * 7.0, cy - 1.8 + sway, 1.3), (cx - facing * 7.8, cy + 1.2 + sway * 1.4, 0.8)]
        for a, b in zip(tail, tail[1:]):
            for p, n in capsule(a[:2], b[:2], a[2], b[2]).items():
                if p not in disc:
                    px[p] = tone(n, facing, look.hair)
        tx, ty = int(round(cx - facing * 3.6)), int(round(cy - 3.4))
        px[(tx, ty)] = look.tie
        px[(tx, ty + 1)] = look.tie
    ex, ey = int(round(cx + facing * 1.9)), int(round(cy + 0.2))
    mx, my = int(round(cx + facing * 2.4)), int(round(cy + 2.6))
    if face == 'hurt':                       # eyes squeezed shut, the mouth a little o
        px[(ex, ey)] = look.eye
        px[(ex - facing, ey - 1)] = look.eye
        px[(ex - facing, ey + 1)] = look.eye
        px[(mx, my)] = look.mouth
    elif face == 'happy':                    # a grin, eyes creased
        px[(ex, ey)] = look.eye
        px[(ex - facing, ey)] = look.eye
        px[(mx, my)] = look.mouth
        px[(mx - facing, my)] = look.mouth
        px[(mx, my - 1)] = '#FFFFFF'
    else:
        px[(ex, ey)] = look.eye
        px[(ex, ey + 1)] = look.eye
        px[(mx, my)] = look.mouth
        px[(mx - facing, my)] = look.mouth


# ---- the story, frame by frame: who is where, in what pose

A_X, B_X, FEET = 19, 45, 60          # where each stands in guard, and the row of the ground under them
HIT_B, HIT_A, BUMP = 3, 9, 14         # the punch lands, the kick lands, the gloves meet

# (pose, how far forward of the guard spot, bob) for each frame
ROOK_PLAN = [('guard', 0, 0), ('guard', 0, 1), ('step', 1, 0), ('punch', 5, 0), ('punch', 5, 0), ('guard', 2, 0),
             ('guard', 0, 1), ('guard', 0, 0), ('guard', 0, 1), ('hurt', 0, 0), ('hurt', -2, 0), ('guard', -1, 0),
             ('guard', 0, 1), ('reach', 0, 0), ('reach', 2, 0), ('reach', 2, 0), ('reach', 1, 0), ('guard', 1, 0),
             ('guard', 0, 1), ('guard', 0, 0)]
SKY_PLAN = [('guard', 0, 0), ('guard', 0, 1), ('guard', 0, 0), ('hurt', 0, 0), ('hurt', -2, 0), ('guard', -1, 0),
            ('guard', 0, 1), ('guard', 0, 0), ('chamber', 1, 0), ('kick', 5, 0), ('kick', 5, 0), ('chamber', 2, 0),
            ('guard', 0, 1), ('reach', 0, 0), ('reach', 2, 0), ('reach', 2, 0), ('reach', 1, 0), ('guard', 1, 0),
            ('guard', 0, 1), ('guard', 0, 0)]


def since(k, frame):
    """How many frames ago `frame` was, round the loop."""
    return (k - frame) % FRAMES


def cast(k):
    """Both fighters in frame k: (rook's pixels, sky's pixels, rook's joints, sky's joints)."""
    pa, da, ba = ROOK_PLAN[k]
    pb, db, bb = SKY_PLAN[k]
    xa, xb = A_X + da, B_X - db
    happy = since(k, BUMP) < 4
    fa = 'hurt' if pa == 'hurt' else 'happy' if happy else 'calm'
    fb = 'hurt' if pb == 'hurt' else 'happy' if happy else 'calm'
    sway = 1.2 if pb == 'hurt' else -1.0 if pb == 'kick' else 0.6 if bb else 0.0
    return (fighter(ROOK, pa, xa, FEET, 1, fa, ba), fighter(SKY, pb, xb, FEET, -1, fb, bb, sway),
            joints(ROOK, pa, xa, FEET, 1, ba), joints(SKY, pb, xb, FEET, -1, bb))


def shadow(x0, x1, y):
    """A soft dark oval on the street under a fighter: {(x, y): how dark}."""
    out = {}
    for x in range(int(x0), int(x1) + 1):
        out[(x, y)] = 0.5
        out[(x, y + 1)] = 0.25
    out[(int(x0) - 1, y)] = 0.2
    out[(int(x1) + 1, y)] = 0.2
    return out


def impact(i, x, y):
    """A cartoon hit, frame i of 3: a white star, then a ring of yellow sparks, then a few cooling."""
    d = {}
    if i == 0:
        for r in range(0, 4):
            for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r)):
                d[(x + dx, y + dy)] = '#FFFFFF' if r < 2 else '#FFF8B0'
        for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            d[(x + dx, y + dy)] = '#FFE23C'
        return outlined(d, '#FF9024')
    rays = 8
    for j in range(rays):
        a = 2 * math.pi * (j + 0.5) / rays
        for r, c in (((3.0, '#FFF8B0'), (4.2, '#FFE23C')) if i == 1 else ((5.4, '#FF9024'),)):
            d[(int(round(x + r * math.cos(a))), int(round(y + r * math.sin(a))))] = c
    return d


def sparkle(i, x, y):
    """The sparkle over the gloves as they meet, frame i of 4."""
    d = {}
    r = (3, 4, 2, 1)[i]
    d[(x, y)] = '#FFFFFF'
    for s in range(1, r + 1):
        for dx, dy in ((s, 0), (-s, 0), (0, s), (0, -s)):
            d[(x + dx, y + dy)] = '#FFFFFF' if s < r else '#FFE890'
    if i == 1:
        for dx, dy in ((2, 2), (-2, 2), (2, -2), (-2, -2)):
            d[(x + dx, y + dy)] = '#FFE890'
    return d


# ---- the health bars

BAR = {'frame': '#E0E6FF', 'edge': INK, 'fill': ('#FFF06A', '#FFC21E'), 'hurt': '#FFFFFF',
       'lost': ('#F4324A', '#A01434'), 'empty': ('#2A1034', '#1C0A24')}
CHUNK = 0.24


def health(k, hit):
    """A bar's health and its just-lost part at frame k: (left, lost), each 0..1. The frame after the
    hit it loses CHUNK, shown white, then red, draining over two frames; two frames after the
    gloves meet it fills again, over three."""
    refill = BUMP + 2
    if k <= hit:
        return 1.0, 0.0
    if k < refill:
        return 1.0 - CHUNK, CHUNK * {1: 1.0, 2: 1.0, 3: 0.5}.get(k - hit, 0.0)
    return 1.0 - CHUNK * max(0.0, 1 - (k - refill + 1) / 3), 0.0


def bar(x0, x1, y, frac, lost, flash, toward):
    """A health bar from x0 to x1 (inclusive) at rows y..y+3, emptying toward its `toward` end
    (+1 its right end, -1 its left)."""
    d = {}
    w = x1 - x0 - 1
    for x in range(x0, x1 + 1):
        d[(x, y)] = BAR['frame']
        d[(x, y + 3)] = BAR['frame']
    for yy in (y + 1, y + 2):
        d[(x0, yy)] = BAR['frame']
        d[(x1, yy)] = BAR['frame']
    full = int(round(w * frac))
    gone = int(round(w * lost))
    for i in range(w):
        x = x1 - 1 - i if toward > 0 else x0 + 1 + i
        for r, yy in enumerate((y + 1, y + 2)):
            if i >= w - full:
                c = BAR['fill'][r]
            elif i >= w - full - gone:
                c = BAR['hurt'] if flash else BAR['lost'][r]
            else:
                c = BAR['empty'][r]
            d[(x, yy)] = c
    return outlined(d, BAR['edge'])


def bars(k, y):
    fa, la = health(k, HIT_A)
    fb, lb = health(k, HIT_B)
    return merged(bar(2, 28, y, fa, la, since(k, HIT_A) == 1, 1), bar(35, 61, y, fb, lb, since(k, HIT_B) == 1, -1))


# ---- the street at night

class Layout:
    """Where things are in one version."""

    def __init__(self, art):
        self.art = art
        self.bars = 2 if art else 28
        self.top = 0 if art else 27              # nothing moves above this row on the face
        # the buildings at the sides: (first column, last column, roof row)
        self.left = (0, 13, 9) if art else (0, 10, 3)
        self.right = (50, 63, 12) if art else (53, 63, 7)
        # the neon signs' boards: (x, y) of their top left
        self.arrow = (4, 14) if art else (3, 7)
        self.bolt = (54, 17) if art else (56, 11)


SKY_STOPS = [(0, '#05050C'), (24, '#0A0918'), (40, '#120E26'), (63, '#120E26')]
WALL = ('#0C0A1A', '#15122A', '#221E3E')          # the buildings: shade, face, a lit edge
LIT = ('#FFD27A', '#E89A48')                       # a lit window, its lower pane
DIM = ('#3C3458', '#2C2644')                       # a dark one


def building(v, x0, x1, roof, toward, windows):
    """A tall building at a side of the street: dark, its cornice lit (and in the art version its
    edge toward the street), and windows (x, y, lit) two rows tall."""
    edge = (x1 if toward > 0 else x0) if v.art else None
    for y in range(roof, 47):
        for x in range(max(0, x0), min(N - 1, x1) + 1):
            c = WALL[1]
            if x == edge or y == roof:
                c = WALL[2]
            elif y == roof + 1:
                c = WALL[0]
            gk.put(v, x, y, C(c))
    for x, y, on in windows:
        pane = LIT if on else DIM
        gk.put(v, x, y, C(pane[0]))
        gk.put(v, x, y + 1, C(pane[1]))


def board(v, x0, y0, w, h):
    """The dark board a neon sign is mounted on, with a thin steel frame."""
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            frame = x in (x0, x0 + w - 1) or y in (y0, y0 + h - 1)
            gk.put(v, x, y, C('#24264A' if frame else '#07060E'))


def water_tower(v, x0, y0):
    """A little water tank on legs on a roof, against the sky."""
    rows = ['.####.', '######', '#####.', '######', '.#..#.', '.#..#.']
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == '#':
                gk.put(v, x0 + i, y0 + j, C('#1E1A36' if i < 4 else '#141026'))
    gk.put(v, x0 + 1, y0, C('#3A3460'))
    gk.put(v, x0 + 2, y0, C('#3A3460'))


def skyline(v):
    """The far buildings across the street, behind the crowd: dark, with a few windows lit."""
    rnd = random.Random(4)
    x = 0
    while x < N:
        w = 6 + rnd.randrange(6)
        top = (27 if not v.art else 20) + rnd.randrange(6)
        for xx in range(x, min(N, x + w)):
            for y in range(top, 47):
                gk.put(v, xx, y, C('#1A1632' if y == top else mix('#110E24', '#151230', (y - top) / 20)))
        for _ in range(2 if v.art else 1):
            wx, wy = x + 1 + rnd.randrange(max(1, w - 2)), top + 2 + rnd.randrange(6)
            if wx < N and wy < 34:
                gk.put(v, wx, wy, C(rnd.choice(('#2E3866', '#3A4470', '#5A4A3A'))))
        x += w


def moon(v, cx, cy, r):
    """A full moon low over the far buildings, its glow on the sky round it (art version)."""
    for y in range(N):
        for x in range(N):
            d = math.hypot(x - cx, y - cy)
            p = v.back.get(x, y)
            if d <= r:
                s = (x - cx) * 0.5 - (y - cy) * 0.6
                c = '#F6F0FF' if s > -r * 0.25 else '#E0D6F6' if s > -r * 0.7 else '#C4B8E6'
                for mx, my, mr in ((-0.32, -0.1, 0.3), (0.3, 0.38, 0.22)):
                    if math.hypot(x - cx - mx * r, y - cy - my * r) <= mr * r:
                        c = mix(c, '#B4A6DC', 0.45)
                v.back.put(x, y, C(c))
            elif d < r + 7 and p:
                v.back.put(x, y, C(mix(p[1], '#5A4A9C', 0.35 * (1 - (d - r) / 7) ** 1.5)))


def stars(v):
    """A few faint stars over the rooftops (art version)."""
    for x, y in ((24, 9), (41, 12), (33, 15), (18, 16), (46, 8), (29, 11)):
        gk.put(v, x, y, C('#4A4A7C' if (x + y) % 3 else '#8A8AC0'))


def manhole(v, cx, cy):
    """A round iron cover in the street, seen low: a flat oval, its rim catching the lamp."""
    for y in range(cy - 1, cy + 2):
        for x in range(cx - 4, cx + 5):
            d = math.hypot((x - cx) / 4.4, (y - cy) / 1.5)
            if d <= 1:
                rim = d > 0.62
                c = '#4A4472' if rim and y < cy else '#2A2648' if rim else ('#1C1A34' if (x + y) % 2 else '#24213E')
                gk.put(v, x, y, C(c))


def street(v):
    """The pavement and the asphalt: the lamp's pool in the middle, the neon's colour at the sides."""
    for y in range(47, N):
        for x in range(N):
            if y == 47:
                c = '#4A4470'
            elif y == 48:
                c = '#2A2648'
            elif y == 49:
                c = '#14122A'
            else:
                d = math.hypot((x - 32) / 30, (y - 58) / 9)
                c = mix('#100E20', '#2E2A52', max(0.0, 1 - d) ** 0.8)
                cy = max(0.0, 1 - math.hypot(x / 16, (y - 52) / 12))
                mg = max(0.0, 1 - math.hypot((63 - x) / 16, (y - 52) / 12))
                c = mix(c, '#0C7C9C', 0.5 * cy)
                c = mix(c, '#B01C84', 0.5 * mg)
            gk.put(v, x, y, C(c))


# ---- neon on the buildings

ARROW = ['.###.',
         '.#.#.',
         '.#.#.',
         '.#.#.',
         '.#.#.',
         '##.##',
         '#...#',
         '.#.#.',
         '..#..']
BOLT = ['....##',
        '...##.',
        '..##..',
        '.#####',
        '...##.',
        '..##..',
        '.##...',
        '##....']


def tubes(rows, x0, y0):
    return {(x0 + i, y0 + j) for j, row in enumerate(rows) for i, ch in enumerate(row) if ch == '#'}


def buzz(n, off):
    """A neon tube's strength each frame: steady, but for a dip on the frames in `off`."""
    return [0.55 if k in off else 1.0 for k in range(n)]


def string_lights(v):
    """The art version's party lights strung across the street: their wire, and the bulbs on it."""
    a, b, sag = (13, 15), (50, 18), 7
    wire = []
    for x in range(a[0] + 1, b[0]):
        t = (x - a[0]) / (b[0] - a[0])
        wire.append((x, int(round(a[1] + (b[1] - a[1]) * t + sag * 4 * t * (1 - t)))))
    for x, y in wire:
        gk.put(v, x, y, C('#2A2644'))
    return [(x, y + 1) for x, y in wire[2::4]]


# ---- the crowd behind the fence

FENCE_TOP = 34
CROWD = [  # (x, how much lower, coat, hair, the light they wave)
    (1, 2, '#24305A', '#120C18', None), (6, 0, '#46245A', '#3A2210', 'm'), (11, 1, '#1E4050', '#0C0A14', None),
    (16, 0, '#342C66', '#5A3418', 'c'), (21, 2, '#4C2448', '#100A10', None), (26, 0, '#223660', '#2A1808', 'y'),
    (31, 1, '#46305A', '#5A3418', None), (36, 0, '#1E3A50', '#0C0A14', 'm'), (41, 2, '#342C66', '#3A2A10', None),
    (46, 0, '#4C2448', '#120A10', 'c'), (51, 1, '#223660', '#2A1808', None), (56, 0, '#3A2C5C', '#100A10', 'y'),
    (61, 2, '#46245A', '#1A1018', None)]
FACES = ('#8A6458', '#6C4A3E', '#9C7A6A', '#5C3E34')
STICKS = {'m': ('#FF46C0', '#FFC0EC'), 'c': ('#38E4FF', '#C8F8FF'), 'y': ('#FFE23C', '#FFF8C0')}
RIM = '#9A8AD8'


def crowd(k):
    """Heads and shoulders behind the fence, bobbing; arms go up and lights wave when a blow lands
    or the gloves meet."""
    loud = since(k, HIT_B) < 3 or since(k, HIT_A) < 3 or since(k, BUMP) < 4
    d = {}
    for i, (x, low, coat, hair, stick) in enumerate(CROWD):
        hop = 1 if loud and (k // 2 + i) % 2 == 0 else 0
        top = 37 + low - hop
        face = FACES[i % len(FACES)]
        # shoulders, lit along the top by the street lamp
        for y in range(top + 4, 47):
            for xx in range(x - 2, x + 3):
                d[(xx, y)] = mix(coat, RIM, 0.35) if y == top + 4 and abs(xx - x) < 2 else \
                    coat if abs(xx - x) < 2 or y > top + 4 else mix(coat, '#000000', 0.25)
        # a round head: hair on top, the face below
        for y in range(top, top + 4):
            for xx in range(x - 1, x + 2):
                d[(xx, y)] = hair if y < top + 2 else face
        d[(x - 1, top)] = mix(hair, RIM, 0.45)
        d[(x, top)] = mix(hair, RIM, 0.6)
        d[(x + 1, top)] = mix(hair, RIM, 0.3)
        d[(x - 1, top + 3)] = mix(face, '#000000', 0.3)
        if stick or loud:
            side = 1 if i % 2 else -1
            up = loud or (k // 5 + i) % 2 == 0
            hx = x + 2 * side
            for y in range(top - (3 if up else 0), top + 4):
                d[(hx, y)] = coat
            if stick:
                lean = (0, 1, 0, -1)[(k // 2 + i) % 4] if up else 0
                c0, c1 = STICKS[stick]
                y0 = top - (4 if up else 1)
                d[(hx + lean, y0)] = c1
                d[(hx + lean, y0 - 1)] = c0
    return d


def fence(d):
    """A chain-link fence over the crowd: the mesh faint, a top rail, and posts."""
    for y in range(FENCE_TOP + 2, 47):
        for x in range(N):
            if (x + y) % 6 == 0 or (x - y) % 6 == 0:
                under = d.get((x, y), '#17142E')
                d[(x, y)] = mix(under, '#9AA4D0', 0.2)
    for x in range(N):
        d[(x, FENCE_TOP)] = '#B8C2E4'
        d[(x, FENCE_TOP + 1)] = '#5A6288'
    for px in (2, 32, 61):
        for y in range(FENCE_TOP, 47):
            d[(px, y)] = '#8A94C0' if y > FENCE_TOP + 1 else '#D8E0FA'
            d[(px + 1, y)] = '#4A5276' if y > FENCE_TOP + 1 else '#8A94C0'
    return d


# ---- the picture

def action(v, lay):
    out = []
    for k in range(FRAMES):
        rook, sky, ja, jb = cast(k)
        d = {}
        xa, xb = (ja['foot_f'][0] + ja['foot_n'][0]) / 2, (jb['foot_f'][0] + jb['foot_n'][0]) / 2
        for p, a in merged(shadow(xa - 6, xa + 6, FEET), shadow(xb - 6, xb + 6, FEET)).items():
            d[p] = mix(gk.under(v, *p), '#000000', a)
        d.update(rook)
        d.update(sky)
        i = since(k, HIT_B)
        if i < 3:
            gx, gy = ja['glove_n'] if i == 0 else (ja['glove_n'][0] + 1, ja['glove_n'][1])
            d.update(impact(i, int(round(gx + 3)), int(round(gy))))
        i = since(k, HIT_A)
        if i < 3:
            fx, fy = jb['foot_n']
            d.update(impact(i, int(round(fx - 3)), int(round(fy - 1))))
        i = since(k, BUMP + 1)
        if i < 4:
            d.update(sparkle(i, 32, FEET - 22 + (1 if i > 1 else 0)))
        d.update(bars(k, lay.bars))
        d.update(emblem(lay.bars))
        out.append(clip(d, 0, lay.top, N - 1, N - 1))
    return out


def emblem(y):
    """A little gold bolt between the bars."""
    return outlined({(x + 30, y + j): c for j, row in enumerate(['..y', '.yY', 'yyy', 'Yy.', 'y..'])
                     for x, ch in enumerate(row) if ch != '.'
                     for c in [{'y': '#FFC21E', 'Y': '#FFF8B0'}[ch]]}, INK)


def paint(v):
    lay = Layout(v.art)
    gk.backdrop(v, SKY_STOPS)
    if v.art:
        moon(v, 31.5, 14.5, 5.3)
        stars(v)
    skyline(v)
    lx0, lx1, lroof = lay.left
    rx0, rx1, rroof = lay.right
    if v.art:
        building(v, lx0, lx1, lroof, 1, [(x, y, (x * 7 + y) % 3 != 0) for x in (1, 11) for y in range(15, 33, 5)])
        building(v, rx0, rx1, rroof, -1, [(x, y, (x * 5 + y) % 3 != 1) for x in (52, 62) for y in range(15, 33, 5)])
        water_tower(v, 3, lroof - 6)
        bulbs = string_lights(v)
    else:
        building(v, lx0, lx1, lroof, 1, [])
        building(v, rx0, rx1, rroof, -1, [])
        water_tower(v, 54, rroof - 6)
    board(v, lay.arrow[0] - 1, lay.arrow[1] - 1, 7, 11)
    board(v, lay.bolt[0] - 1, lay.bolt[1] - 1, 8, 10)
    street(v)
    manhole(v, 32, 62)
    # the neon: a cyan arrow on the left, a magenta bolt on the right, each with one dip a loop
    v.anim('arrow', gk.neon(v, FRAMES, tubes(ARROW, *lay.arrow), 'cyan', buzz(FRAMES, {7}), halo=0.45), role='light',
           lit=False)
    v.anim('bolt', gk.neon(v, FRAMES, tubes(BOLT, *lay.bolt), 'magenta', buzz(FRAMES, {12}), halo=0.45),
           role='light', lit=False)
    if v.art:
        v.anim('bulbs', gk.bulbs(v, FRAMES, bulbs, colours=('m', 'c', 'y'), hold=5, of=2, dim=0.45, halo=0.25),
               role='light', lit=False)
    v.anim('crowd', [fence(crowd(k)) for k in range(FRAMES)], role='bg', lit=False)
    v.anim('action', action(v, lay), lit=False)


def play_colours():
    """Every colour the fighters, their hits and the bars are drawn in, kept exact by the palette fit."""
    out = set()
    for k in range(FRAMES):
        rook, sky, _, _ = cast(k)
        out |= set(rook.values()) | set(sky.values())
        out |= set(bars(k, 0).values()) | set(emblem(0).values())
    for i in range(3):
        out |= set(impact(i, 30, 40).values())
    for i in range(4):
        out |= set(sparkle(i, 30, 40).values())
    return out


if __name__ == '__main__':
    gk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED, keep=play_colours())
