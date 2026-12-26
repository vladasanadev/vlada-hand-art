"""props.py - things to put in a scene: the ground, hands, clocks, bulbs, phones, laptops, a doodle engineer, real gadgets."""
import math

import numpy as np
import skia

from ink import NOISE, ell, rrect, catmull
from cast import blinks, eyes, limb, mouth


def ground(S, y=1330, seed=3, buried="rocks"):
    """The dark ground every full sheet stands on, with things buried in it: "rocks", "parts" or "sea". The yellow subtitles
    live here, so keep it free of drawings."""
    x = np.linspace(-30, S.W + 30, 90)
    top = y + 5 * NOISE[(seed * 700 + (x * 0.35).astype(int)) % len(NOISE)] + 9 * np.sin(x / 190 + seed)
    P = np.vstack([np.stack([x, top], 1), [(S.W + 40, S.H + 40), (-40, S.H + 40)]])
    S.shape(P, "ground", None, off=(0, 0), amp=0)
    c1, c2 = S.th["edge"]
    S.line(np.stack([x, top], 1), c1, 9, amp=0)
    S.line(np.stack([x, top + 24], 1)[4:40], c2, 5, amp=1)
    S.line(np.stack([x, top + 24], 1)[52:86], c2, 5, amp=1)
    r = np.random.default_rng(seed * 9)
    for _ in range(22):
        S.dot(r.uniform(20, S.W - 20), r.uniform(y + 60, S.H - 20), r.uniform(2.5, 5), "soil")
    if buried == "sea":
        spots = [(120, 1660), (330, 1800), (540, 1670), (750, 1810), (950, 1680)]
        for k, (cx, cy) in enumerate(spots):
            with S.at(cx, cy, 1.2, 16 * math.sin(k * 3 + seed)):
                _buried(S, ("shell", "fish", "anchor", "starfish", "fish")[(k + seed) % 5])
        return
    kinds = dict(rocks=("crystal", "gear", "bone", "crystal", "shell", "gear", "crystal"),
                 parts=("chip", "egg", "note", "chip", "claw", "egg", "note"))[buried]
    spots = [(110, 1640), (300, 1790), (500, 1660), (690, 1810), (870, 1650), (1010, 1800), (120, 1860)]
    for k, (cx, cy) in enumerate(spots):
        kind = kinds[(k + seed) % len(kinds)]
        with S.at(cx + 14 * math.sin(k * 9 + seed), cy, 1.15, 24 * math.sin(k * 3 + seed)):
            _buried(S, kind)


def _buried(S, kind, c="soil"):
    L = lambda P, w=8, **k: S.line(P, c, w, **k)
    if kind == "crystal":
        for dx, h, w in ((-34, 66, 17), (6, 100, 22), (44, 58, 16)):
            L([(dx - w, 40), (dx - w, 40 - h * 0.7), (dx, 40 - h), (dx + w, 40 - h * 0.7), (dx + w, 40)])
            L([(dx - w * 0.2, 36), (dx - w * 0.2, 40 - h * 0.66)], 5)
        L([(-62, 42), (70, 42)])
    elif kind == "gear":
        P = []
        for j in range(10):
            for q, rr in ((-9, 40), (-6, 56), (6, 56), (9, 40)):
                a = math.radians(36 * j + q)
                P.append((rr * math.cos(a), rr * math.sin(a)))
        L(P, closed=True)
        L(ell(0, 0, 16))
    elif kind == "bone":
        L([(-48, -8), (48, -8)]); L([(-48, 10), (48, 10)])
        for sg in (-1, 1):
            L(ell(sg * 58, -14, 15, 14, 0, 360, 14)); L(ell(sg * 58, 16, 15, 14, 0, 360, 14))
    elif kind == "shell":
        t = np.linspace(0.6, 6 * math.pi, 70)
        L(np.stack([3.0 * t * np.cos(t), 3.0 * t * np.sin(t)], 1))
    elif kind == "fish":
        L([(-52, 0), (-10, -30), (38, -6), (66, -30), (62, 28), (38, 4), (-10, 30)], curve=True, closed=True)
        L(ell(-26, -6, 4))
    elif kind == "anchor":
        L([(0, -34), (0, 50)]); L(ell(0, -48, 13)); L([(-26, -18), (26, -18)]); L([(-46, 12), (-34, 40), (0, 52), (34, 40), (46, 12)], curve=True)
    elif kind == "starfish":
        L([((54 if j % 2 == 0 else 24) * math.sin(math.radians(36 * j)), -(54 if j % 2 == 0 else 24) * math.cos(math.radians(36 * j))) for j in range(10)], closed=True)
    elif kind == "chip":
        L(rrect(-40, -40, 40, 40, 8))
        for j in range(4):
            for sg in (-1, 1):
                L([(sg * 42, -28 + 19 * j), (sg * 60, -28 + 19 * j)], 6)
        L(ell(-20, -20, 6))
    elif kind == "egg":
        L([(0, -58), (34, -20), (42, 18), (24, 48), (0, 56), (-24, 48), (-42, 18), (-34, -20)], curve=True, closed=True)
        L([(-38, 4), (-20, -10), (0, 6), (20, -10), (38, 4)], 6)
    elif kind == "note":
        L(ell(-24, 34, 18, 13)); L([(-6, 34), (-6, -44), (44, -54), (44, 24)]); L(ell(27, 24, 18, 13))
    elif kind == "claw":
        L([(-8, 50), (-46, 14), (-44, -40), (-18, -58), (-12, -24), (0, -8), (12, -26), (28, -54), (46, -20), (34, 20), (8, 50)], curve=True)


