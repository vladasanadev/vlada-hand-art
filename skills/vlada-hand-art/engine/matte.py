"""matte.py - small repairs to the live cut-out: a static chair, dark room left in the hair edges."""
import numpy as np


def box(a, r):
    """Box blur of a 2-D array, twice (smooth enough for a matte)."""
    for _ in range(2):
        for ax in (0, 1):
            b = np.pad(a, [(r + 1, r) if k == ax else (0, 0) for k in (0, 1)], mode="edge").cumsum(ax, dtype=np.float64)
            n = 2 * r + 1
            a = (np.take(b, np.arange(n, b.shape[ax]), ax) - np.take(b, np.arange(0, b.shape[ax] - n), ax)) / n
    return a.astype(np.float32)


def smooth(x, a, b):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def drop_plate(rgb, a, plate, y0):
    """Remove what never moves (the arm of a chair) from the matte, by comparing with a clean plate of it (an RGB crop of the
    left edge of the frame, starting at row y0, median of frames where nothing else is there)."""
    h, w = plate.shape[:2]
    f = rgb[y0:y0 + h, :w].astype(np.float32)
    f = np.dstack([box(f[..., c], 1) for c in range(3)])
    d = np.abs(f - plate).max(-1)
    keep = smooth(d, 14, 34)
    keep = smooth(box(keep.astype(np.float32), 3), 0.42, 0.80)
    keep[:, -20:] = np.maximum(keep[:, -20:], np.linspace(0, 1, 20)[None])
    a = a.copy()
    a[y0:y0 + h, :w] *= keep
    return a


def hair_edge(rgb, a, y1, q=3, lo=14, hi=40):
    """Near the outline of warm hair (red, brown, blond), let go of pixels that are the dark grey room behind it.
    y1 = the row where the hair stops; lo/hi = how warm (red minus blue) a pixel must be to count as hair."""
    r = rgb[:y1:q, ::q].astype(np.float32)
    s = a[:y1:q, ::q]
    warm = smooth(box(r[..., 0] - r[..., 2], 2), lo, hi)
    band = 1 - smooth(box(s, 14), 0.72, 0.97)
    k = 1 - band * (1 - warm)
    k = box(k, 1).repeat(q, 0).repeat(q, 1)[:y1, :a.shape[1]]
    fade = np.clip((y1 - np.arange(y1)) / 60, 0, 1)[:, None]
    a = a.copy()
    a[:y1] *= 1 - fade * (1 - k)
    return a
