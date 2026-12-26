"""cast.py - the characters: Rocky the quartz crystal, the ninja chip, the rock lobster, and faces for anything."""
import math

import numpy as np

from ink import ell, rrect, clamp


def eyes(S, x, y, gap, r, look=(0, 0), blink=False, mood="happy", col="dark"):
    for s in (-1, 1):
        ex = x + s * gap / 2
        if blink or mood in ("sleep", "squeeze"):
            if mood == "squeeze":
                S.line([(ex - s * r, y - r * 0.7), (ex + s * r * 0.7, y), (ex - s * r, y + r * 0.7)], col, r * 0.42)
            else:
                S.line(ell(ex, y - r * 0.2, r, r * 0.7, 20, 160, 10), col, r * 0.4)
            continue
        S.circle(ex, y, r, "white", col, r * 0.26, ry=r * 1.12, off=(0, 0), amp=0.4)
        S.dot(ex + look[0] * r * 0.42, y + look[1] * r * 0.42, r * 0.56, col)
        S.dot(ex + look[0] * r * 0.42 - r * 0.2, y + look[1] * r * 0.42 - r * 0.24, r * 0.19, "white")
        if mood == "angry":
            S.line([(ex + s * r * 1.1, y - r * 1.9), (ex - s * r * 1.0, y - r * 1.25)], col, r * 0.36)
        if mood == "wow":
            S.line(ell(ex, y - r * 1.5, r * 0.9, r * 0.45, 200, 340, 8), col, r * 0.28)


def mouth(S, x, y, w, kind="smile", col="dark"):
    if kind == "smile":
        S.line(ell(x, y - w * 0.18, w * 0.5, w * 0.42, 20, 160, 14), col, w * 0.13)
    elif kind == "open":
        S.shape(np.vstack([ell(x, y, w * 0.5, w * 0.58, 0, 180, 14), [(x - w * 0.5, y)]]), "red", col, w * 0.1, off=(0, 0), amp=0.4)
        S.line(ell(x, y + w * 0.42, w * 0.26, w * 0.16, 200, 340, 8), "rose", w * 0.12)
    elif kind == "o":
        S.circle(x, y, w * 0.24, "red", col, w * 0.1, ry=w * 0.32, off=(0, 0), amp=0.3)
    elif kind == "wavy":
        q = np.linspace(-0.5, 0.5, 20)
        S.line(np.stack([x + q * w, y + w * 0.1 * np.sin(q * 18)], 1), col, w * 0.12)
    elif kind == "flat":
        S.line([(x - w * 0.35, y), (x + w * 0.35, y - w * 0.06)], col, w * 0.13)


def blinks(t, every=2.3, off=0.0):
    return ((t + off) % every) < 0.11


def limb(S, pts, w=11, col="main"):
    S.line(pts, col, w, curve=True, taper=0.1)


def hand(S, x, y, r=15, fill="rose"):
    S.circle(x, y, r, fill, "main", 5, off=(2, -1), amp=0.5)


def shoe(S, x, y, d=1, fill="blue"):
    S.shape([(x - 14 * d, y - 18), (x + 6 * d, y - 18), (x + 40 * d, y - 4), (x + 40 * d, y + 10), (x - 16 * d, y + 10)], fill, "main", 5, off=(2, -1), amp=0.6)