def sprinkle(S, pts, t0=0.0, seed=0):
    """Little stars, hearts and twinkles on the free paper. Easy to overdo: never on a photo, never in the first shot."""
    cols = ("yellow", "pink", "sky", "mint", "violet")
    for k, (x, y, r) in enumerate(pts):
        q = S.pop(t0 + 0.1 * k)
        if q <= 0:
            continue
        with S.at(x, y, q, 8 * math.sin(k * 5)):
            kind = (k + seed) % 4
            if kind == 0:
                S.star(0, 0, r, cols[k % 5])
            elif kind == 1:
                S.twinkle(0, 0, r * 1.1, ("blue", "mint", "violet")[k % 3])
            elif kind == 2:
                S.heart(0, 0, r * 0.85, "pink")
            else:
                th = np.linspace(0, 4 * math.pi, 40)
                S.line(np.stack([r * 0.8 * th / th[-1] * np.cos(th), r * 0.8 * th / th[-1] * np.sin(th)], 1), cols[(k + 1) % 5], 5)


def fork(S, x, y, s=1.0, amp=0.0, phase=0.0, fill=None, line="main", face=True, mood="happy", mouth_="smile", w=8, legs=False):
    """A tuning fork, (x, y) = bottom of the stem; about 520 tall. amp bends the tines apart (px)."""
    fill = fill or [("sky", 0.75), ("violet", 0.25)]
    a = amp * math.sin(phase)
    with S.at(x, y, s):
        def tine(sg):
            q = np.linspace(0, 1, 9)
            yy = -190 - 330 * q
            bend = sg * a * q ** 2
            o = np.stack([sg * 104 + bend, yy], 1)
            i = np.stack([sg * 48 + bend, yy], 1)
            return o, i
        lo, li = tine(-1)
        ro, ri = tine(1)
        top_l = [(li[-1, 0] - 28, li[-1, 1] - 14)]
        top_r = [(ri[-1, 0] + 28, ri[-1, 1] - 14)]
        cup_in = ell(0, -190, 48, 46, 180, 0, 10)
        P = np.vstack([[(-26, 0)], [(-26, -92)], ell(-10, -186, 94, 92, 110, 178, 6), lo, top_l, li[::-1],
                       cup_in[1:-1], ri, top_r, ro[::-1], ell(10, -186, 94, 92, 2, 70, 6), [(26, -92)], [(26, 0)], [(0, 10)]])
        S.shape(P, fill, line, w)
        S.line([(-84 + 0 * a, -230), (-86 + a * -0.5, -400)], "white", 8)
        if face:
            eyes(S, 0, -124, 50, 15, (0, 0), blinks(S.t), mood)
            mouth(S, 0, -88, 30, mouth_)


def zigs(S, x, y, r, n=3, side=1, col="blue", w=7, grow=16):
    for k in range(n):
        rr = r + k * grow * 1.9
        a = 34
        S.line(ell(x, y, rr, rr * 1.2, (-a if side > 0 else 180 - a), (a if side > 0 else 180 + a), 12), col, w)


