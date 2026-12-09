import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mountains_kit import (Builder, Canvas, layer, frames_of, composite, reflection, assert_calm, mix, mul,
                           noise, smooth, stack, flap, TAU, FRAMES)

b = Builder('mount-fuji')
SKY = ("#1C2050", "#F6A27A")
BG = {"gradient": list(SKY)}
SHORE = 45          # first row of the lake


# Stars and a thin crescent moon in the darkening corners.
stars = Canvas()
for x, y, c in [(4, 3, "#E8E4FF"), (10, 9, "#B8B4E0"), (57, 4, "#D8D4F8"), (62, 11, "#A8A4D4"), (54, 15, "#C8C0E8"),
                (2, 14, "#A8A4D4")]:
    stars.set(x, y, c)
b.add(layer(stars), 'deco')
moon = Canvas()
moon.ellipse(7, 6, 2.6, 2.6, "#FFF0D0")
for p in [p for p in list(moon.px) if ((p[0] - 8.6) ** 2 + (p[1] - 5.0) ** 2) <= 2.3 ** 2]:
    moon.px.pop(p)
b.add(layer(moon), 'deco')

# Art version: a few more stars across the upper sky.
art_stars = Canvas()
for x, y, c in [(20, 4, "#D8D4F8"), (31, 2, "#E8E4FF"), (40, 6, "#B8B4E0"), (47, 3, "#C8C0E8"), (25, 10, "#A8A4D4")]:
    art_stars.set(x, y, c)
b.art(layer(art_stars), 'deco')