def rocky(S, x, y, s=1.0, mood="happy", mouth_="smile", look=(0, 0), arms="down", legs=True, hat=None, bend=0.0,
          sx=1.0, sy=1.0, rot=0.0, tint="violet", face=True, shoes="blue", t=None, sweat=False):
    """Quartz point with a face. (x, y) is where the feet stand; about 330 units tall, 200 wide at s = 1."""
    t = S.t if t is None else t
    old = S.warp
    with S.at(x, y, s * sx, rot, s * sy):
        leg = 62 if legs else 0
        if legs:
            limb(S, [(-36, -66), (-40, -34), (-42, -8)])
            limb(S, [(36, -66), (40, -34), (42, -8)])
            shoe(S, -46, -8, -1, shoes)
            shoe(S, 46, -8, 1, shoes)
        if bend:
            def warp(P, b=bend):                          # bends sideways like a noodle, base fixed
                u = np.clip((-leg - P[:, 1]) / 330, -0.1, 1.3)
                return np.stack([P[:, 0] + 210 * b * u ** 2, P[:, 1] + 60 * abs(b) * u ** 2 + P[:, 0] * b * 0.55 * u], 1)
            S.warp = warp
        o = -leg
        BL, BR, SL, SR, T = (-84, o), (84, o), (-98, o - 196), (98, o - 184), (8, o - 336)
        ML, MR = (-34, o + 8), (40, o + 8)
        CL, CR = (-40, o - 176), (46, o - 168)
        S.shape([BL, SL, CL, ML], [("violet", 0.42) if tint == "violet" else (tint, 0.42)], "main", 6)
        S.shape([ML, CL, CR, MR], [("rose", 0.55)], "main", 6)
        S.shape([MR, CR, SR, BR], [("violet", 0.72) if tint == "violet" else (tint, 0.72)], "main", 6)
        S.shape([SL, T, CL], [("sky", 0.35)], "main", 6)
        S.shape([CL, T, CR], [("rose", 0.28)], "main", 6)
        S.shape([CR, T, SR], [("violet", 0.55)], "main", 6)
        S.line([(-70, o - 150), (-72, o - 60)], "white", 7)
        S.line([(-14, o - 206), (2, o - 262)], "white", 6)
        if face:
            fy = o - 118
            eyes(S, 3, fy, 62, 19, look, blinks(t) and mood not in ("wow",), mood)
            mouth(S, 3, fy + 46, 40, mouth_)
            for q in (-1, 1):
                S.circle(3 + q * 56, fy + 34, 13, ("pink", 0.8), None, knock=False, off=(0, 0))
        if sweat:
            S.shape([(-120, o - 250), (-132, o - 226), (-120, o - 216), (-108, o - 226)], "sky", "blue", 4, curve=True)
        # arms
        A = {"down": ([(-92, o - 110), (-124, o - 78), (-126, o - 40)], [(92, o - 110), (124, o - 78), (126, o - 40)]),
             "up": ([(-94, o - 120), (-138, o - 160), (-146, o - 226)], [(94, o - 120), (138, o - 160), (146, o - 226)]),
             "hips": ([(-92, o - 120), (-146, o - 96), (-98, o - 60)], [(92, o - 120), (146, o - 96), (98, o - 60)]),
             "wave": ([(-92, o - 110), (-124, o - 78), (-126, o - 40)], [(94, o - 120), (140, o - 160), (150 + 14 * math.sin(t * 12), o - 232)]),
             "tada": ([(-94, o - 116), (-150, o - 140), (-190, o - 190)], [(94, o - 116), (150, o - 140), (190, o - 190)]),
             "point": ([(-92, o - 110), (-124, o - 78), (-126, o - 40)], [(94, o - 118), (140, o - 128), (186, o - 134)])}.get(arms)
        if A:
            for a in A:
                limb(S, a)
                hand(S, *a[-1])
        if hat == "magic":
            with S.at(2, o - 300, 1.0, -6):
                S.shape([(-104, 26), (0, 44), (104, 26), (98, 6), (0, 22), (-98, 6)], "dark", "main", 6, curve=False)
                S.shape([(-62, 14), (-72, -120), (72, -120), (62, 14), (0, 24)], "dark", "main", 6)
                S.shape([(-64, -16), (0, -6), (64, -16), (66, -46), (0, -36), (-66, -46)], "yellow", "main", 5)
                S.star(0, -26, 17, "pink", "main", 3)
        S.warp = old