def palm(S, x, y, d=1, s=1.0):
    """A big flat hand in a pink satin sleeve, pushing towards d (1 = right). (x, y) = the palm's face."""
    with S.at(x, y, s):
        S.shape([(-d * 150, -96), (-d * 470, -120), (-d * 470, 130), (-d * 150, 96)], ["pink", ("red", 0.55)], "main", 8)
        S.shape([(-d * 176, -108), (-d * 130, -104), (-d * 130, 104), (-d * 176, 108)], "white", "main", 7)
        S.shape([(-d * 134, -76), (-d * 60, -118), (-d * 14, -128), (0, -96), (0, 100), (-d * 20, 126), (-d * 62, 112), (-d * 134, 78)], "skin", "main", 8, curve=True)
        for k in range(3):
            yy = -56 + 52 * k
            S.line([(-d * 6, yy), (-d * 62, yy + 2)], "main", 5)
        S.shape([(-d * 118, -70), (-d * 84, -150), (-d * 40, -168), (-d * 30, -138), (-d * 66, -92)], "skin", "main", 7, curve=True)
        for k in range(4):
            S.shape(rrect(-d * 20 - 12, -86 + 52 * k, -d * 20 + 12, -62 + 52 * k, 8), ("red", 0.8), None, knock=False)


def finger(S, x, y, s=1.0, rot=0):
    """Pointing finger coming from the right; (x, y) = fingertip."""
    with S.at(x, y, s, rot):
        S.shape([(300, -90), (620, -120), (620, 170), (300, 150)], ["pink", ("red", 0.55)], "main", 8)
        S.shape([(276, -104), (320, -104), (320, 164), (276, 160)], "white", "main", 7)
        S.shape([(0, 0), (14, -26), (150, -40), (280, -72), (284, 130), (160, 128), (120, 100), (118, 34), (14, 26)], "skin", "main", 8, curve=False)
        S.line([(122, 34), (190, 30)], "main", 6)
        S.line([(130, 70), (190, 68)], "main", 6)
        S.shape(rrect(8, -20, 48, 12, 14), ("red", 0.9), "main", 4)


def bulb(S, x, y, s=1.0, on=False, t=None):
    t = S.t if t is None else t
    with S.at(x, y, s):
        if on:
            S.rays(0, -20, 126, 196, 12, col="orange", w=9)
        S.shape([(-34, 78), (-40, 44), (-84, -4), (-78, -76), (-30, -112), (30, -112), (78, -76), (84, -4), (40, 44), (34, 78)], ["yellow", ("white", 0.18)] if on else ("sky", 0.25), "main", 8, curve=True)
        S.line([(-18, 70), (-26, 0), (-8, 20), (8, -4), (22, 18), (18, 70)], "red" if on else "main", 6)
        for k in range(3):
            S.rect(-36 + 3 * k, 78 + 20 * k, 36 - 3 * k, 98 + 20 * k, ("steel", 0.8), "main", 6, r=6)
        if on:
            eyes(S, 0, -40, 48, 13, (0, 0), blinks(t, 1.7))
            mouth(S, 0, -8, 28, "smile")


def battery(S, x, y, s=1.0, rot=0):
    with S.at(x, y, s, rot):
        S.rect(-34, -158, 34, -130, ("steel", 0.9), "main", 7, r=6)
        S.rect(-74, -132, 74, 140, ["yellow"], "main", 8, r=14)
        S.shape([(-72, 40), (72, 40), (72, 138), (-72, 138)], ["dark"], "main", 7)
        S.line([(-20, -86), (20, -86)], "main", 10)
        S.line([(0, -106), (0, -66)], "main", 10)
        eyes(S, 0, -20, 56, 15, (1, 0), blinks(S.t, 2.0))
        mouth(S, 0, 14, 30, "smile")
        S.line([(-20, 90), (20, 90)], "white", 10)


