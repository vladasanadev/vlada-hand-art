"""ink.py - crayon, marker and pen on paper, drawn on a skia canvas, for stop-motion stories.

Every scene is a function drawn again for each held step (10 a second), so things can move: strokes draw on,
fills wipe in, characters squash, bend, blink. Line wobble is fixed per stroke (no boiling, no shake)."""
import math
import sys
from pathlib import Path

import numpy as np
import skia

import pen

THEMES = {
    "riso": dict(paper=(247, 243, 234), main=(214, 30, 48), pink=(255, 96, 160), blue=(38, 104, 196),
                 mint=(0, 158, 132), violet=(122, 88, 182), yellow=(255, 208, 74), orange=(255, 138, 84), soil=(158, 30, 58),
                 red=(214, 30, 48), dark=(74, 12, 44), white=(247, 243, 234), sky=(120, 180, 240),
                 green=(40, 140, 96), rose=(255, 176, 200), ground=(112, 14, 36), steel=(150, 168, 196),
                 skin=(255, 196, 160), gold=(222, 160, 40)),
    "velvet": dict(paper=(100, 13, 30), main=(255, 246, 238), pink=(255, 110, 190), blue=(120, 150, 255),
                   mint=(120, 245, 200), violet=(196, 150, 255), yellow=(255, 200, 84), orange=(255, 150, 100), soil=(126, 26, 48),
                   red=(255, 96, 150), dark=(52, 3, 14), white=(255, 250, 244), sky=(90, 230, 255),
                   green=(150, 240, 130), rose=(255, 170, 205), ground=(70, 6, 18), steel=(190, 200, 230),
                   skin=(255, 200, 170), gold=(255, 200, 84)),
}
# "edge": the two pens that draw the horizon. Add a look of your own: ink.THEMES["mine"] = dict(ink.THEMES["riso"], ground=(20, 90, 60), ...)
THEMES["riso"]["edge"] = THEMES["velvet"]["edge"] = ("main", "pink")
THEMES["sea"] = dict(THEMES["riso"], ground=(16, 40, 96), soil=(40, 76, 150), edge=("blue", "sky"))      # riso paper on a deep blue ground
THEMES["deep"] = dict(THEMES["velvet"], paper=(12, 34, 88), ground=(8, 22, 62), soil=(34, 66, 138), dark=(5, 14, 44),
                      main=(240, 248, 255), blue=(110, 170, 255), gold=(255, 206, 110), edge=("sky", "mint"))      # crayons on dark blue paper
_rng = np.random.default_rng(11)


def _smooth_noise(n=8192, k=14):
    x = _rng.normal(0, 1, n)
    f = np.fft.rfft(x)
    fr = np.arange(len(f))
    f *= np.exp(-(fr / (n / k / 2)) ** 2)
    y = np.fft.irfft(f, n)
    return y / y.std()


NOISE = _smooth_noise()
_tf = {}


def face(*families):
    """The first of these fonts that is installed, in bold (only the subtitles use a font; the drawing never does)."""
    if families not in _tf:
        mgr = skia.FontMgr()
        have = {mgr.getFamilyName(k) for k in range(mgr.countFamilies())}
        fam = next((f for f in families if f in have), families[-1])
        _tf[families] = skia.Typeface(fam, skia.FontStyle.Bold())
    return _tf[families]


def resample(P, step=5.0):
    seg = np.hypot(*np.diff(P, axis=0).T)
    cum = np.concatenate([[0], np.cumsum(seg)])
    L = cum[-1]
    if L < 1e-6:
        return P[:1].repeat(2, 0), 0.0
    n = max(2, int(L / step) + 1)
    s = np.linspace(0, L, n)
    return np.stack([np.interp(s, cum, P[:, 0]), np.interp(s, cum, P[:, 1])], 1), L


def catmull(P, closed=False, n=12):
    P = np.asarray(P, float)
    if closed:
        Q = np.vstack([P[-1], P, P[0], P[1]])
    else:
        Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        out.append(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (-a + 3 * b - 3 * c + d) * t ** 3))
    out = np.vstack(out)
    return np.vstack([out, out[0] if closed else P[-1]])


def ell(cx, cy, rx, ry=None, a0=0, a1=360, n=40):
    ry = rx if ry is None else ry
    a = np.radians(np.linspace(a0, a1, n))
    return np.stack([cx + rx * np.cos(a), cy + ry * np.sin(a)], 1)


