import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import G, sprite, sprite_from, clock_text, write, hash01, mirror  # noqa: E402

L = []
def add(label, layer):
    L.append((label, layer))

N = 16
HORIZON = 40       # first sea row
SHORE = 53         # first sand row

def lerp(a, b, t):
    a = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02X%02X%02X" % tuple(round(a[k] + (b[k] - a[k]) * t) for k in range(3))

def ramp(stops, y):
    for (y0, c0), (y1, c1) in zip(stops, stops[1:]):
        if y0 <= y <= y1:
            return lerp(c0, c1, (y - y0) / max(1, y1 - y0))
    return stops[-1][1]

# sky: one colour per row, indigo overhead to gold at the horizon
SKY = [(0, "#17143C"), (20, "#2C1C58"), (28, "#5A2468"), (34, "#A23E62"), (38, "#E06A4A"), (39, "#F39A4C")]
CH = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
sky_rows, sky_leg = [], {}
for y in range(HORIZON):
    sky_rows.append(CH[y] * 64)
    sky_leg[CH[y]] = ramp(SKY, y)
add("sky", sprite(0, 0, sky_rows, sky_leg))

# the sun, half set, and its warm light
add("sun-glow", {"type": "effect", "effect": "flicker", "x": 19, "y": 27, "w": 26, "h": 26, "radius": 13,
                 "intensity": 0.3, "speed": 1, "colors": ["#FF9A50"]})
sun = G(64, 64)
sun.disc(31.5, HORIZON, 8.2, "s")
sun.disc(31.5, HORIZON, 6.0, "S")
for y in range(HORIZON, 64):
    for x in range(64):
        sun.set(x, y, ".")
add("sun", sprite_from(sun, {"s": "#FFB45A", "S": "#FFE08A"}))

# sea, darkening toward the shore
SEA = [(HORIZON, "#6A3C7A"), (HORIZON + 3, "#3E2E6C"), (SHORE - 1, "#24275A")]
sea_rows, sea_leg = [], {}
for i, y in enumerate(range(HORIZON, SHORE)):
    sea_rows.append(CH[i] * 64)
    sea_leg[CH[i]] = ramp(SEA, y)
add("sea", sprite(0, HORIZON, sea_rows, sea_leg))

# the sun's path on the water: dashes on every other row, narrowing toward the shore,
# each sliding a pixel back and forth on its own beat
ROWS = list(range(HORIZON + 1, SHORE - 2, 2))
DASHES = []
for k, y in enumerate(ROWS):
    half = 8.5 - 1.3 * k
    ch = "gg" + "oor"
    ch = "g" if k == 0 else ("o" if k < 3 else "r")
    xs = 31.5 - half
    segs = [(xs, 31.5 - 1), (31.5 + 1, 31.5 + half)] if k % 2 == 0 else [(xs + 1, 31.5 + half - 1)]
    for (sx, ex) in segs:
        DASHES.append((round(sx), round(ex), y, ch, hash01(k, round(sx), 3)))
def shimmer(f):
    g = G(64, 64)
    for (sx, ex, y, ch, ph) in DASHES:
        off = round(0.75 * math.sin(2 * math.pi * (f / N + ph)))
        for x in range(sx + off, ex + 1 + off):
            g.set(x, y, ch)
    return g
frames = [shimmer(f) for f in range(N)]
x0 = min(g.crop()[0] for g in frames); y0 = min(g.crop()[1] for g in frames)
x1 = max(g.crop()[0] + len(g.crop()[2][0]) for g in frames)
y1 = max(g.crop()[1] + len(g.crop()[2]) for g in frames)
fr = [["".join(g.c[y][x0:x1]) for y in range(y0, y1)] for g in frames]
add("shimmer", sprite(x0, y0, fr[0], {"g": "#FFD27A", "o": "#F49A50", "r": "#C8604E"}, poses=fr[1:]))

# sand
add("sand", {"type": "rect", "x": 0, "y": SHORE, "w": 64, "h": 64 - SHORE, "color": "#B9785A"})
st = G(64, 64)
for x in range(64):
    for y in range(SHORE + 1, 64):
        v = hash01(x, y, 7)
        if v < 0.08:
            st.set(x, y, "d")
        elif v > 0.95:
            st.set(x, y, "l")
    st.set(x, SHORE, "w")    # wet sand at the water's edge
add("sand-tex", sprite_from(st, {"d": "#A0664E", "l": "#CF9068", "w": "#8E5A54"}))

# a few still wave lines out on the water
wv = G(64, 64)
for (y, xs) in [(44, [3, 14, 47, 57]), (47, [8, 21, 40, 52]), (50, [1, 17, 44, 58])]:
    for x in xs:
        if abs(x - 31.5) > 11:
            wv.rect(x, y, 3 + (x % 3), 1, "w")
add("waves", sprite_from(wv, {"w": "#4A3C82"}))

