"""ice-cream-truck: Ice Cream Truck, the second of Summer Begins. Noon in a street of pastel houses and round trees.
A round-cornered old truck in cream and mint with a pink stripe stands at the kerb, a giant pink swirl cone on its
roof, a striped awning over the open window and a cheerful seller inside. Its side shows pictures of lollies, no words.

The story, once a loop: a child runs up with a coin held out, the seller leans out with a cone, and the child turns
away with it, pleased. The scoop slides off and lands by the kerb. The child's face falls and the friends gasp; the
seller leans out again with a bigger cone, and everyone beams. The fallen scoop melts to a pink puddle and dries in
the noon sun, and the child runs home with the new cone, so the street is as it was when the loop joins.

The art version has the truck large, its cone high against the sky, and two friends. The face has a
smaller truck that stands wholly below the date, and one friend. Everything changes on even frames only, so that each
pose lasts two frames or more. The awning bobs up and down; its stripes never slide sideways."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import summer_kit as sk  # noqa: E402
from summer_kit import N, mix, tone  # noqa: E402

SLUG = 'ice-cream-truck'
META = {"title": "Ice Cream Truck", "category": "everyday",
        "description": "Noon on a sunny street: a scoop slides off its cone, and the ice cream seller leans out with a "
                       "bigger one. #icecream #summer #pixelart"}

# ---- when things happen (frames, all even)
RUN_IN, ASK, SELL, TAKE, TURN, SLIP, FALL, SPLAT, AGAIN, BEAM, GO, GONE = 8, 14, 16, 18, 20, 22, 24, 26, 30, 32, 38, 44

EYE = '#2A1022'
PINK, PINK_L, PINK_D = '#FF7CA8', '#FFB8CC', '#E04C88'
CREAM, CREAM_D = '#FFF4DC', '#EAD2B8'
WAFFLE, WAFFLE_D = '#F4B45C', '#C87C38'
COIN = '#FFD838'


class Plan:
    """Where things stand in each version."""

    def __init__(self, art):
        self.art = art
        if art:
            self.body = (9, 21, 50, 46)                # the truck's left, roof, right, lowest row
            self.cab = 20                              # the cab's last column
            self.window = (24, 29, 42, 38)
            self.awning = (22, 24, 44, 28)
            self.wheels, self.wheel = (16, 43), 9
            self.road, self.kerb = 43, 52
            self.hero, self.sole = 28, 61
            self.seller = 29
            self.hand = (38, 43)                       # where seller and child meet
            self.runs = [4, 12, 20]
            self.friends = [('girl', 48, 60), ('boy', 59, 62)]
        else:
            self.body = (14, 40, 52, 55)
            self.cab = 25
            self.window = (31, 45, 46, 51)
            self.awning = (29, 41, 48, 43)
            self.wheels, self.wheel = (20, 46), 7
            self.road, self.kerb = 51, 59
            self.hero, self.sole = 23, 62
            self.seller = 41
            self.hand = (33, 51)
            self.runs = [4, 11, 17]
            self.friends = [('boy', 57, 62)]


# ---- the street

def house(x0, x1, eave, base, peak, wall, roof, panes, door=None):
    """A pastel house with a gable; panes: (x, y, w, h) in one sheet of glass each, with no bars."""
    d = {}
    mid, half = (x0 + x1) / 2, (x1 - x0) / 2 + 2
    for y in range(peak, base + 1):
        for x in range(x0 - 2, x1 + 3):
            reach = half * (y - peak + 1) / (eave - peak + 1)
            if y <= eave and abs(x - mid) <= reach:
                d[(x, y)] = tone(roof, 5.2 if abs(x - mid) > reach - 2.2 and x > mid else 7.4) \
                    if abs(x - mid) > reach - 2.2 else mix(tone(wall, 8.2), '#FFFFFF', .2)
            elif y > eave and x0 <= x <= x1:
                d[(x, y)] = mix(tone(wall, 8.2 if x < x1 - 2 else 7.2), '#FFFFFF', .2)
            elif y == eave + 1:
                continue
    for x in range(x0, x1 + 1):
        d[(x, eave + 1)] = tone(wall, 6.6)
    for x, y, w, h in panes:
        d.update(sk.rect(x - 1, y - 1, x + w, y + h, '#FFFDF0'))
        d.update(sk.rect(x, y, x + w - 1, y + h - 1, lambda a, b: '#8CCCE8' if (a - x) + (b - y) > 1 else '#C8F0F8'))
    if door:
        x, y, w = door
        d.update(sk.rect(x - 1, y - 1, x + w, base, '#FFFDF0'))
        d.update(sk.rect(x, y, x + w - 1, base, tone(roof, 5.6)))
    return d


def tree(cx, cy, d, foot):
    """A round tree, lit from the upper left."""
    out = sk.rect(cx - 1, cy, cx, foot, lambda x, y: tone('su_wood', 5 if x < cx else 3.6))
    r = d / 2
    for x, y in sk.disc(cx, cy, d):
        v = ((x - cx) + (y - cy)) / r
        out[(x, y)] = tone('su_leaf', 8 if v < -.75 else 6.8 if v < .35 else 5.4)
    return out


def cloud(x, y, w):
    d = {}
    for cx, cy, s in ((x, y, w * .45), (x + w * .34, y - w * .12, w * .6), (x + w * .72, y, w * .42)):
        for a in range(N):
            for b in range(N):
                if math.hypot(a - cx, b - cy) <= s / 2 and b <= y + w * .1:
                    d[(a, b)] = '#FFFFFA' if b < y else '#E4F6F6'
    return d


def street(plan):
    f = sk.ground(sk.SKIES['noon'])
    r, kb = plan.road, plan.kerb
    if plan.art:
        sk.lay(f, cloud(3, 8, 13), cloud(48, 12, 14))
        sk.lay(f, tree(12, 19, 13, r - 2), tree(48, 20, 11, r - 2))
        sk.lay(f, house(-6, 7, 24, r - 2, 16, 'su_yellow', 'su_coral', [(0, 27, 4, 6)], None))
        sk.lay(f, house(52, 68, 28, r - 2, 18, 'su_violet', 'su_blue', [(55, 31, 4, 6)], (61, 33, 4)))
    else:
        sk.lay(f, tree(11, 39, 11, r - 2), tree(50, 42, 9, r - 2))
        sk.lay(f, house(-7, 5, 34, r - 2, 27, 'su_yellow', 'su_coral', [(0, 37, 3, 6)], None))
        sk.lay(f, house(56, 70, 35, r - 2, 27, 'su_violet', 'su_blue', [(58, 38, 4, 6)], None))
    sk.lay(f, sk.rect(0, r - 3, 63, r - 1, lambda x, y: tone('su_grass', 8 if y == r - 3 else 7)))
    sk.lay(f, sk.rect(0, r, 63, kb - 1, lambda x, y: '#D8CCD0' if y == r else '#9C98B4' if y < kb - 1 else '#8884A4'))
    top = kb + (1 if plan.art else 0)
    sk.lay(f, sk.rect(0, kb, 63, N - 1, lambda x, y:
                      '#FFFAEC' if y <= top else '#D0BCB8' if y == top + 1 else
                      '#F0DCC0' if (x - (y - kb) * .5) % 16 >= 1 else '#E0C6AC'))
    return f


# ---- the truck

def swirl_cone(cx, top, art):
    """The giant cone on the roof: soft pink ice cream in slanting turns, in a waffle cone."""
    halves = [1, 2, 3, 3, 5, 5, 4, 6, 7, 7, 6] if art else [1, 2, 3, 4, 5, 4]
    cone = [7, 6, 5, 5, 4, 4, 3, 3, 3] if art else [4, 4, 3, 3, 2, 2]
    d, turn = {}, 3.6 if art else 3
    for j, h in enumerate(halves):
        for x in range(-h, h + 1):
            t = (j + .3 * x + .4) % turn
            c = PINK_L if t < 1.1 else PINK if t < turn - 1 else PINK_D
            if x > h - 2 and h > 2:
                c = mix(c, PINK_D, .6)
            d[(cx + x, top + j)] = c
    d.update({(cx + 1, top): PINK, (cx - 1, top + 1): PINK_L})
    del d[(cx - 1, top)]
    y = top + len(halves)
    for j, h in enumerate(cone):
        for x in range(-h, h + 1):
            c = WAFFLE_D if (x + j) % 4 == 0 and j else '#FFD890' if x < -h + 2 or not j else WAFFLE
            d[(cx + x, y + j)] = c
    return sk.outlined(d)


def lolly(kind, x, y, c, lit):
    """A picture of a lolly: a bar 4 wide on a stick, or a round one 4 across."""
    d = {}
    if kind == 'bar':
        d.update(sk.rect(x, y, x + 3, y + 5, c))
        d.pop((x, y)), d.pop((x + 3, y))
        d.update({(x + 1, y + 1): lit, (x + 1, y + 2): lit, (x, y + 5): c})
        d.update(sk.rect(x + 1, y + 6, x + 2, y + 7, WAFFLE_D))
    else:
        d.update({q: c for q in sk.disc(x + 1, y + 1, 4)})
        d[(x + 1, y + 1)] = lit
        d.update({(x + 1, y + 4): WAFFLE_D, (x + 1, y + 5): WAFFLE_D})
    return d


def rounded(x0, y0, x1, y1, cut, nose=False):
    """A box whose upper corners are cut by the steps in `cut`, the lower ones by one pixel
    (but not the left one under a `nose`)."""
    out = []
    for y in range(y0, y1 + 1):
        n = cut[y - y0] if y - y0 < len(cut) else 1 if y == y1 else 0
        out += [(x, y) for x in range(x0 + (0 if y == y1 and nose else n), x1 + 1 - n)]
    return out


def truck(plan):
    """The truck without its awning or its seller."""
    art = plan.art
    x0, y0, x1, y1 = plan.body
    d = {}
    stripe = y1 - 7 if art else y1 - 4
    thick = 2 if art else 1
    for x, y in rounded(x0, y0, x1, y1, [4, 2, 1, 1] if art else [3, 1, 1], nose=True):
        if y < stripe:
            c = '#FFFFF4' if y <= y0 + 1 or x <= x0 + 1 else CREAM_D if x >= x1 - 1 else CREAM
        elif y < stripe + thick:
            c = PINK if x < x1 - 1 else PINK_D
        else:
            c = tone('su_mint', 7.6 if y == stripe + thick else 6.4 if y < y1 - 1 and x < x1 - 1 else 5.2)
        d[(x, y)] = c
    if art:                                                      # the bonnet swells forward under the windscreen
        for y in range(y0 + 13, y1 + 1):
            for x in range(x0 - 3 + (y == y0 + 13) * 2, x0):
                if not (y == y1 and x == x0 - 3):
                    d[(x, y)] = '#FFFFF4' if y < stripe else PINK if y < stripe + thick else tone('su_mint', 6.4)
    else:
        for y in range(y0 + 8, y1 + 1):
            for x in range(x0 - 2 + (y == y0 + 8), x0):
                d[(x, y)] = '#FFFFF4' if y < stripe else PINK if y < stripe + thick else tone('su_mint', 6.4)
    lamp = (x0 - 3, stripe - 4) if art else (x0 - 2, stripe - 2)
    n = 3 if art else 2
    out = sk.outlined(d)
    out.update(sk.rect(lamp[0], lamp[1], lamp[0] + n - 1, lamp[1] + n - 1, '#FFD84C'))
    out[lamp] = '#FFF8C0'
    # the cab's window, round at the corners, and the line of its door
    cx0, cx1 = x0 + (1 if art else 1), plan.cab - (2 if art else 2)
    wy0, wy1 = y0 + (5 if art else 3), y0 + (12 if art else 7)
    glass = {(x, y): '#B8ECF4' if (x - cx0) + (y - wy0) < (5 if art else 3) else '#6CBCD8'
             for x, y in rounded(cx0, wy0, cx1, wy1, [1])}
    out.update(sk.outlined(glass, tone('su_mint', 2.4)))
    if art:
        for y in range(wy1 + 2, y1 - 1):
            out[(plan.cab, y)] = mix(out[(plan.cab, y)], '#5C4878', .38)
        out.update(sk.rect(plan.cab - 3, stripe - 2, plan.cab - 2, stripe - 2, '#8C84A8'))
    # the window's dark inside, its sill, and the pictures
    a, b, c, e = plan.window
    out.update(sk.rect(a - 1, b - 1, c + 1, e, sk.INK))
    out.update(sk.rect(a, b, c, e, lambda x, y: '#5C3C84' if y > b + 1 else '#4A2C70'))
    if art:
        out.update(sk.rect(a + 13, b + 4, c, b + 4, '#A480CC'))  # a shelf of tubs behind the seller
        for i, q in enumerate(('#8CE4C0', '#FFDC50', PINK)):
            out.update(sk.rect(a + 13 + 2 * i, b + 2, a + 14 + 2 * i, b + 3, q))
        out.update(lolly('bar', 45, 30, '#FF6C5C', '#FFC0A8'))
        out.update(lolly('round', 27, 42, '#FFDC50', '#FFFBD0'))
        out.update(lolly('round', 33, 42, '#B48CE8', '#E8D8FC'))
    else:
        out.update(lolly('bar', 47, 43, '#FF6C5C', '#FFC0A8') if c < 45 else {})
    for wx in plan.wheels:
        wy = y1 + (1 if art else 0)
        arch = {q: sk.INK for q in sk.disc(wx, wy, plan.wheel + 2) if q[1] <= y1}
        tyre = {q: '#3C3450' for q in sk.disc(wx, wy, plan.wheel)}
        hub = {q: '#FFF4DC' for q in sk.disc(wx, wy, plan.wheel - 4)}
        hub.update({q: PINK for q in sk.disc(wx, wy, plan.wheel - 6)} if art else {})
        out.update({**arch, **tyre, **hub})
    cx = (a + c) // 2 - (1 if art else 0)
    cone = swirl_cone(cx, 2 if art else y0 - 11, art)
    return {**cone, **out} if art else {**out, **{q: c for q, c in cone.items() if q[1] <= y0 + 1}}


def awning(plan, drop):
    """Pink and white stripes with a scalloped edge; `drop`: 1 when it bobs down."""
    x0, y0, x1, y1 = plan.awning
    w = 4 if plan.art else 3
    d = {}
    for x in range(x0, x1 + 1):
        n = (x - x0) // w
        last = (x - x0) % w
        pink = n % 2 == 0
        end = y1 - (1 if plan.art and last in (0, w - 1) else 0)
        for y in range(y0, end + drop + 1):
            low = y >= end + drop - (1 if plan.art else 0)
            d[(x, y)] = (PINK_D if low else '#FF6C9C') if pink else ('#E8D4E0' if low else '#FFFFFA')
    return {q: c for q, c in sk.outlined(d).items() if q[1] >= y0}


# ---- the people

def look(skin, hair, top, under, shoe, style):
    return {'skin': skin, 'hair': hair, 'top': top, 'under': under, 'shoe': shoe, 'style': style}


PEOPLE = {
    'hero': look('su_skin_d', 'su_hair_black', 'su_coral', 'su_blue', '#FFFFFA', 'curls'),
    'girl': look('su_skin_a', 'su_hair_blond', 'su_violet', None, '#E04C88', 'tails'),
    'boy':  look('su_skin_b', 'su_hair_brown', 'su_yellow', 'su_blue', '#E8503C', 'cap'),
}
# Heads, 10 wide. h, H, d: hair, its light, its shade; b, B: a cap, its peak; f: skin. Features are added by face().
HEADS = {
    'curls': ['..hhHhhh..',
              '.hHhhhhHh.',
              'hHhhHhhhhh',
              'hhhhhhhhhd',
              'hhffffffhd',
              'hffffffffd',
              '.ffffffff.',
              '.ffffffff.',
              '.ffffffff.',
              '..ffffff..'],
    'tails': ['..hHHhhh..',
              '.hHhhhhhh.',
              'hHhhhhhhhd',
              'hhhhffhhhd',
              'hhffffffhd',
              'hffffffffd',
              'hffffffffd',
              '.ffffffff.',
              '.ffffffff.',
              '..ffffff..'],
    'cap':   ['...bbbb...',
              '..bLbbbb..',
              '.bLbbbbbb.',
              '.bbbbbbbb.',
              'BBBBBBBBBB',
              'hffffffffd',
              'hffffffffd',
              '.ffffffff.',
              '.ffffffff.',
              '..ffffff..'],
}


def face(mood, way):
    """{(column, row): e, c, m or t} on a head: two eyes 2 high, cheeks and a mouth, turned a pixel `way`."""
    d = {}
    up = -1 if mood == 'up' else 0
    for x in (3 + way, 6 + way):
        d[(x, 5 + up)] = d[(x, 6 + up)] = 'e'
    for x in (1 + max(0, way), 8 + min(0, way)):
        d[(x, 7)] = 'c'
    a = 3 + way
    if mood in ('smile', 'up'):
        d.update({(a, 7): 'm', (a + 3, 7): 'm', (a + 1, 8): 'm', (a + 2, 8): 'm'})
    elif mood == 'beam':                                            # an open smile with a pink tongue
        d.update({(a + i, 7): 'm' for i in range(4)})
        d.update({(a + 1, 8): 't', (a + 2, 8): 't'})
    elif mood == 'sad':
        d.update({(a + 1, 7): 'm', (a + 2, 7): 'm', (a, 8): 'm', (a + 3, 8): 'm'})
    elif mood == 'gasp':
        d.update({(a + i, 7 + j): 'm' for i in (1, 2) for j in (0, 1)})
    return d


def head(who, mood, way, x0, y0):
    """A head with its top left at (x0, y0): (pixels, worth)."""
    g = PEOPLE[who]
    skin = tone(g['skin'], 7)
    pal = {'h': tone(g['hair'], 4.6), 'H': tone(g['hair'], 6.8), 'd': tone(g['hair'], 3), 'f': skin,
           'b': '#3C8CE0', 'L': '#8CCCF8', 'B': '#2460B8', 'e': EYE, 'c': mix(skin, '#F0607C', .36),
           'm': mix(tone(g['skin'], 3), '#C02040', .5), 't': '#FF8C98'}
    rows = HEADS[g['style']]
    px = {(x0 + i, y0 + j): pal[ch] for j, row in enumerate(rows) for i, ch in enumerate(row) if ch in pal}
    worth = {q: sk.HEAD for q in px}
    for (i, j), ch in face(mood, way).items():
        px[(x0 + i, y0 + j)] = pal[ch]
        worth[(x0 + i, y0 + j)] = sk.EYES if ch in 'em' else sk.HEAD
    if g['style'] == 'tails':
        for side, x in ((-1, x0 - 1), (1, x0 + 10)):
            for j, w in ((4, 1), (5, 2), (6, 2), (7, 2), (8, 1)):
                for i in range(w):
                    px[(x + side * i, y0 + j)] = tone(g['hair'], 5.6 if side < 0 else 4.2)
            px[(x, y0 + 4)] = '#FF6C9C'
    return px, worth


def kid(who, pose='stand', mood='smile', way=0, hands=None, held=None):
    """A child round (0, 0), the place between the soles, 20 high: (pixels, worth).
    pose: stand, or stride or pass for running `way`; hands: {side: (x, y)}; held: pixels behind the hands."""
    g = PEOPLE[who]
    skin, skin_d = tone(g['skin'], 7), tone(g['skin'], 5.2)
    top, top_l, top_d = tone(g['top'], 6), tone(g['top'], 7.6), tone(g['top'], 4.4)
    run = pose != 'stand'
    lift = -1 if pose == 'stride' else 0
    fig = {}
    feet = {'stand': [((-2, -4), (-2, -1)), ((2, -4), (2, -1))],
            'stride': [((-1, -4), (-3 * way, -3), (-6 * way, -3)), ((1, -4), (3 * way, -3), (5 * way, -1))],
            'pass': [((-1, -4), (-1 * way, -3), (-3 * way, -2)), ((1, -4), (way, -2), (way, 0))]}[pose]
    for n, pts in enumerate(feet):
        fig.update(sk.thick([(x, y + (lift if i == 0 else 0)) for i, (x, y) in enumerate(pts)], skin if n == 0 else skin_d, 2))
        x, y = pts[-1]
        if run:
            fig.update({(x + i * way, y + j): g['shoe'] for i in (0, 1) for j in (-1, 0)})
        else:
            fig.update({(x + i - (1 if n == 0 else 0), y + 1): g['shoe'] for i in (0, 1)})
            fig.update({(x + i - (1 if n == 0 else 0), y): g['shoe'] for i in (0, 1)})
    for y in range(-11, -3):
        half = (3, 3, 3, 3, 3, 3, 3, 4)[y + 11] if g['under'] else (2, 3, 3, 3, 3, 4, 4, 5)[y + 11]
        for x in range(-half, half + 1):
            c = top_l if x < -1 else top_d if x > half - 2 else top
            if g['under'] and y >= -6:
                c = tone(g['under'], 5 if x < 1 else 3.8)
            fig[(x, y + lift)] = c
    hands = hands or {}
    arms = {}
    for side in (-1, 1):
        hx, hy = hands.get(side, (side * 5, -5))
        sx, sy = side * 3, -10 + lift
        arm = sk.thick([(sx, sy), (hx, hy)], skin if side < 0 else skin_d, 2)
        arm.update(sk.thick([(sx, sy), (sx + (hx - sx) * .35, sy + (hy - sy) * .35)], top_l if side < 0 else top_d, 2.2))
        arms[side] = arm
    hd, worth = head(who, mood, way, -5, -21 + lift)
    body = sk.outlined({(round(x), round(y)): c for (x, y), c in fig.items()})
    if held:
        body.update(sk.outlined(held))
    limbs = {}
    for arm in arms.values():
        limbs.update({(round(x), round(y)): c for (x, y), c in arm.items()})
    edge = {q: c for q, c in sk.outlined(limbs).items() if q in limbs or q not in fig}
    body.update(edge)
    if held:
        body.update({q: c for q, c in held.items() if q not in limbs})
    body.update(sk.outlined(hd))
    return body, {q: worth.get(q, sk.BODY) for q in body}


SELLER = {
    True: ['..wwwwww..',
           '.wwwwwwww.',
           '.pppppppp.',
           '.hhffffhh.',
           'hhffffffhd',
           'hffeffeffd',
           'hffeffeffd',
           '.cfmffmfc.',
           '..ffmmff..'],
    False: ['.wwwwww.',
            'hffffffh',
            'hfeffefh',
            'hfeffefh',
            '.ffmmff.'],
}


def seller(plan, out, gives):
    """The seller in the window; out: leaning towards the child, with `gives` (a cone) in hand.
    Returns (pixels in the window, worth, the arm and cone in front of the awning)."""
    art = plan.art
    a, b, c, e = plan.window
    skin = tone('su_skin_b', 7.6)
    pal = {'w': '#FFFFFA', 'p': PINK, 'h': tone('su_hair_copper', 5), 'd': tone('su_hair_copper', 3.8), 'f': skin,
           'c': mix(skin, '#F0607C', .4), 'e': EYE, 'm': '#B83050'}
    rows = SELLER[art]
    hx, hy = plan.hand
    toward = 1 if hx > plan.seller else -1
    x = plan.seller - len(rows[0]) // 2 - (toward if out else 0)     # back from the cone, so it hides no eye
    y, arm = b, {}
    px = sk.sprite(rows, pal, x, y)
    worth = {q: sk.EYES if c in (EYE, pal['m']) else sk.HEAD for q, c in px.items()}
    m = x + len(rows[0]) // 2
    coat = {}
    for yy in range(y + len(rows), e + 1):
        for xx in range(m - 5 if art else m - 4, m + (5 if art else 4)):
            coat[(xx, yy)] = '#C8E4FC' if xx < m + 2 else '#9CBCE8'
    near = {q: v for q, v in sk.outlined({**coat, **px}).items() if a <= q[0] <= c and b <= q[1] <= e}
    if out:
        sx, sy = m + toward * 4, e - (1 if art else 0)
        sleeve = sk.thick([(sx, sy), ((sx + hx) / 2, sy + 1), (hx, hy - 2)], '#C8E4FC', 2.2)
        grip = {q: skin for q in sk.disc(hx, hy - 2, 2)}
        sleeve = {(round(p), round(q)): v for (p, q), v in sleeve.items()}
        cone = sk.moved(gives, hx, hy - 2)
        arm = {**sk.outlined(sleeve), **sk.outlined(cone), **grip}
    return near, {q: worth.get(q, sk.BODY) for q in near}, arm


# ---- cones in the hand: the grip is at (0, 0)
SCOOP = ['.lpp.', 'lpppp', 'ppppq', '.pqq.']
PAL = {'l': PINK_L, 'p': PINK, 'q': PINK_D, 'w': WAFFLE, 'v': WAFFLE_D, 'L': '#FFD890',
       'c': '#FFF4DC', 'C': '#FFFFFA', 'k': '#EAD2B8', 'g': '#8CE4C0', 'G': '#C8FCE4', 'r': '#E8304C'}
WAFER = ['Lwwwv', '.Lwv.', '.wwv.', '..w..']
SMALL = sk.sprite(SCOOP[:-1] + WAFER, PAL, -2, -5)
EMPTY = sk.sprite(WAFER, PAL, -2, -2)
SLID = {**EMPTY, **sk.sprite(SCOOP, PAL, -5, -5)}
BIG = sk.sprite(['..rr...', '.lppp..', 'lppppq.', 'pppppq.', 'Ggggsg.', 'CcccckK', 'ccccckk',
                 'LwwwwvV', '.Lwwwv.', '.Lwwv..', '..wwv..', '..wv...'],
                dict(PAL, s='#58C0A0', K='#EAD2B8', V=WAFFLE_D), -3, -9)


def fallen(plan, k, x):
    """The scoop from the moment it leaves the cone: falling, landed, melting, drying."""
    floor = plan.kerb + 3
    if FALL <= k < SPLAT:
        return sk.outlined(sk.sprite(SCOOP, PAL, x - 2, floor - 8))
    if not SPLAT <= k < GO + 4:
        return {}
    rows = {0: ['...lpp...', '..lpppp..', '.lppppq..', 'pppppppqp', '.qpp.qqq.'],
            1: ['...lpp...', '.lpppppq.', 'ppppppppq', '.qpppqqq.'],
            2: ['..lpppp..', 'lpppppppq', '.ppqqqqq.'],
            3: ['.lpppppp.', 'ppppppqqq'],
            4: ['..ppppp..', '.ppppppp.'],
            5: ['..ppppp..']}
    stage = sk.at_frame([(0, 0), (SPLAT + 4, 1), (SPLAT + 6, 2), (SPLAT + 8, 3), (SPLAT + 10, 4), (SPLAT + 14, 5)], k)
    px = sk.sprite(rows[stage], PAL, x - 4, floor + 1 - len(rows[stage]))
    if stage < 3:
        return sk.outlined(px, mix(sk.INK, PINK_D, .25))
    return {q: mix(c, '#F0DCC0', {3: .12, 4: .4, 5: .7}[stage]) for q, c in px.items()}


# ---- a frame

PLANS = {art: Plan(art) for art in (False, True)}
BACK = {}


def backdrop_of(art):
    if art not in BACK:
        plan = PLANS[art]
        f = street(plan)
        x0, _, x1, y1 = plan.body
        for x in range(x0 - 1, x1 + 3):                             # the truck's short noon shadow
            for y in range(y1 + 1, plan.kerb):
                f[(x, y)] = mix(f[(x, y)], '#382C5C', .5)
        sk.lay(f, truck(plan))
        BACK[art] = f
    return BACK[art]


def hero(plan, k):
    """The child with the coin: (x, pixels, worth) or None while away."""
    x, (hx, hy) = plan.hero, plan.hand
    to = (hx - x, hy - plan.sole)
    if RUN_IN <= k < ASK:
        i = (k - RUN_IN) // 2
        coin = {(9, -12): COIN, (10, -12): COIN, (9, -11): COIN, (10, -11): '#D89820'}
        return (plan.runs[i], *kid('hero', ('pass', 'stride')[i % 2], 'beam', 1, {1: (8, -11), -1: (-6, -8)}, coin))
    if ASK <= k < TAKE:
        coin = {(to[0] + i, to[1] + j): COIN for i in (0, 1) for j in (-1, 0)} if k < SELL else None
        return (x, *kid('hero', 'stand', 'up', 1, {1: (to[0] - 1, to[1] + 1)}, coin))
    if TAKE <= k < TURN:
        return (x, *kid('hero', 'stand', 'beam', 1, {1: (9, -11)}, sk.moved(SMALL, 10, -12)))
    if TURN <= k < AGAIN:
        cone = SMALL if k < SLIP else SLID if k < FALL else EMPTY
        mood = 'beam' if k < SLIP else 'smile' if k < FALL else 'gasp' if k < SPLAT else 'sad'
        return (x, *kid('hero', 'stand', mood, -1, {-1: (-9, -11)}, sk.moved(cone, -10, -12)))
    if AGAIN <= k < BEAM:
        return (x, *kid('hero', 'stand', 'up', 1, {1: (to[0] - 1, to[1] + 1)}))
    if BEAM <= k < GO:
        up = -1 if (k // 2) % 2 else 0
        return (x, *kid('hero', 'stand', 'beam', 0, {-1: (-9, -11 + up), 1: (7, -14 + up)}, sk.moved(BIG, -10, -12 + up)))
    if GO <= k < GONE:
        i = (k - GO) // 2
        return (plan.runs[2 - i], *kid('hero', ('stride', 'pass')[i % 2], 'beam', -1, {-1: (-9, -11), 1: (6, -8)},
                                      sk.moved(BIG, -10, -12)))
    return None


def friend(who, k, art):
    """What the friends do: they watch, gasp at the splat and cheer at the new cone."""
    treat = sk.sprite(['.ll.', 'lrrr', 'rrrr', 'rrrr', '.vv.', '.vv.'], {'l': '#FFC0A8', 'r': '#F8504C', 'v': WAFFLE_D},
                      -2, -7) if who == 'boy' and not art else None
    side = -1 if who == 'boy' else 1                                # the hand that does not wave
    mine = {side: (side * 6, -8)} if treat else {}      # in the art version the two stand too close for a lolly
    way = -1 if RUN_IN <= k < GONE else 0
    if SPLAT <= k < BEAM:
        mood = 'gasp'
    elif BEAM <= k < GO:
        mood, up = 'beam', -2 if ((k // 2) % 2) == (who == 'girl') else 0
        mine[-side] = (-side * 7, -13 + up)
    else:
        mood = 'smile'
    return kid(who, 'stand', mood, way, mine, sk.moved(treat, side * 6, -8) if treat else None)


def frame(k, art):
    k = k // 2 * 2
    plan = PLANS[art]
    f = dict(backdrop_of(art))
    worth = {}

    def put(got, x=0, y=0):
        px, dear = got
        sk.lay(f, sk.moved(px, x, y))
        worth.update({(x + a, y + b): w for (a, b), w in dear.items()})
    out = SELL <= k < TAKE or AGAIN <= k < BEAM
    px, dear, arm = seller(plan, out, BIG if k >= AGAIN else SMALL)
    put((px, dear))
    sk.lay(f, awning(plan, 1 if k % 12 >= 6 else 0), arm)
    cast = [(x, sole, friend(who, k, art)) for who, x, sole in plan.friends]
    got = hero(plan, k)
    if got:
        cast.insert(0, (got[0], plan.sole, got[1:]))
    for x, sole, _ in cast:                                         # short shadows: the sun is overhead
        for a in range(-6, 7):
            for q in ((x + a, sole), (x + a, sole + 1)):
                if q in f and abs(a) < 7 - 2 * (q[1] - sole):
                    f[q] = mix(f[q], '#8C5C84', .45)
    sk.lay(f, fallen(plan, k, plan.hero - 12))
    for x, sole, px in cast:
        put(px, x, sole - 1)
    return f, worth


KEEP = {sk.INK, EYE, PINK, PINK_L, PINK_D, CREAM, COIN}
KEYS = (0, 10, 16, 20, 24, 26, 30, 34)

if __name__ == '__main__':
    problems, code = sk.build(SLUG, frame, META, text='dark', keep=KEEP)
    sk.review(SLUG, KEYS)
    sk.finish(problems, code)