def rrect(x0, y0, x1, y1, r=0):
    if r <= 0:
        return np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], float)
    q = []
    for cx, cy, a in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        q.append(ell(cx, cy, r, r, a, a + 90, 9))
    q = np.vstack(q)
    return np.vstack([q, q[0]])


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def ease(p):
    p = clamp(p)
    return p * p * (3 - 2 * p)


_cells, _field = {}, {}


def _hatch(n=512):
    """A seamless field of slanted crayon strokes, evened out to 0..1 (so "below d" covers exactly d of the paper)."""
    if n not in _field:
        r = np.random.default_rng(3)
        fy, fx = np.meshgrid(np.fft.fftfreq(n), np.fft.fftfreq(n), indexing="ij")
        a = math.radians(-38)
        u, v = fx * math.cos(a) + fy * math.sin(a), -fx * math.sin(a) + fy * math.cos(a)

        def noise(along, across, lo=0.0):
            f = np.fft.fft2(r.normal(0, 1, (n, n)))
            k = np.exp(-(u * along) ** 2 - (v * across) ** 2) * (1 - np.exp(-(np.hypot(u, v) / max(lo, 1e-9)) ** 2) if lo else 1)
            y = np.fft.ifft2(f * k).real
            return y / y.std()
        z = noise(150, 9, 0.035) + 0.28 * noise(3, 3)
        rank = np.empty(n * n)
        rank[np.argsort(z, axis=None)] = np.linspace(0, 1, n * n)
        _field[n] = rank.reshape(n, n)
    return _field[n]


def _cell(col, d):
    """Crayon at coverage d; at 1.0 a felt-tip fill, solid with faint streaks."""
    key = (col, round(d, 2))
    if key not in _cells:
        z = _hatch()
        a = np.clip((d - z) * 7 + 0.5, 0, 1) if d < 1 else 0.88 + 0.12 * np.clip((z - 0.08) * 6, 0, 1)
        px = np.empty(z.shape + (4,), np.uint8)
        px[..., :3] = np.array(col)[None, None]
        px[..., 3] = (a * 255).astype(np.uint8)
        _cells[key] = skia.Image.fromarray(px, colorType=skia.kRGBA_8888_ColorType)
    return _cells[key]