# palm on the left, a silhouette against the sunset
palm = G(64, 64)
CX, CY = 11, 31
# trunk: a gentle curve, notched
for i in range(0, 64 - CY):
    t = i / (63 - CY)
    x = CX - 0.5 - 5.5 * t ** 1.7
    y = CY + i
    w = 2 if t < 0.55 else 3
    for k in range(w):
        palm.set(x + k, y, "n" if (i % 3 == 0 and k == w - 1) else "k")
def bez(p0, p1, p2, t):
    return ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
            (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
for (end, ctrl) in [((-12, 7), (-6, -5)), ((9, 8), (5, -5)), ((-8, -1), (-3, -6)),
                    ((8, -1), (3, -6)), ((-6, 10), (-4, 1)), ((7, 10), (5, 1))]:
    p0 = (CX, CY); p2 = (CX + end[0], CY + end[1]); p1 = (CX + ctrl[0], CY + ctrl[1])
    steps = 24
    for j in range(steps + 1):
        t = j / steps
        x, y = bez(p0, p1, p2, t)
        palm.set(x, y, "k")
        # leaflets hang under the rib, longest mid-frond
        if 0.15 < t < 0.95 and j % 2 == 0:
            ln = 1 + round(2.2 * math.sin(math.pi * t))
            for d in range(1, ln + 1):
                palm.set(x + (0.5 if end[0] > 0 else -0.5) * d * 0.6, y + d, "k")
palm.disc(CX, CY + 1, 1.7, "c")
palm.set(CX - 1, CY + 2, "k"); palm.set(CX + 1, CY + 2, "k")
add("palm", sprite_from(palm, {"k": "#1C1230", "n": "#2C1E46", "c": "#2A1A36"}))

# a striped beach umbrella planted in the sand, right
umb = G(64, 64)
UX, UTOP = 51, 44
for y in range(UTOP + 4, SHORE + 6):
    umb.set(UX, y, "p")
for dy in range(0, 5):
    half = [2, 5, 7, 8, 9][dy]
    for x in range(UX - half, UX + half + 1):
        seg = int((x - UX + 9) // 3.6)
        umb.set(x, UTOP + dy, "a" if seg % 2 == 0 else "b")
for x in range(UX - 9, UX + 10, 2):
    umb.set(x, UTOP + 5, "a" if ((x - UX + 9) // 3.6) % 2 == 0 else "b")
add("umbrella", sprite_from(umb, {"a": "#E86A5A", "b": "#F2E2C8", "p": "#5A3A40"}))

# a beach towel on the sand beside it
add("towel", sprite(37, SHORE + 6, ["tttttttttttt", "TTTTTTTTTTTT", "tttttttttttt"],
                    {"t": "#3F9AA8", "T": "#F2E2C8"}))

# foam: a steady line that laps up the wet sand and back, kept clear of the trunk and pole
KEEP_CLEAR = set()
for g in (palm, umb):
    for y in range(SHORE - 2, SHORE + 2):
        for x in range(64):
            if g.get(x, y) not in (".", None):
                KEEP_CLEAR |= {x - 1, x, x + 1}
def foam(f):
    g = G(64, 64)
    reach = 0.5 - 0.5 * math.cos(2 * math.pi * f / N)
    for x in range(64):
        if x in KEEP_CLEAR:
            continue
        if hash01(x, 11) < 0.9:
            g.set(x, SHORE - 1, "f" if hash01(x, 3) < 0.75 else "F")
        if hash01(x // 3, 5) < reach * 0.8:
            g.set(x, SHORE, "F")
    return g
ff = [foam(f) for f in range(N)]
fr = [["".join(g.c[y][0:64]) for y in range(SHORE - 1, SHORE + 1)] for g in ff]
add("foam", sprite(0, SHORE - 1, fr[0], {"f": "#E8D8E8", "F": "#A898C8"}, poses=fr[1:]))

# the first stars, high in the corners
add("stars-left", {"type": "effect", "effect": "stars", "x": 1, "y": 1, "w": 11, "h": 15, "count": 3, "seed": 12,
                   "colors": ["#FFF0E0"], "intensity": 0.75})
add("stars-right", {"type": "effect", "effect": "stars", "x": 52, "y": 1, "w": 11, "h": 15, "count": 3, "seed": 6,
                    "colors": ["#FFF0E0"], "intensity": 0.75})

# two distant gulls
add("gulls", sprite(47, 27, ["k.k...", ".k....", "....k.k", ".....k."], {"k": "#2A1A40"}))

scene = {
    "schema": "pixoo-scene/v1", "name": "summer",
    "background": "#17143C",
    "frames": N, "speed_ms": 110,
    "layers": [l for _, l in L],
    "device_text": clock_text("#FFF1DC", "#F7A96A"),
}
write("summer", scene, {"labels": [k for k, _ in L], "glow": ["sun-glow"],
                        "allow": [["shimmer", "sea"], ["shimmer", "sun"], ["foam", "sea"], ["foam", "sand"],
                                  ["foam", "sand-tex"]]})