def chip(S, x, y, s=1.0, mood="happy", mouth_="smile", look=(0, 0), rot=0, label="", t=None, band=None):
    """Square microchip fellow, centred; 220 units wide."""
    t = S.t if t is None else t
    with S.at(x, y, s, rot):
        for k in range(5):
            q = -76 + 38 * k
            for sg in (-1, 1):
                S.line([(sg * 106, q), (sg * 134, q), (sg * 142, q + 12)], "main" if S.light else "steel", 9)
        S.rect(-108, -108, 108, 108, ["dark", ("violet", 0.35)], "main", 7, r=16)
        S.circle(-78, -78, 9, "paper", None, off=(0, 0))
        for g, r in ((62, 25),):
            for sg in (-1, 1):
                S.circle(sg * g / 2 + 2, -8, r, "white", "white", 3, ry=28, off=(0, 0))
                S.dot(sg * g / 2 + 2 + look[0] * 10, -8 + look[1] * 10, 13, "dark")
                S.dot(sg * g / 2 - 3 + look[0] * 10, -14 + look[1] * 10, 4.5, "white")
        if mood == "angry":
            S.line([(-62, -58), (-16, -40)], "white", 9)
            S.line([(66, -58), (20, -40)], "white", 9)
        if mouth_ == "open":
            S.shape(np.vstack([ell(2, 36, 26, 26, 0, 180, 12), [(-24, 36)]]), "red", "white", 5, off=(0, 0))
        else:
            S.line(ell(2, 30, 26, 20, 20, 160, 12), "white", 7)
        if band:
            S.shape([(-116, -76), (116, -76), (116, -46), (-116, -46)], band, "main", 5)
            S.circle(0, -61, 12, "white", "main", 4, off=(0, 0))
        if label:
            S.text(label, 0, 92, 34, "white", "c")