class Ink:
    slow = 0.9
    person = False                                     # is there a real person in front of this sheet? (set by film.py)

    def page(self):                                    # in room(S): hangs the page on the wall (set by film.py)
        pass

    def __init__(self, W, H, theme="riso", t=0.0, seed=1):
        self.W, self.H, self.t, self.theme = W, H, t, theme
        self.th = THEMES[theme]
        self.light = sum(self.th["paper"]) > 380           # light paper or dark paper
        self.surf = skia.Surface(W, H)
        self.c = self.surf.getCanvas()
        self.c.clear(self.rgb("paper"))
        self.cam = skia.Matrix()
        self.n, self._g, self.warp, self.k = seed * 1000, None, None, 1.0
        self.seed, self._cnt, self.msk = seed, {}, None

    def _id(self):
        """A stable identity for the stroke being drawn (the lines of code that ask for it), so its wobble never
        changes when something else appears."""
        f, h = sys._getframe(2), self.seed
        while f is not None and f.f_code.co_name not in ("sheet", "<module>"):
            if f.f_code.co_filename != __file__:
                h = (h * 1000003 + f.f_lineno) & 0x7FFFFFFF
            f = f.f_back
        c = self._cnt[h] = self._cnt.get(h, 0) + 1
        self.n = (h * 31 + c * 7919) % 1000003

    # ---- colour
    def rgb(self, name, a=1.0):
        c = self.th.get(name, name) if isinstance(name, str) else name
        return skia.Color(int(c[0]), int(c[1]), int(c[2]), int(255 * a))

    def camera(self, cx=None, cy=None, zoom=1.0, rot=0.0):
        cx, cy = self.W / 2 if cx is None else cx, self.H / 2 if cy is None else cy
        self.c.translate(self.W / 2, self.H / 2)
        self.c.scale(zoom, zoom)
        self.c.rotate(rot)
        self.c.translate(-cx, -cy)
        self.cam = self.c.getTotalMatrix()

    # ---- timing
    def draw(self, t0, dur, fn):
        """Draw fn's strokes on, in order, between t0 and t0 + dur."""
        p = (self.t - t0) / max(dur, 1e-6)
        if p <= 0:
            return False
        if p >= 1 or self._g is not None:
            fn()
            return True
        n0 = dict(self._cnt)
        self._g = dict(dry=True, total=0.0, acc=0.0, pos=0.0)
        fn()
        tot = self._g["total"]
        self._cnt = n0
        self._g = dict(dry=False, total=tot, acc=0.0, pos=p * tot)
        fn()
        self._g = None
        return True

    def _op(self, w):
        g = self._g
        if g is None:
            return 1.0
        if g["dry"]:
            g["total"] += w
            return None
        a = g["acc"]
        g["acc"] += w
        p = (g["pos"] - a) / max(w, 1e-6)
        return None if p <= 0 else min(1.0, p)

    def pop(self, t0, dur=0.28):
        """1 from t0 on: things are put down on the paper, they never grow or bounce."""
        return 1.0 if self.t >= t0 - 1e-6 else 0.0

    def at(self, x, y, s=1.0, rot=0.0, sy=None):
        return _At(self, x, y, s, rot, sy)

    # ---- pens
    def _paint(self, col, a=1.0, w=None):
        p = skia.Paint(AntiAlias=True, Color=self.rgb(col, a))
        if w is not None:
            p.setStyle(skia.Paint.kStroke_Style)
            p.setStrokeWidth(w)
            p.setStrokeCap(skia.Paint.kRound_Cap)
            p.setStrokeJoin(skia.Paint.kRound_Join)
        return p

    def _wob(self, P, amp, L):
        self._id()
        d = np.gradient(P, axis=0)
        nrm = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(1e-6, np.hypot(*d.T))[:, None]
        s = np.linspace(0, L, len(P))
        off = NOISE[(self.n * 331 + (s * self.slow).astype(int)) % len(NOISE)]
        fade = np.minimum(1, np.minimum(s, L - s) / 14 + 0.25)
        return P + nrm * (off * amp * fade)[:, None]

    def line(self, pts, col="main", w=7, curve=False, closed=False, amp=1.2, taper=0.45, flat=False):
        P = np.asarray(pts, float)
        P = catmull(P, closed) if curve else (np.vstack([P, P[0]]) if closed else P)
        P, L = resample(P)
        P = self._wob(P, amp, L)
        if self.warp is not None:
            P = self.warp(P)
        p = self._op(L + 12)
        if p is None:
            return
        self._stroke(P, col, w, p, 0 if closed else taper, flat)

    def _stroke(self, P, col, w, p=1.0, taper=0.45, flat=False):
        n = max(2, int(math.ceil(len(P) * p)))
        N = len(P)
        u = np.arange(N) * 5.0
        ww = w * (1 + (0.13 if w < 20 else 0.055) * NOISE[(self.n * 577 + (u * (1.3 if w < 20 else 0.5)).astype(int)) % len(NOISE)])
        if taper and not flat:
            e = np.minimum(u, u[-1] - u) / max(1.0, 3.2 * w)
            ww = ww * np.minimum(1, (1 - taper) + e)
        c, pt = self.c, self._paint(col, 1.0, w)
        step = 3
        for i in range(0, n - 1, step):
            j = min(n - 1, i + step)
            path = skia.Path()
            path.moveTo(*P[i])
            for q in range(i + 1, j + 1):
                path.lineTo(*P[q])
            pt.setStrokeWidth(float(max(0.8, ww[i:j + 1].mean())))
            c.drawPath(path, pt)

    def _fill(self, path, fill, pf=1.0, off=(4, -3)):
        """fill: 'pink' (felt tip) | ('pink', .5) crayon, half the paper showing | a list of those, bottom first."""
        c = self.c
        lay = fill if isinstance(fill, list) else [fill]
        c.save()
        b = path.getBounds()
        if pf < 1:                                       # wipes in along a slant, like marker strokes
            a = math.radians(-24)
            d = skia.Path()
            x0, x1 = b.left() - b.height() * 0.5 - 10, b.right() + b.height() * 0.5 + 10
            xe = x0 + (x1 - x0) * pf
            k = math.tan(a) * b.height()
            d.moveTo(x0 - 20, b.top() - 12); d.lineTo(xe - k / 2, b.top() - 12)
            d.lineTo(xe + k / 2, b.bottom() + 12); d.lineTo(x0 - 20, b.bottom() + 12); d.close()
            c.clipPath(d, True)
        c.translate(*off)
        for f in lay:
            nm, dn = f if isinstance(f, tuple) and isinstance(f[1], float) else (f, 1.0)
            pt = self._paint(nm)
            if dn < 1 or nm not in ("white", "paper", "ground", "dark"):
                pt.setShader(self._crayon(nm, dn))
            c.drawPath(path, pt)
        c.restore()

    def _crayon(self, nm, dn):
        col = self.th.get(nm, nm) if isinstance(nm, str) else nm
        im = _cell(tuple(int(v) for v in col), dn)
        m = skia.Matrix()
        inv = skia.Matrix()
        tot = self.c.getTotalMatrix()
        if tot.invert(inv):                             # the crayon grain stays glued to the paper whatever the object does
            m = skia.Matrix.Concat(skia.Matrix.Concat(inv, self.cam), m)
        return im.makeShader(skia.TileMode.kRepeat, skia.TileMode.kRepeat,
                             skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear), m)

    def shape(self, pts, fill=None, line="main", w=7, curve=False, knock=True, amp=1.2, off=(4, -3)):
        """A closed outline: knocks out what is behind it, colour (misregistered a hair), then the line."""
        P = np.asarray(pts, float)
        P = catmull(P, True) if curve else (P if np.allclose(P[0], P[-1]) else np.vstack([P, P[0]]))
        P, L = resample(P)
        P = self._wob(P, amp, L)
        P[-1] = P[0]
        if self.warp is not None:
            P = self.warp(P)
        ar = abs(np.dot(P[:-1, 0], P[1:, 1]) - np.dot(P[1:, 0], P[:-1, 1])) / 2
        wt = (L + 12 if line else 0) + (1.1 * math.sqrt(ar) if fill else 0)
        p = self._op(wt)
        if p is None:
            return
        path = skia.Path()
        path.addPoly([skia.Point(*q) for q in P], True)
        if knock:
            self.c.drawPath(path, self._paint("paper"))
        pl, pf = (min(1, p / 0.6), clamp((p - 0.4) / 0.6)) if line and fill else (p, p)
        if fill and pf > 0:
            self._fill(path, fill, pf, off)
        if line:
            self._stroke(P, line, w, pl, 0)

    def circle(self, x, y, r, fill=None, line="main", w=7, ry=None, **k):
        self.shape(ell(x, y, r, ry, -100, 260, max(14, int(r / 3) + 14)), fill, line, w, **k)

    def rect(self, x0, y0, x1, y1, fill=None, line="main", w=7, r=0, **k):
        self.shape(rrect(x0, y0, x1, y1, r), fill, line, w, **k)

    def dot(self, x, y, r, col="main"):
        p = self._op(14)
        if p is None:
            return
        q = np.array([[x, y]], float)
        if self.warp is not None:
            q = self.warp(q)
        self.c.drawCircle(float(q[0, 0]), float(q[0, 1]), r, self._paint(col))

    # ---- handwriting: every letter is drawn with the pen (pen.py), no font
    CAP = 0.66                                         # cap height of a line of "size"

    def tw(self, s, size):
        """Width of a handwritten line."""
        return pen.width(s) * size * self.CAP

    def _letters(self, s, x, y, h, col, w, align="l", rot=0.0, jit=1.0, twice=False):
        self._id()
        r = np.random.default_rng(self.n * 7 + len(s))
        n0 = self.n
        self.slow = min(0.9, 60 / h)                                            # big letters: slow, relaxed wobble
        xx = -pen.width(s) * h * {"l": 0, "c": 0.5, "r": 1}[align]
        with self.at(x, y, 1.0, rot):
            for j, ch in enumerate(s):
                if ch == " ":
                    xx += pen.SPACE * h
                    continue
                gw, strokes = pen.glyph(ch)
                dy, k = r.normal(0, 0.020 * h * jit), 1 + r.normal(0, 0.022 * jit)
                an, sl = math.radians(r.normal(0, 1.7 * jit)), r.normal(0.03, 0.018 * jit)
                for kind, P in strokes:
                    P = np.array(P, float) * h * k
                    P = P + r.normal(0, 0.011 * h * jit, P.shape)               # nobody writes the same 2 twice
                    P = np.stack([P[:, 0] + sl * P[:, 1], -P[:, 1]], 1)
                    P = np.stack([P[:, 0] * math.cos(an) - P[:, 1] * math.sin(an), P[:, 0] * math.sin(an) + P[:, 1] * math.cos(an)], 1)
                    P = P + (xx, dy)
                    if kind == "d":
                        self.dot(P[0, 0], P[0, 1], w * 0.72, col)
                        continue
                    Q = catmull(P) if kind == "c" else P
                    for go in range(2 if twice else 1):                         # big letters are gone over twice
                        off = (r.normal(0, 0.10 * w), r.normal(0, 0.10 * w)) if go else (0, 0)
                        self.line(Q + off, col, w * (0.86 if twice else 1), amp=0.012 * h, taper=0.25)
                xx += (gw + pen.GAP) * h
        self.n, self.slow = n0, 0.9

    def text(self, s, x, y, size, col="main", align="l", rot=0.0, hl=None, jit=1.0):
        """A handwritten line. hl: marker colour swiped behind it."""
        W, h = self.tw(s, size), size * self.CAP
        if hl:
            with self.at(x, y, 1.0, rot):
                x0 = -W * {"l": 0, "c": 0.5, "r": 1}[align]
                self.marker(x0 - h * 0.28, -h * 1.22, x0 + W + h * 0.28, h * 0.30, hl)
        self._letters(s, x, y, h, col, max(3.4, h * 0.125), align, rot, jit)
        return W

    def big(self, s, x, y, size, fill="yellow", line="main", align="c", rot=0.0):
        """A title: thick marker letters, flat on the paper, over one swipe of a second colour."""
        W, h = self.tw(s, size), size * self.CAP
        if fill and fill != "white":
            with self.at(x, y, 1.0, rot):
                x0 = -W * {"l": 0, "c": 0.5, "r": 1}[align]
                self.marker(x0 - h * 0.18, -h * 0.80, x0 + W + h * 0.18, h * 0.02, fill if isinstance(fill, str) else fill[0], 0.60)
        self._letters(s, x, y, h, line, h * 0.135, align, rot, 1.0, True)
        return W

    def marker(self, x0, y0, x1, y1, col, dens=0.62, nib=None):
        """A highlighter scribble: back and forth with a wide felt tip, strokes darker where they overlap."""
        h = y1 - y0
        nib = nib or max(14, h * 0.40)
        p = self._op((x1 - x0) * 0.5)
        self._id()
        if p is None:
            return
        r = np.random.default_rng(self.n * 3)
        rows = max(2, int(round(h / (nib * 0.78))))
        ys = np.linspace(y0 + nib * 0.5, y1 - nib * 0.5, rows)
        pt = self._paint(col, 0.66, nib)
        for j, yy in enumerate(ys):
            q = clamp(p * rows - j)
            if q <= 0:
                continue
            a, b = x0 + r.normal(0, 7), x1 + r.normal(0, 10)
            if j % 2:
                a, b = b, a
            u = np.linspace(0, q, 16)
            t0, t1 = r.normal(3, 2), r.normal(-3, 2)
            path = skia.Path()
            path.moveTo(a, yy + t0)
            for v in u[1:]:
                path.lineTo(a + (b - a) * v, yy + t0 + (t1 - t0) * v + 2.2 * math.sin(v * 5 + j))
            self.c.drawPath(path, pt)

    # ---- small stuff
    def star(self, x, y, r, col="yellow", line="main", w=4, rot=0, dens=0.7):
        P = [(x + (r if k % 2 == 0 else r * 0.46) * math.cos(math.radians(-90 + k * 36 + rot)),
              y + (r if k % 2 == 0 else r * 0.46) * math.sin(math.radians(-90 + k * 36 + rot))) for k in range(10)]
        self.shape(P, (col, dens), line, w, amp=0.6)

    def twinkle(self, x, y, r, col="blue", w=4):
        P = []
        for k in range(8):
            rr = r if k % 2 == 0 else r * 0.2
            P.append((x + rr * math.cos(math.radians(k * 45 - 90)), y + rr * math.sin(math.radians(k * 45 - 90))))
        self.shape(P, (col, 0.55), col, w, amp=0.3)

    def heart(self, x, y, s, col="pink", line="main", w=4):
        t = np.linspace(0, 2 * math.pi, 40)
        P = np.stack([x + s * np.sin(t) ** 3, y - s / 16 * (13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))], 1)
        self.shape(P, (col, 0.75), line, w, amp=0.5)

    def note(self, x, y, s, col="blue", two=False):
        """music note"""
        self.shape(ell(x, y, 0.30 * s, 0.22 * s), col, col, 3, amp=0.3)
        self.line([(x + 0.27 * s, y), (x + 0.27 * s, y - s)], col, max(3, s * 0.075), amp=0.3, flat=True)
        if two:
            self.shape(ell(x + 0.75 * s, y - 0.1 * s, 0.30 * s, 0.22 * s), col, col, 3, amp=0.3)
            self.line([(x + 1.02 * s, y - 0.1 * s), (x + 1.02 * s, y - 1.1 * s)], col, max(3, s * 0.075), amp=0.3, flat=True)
            self.line([(x + 0.27 * s, y - s), (x + 1.02 * s, y - 1.1 * s)], col, max(5, s * 0.16), amp=0.3, flat=True)
        else:
            self.line([(x + 0.27 * s, y - s), (x + 0.45 * s, y - 0.72 * s), (x + 0.62 * s, y - 0.6 * s)], col, max(4, s * 0.1), curve=True, amp=0.3)

    def bolt(self, x, y, s, col="yellow", line="main", w=6, rot=0):
        with self.at(x, y, s, rot):
            self.shape([(14, -100), (-52, 14), (-8, 10), (-26, 100), (54, -26), (8, -20), (46, -100)], col, line, w / s)

    def rays(self, x, y, r0, r1, n=10, a0=0, a1=360, col="main", w=6):
        for k in range(n):
            a = math.radians(a0 + (a1 - a0) * k / (n if a1 - a0 == 360 else max(1, n - 1)))          # still: no flicker
            q = 1.0 if k % 2 == 0 else 0.7
            self.line([(x + r0 * math.cos(a), y + r0 * math.sin(a)), (x + (r0 + (r1 - r0) * q) * math.cos(a), y + (r0 + (r1 - r0) * q) * math.sin(a))], col, w)

    def arrow(self, p0, p1, col="main", w=7, bend=0.0, head=26):
        p0, p1 = np.array(p0, float), np.array(p1, float)
        d = p1 - p0
        L = np.hypot(*d)
        nrm = np.array([-d[1], d[0]]) / L
        m = (p0 + p1) / 2 + nrm * bend * L
        t = np.linspace(0, 1, 24)[:, None]
        B = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * m + t ** 2 * p1
        self.line(B, col, w)
        e = (p1 - m) / np.hypot(*(p1 - m))
        for s in (1, -1):
            a = math.radians(s * 32)
            v = np.array([e[0] * math.cos(a) - e[1] * math.sin(a), e[0] * math.sin(a) + e[1] * math.cos(a)])
            self.line([p1 - v * head, p1], col, w)

    def img(self, im, x, y, w, rot=0.0, shadow=0.3, alpha=1.0):
        """A real photo cut-out (skia image) centred at x, y, w wide."""
        p = self._op(60)
        if p is None:
            return
        k = w / im.width()
        c = self.c
        c.save()
        c.translate(x, y)
        c.rotate(rot)
        c.scale(k, k)
        so = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
        if shadow:
            sp = skia.Paint(ImageFilter=skia.ImageFilters.DropShadowOnly(8 / k, 12 / k, 10 / k, 10 / k, skia.Color(60, 8, 24, int(255 * shadow))))
            c.drawImage(im, -im.width() / 2, -im.height() / 2, so, sp)
        c.drawImage(im, -im.width() / 2, -im.height() / 2, so, skia.Paint(AntiAlias=True, Alphaf=alpha))
        self.real(lambda m, p: m.drawImage(im, -im.width() / 2, -im.height() / 2, so, p))
        c.restore()

    def art(self, im, x, y, w, rot=0.0):
        """Your own drawing (load("cat.png"), background already removed by scripts/cut_art.py), centred at x, y, w wide.
        Inside S.draw(...) it appears the way a marker fills paper: wiped on along a slant, in stop-motion steps."""
        k = w / im.width()
        h = im.height() * k
        p = self._op(1.6 * w)
        if p is None:
            return
        c = self.c
        with self.at(x, y, 1.0, rot):
            if p < 1:
                lean = 0.42 * h
                xe = -w / 2 - lean + (w + 2 * lean) * p
                d = skia.Path()
                d.addPoly([skia.Point(-w, -h / 2 - 9), skia.Point(xe + lean / 2, -h / 2 - 9), skia.Point(xe - lean / 2, h / 2 + 9), skia.Point(-w, h / 2 + 9)], True)
                c.clipPath(d, True)
            c.scale(k, k)
            c.drawImage(im, -im.width() / 2, -im.height() / 2, skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear), skia.Paint(AntiAlias=True))

    def real(self, draw):
        """draw(canvas, paint) paints a real photo; remembered, so the paper grain and ink specks stay off it."""
        if self.msk is None:
            self.msk = skia.Surface(self.W, self.H)
        m = self.msk.getCanvas()
        m.save()
        m.setMatrix(self.c.getTotalMatrix())
        draw(m, skia.Paint(AntiAlias=True))
        m.restore()

    # ---- the print
    def array(self):
        """RGB uint8 of the finished sheet: a soft glow on dark paper, then paper grain, mottling and ink specks."""
        a = self.surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3]
        P = np.array(self.th["paper"], np.float32)
        f = a.astype(np.float32)
        if not self.light:
            small = f[::4, ::4]
            b = np.clip(small - P - 30, 0, 255)
            im = skia.Image.fromarray(np.dstack([b.astype(np.uint8), np.full(b.shape[:2], 255, np.uint8)]), colorType=skia.kRGBA_8888_ColorType)
            s = skia.Surface(self.W, self.H)
            pt = skia.Paint(ImageFilter=skia.ImageFilters.Blur(5.0, 5.0))
            s2 = skia.Surface(im.width(), im.height())
            s2.getCanvas().drawImage(im, 0, 0, skia.SamplingOptions(), pt)
            s.getCanvas().drawImageRect(s2.makeImageSnapshot(), skia.Rect.MakeWH(self.W, self.H), skia.SamplingOptions(skia.FilterMode.kLinear))
            g = s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3].astype(np.float32)
            f = 255 - (255 - f) * (1 - np.clip(g * 0.28, 0, 255) / 255)
        tex, sp = paper_tex(self.W, self.H)
        if self.msk is not None:
            free = 1 - self.msk.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)[..., 3:].astype(np.float32) / 255
            tex, sp = 1 + (tex - 1) * free, sp * free
        f = f * tex
        f = f + (P * tex - f) * sp
        return np.clip(f, 0, 255).astype(np.uint8)