def clock(S, x, y, r, sec, minute=50, hour=10, face=True, w=10, fill=None, mood="happy", mouth_="smile"):
    S.circle(x, y, r * 1.12, ["red" if S.light else "pink"], "main", w)
    S.circle(x, y, r, fill or "white", "main", w * 0.8)
    for k in range(60):
        a = math.radians(k * 6)
        big = k % 5 == 0
        if big or r > 200:
            r0 = r * (0.84 if big else 0.91)
            S.line([(x + r0 * math.sin(a), y - r0 * math.cos(a)), (x + r * 0.95 * math.sin(a), y - r * 0.95 * math.cos(a))], "dark" if S.light else "blue", w * (0.8 if big else 0.35), flat=True)
    if face:
        eyes(S, x, y - r * 0.24, r * 0.52, r * 0.13, (0.4 * math.sin(math.radians(sec * 6)), -0.4 * math.cos(math.radians(sec * 6))), blinks(S.t), mood)
        mouth(S, x, y + r * 0.34, r * 0.34, mouth_)
    for v, L, ww, col in ((hour * 30 + minute * 0.5, 0.42, 1.3, "blue"), (minute * 6, 0.62, 1.0, "blue"), (sec * 6, 0.80, 0.6, "red")):
        a = math.radians(v)
        S.line([(x - 0.12 * r * math.sin(a), y + 0.12 * r * math.cos(a)), (x + L * r * math.sin(a), y - L * r * math.cos(a))], col, w * ww, flat=True, amp=0.4)
    S.dot(x, y, w * 1.2, "red")


def watch(S, x, y, r, inside=None, strap="blue", L=2.0):
    """A wristwatch, straps cropped by the page; inside() draws in the dial."""
    st = [strap, ("violet", 0.35)]
    S.shape([(x - r * 0.62, y - r * 0.8), (x - r * 0.52, y - r * L), (x + r * 0.52, y - r * L), (x + r * 0.62, y - r * 0.8)], st, "main", 8)
    S.shape([(x - r * 0.62, y + r * 0.8), (x - r * 0.52, y + r * L), (x + r * 0.52, y + r * L), (x + r * 0.62, y + r * 0.8)], st, "main", 8)
    for k in range(3):
        S.circle(x, y + r * (1.32 + 0.24 * k), r * 0.06, "dark", None)
    for sg in (-1, 1):
        S.line([(x + sg * r * 0.42, y - r * 1.05), (x + sg * r * 0.36, y - r * (L - 0.05))], "white", 4)
        S.line([(x + sg * r * 0.42, y + r * 1.05), (x + sg * r * 0.36, y + r * (L - 0.05))], "white", 4)
    S.rect(x + r * 1.0, y - r * 0.16, x + r * 1.24, y + r * 0.16, "gold", "main", 7, r=8)
    S.circle(x, y, r * 1.1, ["yellow", ("orange", 0.45)], "main", 9)
    S.circle(x, y, r * 0.92, "white", "main", 7)
    for k in range(12):
        a = math.radians(30 * k)
        S.line([(x + r * 0.78 * math.sin(a), y - r * 0.78 * math.cos(a)), (x + r * 0.87 * math.sin(a), y - r * 0.87 * math.cos(a))], "main", 7, flat=True)
    if inside:
        inside()


def phone(S, x, y, s=1.0, screen=None, rot=0, fill="blue"):
    with S.at(x, y, s, rot):
        S.rect(-112, -220, 112, 220, [fill, ("violet", 0.3)], "main", 9, r=34)
        S.rect(-92, -198, 92, 198, "white", "main", 6, r=20)
        S.shape(rrect(-30, -190, 30, -172, 9), "dark", None)
        if screen:
            screen()


def laptop(S, x, y, s=1.0, screen=None):
    with S.at(x, y, s):
        S.rect(-210, -210, 210, 70, ["steel"], "main", 9, r=20)
        S.rect(-186, -188, 186, 48, "white", "main", 6, r=8)
        S.shape([(-210, 74), (210, 74), (268, 150), (-268, 150)], [("steel", 0.6)], "main", 9)
        for j in range(3):
            for k in range(11):
                xx = -190 + 36 * k - 6 * j + (j * 1.2) * (k - 5)
                S.rect(xx, 84 + 15 * j, xx + 24, 94 + 15 * j, "main", None, r=3)
        S.shape([(-268, 150), (268, 150), (262, 168), (-262, 168)], ["steel"], "main", 7)
        if screen:
            screen()


