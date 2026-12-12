"""Shared pieces for the landscape faces: layout, noise, palettes, and the
recurring scenery (ridges, water, surf, trees, birds), drawn on lib.Grid.

Layout every face keeps (the panel draws the time and date):
- clock: font 22 at y 6, centred across 64; date: font 18 at y 18.
- the calm zone x 12..52, y 4..24 holds nothing but sky.
- scenery starts at y 26 or below there; corners (x < 12 or x > 52) may
  carry a sun, moon, stars or a distant bird above that.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.append(os.path.dirname(HERE))
from lib import Grid, sprite, anim_sprite, write, verify, run_check, previews  # noqa: E402,F401
from paths import DESIGNS, SCRATCH, scratch_dir  # noqa: E402,F401

FRAMES = 16


def noise(x, y, k=0):
    v = math.sin(x * 12.9898 + y * 78.233 + k * 37.719) * 43758.5453
    return v - math.floor(v)


def smooth(x, k=0, scale=8.0):
    """1-D value noise in 0..1, smooth along x."""
    x0 = math.floor(x / scale)
    t = x / scale - x0
    t = t * t * (3 - 2 * t)
    a, b = noise(x0, 0, k), noise(x0 + 1, 0, k)
    return a + (b - a) * t


def ridge(g, y_base, amp, k, ch, scale=10.0, octaves=2, y_end=64, x0=0, x1=63):
    """Fill from a noisy skyline down to y_end; returns the skyline heights."""
    tops = {}
    for x in range(x0, x1 + 1):
        h = 0.0
        a = 1.0
        s = scale
        for o in range(octaves):
            h += a * (smooth(x, k + o * 7, s) - 0.5)
            a *= 0.5
            s /= 2.3
        top = int(round(y_base - amp * h * 2))
        tops[x] = top
        for y in range(top, y_end):
            g.set(x, y, ch)
    return tops


def shade_by_height(g, tops, chars, y_end):
    """Recolour a filled ridge in bands from its skyline down."""
    for x, top in tops.items():
        for y in range(top, y_end):
            if g.get(x, y) == '.':
                continue
            i = min(len(chars) - 1, (y - top) * len(chars) // max(1, y_end - top))
            g.set(x, y, chars[i])


def scene(name, background, layers, text_colors, frames=FRAMES, speed_ms=150):
    clock, date = text_colors
    return {
        "schema": "pixoo-scene/v1",
        "name": name,
        "background": background,
        "frames": frames,
        "speed_ms": speed_ms,
        "layers": layers,
        "device_text": [
            {"kind": "clock", "x": 0, "y": 6, "w": 64, "font": 22, "align": "center", "color": clock},
            {"kind": "month_day", "x": 0, "y": 18, "w": 64, "font": 18, "align": "center", "color": date},
        ],
    }


class Builder:
    """Collects layers with their verify roles, then writes and checks the face
    and its art version.

    The face (`<slug>/scene.json`) carries the panel-drawn clock and date and
    keeps the calm zone clear. The art version (`<slug>/art/scene.json`) is
    the same picture with no text, for the gallery: the layers added with
    `only='art'` fill the space the clock and date took (clouds, birds, a
    moon, stars, a balloon); layers with `only='face'` are left out of it.
    """

    def __init__(self, name):
        self.name = name
        self.items = []  # (layer, role, only)

    def add(self, layer, role, only=None):
        assert only in (None, 'face', 'art'), only
        self.items.append((layer, role, only))

    def art(self, layer, role):
        """A layer for the art version only."""
        self.add(layer, role, only='art')

    @property
    def layers(self):
        return [l for l, _, o in self.items if o != 'art']

    @property
    def roles(self):
        return [r for _, r, o in self.items if o != 'art']

    def finish(self, background, text_colors, meta, speed_ms=150, frames=FRAMES, art_background=None):
        sc = scene(self.name, background, self.layers, text_colors, frames, speed_ms)
        out = os.path.join(DESIGNS, self.name)
        path = os.path.join(out, 'scene.json')
        write(path, sc)
        with open(os.path.join(out, 'meta.json'), 'w') as f:
            json.dump(dict(meta, clock=text_colors[0], date=text_colors[1]), f, indent=1)
            f.write('\n')
        problems = verify(sc, self.roles)
        code, report = run_check(path)
        previews(path, out)
        print(f'{self.name}: {len(self.layers)} layers')
        print('verify:', problems or 'clean')
        print('check exit', code)
        print(report[-1200:])
        art = self.finish_art(background if art_background is None else art_background, meta, speed_ms, frames)
        if art:   # a finding on the art version counts as one on the design
            problems = list(problems) + [f'art: {p}' for p in art[1]]
            code = code or art[2]
        return path, problems, code

    def finish_art(self, background, meta, speed_ms=150, frames=FRAMES):
        """The art version: no panel text, no calm zone, the art-only layers in."""
        items = [(l, r) for l, r, o in self.items if o != 'face']
        if not any(o == 'art' for _, _, o in self.items):
            print('art: NO art-only layers yet; add some with b.art(layer, role)')
            return None
        sc = scene(self.name + '-art', background, [l for l, _ in items], ('#000000', '#000000'), frames, speed_ms)
        sc['device_text'] = []
        out = os.path.join(DESIGNS, self.name, 'art')
        path = os.path.join(out, 'scene.json')
        write(path, sc)
        with open(os.path.join(out, 'meta.json'), 'w') as f:
            json.dump(meta, f, indent=1)
            f.write('\n')
        problems = verify(sc, [r for _, r in items], calm=(0, 0, -1, -1))
        code, report = run_check(path)
        previews(path, out)
        print(f'art: {len(items)} layers')
        print('art verify:', problems or 'clean')
        print('art check exit', code)
        print(report[-600:])
        return path, problems, code


def frames_of(fn):
    """One Grid per frame, drawn by fn(grid, k, u) with u = k / FRAMES."""
    out = []
    for k in range(FRAMES):
        g = Grid()
        fn(g, k, k / FRAMES)
        out.append(g)
    return out


def palm(g, base_x, base_y, top_x, top_y, sway, fronds, trunk='t', trunk_hi='T', leaf='l', leaf_hi='L', leaf_dk='d',
         nut='n'):
    """A curved palm trunk from (base) to (top), its crown of fronds swayed by `sway` px."""
    n = max(abs(top_y - base_y), 1)
    for i in range(n + 1):
        t = i / n
        x = base_x + (top_x - base_x) * (t ** 1.6) + sway * 0.25 * t * t
        y = base_y - (base_y - top_y) * t
        xi, yi = int(round(x)), int(round(y))
        g.set(xi, yi, trunk)
        g.set(xi + 1, yi, trunk_hi if i % 3 else trunk)
    cx, cy = top_x + sway * 0.25, top_y
    for ang, length, droop in fronds:
        a = math.radians(ang) + sway * 0.04
        for s in range(1, length + 1):
            f = s / length
            x = cx + math.cos(a) * s
            y = cy - math.sin(a) * s + droop * f * f * length * 0.5
            xi, yi = int(round(x)), int(round(y))
            g.set(xi, yi, leaf_hi if f < 0.35 else leaf)
            # leaflets hang below the rib
            if 0.2 < f < 0.95:
                g.set(xi, yi + 1, leaf_dk if s % 2 else leaf)
    g.set(int(round(cx)), cy + 1, nut)
    g.set(int(round(cx)) + 1, cy + 1, nut)
    g.set(int(round(cx)), cy, leaf_dk)


def bird(g, x, y, up, ch='b'):
    """A distant bird, wings up or down."""
    if up:
        g.blit([f"{ch}.{ch}", f".{ch}."], x - 1, y)
    else:
        g.blit([f".{ch}.", f"{ch}.{ch}"], x - 1, y)