class _At:
    def __init__(self, S, x, y, s, rot, sy):
        self.S, self.a = S, (x, y, s, rot, sy)

    def __enter__(self):
        x, y, s, rot, sy = self.a
        self.S.c.save()
        self.S.c.translate(x, y)
        self.S.c.rotate(rot)
        s = max(s, 1e-3)
        self.S.c.scale(s, s if sy is None else max(sy, 1e-3))
        return self.S

    def __exit__(self, *e):
        self.S.c.restore()


_tex = {}


def paper_tex(W, H):
    """(multiply texture, speck mask) for a W x H sheet: grain, soft mottling, a light vignette, missed ink."""
    if (W, H) not in _tex:
        r = np.random.default_rng(5)
        g = r.normal(0, 0.016, (H, W))
        lo = r.normal(0, 1, (H // 40 + 3, W // 40 + 3)).astype(np.float32)
        yy, xx = np.linspace(0, lo.shape[0] - 2.001, H), np.linspace(0, lo.shape[1] - 2.001, W)
        yi, xi = yy.astype(int), xx.astype(int)
        fy, fx = (yy - yi)[:, None], (xx - xi)[None]
        m = (lo[yi][:, xi] * (1 - fy) * (1 - fx) + lo[yi + 1][:, xi] * fy * (1 - fx) + lo[yi][:, xi + 1] * (1 - fy) * fx + lo[yi + 1][:, xi + 1] * fy * fx)
        vy, vx = np.mgrid[0:H, 0:W].astype(np.float32)
        vig = 1 - 0.10 * (((vx / W - 0.5) * 1.4) ** 2 + ((vy / H - 0.5) * 1.1) ** 2) ** 1.1
        tex = ((1 + g + 0.012 * m) * vig).astype(np.float32)[..., None]
        s = r.random((H, W)).astype(np.float32)
        s = (s + np.roll(s, 1, 0) + np.roll(s, 1, 1)) / 3
        sp = np.clip((0.155 - s) * 9, 0, 0.75)[..., None]
        _tex[W, H] = tex, sp.astype(np.float32)
    return _tex[W, H]


_imgs = {}


def load(path):
    path = str(path)
    if path not in _imgs:
        _imgs[path] = skia.Image.open(path)
    return _imgs[path]