def girl(S, x, y, s=1.0, look=(0, 0), mouth_="smile", arm_r=None, arm_l=None, bunny=False, mood="happy", t=None,
         hair=("orange", ("red", 0.45)), jacket=("pink", ("red", 0.62)), glasses="red"):
    """A doodle engineer: red bun, red glasses, pink satin jacket; change the colours to make her someone else (glasses=None
    takes them off). (x, y) = waist; about 520 tall."""
    t = S.t if t is None else t
    hair, jacket, dk = list(hair), list(jacket), "main"
    with S.at(x, y, s):
        S.circle(4, -474, 62, hair, dk, 7)                                     # bun
        S.line(ell(4, -474, 34, 34, 200, 480, 16), dk, 5)
        S.line([(-52, -500), (-86, -530)], dk, 5)
        S.line([(56, -506), (92, -526)], dk, 5)
        S.shape([(-108, -300), (-116, -370), (-92, -432), (-40, -462), (40, -464), (94, -432), (116, -370), (108, -300), (60, -260), (-60, -260)], hair, dk, 7, curve=True)
        if bunny:
            for sg in (-1, 1):
                with S.at(sg * 52, -470, 1, sg * 12):
                    S.shape(ell(0, -84, 32, 100, -90, 270, 26), "white", dk, 7)
                    S.shape(ell(0, -76, 14, 66, -90, 270, 20), ("pink", 0.8), None, knock=False)
        S.shape([(-24, -220), (24, -220), (30, -160), (-30, -160)], "skin", dk, 6)
        S.shape([(-150, 0), (-164, -96), (-104, -180), (-34, -196), (34, -196), (104, -180), (164, -96), (150, 0)], jacket, dk, 8, curve=False)
        S.shape([(-42, -194), (42, -194), (30, 0), (-30, 0)], "white", dk, 6)
        S.line([(-44, -192), (-60, -130), (-32, -84), (-30, 0)], "white", 7)
        S.line([(44, -192), (60, -130), (32, -84), (30, 0)], "white", 7)
        S.shape([(-94, -340), (-88, -400), (0, -420), (88, -400), (94, -340), (76, -262), (28, -218), (-28, -218), (-76, -262)], "skin", dk, 7, curve=True)
        S.shape([(-102, -318), (-104, -388), (-66, -430), (8, -440), (-14, -404), (-58, -380), (-80, -340), (-86, -284), (-100, -262)], hair, None, curve=True)
        S.shape([(102, -318), (104, -388), (66, -430), (-4, -440), (22, -404), (62, -380), (82, -340), (88, -284), (102, -262)], hair, None, curve=True)
        S.line([(0, -434), (-16, -402), (-58, -380), (-80, -340), (-86, -284), (-104, -254)], dk, 6, curve=True)
        S.line([(4, -434), (24, -402), (62, -380), (82, -340), (88, -284), (106, -254)], dk, 6, curve=True)
        for sg in (-1, 1):
            S.circle(sg * 42, -322, 32 if glasses else 22, "white", glasses or "dark", 9 if glasses else 5, ry=27 if glasses else 24, off=(0, 0))
            if blinks(t, 2.1):
                S.line([(sg * 42 - 14, -320), (sg * 42 + 14, -320)], "dark", 6)
            else:
                S.dot(sg * 42 + look[0] * 11, -322 + look[1] * 9, 12, "dark")
                S.dot(sg * 42 + look[0] * 11 - 4, -327 + look[1] * 9, 4, "white")
            S.circle(sg * 62, -276, 14, ("pink", 0.75), None, knock=False)
        if glasses:
            S.line([(-12, -326), (12, -326)], glasses, 8)
        mouth(S, 0, -262, 34, mouth_)
        for a in (arm_l, arm_r):
            if a:
                P = catmull(np.array(a, float))
                S.line(P, dk, 60, amp=0.5, taper=0)
                S.line(P, (jacket[-1][0] if isinstance(jacket[-1], tuple) else jacket[-1]) if S.light else jacket[0], 46, amp=0.5, taper=0)
                S.circle(*a[-1], 27, "skin", dk, 6)


def chopsticks(S, x, y, s=1.0, rot=0, gap=26):
    """Two chopsticks from the upper right, tips meeting at (x, y)."""
    with S.at(x, y, s, rot):
        S.shape([(-8, -gap), (560, -330), (580, -300), (0, -gap + 14)], ["dark"], "main", 6)
        S.shape([(0, gap - 10), (600, -210), (614, -176), (-6, gap + 6)], ["dark"], "main", 6)
        S.line([(440, -262), (458, -236)], "yellow", 10)
        S.line([(478, -168), (490, -138)], "yellow", 10)


