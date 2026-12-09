"""Helpers for writing pixoo-scene/v1 JSON by hand-painting character grids."""
import json
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from paths import DESIGNS  # noqa: E402,F401


class Grid:
    """A W x H character grid; '.' is transparent."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.g = [['.'] * w for _ in range(h)]

    def put(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.g[y][x] = c

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.g[y][x]
        return '.'

    def rect(self, x0, y0, x1, y1, c):
        """Inclusive rectangle."""
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, c)

    def stamp(self, x0, y0, art, keep_dots=True):
        rows = art if isinstance(art, list) else [r for r in art.strip('\n').split('\n')]
        for dy, row in enumerate(rows):
            for dx, c in enumerate(row):
                if c not in '. ' or not keep_dots:
                    self.put(x0 + dx, y0 + dy, c)

    def rows(self):
        return [''.join(r) for r in self.g]

    def bbox(self):
        """Crop to the painted area: returns (x, y, rows)."""
        ys = [y for y in range(self.h) if any(c != '.' for c in self.g[y])]
        xs = [x for x in range(self.w) if any(self.g[y][x] != '.' for y in range(self.h))]
        if not ys:
            return 0, 0, ['.']
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        return x0, y0, [''.join(self.g[y][x0:x1 + 1]) for y in range(y0, y1 + 1)]


def art(s):
    return [r for r in s.strip('\n').split('\n')]


def sprite(x, y, rows, legend, poses=None, **kw):
    d = {"type": "sprite", "x": x, "y": y, "rows": rows, "legend": legend}
    if poses:
        d["poses"] = poses
    d.update(kw)
    return d


def grid_sprite(grid, legend, at=(0, 0), **kw):
    """A sprite from a full-panel grid, cropped to what is painted."""
    x, y, rows = grid.bbox()
    return sprite(at[0] + x, at[1] + y, rows, legend, **kw)


def anim_sprite(frames_grids, legend, **kw):
    """One sprite from a list of same-size full-panel grids, one per frame.
    Cropped to the union bbox of all frames."""
    xs, ys = [], []
    for g in frames_grids:
        for y in range(g.h):
            for x in range(g.w):
                if g.g[y][x] != '.':
                    xs.append(x)
                    ys.append(y)
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    crop = [[''.join(g.g[y][x0:x1 + 1]) for y in range(y0, y1 + 1)] for g in frames_grids]
    return sprite(x0, y0, crop[0], legend, poses=crop[1:] if len(crop) > 1 else None, **kw)


def star1(x, y, color, seed, intensity=1.0, speed=1):
    """A single twinkling pixel at exactly (x, y)."""
    return {"type": "effect", "effect": "stars", "x": x, "y": y, "w": 1, "h": 1,
            "count": 1, "colors": [color], "seed": seed, "intensity": intensity, "speed": speed}


def clock_text(clock_color, date_color):
    return [
        {"kind": "clock", "x": 0, "y": 6, "w": 64, "font": 22, "align": "center", "color": clock_color},
        {"kind": "month_day", "x": 0, "y": 18, "w": 64, "font": 18, "align": "center", "color": date_color},
    ]


def write(path, scene, meta=None, meta_path=None):
    """The scene, and the layer groups analyze.py reads (layout.json beside it unless meta_path)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        json.dump(scene, f, indent=1)
        f.write('\n')
    if meta is not None:
        with open(meta_path or os.path.join(os.path.dirname(path), 'layout.json'), 'w') as f:
            json.dump(meta, f, indent=1)


def particle_snow(n_frames, area, blocked, flakes, seed=5, chars="WSd"):
    """Hand-simulated snow as full-panel grids, one per frame.

    area: (x0, y0, x1, y1) inclusive box the flakes live in.
    blocked: set of (x, y) a flake may not sit on or next to (8-neighbour).
    Each flake falls 1 px a frame for the whole loop, fading in at the top of
    its path and out at the bottom, with a gentle one-pixel sway; a flake that
    would land on or next to something blocked is hidden that frame (it passes
    behind it)."""
    import math
    import random
    rnd = random.Random(seed)
    x0, y0, x1, y1 = area
    w = x1 - x0 + 1
    near = set()
    for (bx, by) in blocked:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                near.add((bx + dx, by + dy))
    grids = [Grid(64, 64) for _ in range(n_frames)]
    for k in range(flakes):
        fx = x0 + (k * w / flakes + rnd.random() * 2) % w
        top = rnd.randint(y0 - n_frames // 2, y1 - n_frames // 2)
        phase = rnd.randrange(n_frames)
        sway_phase = rnd.random()
        full = chars[0] if k % 3 == 0 else chars[1]
        for t in range(n_frames):
            s_ = (t + phase) % n_frames
            y = top + s_
            sway = round(0.9 * math.sin(2 * math.pi * (s_ / n_frames * 2 + sway_phase)))
            x = int(fx) + sway
            if not (x0 <= x <= x1 and y0 <= y <= y1) or (x, y) in near:
                continue
            if any(grids[t].get(x + dx, y + dy) != '.' for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                continue                     # never two flakes side by side
            c = chars[2] if s_ in (0, n_frames - 1) else full
            grids[t].put(x, y, c)
    return grids
