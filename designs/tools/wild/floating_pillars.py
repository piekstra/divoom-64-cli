"""floating-pillars: Floating Pillars, the second design of Wild Places (2027-04-11).

The picture. Sheer, slender pillars of quartz sandstone rise out of a sea of mist, as at
Zhangjiajie, drawn from their shapes. They stand in three layers. The near pillars, at the
panel's sides, are tall and dark and crisp: grey-ochre rock cut by long vertical fissures,
with horizontal bedding, green scrub clinging to their ledges and flat tops crowned with
small layered pines. Behind them a middle rank stands paler and bluer, its pillars'
feet lost in a mist bank; behind that a far rank is little more than pale blue shapes
fading into the haze, many of them short and half hidden. Soft morning light comes from
the left: each pillar's left face is warm and lit, its right face cool grey-blue. The sky
is a pale, misty morning blue, warm toward the light. No people, no paths, no railings.

The loop, 40 frames at 250 ms (10 s), calm and seamless. Three mist banks drift slowly
sideways between the layers, the far and the low ones to the right, the middle one to the
left: each pixel thickens and thins once a loop (wild_kit.mist, checked with veil_problems
below). One small bird glides slowly far off, at sub-pixel places (wild_kit.glider). The
tips of a few pines on the near pillars lean 1 px and back once a loop, each pose held
for seconds. Nothing else moves.

The face. The clock and date sit on the misty sky over x 12-52, y 4-24, which stays still.
The two near pillars rise high only in the side columns, the left one crowned with pines
beside the clock; in the middle the middle and far pillars are short, their tops below row
28, so the centre is the deep misty gulf, and the bird glides there. The art version has
the pillars tall through the whole panel, the middle rank reaching up into the sky.

Helpers of this file that belong in the kit: veil_problems() (the veil rule on veil_alpha
frames, the check the brief names) and pine() (a layered cliff pine with held poses).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wild_kit as wk  # noqa: E402
from wild_kit import N, mix, noise, smooth, shade, vnoise  # noqa: E402

SLUG = 'floating-pillars'
FRAMES = 40
SPEED = 250
META = {"title": "Floating Pillars", "category": "nature",
        "description": "Sheer sandstone pillars crowned with pines rise in layers out of drifting "
                       "morning mist. #zhangjiajie #mountains #pixelart"}

# quartz sandstone, grey-ochre: cool and dark in its fissures, warm buff where the sun is
wk.register_ramps({
    'wp_pillar': wk.make_ramp(['#1C1A20', '#3A3634', '#6A6150', '#A3936E', '#DCCBA2']),
})

# A misty morning: pale blue at the top, paling to a soft grey-white haze at the gulf,
# warmer toward the light on the left.
STOPS = [(0, '#A6BAD6'), (12, '#B4C4DC'), (26, '#C8D2E0'), (40, '#DCE2E8'), (63, '#E6EAEC')]
SUN_GLOW = (-12, 16, 46, '#FFF0D6')
MIST_COOL = '#E6ECF2'
MIST_WARM = '#F4EEE4'
CLOUD_BODY = '#C4CEDC'              # a cloud bank's body below its lit top
BIRD = '#3C4250'


def sky_at(x, y):
    return wk.sky_at(STOPS, x, y, SUN_GLOW)


def mist_colour(x, y):
    """The mist, warm where the light comes in on the left, cool on the right."""
    return mix(MIST_WARM, MIST_COOL, min(1.0, max(0.0, x / 60.0)))


HAZE = mix(wk.sky_colour(STOPS, 44), '#B8C6DA', 0.45)     # the middle rank's air, blue-grey
FAR_HAZE = mix(wk.sky_colour(STOPS, 30), '#C2CEE2', 0.4)  # the far rank's, paler and bluer


# ---- the layouts
# pillar: (centre x, top row, half-width at the top, seed); each layer: its pillars, its
# distance through the air, the mist bank below it (its top row, how deep it fades, how
# thick at most), and the drifting mist on that bank (drift +1 right, -1 left)

FACE = dict(
    far=dict(dist=0.7, haze=FAR_HAZE, fog=(37, 8, 0.85), drift=1, pines=False, pillars=[
        (12.5, 34, 1.4, 1), (18.0, 31, 1.7, 2), (23.5, 35, 1.3, 3), (29.0, 32, 1.6, 4),
        (34.5, 29, 1.9, 5), (40.5, 33, 1.5, 6), (45.5, 30, 1.7, 7), (51.0, 34, 1.4, 8)]),
    mid=dict(dist=0.36, haze=HAZE, fog=(48, 8, 0.85), drift=-1, pines=True, pillars=[
        (16.0, 36, 2.3, 11), (25.5, 40, 1.9, 12), (38.0, 34, 2.5, 13), (47.5, 38, 2.1, 14)]),
    near=dict(dist=0.03, haze=HAZE, fog=(57, 7, 0.8), drift=1, pines=True, pillars=[
        (4.4, 9, 4.6, 21), (60.5, 14, 4.0, 22), (13.5, 44, 3.2, 23), (51.5, 46, 3.0, 24)]),
    bird=dict(c=(31.0, 32.0), r=(4.0, 0.4), shape=['kk.kk', '..k..']),
    stir=[21, 122],                 # the pines that stir (by their pillar's seed)
)

ART = dict(
    far=dict(dist=0.7, haze=FAR_HAZE, fog=(33, 8, 0.85), drift=1, pines=False, pillars=[
        (6.5, 26, 1.5, 1), (10.5, 30, 1.3, 2), (19.0, 20, 1.8, 3), (29.0, 15, 1.9, 4),
        (38.5, 24, 1.6, 5), (47.5, 19, 1.7, 6), (55.0, 27, 1.5, 7), (33.5, 29, 1.3, 8)]),
    mid=dict(dist=0.36, haze=HAZE, fog=(46, 8, 0.85), drift=-1, pines=True, pillars=[
        (14.5, 17, 2.6, 11), (24.0, 9, 3.0, 12), (34.0, 21, 2.4, 13), (43.5, 12, 2.8, 14),
        (51.0, 24, 2.3, 15)]),
    near=dict(dist=0.03, haze=HAZE, fog=(57, 7, 0.8), drift=1, pines=True, pillars=[
        (3.5, 8, 5.2, 21), (59.5, 11, 4.8, 22), (17.5, 37, 3.4, 23), (46.5, 33, 3.2, 24)]),
    bird=dict(c=(33.0, 30.0), r=(5.0, 0.4), shape=['kk.kk', '..k..']),
    stir=[21, 122, 24],
)


# ---- a pillar

def pillar_rows(P, bottom=N):
    """A pillar's rows from its top down: {y: (left edge, right edge, centre, half)}. It widens
    a little toward its foot, its crown is a touch narrower, and its edges step in and out at
    the bedding planes and where blocks have fallen away, so it reads as stacked blocks of
    sandstone rather than a smooth column."""
    cx, top, half, seed = P
    rows = {}
    for y in range(top, bottom):
        t = (y - top) / 40.0
        h = half * (1.0 + 0.22 * t) * (0.85 if y - top < 2 else 1.0)
        c = cx + 0.6 * (smooth(y * 0.7, seed, 7.0) - 0.5)
        bed = (y + 3 * seed) % 6 == 0
        jl = 0.4 * (smooth(y * 1.0, seed + 3, 3.0) - 0.5) + (0.45 if bed and noise(seed, y, 1) > 0.5 else 0)
        jr = 0.4 * (smooth(y * 1.0, seed + 7, 3.0) - 0.5) - (0.45 if bed and noise(seed, y, 2) > 0.5 else 0)
        if y - top > 3 and noise(seed, (y + seed) // 5, 11) > 0.8:
            jl += 0.9                                        # a block fallen from the left
        if y - top > 3 and noise(seed, (y + 2 * seed) // 5, 12) > 0.8:
            jr -= 0.9                                        # and from the right
        rows[y] = (c - h + jl, c + h + jr, c, h)
    return rows


SUNLIT = '#F8DCAA'                  # the morning sun on the rock, warm


def pillar_colour(x, y, P, rows, near):
    """A pillar pixel's colour, before the air: lit and warm on its left face, cool grey-blue
    on its right, cut by long vertical fissures with a pale rib beside each, faint bedding,
    and tufts of scrub clinging to the ledges. near: True (the near rank), False (the
    middle), None (the far rank, which shows no scrub)."""
    cx, top, half, seed = P
    xl, xr, c, h = rows[y]
    u = max(-1.0, min(1.0, (x + 0.5 - c) / max(0.7, h)))
    tex = vnoise(x * 1.0, y * 0.5, 1.6, 30 + seed) - 0.5
    step = 7.4 - 2.4 * (u + 1) + 0.8 * tex
    if near:
        step -= 0.3 + 0.4 * (u + 1) / 2                      # the near rank: darker, its shade deeper
    if x + 0.5 - xl < 1.0:
        step += 0.6                                          # the lit edge
    if xr - (x + 0.5) < 1.0:
        step -= 0.4                                          # the far edge in shade
    # long vertical fissures: a few per pillar, each running for some rows, then breaking
    nf = 2 if h < 2.2 else 3 if h < 3.6 else 4
    for i in range(nf):
        fu = -0.7 + 1.5 * (i + 0.5) / nf + 0.25 * (noise(seed, i, 3) - 0.5)
        fx = c + fu * h
        on = noise(seed * 7 + i, (y + 2 * i) // 5, 4) < 0.72
        if on and abs(x + 0.5 - fx) < 0.5:
            step -= 2.2 if near else 1.4
        elif on and near and 0.5 <= fx - (x + 0.5) < 1.5 and u < 0.3:
            step += 0.6                                      # the lit rib beside it
    if (y + 3 * seed) % 6 == 0:
        step -= 0.6                                          # a bedding plane
    col = shade('wp_pillar', step)
    if u < 0:
        col = mix(col, SUNLIT, 0.2 * min(1.0, -u * 1.5))     # the morning sun on the left face
    col = mix(col, shade('wp_sky', 2.0), 0.3 * (u + 1) / 2)  # the shade takes the sky's blue
    # tufts of scrub on the ledges, above the bedding planes
    if near is not None and y > top + 3:
        ledge = (y + 3 * seed) % 6
        tuft = noise((x + seed) // 2, (y + 3 * seed) // 6, 9) > (0.74 if near else 0.86)
        if tuft and ledge == 5:
            col = shade('wp_forest', 5.6 - 2.4 * (u + 1) / 2 + 0.8 * (noise(x, y, 10) - 0.5))
        elif tuft and ledge == 4 and noise(x, y, 10) > 0.55:
            col = shade('wp_forest', 6.4 - 2.4 * (u + 1) / 2)     # a sprig catching the light
    return col


def crown_cells(P, rows, near):
    """The scrub on a pillar's flat top: a bumpy cap as wide as the rock (a little wider on
    the near rank), {(x, y): u}."""
    cx, top, half, seed = P
    xl, xr, c, h = rows[top]
    pad = 0.5 if near else 0.0
    out = {}
    for x in range(int(math.floor(xl - 1)), int(math.ceil(xr + 1)) + 1):
        if not (xl - pad <= x + 0.5 <= xr + pad):
            continue
        hump = 1 if near and noise(x, seed, 5) > 0.6 else 0
        for y in range(top - hump, top + 1):
            out[(x, y)] = (x + 0.5 - c) / max(0.7, h)
    return out


# Cliff pines in the Huangshan manner: a crooked trunk and flat pads of needles, lit on the
# left. Each row starts with a mark: '^' for the top pad's rows, which lean 1 px when the
# pine stirs, '.' for the rest.
PINES = {
    7: ["^..LLD..",
        "^.LLLDD.",
        "....t...",
        ".LLLLDDD",
        "....t...",
        "...t...."],
    6: ["^..LLD.",
        "^.LLLDD",
        "...t...",
        ".LLLD..",
        "...t..."],
    5: ["^.LLD.",
        "^LLLDD",
        "...t..",
        "...t.."],
    4: ["..LD.",
        ".LLDD",
        "..t.."],
    3: [".LD.",
        "..t."],
}


def pine(x0, y0, height, lean=0, flip=False):
    """A small cliff pine: its foot (the trunk's bottom) at (x0, y0), its top pad shifted
    `lean` px (the stir). flip mirrors its shape, the light staying on the left. Returns
    {(x, y): 'L' | 'D' | 't'}."""
    rows = PINES[height]
    foot = rows[-1].index('t') - 1
    out = {}
    for j, r in enumerate(rows):
        dx = lean if r[0] == '^' else 0
        cells = [(i - foot, ch) for i, ch in enumerate(r[1:]) if ch in 'LDt']
        if flip:
            cells = [(-di, ch) for di, ch in cells]
        for di, ch in cells:
            kind = ch
            if flip and ch != 't':
                kind = 'L' if di <= -1 or (di == 0 and ch == 'D') else 'D'
            out[(x0 + di + dx, y0 - (len(rows) - 1 - j))] = kind
    return out


def pine_colour(kind, near):
    if kind == 't':
        return shade('wp_bark', 3.0 if near else 3.8)
    return shade('wp_forest', (6.4 if kind == 'L' else 3.0) if near else (5.8 if kind == 'L' else 3.6))


# ---- the veil rule

def veil_problems(frames, n=None, gap=3):
    """The veil rule on veil_alpha() frames ({(x, y): alpha}): each pixel's alpha round the
    loop must rise and fall once per visit (no up, down, up again inside a visit), with at
    least `gap` clear frames between one visit and the next. Returns [(pixel, what)] that
    break it; empty is a pass."""
    n = n or len(frames)
    seqs = {}
    for k, f in enumerate(frames):
        for q, a in f.items():
            seqs.setdefault(q, [0.0] * n)[k] = a
    bad = []

    def once(r):
        pk = r.index(max(r))
        return all(r[i] <= r[i + 1] + 1e-9 for i in range(pk)) and \
            all(r[i] + 1e-9 >= r[i + 1] for i in range(pk, len(r) - 1))
    for q, s in seqs.items():
        if all(a > 0 for a in s):
            lo = min(range(n), key=lambda k: s[k])
            if not once([s[(lo + j) % n] for j in range(n)]):
                bad.append((q, 'it rises and falls more than once a loop'))
            continue
        dark = next(k for k in range(n) if s[k] == 0)
        order = [s[(dark + j) % n] for j in range(n)]
        runs, cur, gaps, since = [], [], [], 0
        for a in order:
            if a > 0:
                if not cur and runs:
                    gaps.append(since)
                cur.append(a)
                since = 0
            else:
                if cur:
                    runs.append(cur)
                    cur = []
                since += 1
        if cur:
            runs.append(cur)
        if len(runs) > 1:
            gaps.append(since + next(i for i, a in enumerate(order) if a > 0))
        if any(not once(r) for r in runs):
            bad.append((q, 'it dims and thickens again within one visit'))
        if len(runs) > 1 and min(gaps) < gap:
            bad.append((q, f'it comes back {min(gaps)} frames after it cleared (needs {gap})'))
    return bad


# ---- the picture

def layer_pixels(Ly, near):
    """A layer's pillars and their scrub crowns, before the air: {(x, y): colour}."""
    px = {}
    for P in Ly['pillars']:
        rows = pillar_rows(P)
        for y, (xl, xr, c, h) in rows.items():
            for x in range(int(math.floor(xl)), int(math.ceil(xr)) + 1):
                if 0 <= x < N and xl <= x + 0.5 <= xr:
                    px[(x, y)] = pillar_colour(x, y, P, rows, near if Ly['pines'] else None)
        for (x, y), u in crown_cells(P, rows, near).items():
            if 0 <= x < N and 0 <= y < N:
                px[(x, y)] = shade('wp_forest', (5.4 if near else 5.0) - 1.8 * (u + 1) / 2
                                   + 0.6 * (noise(x, y, 6) - 0.5))
    return px


def pines_of(Ly, near):
    """Where each pillar's pines stand: [(pillar seed, foot x, foot y, height, flip)]. A broad
    near pillar carries two, a tall one and a smaller one; a slender one or a middle one
    carries one; the far rank none."""
    out = []
    if not Ly['pines']:
        return out
    for P in Ly['pillars']:
        cx, top, half, seed = P
        xl, xr, c, h = pillar_rows(P)[top]
        if near and half > 3.5:
            out.append((seed, int(math.floor(c - 0.35 * h)), top - 1, 7, seed % 2 == 0))
            out.append((seed + 100, int(math.floor(c + 0.5 * h)), top - 1, 5, seed % 2 == 1))
        elif near:
            out.append((seed, int(math.floor(c)), top - 1, 6, seed % 2 == 0))
        else:
            out.append((seed, int(math.floor(c)), top - 1, 4 if half > 2.2 else 3, seed % 2 == 0))
    return out


def paint(v):
    L = ART if v.art else FACE
    n = v.n
    wk.sky(v, STOPS, glow_at=SUN_GLOW)
    sky = {(x, y): sky_at(x, y) for y in range(N) for x in range(N)}

    def fog_top(Ly, x):
        top = Ly['fog'][0]
        # a billowing top: broad swells, not columns
        return top + 3.0 * (smooth(x * 1.0, 90 + int(top), 11.0) - 0.5) + 0.8 * (smooth(x * 1.0, 93, 4.0) - 0.5)

    def fog_alpha(Ly, x, y):
        top, depth, most = Ly['fog']
        return most * wk.smoothstep((y - fog_top(Ly, x)) / depth)

    def cloud_colour(Ly, x, y):
        """The bank's colour: its billowing top bright in the morning light, greying a little
        into its body below, so each bank reads as a layer of cloud over the next."""
        d = y - fog_top(Ly, x) - Ly['fog'][1] * 0.6
        return mix(mist_colour(x, y), CLOUD_BODY, 0.55 * wk.smoothstep(d / 9.0))

    def drift_alpha(Ly):
        top, depth, most = Ly['fog']

        def a(x, y):
            d = (y + 0.5 - (top + 1.0)) / 4.0
            return 0.42 * max(0.0, 1 - d * d) * (0.55 + 0.45 * smooth(x * 1.0, 97 + top, 8.0))
        return a

    still = dict(sky)
    under = {}                      # what stands behind each pine pixel
    veils = []
    stirring = []
    problems = []
    for name in ('far', 'mid', 'near'):
        Ly = L[name]
        near = name == 'near'
        lp = layer_pixels(Ly, near)
        air = wk.Depth(Ly['haze'], density=1.0)
        for q, c in lp.items():
            still[q] = air(c, Ly['dist'])
        # the pines on the tops
        if Ly['pines']:
            for (seed, fx, fy, ht, flip) in pines_of(Ly, near):
                stir = seed in L['stir']
                rest = pine(fx, fy, ht, 0, flip)
                for q, kind in rest.items():
                    if 0 <= q[0] < N and 0 <= q[1] < N:
                        under.setdefault(q, still[q])
                        still[q] = air(pine_colour(kind, near), Ly['dist'])
                if stir:
                    lean = pine(fx, fy, ht, -1 if flip else 1, flip)
                    stirring.append((rest, lean, air, Ly['dist'], near, seed))
        # the mist bank below this layer: still, thickening with depth
        for y in range(Ly['fog'][0] - 4, N):
            for x in range(N):
                a = fog_alpha(Ly, x, y)
                if a > 0.003:
                    still[(x, y)] = mix(still[(x, y)], cloud_colour(Ly, x, y), a)
        # the drifting mist on that bank
        top = Ly['fog'][0]
        cells = [(x, y) for y in range(top - 3, top + 6) for x in range(N)
                 if (v.art or not wk.near_calm(x, y))]
        al = wk.mist(n, cells, drift_alpha(Ly), wavelength=18.0, drift=Ly['drift'], seed=101 + top, width=0.7)
        problems += [(name, q, w) for (q, w) in veil_problems(al, n)]
        # nearer layers cover it: remember what it lies on now
        veils.append((name, al, set(lp) | {q for q in still if q[1] >= top - 3}))
    if problems:
        raise ValueError(f'veil rule: {len(problems)} pixels, e.g. {problems[:3]}')
    print(f"{'art' if v.art else 'face'} veils: clean ({sum(len(set().union(*a[1])) for a in veils)} px)")

    # what each veil lies over: the picture as it stood when its bank was laid, i.e. without
    # the nearer layers; the nearer layers' pixels then cover it
    order = ['far', 'mid', 'near']
    nearer = {}
    for i, name in enumerate(order):
        cov = set()
        for later in order[i + 1:]:
            Ly = L[later]
            cov |= set(layer_pixels(Ly, later == 'near'))
            if Ly['pines']:
                for (seed, fx, fy, ht, flip) in pines_of(Ly, later == 'near'):
                    for ln in (-1, 0, 1):
                        cov |= set(pine(fx, fy, ht, ln, flip))
        nearer[name] = cov

    # the bird, far off in the gulf, behind the middle mist
    bd = L['bird']
    path = wk.orbit(n, bd['c'][0], bd['c'][1], bd['r'][0], bd['r'][1], cycles=1)
    bird_col = mix(BIRD, HAZE, 0.4)              # far off, softened by the air

    frames = []
    for k in range(n):
        f = dict(still)
        # the far veil, then the bird, then the nearer veils
        for name, al, _ in veils:
            for q, a in al[k].items():
                if q in nearer[name]:
                    continue
                f[q] = mix(f[q], mist_colour(*q), min(1.0, a))
            if name == 'far':
                b = wk.glider(1, bd['shape'], [path[k]], {'k': bird_col}, lambda x, y: f[(x, y)],
                              keep=lambda x, y: (x, y) not in nearer['far'], levels=4)[0]
                f.update(b)
        for (rest, lean, air, dist, near, seed) in stirring:
            # held poses: at rest, then leaning for a while, at its own time in the loop, with
            # one frame halfway at each change so the tip eases over rather than pops
            start = int(n * (0.15 + 0.4 * (seed % 3) / 3))
            end = start + n // 3
            w = 1.0 if start < k < end else 0.5 if k in (start, end) else 0.0
            if w:
                for q in set(rest) | set(lean):
                    if not (0 <= q[0] < N and 0 <= q[1] < N):
                        continue
                    at_rest = air(pine_colour(rest[q], near), dist) if q in rest else f[q]
                    leaning = air(pine_colour(lean[q], near), dist) if q in lean else under[q]
                    f[q] = mix(at_rest, leaning, w)
        frames.append(f)
    if not v.art:
        frames = [{q: c for q, c in f.items() if v.free(*q)} for f in frames]
    wk.press(v, frames, 'mist', role='anim')


if __name__ == '__main__':
    _, problems, code = wk.build(SLUG, paint, META, n=FRAMES, speed_ms=SPEED,
                                  background={"gradient": [STOPS[0][1], STOPS[2][1]]},
                                  skies={'misty morning': [(y, sky_at(32, y)) for y in range(0, 30)]})
    wk.review(SLUG, face_keys=(0, 10, 20, 30), art_keys=(0, 10, 20, 30))
    wk.crop_view(SLUG, (0, 26, 63, 63), range(0, 40, 8), 'face', scale=6, name='crop-face.png')
    wk.crop_view(SLUG, (0, 0, 63, 63), range(0, 40, 10), 'art', scale=6, name='crop-art.png')
    wk.crop_view(SLUG, (0, 0, 12, 14), range(0, 40, 4), 'art', scale=10, name='crop-pines.png')
    wk.finish(problems, code)