def lobster(S, x, y, s=1.0, t=None, guitar=True, rot=0, strum=True, glasses=True, wow=False):
    """Rock lobster: about 420 wide, 620 tall, centred on the body."""
    t = S.t if t is None else t
    sw = math.sin(t * 9) if strum else 0
    R, D = [("red", 0.92)], ["red"]
    if S.light:
        body, dark = ["orange", ("red", 0.62)], ["orange", ("red", 0.85)]
    else:
        body, dark = ["red", ("pink", 0.4)], ["red"]
    ln = "dark"
    with S.at(x, y, s, rot + 3 * sw):
        # antennae
        S.line([(-34, -190), (-90, -300), (-190 - 8 * sw, -360)], ln, 7, curve=True)
        S.line([(34, -190), (96, -300), (196 - 8 * sw, -350)], ln, 7, curve=True)
        # little legs
        for k in range(4):
            yy = -40 + 42 * k
            S.line([(-78, yy), (-140, yy + 6), (-164, yy + 44 + 6 * sw)], ln, 9, curve=True)
            S.line([(78, yy), (140, yy + 6), (164, yy + 44 - 6 * sw)], ln, 9, curve=True)
        # tail segments + fan
        for k, (w, yy) in enumerate(((64, 268), (72, 222), (82, 172), (90, 120))):
            S.shape(ell(0, yy, w, 40, -100, 260, 26), dark if k % 2 else body, ln, 7)
        S.shape([(-20, 280), (-96, 316), (-104, 372), (-40, 360), (0, 392), (40, 360), (104, 372), (96, 316), (20, 280)], body, ln, 7, curve=True)
        S.line([(-20, 300), (-50, 350)], ln, 5)
        S.line([(20, 300), (50, 350)], ln, 5)
        S.line([(0, 300), (0, 372)], ln, 5)
        # carapace + head
        S.shape([(-88, 96), (-104, 0), (-84, -110), (-46, -178), (0, -204), (46, -178), (84, -110), (104, 0), (88, 96), (0, 122)], body, ln, 8, curve=True)
        S.line([(-60, 40), (0, 62), (60, 40)], ln, 5, curve=True)
        S.line([(-74, -30), (-80, 30)], "white", 9)
        # left claw (up)
        limb(S, [(-92, -70), (-168, -110), (-196, -186)], 24, ln)
        limb(S, [(-92, -70), (-168, -110), (-196, -186)], 13, "red")
        with S.at(-204, -196, 1.0, -14 + 5 * sw):
            S.shape([(-20, 10), (-86, -40), (-92, -130), (-50, -190), (-34, -130), (-20, -96), (4, -134), (34, -178), (62, -110), (46, -30), (16, 10)], body, ln, 8, curve=True)
            S.line([(-62, -60), (-60, -120)], "white", 8)
        if not guitar:
            limb(S, [(92, -70), (168, -110), (196, -186)], 24, ln)
            limb(S, [(92, -70), (168, -110), (196, -186)], 13, "red")
            with S.at(204, -196, 1.0, 14 - 5 * sw):
                S.shape([(20, 10), (86, -40), (92, -130), (50, -190), (34, -130), (20, -96), (-4, -134), (-34, -178), (-62, -110), (-46, -30), (-16, 10)], body, ln, 8, curve=True)
        # face
        if glasses:
            for q in (-1, 1):
                S.shape(rrect(q * 38 - 34, -136, q * 38 + 34, -92, 16), "dark", ln, 5, off=(0, 0))
                S.line([(q * 38 - 18, -126), (q * 38 - 4, -104)], "sky", 7)
            S.line([(-8, -120), (8, -120)], "dark", 8)
        else:
            eyes(S, 0, -116, 76, 27, (0, 0.2), blinks(t), "wow" if wow else "happy")
        S.shape(np.vstack([ell(0, -66, 30, 28, 0, 180, 14), [(-30, -66)]]), "dark", ln, 5, off=(0, 0))
        S.line(ell(0, -46, 14, 8, 200, 340, 8), "rose", 7)
        if guitar:
            with S.at(6, 50, 1.0, -24):
                S.rect(110, -13, 380, 13, "gold", ln, 6, r=4)
                for k in range(6):
                    S.line([(150 + 36 * k, -12), (150 + 36 * k, 12)], ln, 3)
                S.shape([(378, -26), (440, -34), (452, 6), (426, 30), (378, 24)], "blue", ln, 6)
                for k in range(3):
                    S.circle(394 + 18 * k, -38, 7, "white", ln, 3, off=(0, 0))
                S.shape([(-150, 10), (-176, -60), (-110, -88), (-52, -56), (-6, -70), (30, -110), (74, -96), (60, -46), (112, -20), (112, 22), (60, 44), (58, 96), (-4, 104), (-56, 66), (-108, 92), (-160, 74)], ["blue", ("sky", 0.4)], ln, 8, curve=True)
                S.shape([(-96, -30), (30, -40), (60, 6), (24, 42), (-90, 40)], "white", ln, 5, curve=True)
                S.rect(-46, -26, -24, 28, "dark", None, off=(0, 0))
                S.rect(2, -26, 24, 28, "dark", None, off=(0, 0))
                for k in range(4):
                    yy = -9 + 6 * k
                    wob = 2.5 * sw * (1 if k % 2 else -1)
                    S.line([(-84, yy), (30, yy + wob), (400, yy)], "steel", 2.4, amp=0)
            limb(S, [(92, -50), (128, 20), (56, 60 + 22 * sw)], 24, ln)
            limb(S, [(92, -50), (128, 20), (56, 60 + 22 * sw)], 13, "red")
            with S.at(48, 66 + 22 * sw, 0.62, -80):
                S.shape([(-20, 10), (-86, -40), (-92, -130), (-50, -190), (-34, -130), (-20, -96), (4, -134), (34, -178), (62, -110), (46, -30), (16, 10)], body, ln, 9, curve=True)
