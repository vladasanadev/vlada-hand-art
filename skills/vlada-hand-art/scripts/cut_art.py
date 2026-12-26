#!/usr/bin/env python3
"""Your own drawing, out of its paper: a phone photo or a scan of something drawn on white paper -> a transparent PNG.

  python scripts/cut_art.py cat.jpg myvideo/art/cat.png             the drawing, white inside its outline
  python scripts/cut_art.py cat.jpg myvideo/art/cat.png --lines     only the ink, the paper gone everywhere

Soft shadows and a yellowish lamp on the paper are evened out first (a hard-edged shadow would count as ink, so step out
of the light). Then in scenes.py:
  CAT = load(HERE / "art/cat.png")
  S.draw(1.2, 0.6, lambda: S.art(CAT, 540, 700, 620))"""
import argparse
import sys
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "engine"))
from matte import box  # noqa: E402


def grow(m, r):
    """A True/False mask, r pixels fatter."""
    return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(2 * r + 1))) > 127


def paper_light(im, step=0.045):
    """The colour of the empty paper at every pixel: light and shadow, without the drawing. Paper is what can be reached
    from the edge of the picture by small steps in brightness; under the drawing it is filled in from around it."""
    k = max(1, round(max(im.size) / 420))
    small = im.resize((max(1, im.width // k), max(1, im.height // k)), Image.BOX).filter(ImageFilter.MedianFilter(3))
    a = np.asarray(small).astype(np.float32)
    h, w = a.shape[:2]
    lg = np.log(np.maximum(a, 4))
    seen = np.zeros((h, w), bool)
    q = deque([(y, x) for y in range(h) for x in (0, w - 1)] + [(y, x) for x in range(w) for y in (0, h - 1)])
    for y, x in q:
        seen[y, x] = True
    while q:
        y, x = q.pop()
        for v, u in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= v < h and 0 <= u < w and not seen[v, u] and np.abs(lg[v, u] - lg[y, x]).max() < step:
                seen[v, u] = True
                q.append((v, u))

    def fill(m):
        out, have = np.zeros_like(a), np.zeros((h, w), np.float32)
        for r in (2, 6, 18, 54, 160):                                          # near paper first, then from further away
            r = min(r, min(h, w) // 2 - 1)
            n = box(m.astype(np.float32), r)
            v = np.dstack([box(a[..., c] * m, r) for c in range(3)]) / np.maximum(n, 1e-6)[..., None]
            g = np.clip(n * 4, 0, 1) * (1 - have)
            out += v * g[..., None]
            have += g
        return out / np.maximum(have, 1e-6)[..., None]
    m = ~grow(~seen, 1)
    p = fill(m)
    p = fill(m | (((a / np.maximum(p, 1)).min(-1) > 0.90) & ((a / np.maximum(p, 1)).max(-1) < 1.12)))       # and the paper inside the shapes
    return np.dstack([np.asarray(Image.fromarray(p[..., c]).resize(im.size, Image.BICUBIC)) for c in range(3)])


def outside(ink, gap):
    """Paper reachable from the edge of the picture without crossing ink (gaps in the line up to 2 x gap px are closed)."""
    wall = grow(ink, gap)
    h, w = wall.shape
    seen = np.zeros_like(wall)
    q = deque([(y, x) for y in range(h) for x in (0, w - 1)] + [(y, x) for x in range(w) for y in (0, h - 1)])
    while q:
        y, x = q.pop()
        if 0 <= y < h and 0 <= x < w and not seen[y, x] and not wall[y, x]:
            seen[y, x] = True
            q.extend(((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)))
    return grow(seen, gap) & ~ink


def cut_art(src, dst, lines=False, size=1600, strength=1.0):
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    im.thumbnail((size, size), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    paper = paper_light(im)
    f = np.clip(a / np.maximum(paper, 1), 0, 1)                                # 1 = clean paper
    d = 1 - f.min(-1)                                                          # how much ink, whatever its colour
    al = np.clip((d - 0.10) / (0.30 / strength), 0, 1)
    ink = al > 0.35
    rgb = np.clip((f - (1 - al[..., None])) / np.maximum(al[..., None], 1e-3), 0, 1)      # the ink without the paper in it
    if not lines:
        q = max(1, max(im.size) // 700)
        small = np.asarray(Image.fromarray((ink * 255).astype(np.uint8)).resize((im.width // q, im.height // q), Image.BOX)) > 60
        out = Image.fromarray((outside(small, 3) * 255).astype(np.uint8)).resize(im.size, Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.2))
        body = np.maximum(al, 1 - np.asarray(out).astype(np.float32) / 255)
        rgb = np.where(body[..., None] > 1e-3, (rgb * al[..., None] + 1 * np.clip(body - al, 0, 1)[..., None]) / np.maximum(body, 1e-3)[..., None], 1)
        al = body
    o = Image.fromarray(np.dstack([rgb * 255, al * 255]).round().astype(np.uint8), "RGBA")
    box = Image.fromarray((al > 0.2).astype(np.uint8) * 255).filter(ImageFilter.MedianFilter(5)).getbbox()
    if not box:
        raise SystemExit("found no drawing: is the paper white and the ink darker than it?")
    o = o.crop((max(0, box[0] - 6), max(0, box[1] - 6), min(o.width, box[2] + 6), min(o.height, box[3] + 6)))
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    o.save(dst)
    return o


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("dst", help=".png")
    ap.add_argument("--lines", action="store_true", help="keep only the ink")
    ap.add_argument("--strength", type=float, default=1.0, help="2 for faint pencil, 0.7 for dirty paper")
    a = ap.parse_args()
    o = cut_art(a.src, a.dst, a.lines, strength=a.strength)
    print(f"{a.dst}: {o.width} x {o.height}")
