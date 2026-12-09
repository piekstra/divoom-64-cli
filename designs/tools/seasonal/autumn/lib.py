"""Helpers for drawing pixoo-scene/v1 sprites from Python and verifying them."""
import io
import pathlib
import json
import math
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from paths import DESIGNS  # noqa: E402,F401

N = 64


class Grid:
    """A char grid; '.' is transparent."""

    def __init__(self, w=N, h=N):
        self.w, self.h = w, h
        self.g = [['.'] * w for _ in range(h)]

    def set(self, x, y, c):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            self.g[y][x] = c

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.g[y][x]
        return '.'

    def rect(self, x, y, w, h, c):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, c)

    def hline(self, x0, x1, y, c):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            self.set(x, y, c)

    def vline(self, x, y0, y1, c):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            self.set(x, y, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def ellipse(self, cx, cy, rx, ry, c, only=None):
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                    if only is None or only(x, y):
                        self.set(x, y, c)

    def blit(self, rows, x0, y0, transparent='.'):
        for ry, row in enumerate(rows):
            for rx, c in enumerate(row):
                if c != transparent and c != ' ':
                    self.set(x0 + rx, y0 + ry, c)

    def replace_where(self, pred, c):
        for y in range(self.h):
            for x in range(self.w):
                if self.g[y][x] != '.' and pred(x, y, self.g[y][x]):
                    self.g[y][x] = c

    def lit(self):
        return [(x, y) for y in range(self.h) for x in range(self.w) if self.g[y][x] != '.']

    def bbox(self):
        pts = self.lit()
        if not pts:
            return None
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)


def sprite(grid, legend, opacity=None):
    """A sprite layer cropped to what the grid lights."""
    b = grid.bbox()
    x0, y0, x1, y1 = b
    rows = [''.join(grid.g[y][x0:x1 + 1]) for y in range(y0, y1 + 1)]
    used = {c for r in rows for c in r if c != '.'}
    leg = {k: v for k, v in legend.items() if k in used}
    missing = used - set(leg)
    assert not missing, f"legend lacks {missing}"
    out = {"type": "sprite", "x": x0, "y": y0, "rows": rows, "legend": leg}
    if opacity is not None:
        out["opacity"] = opacity
    return out


def anim_sprite(frames, legend, opacity=None):
    """A sprite whose poses are the given grids, one per frame (rows = frame 0)."""
    boxes = [f.bbox() for f in frames if f.bbox()]
    x0 = min(b[0] for b in boxes)
    y0 = min(b[1] for b in boxes)
    x1 = max(b[2] for b in boxes)
    y1 = max(b[3] for b in boxes)
    drawings = [[''.join(f.g[y][x0:x1 + 1]) for y in range(y0, y1 + 1)] for f in frames]
    used = {c for d in drawings for r in d for c in r if c != '.'}
    leg = {k: v for k, v in legend.items() if k in used}
    assert not (used - set(leg)), f"legend lacks {used - set(leg)}"
    out = {"type": "sprite", "x": x0, "y": y0, "rows": drawings[0], "poses": drawings[1:], "legend": leg}
    if opacity is not None:
        out["opacity"] = opacity
    return out


def write(path, scene):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        json.dump(scene, f, indent=1)
        f.write('\n')


SENTINEL = (255, 0, 254)


def render_frames(scene):
    """Render a scene with pixoo preview at scale 1 and return frames as arrays."""
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, 's.json')
        out = os.path.join(d, 'o.gif')
        with open(src, 'w') as f:
            json.dump(scene, f)
        subprocess.run(['pixoo', '-q', 'preview', src, '-o', out, '--scale', '1'], check=True,
                       stdout=subprocess.DEVNULL)
        im = Image.open(io.BytesIO(pathlib.Path(out).read_bytes()))
        frames = []
        try:
            while True:
                frames.append(np.array(im.convert('RGB')))
                im.seek(im.tell() + 1)
        except EOFError:
            pass
        return frames


def layer_masks(scene, i):
    s = {"schema": "pixoo-scene/v1", "background": "#FF00FE",
         "frames": scene.get("frames", 16), "speed_ms": scene.get("speed_ms", 100),
         "layers": [scene["layers"][i]]}
    fr = render_frames(s)
    return [np.any(f != np.array(SENTINEL), axis=2) for f in fr]


def text_mask(scene):
    s = {"schema": "pixoo-scene/v1", "background": "#000000", "frames": 1,
         "layers": [], "device_text": [dict(d, color="#FFFFFF") for d in scene["device_text"]]}
    fr = render_frames(s)
    return np.any(fr[0] != 0, axis=2)


def dilate(m, r=1):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            sh = np.zeros_like(m)
            ys = slice(max(dy, 0), N + min(dy, 0))
            yd = slice(max(-dy, 0), N + min(-dy, 0))
            xs = slice(max(dx, 0), N + min(dx, 0))
            xd = slice(max(-dx, 0), N + min(-dx, 0))
            sh[ys, xs] = m[yd, xd]
            out |= sh
    return out


def verify(scene, roles, text_margin=2, calm=(12, 4, 52, 24)):
    """roles: one of bg|deco|anim|light per layer.

    - anim layers must keep >= 1 clear pixel (8-neighbour) from every deco
      layer and every other anim layer, in every frame;
    - nothing deco/anim within `text_margin` px of the panel text;
    - report deco/anim pixels inside the calm rectangle (x0,y0,x1,y1 inclusive).
    """
    assert len(roles) == len(scene["layers"]), (len(roles), len(scene["layers"]))
    masks = {}
    for i, r in enumerate(roles):
        if r in ('deco', 'anim'):
            masks[i] = layer_masks(scene, i)
    nf = max(len(m) for m in masks.values())
    tm = text_mask(scene)
    problems = []
    x0, y0, x1, y1 = calm
    for i, m in masks.items():
        for f in range(nf):
            mf = m[f % len(m)]
            if (mf & dilate(tm, text_margin)).any():
                ys, xs = np.nonzero(mf & dilate(tm, text_margin))
                problems.append(f"layer {i} within {text_margin}px of panel text at {list(zip(xs, ys))[:4]} frame {f}")
                break
        for f in range(nf):
            mf = m[f % len(m)]
            sub = mf[y0:y1 + 1, x0:x1 + 1]
            if sub.any():
                ys, xs = np.nonzero(sub)
                problems.append(f"layer {i} in calm zone at {[(x + x0, y + y0) for x, y in zip(xs, ys)][:4]} frame {f}")
                break
    for i, r in enumerate(roles):
        if r != 'anim':
            continue
        for f in range(nf):
            mi = dilate(masks[i][f % len(masks[i])], 1)
            for j, mj in masks.items():
                if j == i:
                    continue
                hit = mi & mj[f % len(mj)]
                if hit.any():
                    ys, xs = np.nonzero(hit)
                    problems.append(f"anim layer {i} touches layer {j} in frame {f} at {list(zip(xs.tolist(), ys.tolist()))[:3]}")
    return problems


def run_check(path):
    r = subprocess.run(['pixoo', 'check', path], capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def previews(path, outdir):
    for args, name in ((['--grid'], 'preview-grid.png'), ([], 'preview.png'), ([], 'preview.gif')):
        subprocess.run(['pixoo', '-q', 'preview', path, '-o', os.path.join(outdir, name)] + args,
                       check=True, stdout=subprocess.DEVNULL)