def fuji(c, summit, half_top, base, k=0):
    """Fuji's concave cone: a short crater rim, slopes steep at the top and easing out to the shore."""
    FU = {"L": "#6E5E8E", "l": "#5C5080", "D": "#463E6E", "d": "#3A3460",
          "W": "#FFE6EC", "S": "#F2D0DA", "s": "#ACA6CE", "t": "#C6BEDC"}
    height = base - summit
    span = 30.0
    tops = {}
    for x in range(64):
        dd = max(0.0, abs(x - 32) - half_top)
        y = summit + height * (1 - math.exp(-dd / 9.5)) / (1 - math.exp(-span / 9.5))
        if abs(x - 32) <= half_top and abs(x - 31) <= 1:
            y += 1                                   # the crater's notch
        tops[x] = int(round(y))
    for x, top in tops.items():
        lit = x >= 32
        run = max(0.0, smooth(x, k + 9, 1.4) - 0.45) * 2 * (height * 0.45)   # snow streaks down the gullies
        line = summit + height * 0.28 + 1.5 * (smooth(x, k + 3, 2.5) - 0.5) * 2
        for y in range(top, base + 1):
            d = y - top
            snowy = y < line or y < line + run * (1 - abs(x - 32) / 34)
            if snowy:
                col = ("W" if d == 0 else "S") if lit else ("t" if d == 0 else "s")
            else:
                col = "L" if lit else "D"
                if noise(x, y // 2, k + 4) < 0.08:
                    col = "l" if lit else "d"
            if y > base - 3:
                col = "l" if lit else "d"
            c.set(x, y, FU[col])
    return tops


face_fuji = Canvas()
fuji(face_fuji, 26, 3, SHORE - 1, k=2)
assert_calm(face_fuji)
art_fuji = Canvas()
fuji(art_fuji, 13, 3, SHORE - 1, k=2)
b.add(layer(face_fuji), 'bg', only='face')
b.art(layer(art_fuji), 'bg')

# Dark wooded foothills along the far shore.
hills = Canvas()
for x in range(64):
    top = int(round(41.5 - 1.6 * math.sin(x / 6.5 + 0.4) - 1.0 * math.sin(x / 2.7) - max(0, 10 - x) * 0.25))
    for y in range(top, SHORE):
        hills.set(x, y, "#2A2648" if y > top else "#3A3458")
    if noise(x, 1, 3) < 0.35:
        hills.set(x, top - 1, "#2A2648")
b.add(layer(hills), 'bg')

# The pagoda on the shore at the left, five roofs with upturned eaves.
PG = {"k": "#1A1630", "r": "#241E3C", "e": "#6A5478", "w": "#FFB468", "s": "#2E2848"}
pag = Canvas()
PX, PB = 6, SHORE - 1          # centre column, ground row
pag.hline(PX - 3, PX + 3, PB, PG["k"])           # stone platform
y = PB - 1
for tier, (bw, rw) in enumerate([(2, 5), (2, 5), (1, 4), (1, 4), (1, 3)]):
    for yy in (y, y - 1):                         # the walls of this storey
        pag.hline(PX - bw, PX + bw, yy, PG["k"])
    if tier < 3:
        pag.set(PX, y, PG["w"])                   # a lamp-lit door or window
    y -= 2
    pag.hline(PX - rw + 1, PX + rw - 1, y, PG["r"])   # the eave
    pag.set(PX - rw, y - 1, PG["e"])                  # its tips turn up and catch the glow
    pag.set(PX + rw, y - 1, PG["e"])
    pag.hline(PX - rw + 2, PX + rw - 2, y - 1, PG["r"])
    y -= 2
for yy in range(y - 3, y + 2):                    # the spire and its rings
    pag.set(PX, yy, PG["s"])
pag.set(PX - 1, y - 1, PG["s"])
pag.set(PX + 1, y - 1, PG["s"])
# trees beside it
for (tx, ty, r) in [(13, SHORE - 3, 2.2), (1, SHORE - 2, 1.8), (16, SHORE - 2, 1.6)]:
    pag.ellipse(tx, ty, r, r * 0.9, "#1E1A34")
b.add(layer(pag), 'deco')

# The lake mirrors it all; faint warm ripples drift across.
WATER = "#3A3A6E"
STREAKS = [(48, 22, 7, 2, "#F2B4A0"), (52, 36, 6, -2, "#E6A0A0"), (56, 14, 5, 1.5, "#D89CB0"),
           (60, 44, 6, -1.5, "#E6A8B0"), (50, 54, 4, 1.5, "#F2B4A0")]


def lake_for(version):
    above = composite(BG, stack(b, version))[0]
    fr = [reflection(above, SHORE, 63, WATER, k, tint=0.3, dim=0.86, amp=0.6, streaks=STREAKS) for k in range(FRAMES)]
    for c in fr:
        for x in range(64):
            c.set(x, SHORE, mix(c.get(x, SHORE), "#F4C0A8", 0.35))
    return layer(fr)


b.add(lake_for('face'), 'bg', only='face')
b.art(lake_for('art'), 'bg')

# A small rowboat with a rower, bobbing on the swell.
BOAT = {"h": "#4A2E2A", "H": "#7A4A3A", "r": "#A8684A", "p": "#1E1828", "o": "#8A6A5A", "w": "#E8B8B0"}
BX, BY = 41, 51


def boat(c, k, u):
    bob = 1 if 4 <= k <= 11 else 0
    tilt = 1 if k in (4, 5, 12, 13) else 0
    y = BY + bob
    c.blit(["....p....",
            "...ppp...",
            "o..ppp..o",
            ".o.ppp.o.",
            "rrrrrrrrr",
            ".HHhhhhH.",
            "..hhhhh.."], BX, y, BOAT)
    if tilt:       # the stern dips a touch as the swell passes
        c.set(BX + 8, y + 4, BOAT["H"])
    for x in range(BX - 1 - tilt, BX + 11 + tilt):
        if not (BX + 1 <= x <= BX + 7):
            c.set(x, y + 7, BOAT["w"])


b.add(layer(frames_of(boat)), 'anim')


# Art version: three cranes flying home across the dusk sky.
def cranes(c, k, u):
    flap(c, 43, 9, k, 0, "#2A2240")
    flap(c, 48, 7, k, 3, "#2A2240")
    flap(c, 51, 11, k, 5, "#2A2240")


b.art(layer(frames_of(cranes)), 'anim')

b.finish(BG, ("#FFF4EC", "#FFC6B8"),
         {"title": "Mount Fuji", "category": "nature",
          "description": "Mount Fuji glows at dusk above a calm lake, with a pagoda on the shore and a little rowboat bobbing. #fuji #japan #pixelart"},
         speed_ms=180)