def can(S, x, y, s=1.0, rot=0, open_=0.0, inside=True, amp=0, phase=0, face=False):
    """A metal can on its side, cut away to show the fork; 480 long, 190 tall."""
    with S.at(x, y, s, rot):
        for q in (-1, 1):
            S.line([(-240, q * 34), (-330, q * 40), (-400, q * 30)], "gold", 13, curve=True)
        S.shape(np.vstack([ell(-210, 0, 40, 96, 90, 270, 14), ell(220, 0, 40, 96, -90, 90, 14)]), [("steel", 0.85)], "main", 9)
        S.shape(ell(-210, 0, 36, 92, 0, 360, 26), ["steel", ("violet", 0.4)], "main", 8)
        if inside:
            S.rect(-140, -66, 206, 66, ["dark"], "main", 7, r=26)
            with S.at(-130, 0, 0.56, 90):
                fork(S, 0, 0, 1.0, amp, phase, face=True)
        S.line([(-160, -82), (190, -82)], "white", 9)


def gadget(S, im, screen, x, y, w, inside=None, rot=0.0, fill="yellow", r=0.12, inset=0.04):
    """A real thing with a drawing on its screen: im = a photo cut out of its background (load("watch.png"), no outline),
    screen = (x0, y0, x1, y1) of the screen in that photo. The screen is centred on (x, y) and is w wide; inside() draws on
    it in crayon, in units where the screen is 200 wide and (0, 0) is its middle."""
    sx0, sy0, sx1, sy1 = screen
    k = w / (sx1 - sx0)
    with S.at(x, y, k, rot):
        c = S.c
        cx, cy = (sx0 + sx1) / 2, (sy0 + sy1) / 2
        so = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
        c.drawImage(im, -cx, -cy, so, skia.Paint(ImageFilter=skia.ImageFilters.DropShadowOnly(8 / k, 10 / k, 9 / k, 9 / k, skia.Color(60, 8, 24, 80))))
        c.drawImage(im, -cx, -cy, so)
        S.real(lambda m, p: m.drawImage(im, -cx, -cy, so, p))
        if inside:
            a = (sx1 - sx0) / 2 * (1 - 2 * inset)
            b = (sy1 - sy0) / 2 - (sx1 - sx0) * inset
            q = (sx1 - sx0) * r
            c.save()
            c.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-a, -b, a, b), q, q), True)
            if fill:
                S.shape(rrect(-a, -b, a, b, q), [fill], None, knock=False, off=(0, 0), amp=2)
            c.scale(a / 100, a / 100)
            inside()
            c.restore()


def presenter(S, x=800, y=1328, s=1.12, look=(-0.6, -0.5), talking=True, **k):
    """Stands where the person would stand, in a video with no footage. With real footage it draws nothing."""
    if not S.person:
        girl(S, x, y, s, look, ("open" if int(S.t * 6) % 3 else "smile") if talking else "smile", **k)


def room(S):
    """The room when there is no footage: a wall with the page on it (S.page()), the presenter in front, a desk. Give
    scenes.py its own room(S) to draw another one."""
    S.shape([(-20, -20), (S.W + 20, -20), (S.W + 20, 1400), (-20, 1400)], ("rose" if S.light else "soil", 0.55), None, knock=False, off=(0, 0), amp=0)
    S.page()
    presenter(S, 540, 1332, 1.16, (0.0, -0.2))
    ground(S, 1300, seed=5, buried="sea" if S.theme in ("sea", "deep") else "rocks")
    for x, h, col in ((118, 150, "blue"), (166, 176, "mint"), (212, 138, "orange")):             # pens in a cup
        S.line([(x, 1200), (x + (x - 166) * 0.4, 1200 - h)], col, 17)
    S.shape([(84, 1140), (248, 1140), (232, 1312), (100, 1312)], ["yellow"], "main", 9)
    S.line(ell(956, 1216, 52, 46, -80, 80, 14), "main", 30, amp=0.6)                              # a mug
    S.line(ell(956, 1216, 52, 46, -80, 80, 14), "pink", 14, amp=0.6)
    S.shape([(800, 1140), (958, 1140), (950, 1312), (808, 1312)], ["pink"], "main", 9)
    S.heart(879, 1222, 34, "white", "white", 4)
