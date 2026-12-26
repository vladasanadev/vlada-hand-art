"""the internet is underwater - a 25 second example: 12 scenes, one per spoken idea, every one drawn in code.

No footage in this folder, so a doodle presenter sits in for the person. Film yourself saying it and run
scripts/prepare.py, and it becomes you: keep the drawing, move the scenes to your words."""
from hand import *

END = 25.4
HOOK_TO = 2.86
HOOK = "POV: you find out\nthe internet is underwater"
SUBS = ("the internet|isn't in the sky|it's at the bottom|of the ocean|this is fiber optic|glass as thin as a hair|light goes in one end|and bounces along|the inside to the other end|"
        "even around bends|flash it on and off|billions of times a second|and you're sending data|put a few of these|glass hairs in a cable|as thick as a garden hose|"
        "and lay it across|the ocean floor|about 99% of data|between continents|travels like this|not through satellites|so if you're watching|from another continent|"
        "this video just|crossed an ocean")
RAIN = ("pink", "yellow", "mint", "orange", "violet", "sky", "red")


# ---------------------------------------------------------------- pieces
def band(P, w):
    """The outline of a thick line."""
    P, _ = resample(np.asarray(P, float), 14)
    d = np.gradient(P, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(1e-6, np.hypot(*d.T))[:, None]
    return np.vstack([P + n * w / 2, (P - n * w / 2)[::-1]])


def along(P, u):
    R, _ = resample(np.asarray(P, float), 6)
    return R[int(clamp(u) * (len(R) - 1))]


def lights(S, P, t, n=5, speed=0.5, r=13):
    """Little lights running down a line."""
    R, _ = resample(np.asarray(P, float), 6)
    for k in range(n):
        x, y = R[int(((t * speed + k / n) % 1) * (len(R) - 1))]
        S.circle(x, y, r, "yellow", "red" if S.light else "white", 4, off=(0, 0), amp=0.3)


def pip(S, x, y, s=1.0, mouth_="open", rot=0.0, look=(0.6, 0)):
    """Pip, a flash of light with legs."""
    t = S.t
    run = math.sin(t * 22)
    with S.at(x, y, s, rot):
        for k in range(10):
            a = math.radians(36 * k + 10)
            S.line([(84 * math.cos(a), 84 * math.sin(a)), (118 * math.cos(a), 118 * math.sin(a))], "orange", 11)
        for q in (-1, 1):
            limb(S, [(q * 24, 58), (q * 30 + 22 * run * q, 92), (q * 30 + 38 * run * q, 118)], 11)
            shoe(S, q * 30 + 38 * run * q, 122, 1)
            limb(S, [(q * 62, 6), (q * 98, 20 - 18 * run * q), (q * 118, -8 - 30 * run * q)], 11)
        S.circle(0, 0, 70, ["yellow"], "main", 9)
        eyes(S, 6, -12, 50, 17, look, blinks(t))
        mouth(S, 6, 20, 38, mouth_)


def fish(S, x, y, s=1.0, d=1, col="orange", mood="happy", look=(0, 0)):
    with S.at(x, y, s):
        S.shape([(-d * 70, 0), (-d * 128, -46), (-d * 116, 0), (-d * 128, 48)], [col], "main", 7)
        S.shape([(-d * 78, 0), (-d * 30, -50), (d * 40, -46), (d * 88, 0), (d * 40, 46), (-d * 30, 50)], [col, ("yellow", 0.3)], "main", 7, curve=True)
        S.line([(-d * 20, -14), (-d * 34, 4), (-d * 18, 20)], "main", 5, curve=True)
        eyes(S, d * 38, -12, 34, 14, look, blinks(S.t, 1.9, x), mood)
        mouth(S, d * 46, 18, 22, "o" if mood == "wow" else "smile")


def water(S, y, y1, depth=0.5):
    x = np.linspace(-20, S.W + 20, 70)
    top = y + 13 * np.sin(x / 38)
    S.shape(np.vstack([np.stack([x, top], 1), [(S.W + 20, y1), (-20, y1)]]), ["sky", ("blue", depth)], None, off=(0, 0), amp=0)
    S.line(np.stack([x, top], 1), "blue", 11, amp=0)


def cloud(S, x, y, s=1.0):
    with S.at(x, y, s):
        S.shape([(-150, 50), (-176, 4), (-128, -34), (-96, -84), (-20, -96), (30, -64), (92, -74), (134, -26), (172, 8), (150, 52), (0, 62)], ["white", ("sky", 0.22)], "blue", 9, curve=True)
        eyes(S, 0, -14, 74, 18, (0, 0.4), blinks(S.t))


def land(S, x, y, s=1.0, col="green", flip=1):
    with S.at(x, y, s):
        S.shape([(-190, 40), (-206, -30), (-140, -92), (-40, -70), (40, -110), (130, -84), (196, -20), (186, 60), (96, 106), (10, 84), (-90, 110)], [col, ("yellow", 0.22)], "main", 9, curve=True)
        S.shape([(-60, 14), (-60, -56), (-8, -100), (44, -56), (44, 14)], ["white"], "main", 7)
        S.shape([(-78, -48), (-8, -112), (62, -48)], ["red"], "main", 7)
        S.rect(-24, -26, 8, 14, "blue", "main", 5)
        S.line([(104 * flip, 24), (108 * flip, -30)], "gold", 14)
        S.circle(108 * flip, -52, 34, ["mint"], "main", 6)


def card(S, x, y, s=1.0):
    """This video, as a little screen."""
    with S.at(x, y, s):
        S.rect(-74, -118, 74, 118, ["rose"], "main", 10, r=20)
        c = S.c
        c.save()
        c.clipRect(skia.Rect.MakeLTRB(-66, -110, 66, 110), True)
        girl(S, 0, 112, 0.36, (0, 0), "open")
        c.restore()


def seabed_page(S, y=412):
    """The page: sky on top, sea under it, and the cable lying on the sand."""
    water(S, 214, 800, 0.42)
    x = np.linspace(-20, S.W + 20, 50)
    S.shape(np.vstack([np.stack([x, y + 26 + 7 * np.sin(x / 90)], 1), [(S.W + 20, 800), (-20, 800)]]), ["yellow", ("orange", 0.30)], "main", 8, amp=0.6)
    P = np.stack([x, y + 9 * np.sin(x / 120 + 1)], 1)
    S.line(P, "dark", 34, amp=0.6)
    S.line(P, "red", 20, amp=0.6)
    return P


# ---------------------------------------------------------------- 1. hook: not in the sky, on the sea floor
def hook(S):
    t = S.t
    P = seabed_page(S)
    cloud(S, 475, 112, 0.98)
    if t > 0.62:                                                              # "isn't in the sky"
        S.draw(0.62, 0.45, lambda: (S.line([(330, 24), (620, 186)], "red", 22), S.line([(622, 22), (328, 190)], "red", 22)))
    if t > 1.5:
        lights(S, P, t, 7, 0.32, 15)
    fish(S, 150, 320, 0.82, 1, "orange", "wow" if t > 1.6 else "happy", (0, 0.8) if t > 1.6 else (0.4, 0))
    fish(S, 806, 316, 0.82, -1, "pink", "wow" if t > 1.9 else "happy", (0, 0.8) if t > 1.9 else (-0.4, 0))


# ---------------------------------------------------------------- 2. glass as thin as a hair
def fiber(S):
    t = S.t
    ground(S, 1330, seed=41, buried="sea")
    G = catmull([(-30, 420), (180, 300), (430, 330), (700, 250), (1110, 300)])
    x, k = (205, 1.0) if S.person else (400, 1.25)                              # alone on the page, she gets more of it
    y = 1328 - 538 * k
    H = catmull([(x - 5, y), (x - 55, y - 70), (x + 55, 560), (640, 640), (840, 520), (1110, 570)])
    S.draw(2.95, 0.8, lambda: S.line(G, "blue", 17, amp=0.8))
    if t > 3.75:
        S.line(G, "sky", 8, amp=0.8)
        lights(S, G, t, 4, 0.5, 15)
        S.draw(3.9, 0.35, lambda: S.big("glass", 300, 200, 230, "sky", "blue"))
    girl(S, x, 1328, k, (0.4, -0.9), "smile" if t < 4.4 else "o")
    if t > 4.35:
        S.draw(4.35, 0.45, lambda: S.line(H, "orange", 17, amp=0.8))
        S.draw(4.85, 0.3, lambda: S.big("hair", 850, 470, 200, "orange"))


# ---------------------------------------------------------------- 3. light bounces along the inside
def bounce(S):
    t = S.t
    ground(S, 1330, seed=42, buried="sea")
    y0, y1 = 430, 990
    S.shape([(120, y0), (960, y0), (960, y1), (120, y1)], [("sky", 0.45)], None, off=(0, 0))
    S.line([(120, y0), (960, y0)], "blue", 20)
    S.line([(120, y1), (960, y1)], "blue", 20)
    S.circle(120, (y0 + y1) / 2, 60, [("sky", 0.8)], "blue", 14, ry=(y1 - y0) / 2)
    S.circle(960, (y0 + y1) / 2, 60, [("sky", 0.8)], "blue", 14, ry=(y1 - y0) / 2)
    Z = [(-120, 760), (110, 720), (270, y0 + 120), (440, y1 - 130), (610, y0 + 120), (780, y1 - 130), (950, 700), (1240, 640)]
    R, _ = resample(np.array(Z, float), 6)
    u = clamp((t - 5.42) / 2.75)
    j = max(2, int(u * (len(R) - 1)))
    S.line(R[:j], "yellow", 30, amp=0.6)
    S.line(R[:j], "orange", 7, amp=0.6)
    for x, y, sg in ((270, y0, 1), (440, y1, -1), (610, y0, 1), (780, y1, -1)):             # a mark at each bounce
        if R[j - 1][0] > x:
            for a in (-40, 0, 40):
                r = math.radians(a)
                S.line([(x + 26 * math.sin(r), y - sg * 26 * math.cos(r)), (x + 76 * math.sin(r), y - sg * 76 * math.cos(r))], "red", 12)
    pip(S, *R[j - 1], 1.05)
    S.draw(5.6, 0.3, lambda: S.big("in", 130, 270, 230, "yellow"))
    t > 7.7 and S.draw(7.7, 0.3, lambda: S.big("out", 880, 270, 230, "yellow"))


# ---------------------------------------------------------------- 4. even around bends
def bends(S):
    t = S.t
    ground(S, 1330, seed=43, buried="sea")
    P = catmull([(-80, 260), (380, 210), (820, 280), (930, 500), (720, 670), (360, 690), (150, 880), (330, 1100), (720, 1120), (1180, 1090)])
    S.shape(band(P, 250), [("sky", 0.55)], "blue", 18, amp=0.8)
    R, _ = resample(P, 6)
    d = np.gradient(R, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / np.hypot(*d.T)[:, None]
    s = np.linspace(0, 17, len(R))
    Z = R + n * (62 * (2 * np.abs(2 * (s / 2 % 1) - 1) - 1))[:, None]
    j = max(3, int(clamp((t - 8.42) / 0.92) * (len(Z) - 1)))
    S.line(Z[:j], "yellow", 24, amp=0.4)
    S.line(Z[:j], "orange", 6, amp=0.4)
    pip(S, *Z[j - 1], 0.92)


# ---------------------------------------------------------------- 5. on, off: that's data
SEQ = "1011010011"


def flash(S):
    t = S.t
    presenter(S)
    ground(S, 1330, seed=44, buried="sea")
    k = int((t - 9.55) / 0.22) if t >= 9.55 else -1
    on = 0 <= k < len(SEQ) and SEQ[k] == "1" or k >= len(SEQ)
    bulb(S, 205, 390, 1.55, on)
    for i in range(min(k + 1, 10)):
        x, y = 540 + 118 * (i % 5), 320 + 250 * (i // 5)
        S.big(SEQ[i], x, y, 230, "yellow" if SEQ[i] == "1" else None, "main" if SEQ[i] == "1" else "blue")


def data(S):
    t = S.t
    ground(S, 1330, seed=45, buried="sea")
    P = catmull([(330, 700), (300, 900), (420, 1080), (620, 1060), (720, 900), (780, 860)])
    S.line(P, "blue", 26)
    S.line(P, "sky", 12)
    lights(S, P, t, 5, 0.9, 17)
    laptop(S, 300, 470, 1.05, lambda: girl(S, 0, 46, 0.42, (0.5, 0), "open"))
    phone(S, 850, 560, 1.5, lambda: girl(S, 0, 196, 0.55, (-0.5, 0), "open") if t > 12.1 else None, 3, "pink")
    for i in range(3):                                                         # what the flashes carry
        u = (t - 11.56) * 1.25 - 0.32 * i
        if 0 < u < 1:
            x, y = 400 + 380 * u, 330 - 170 * math.sin(math.pi * u)
            if i == 0:
                S.heart(x, y, 62, "pink", w=8)
            elif i == 1:
                S.note(x, y + 40, 120, "violet", two=True)
            else:
                S.shape([(x - 80, y - 54), (x + 80, y - 54), (x + 80, y + 40), (x - 20, y + 40), (x - 54, y + 78), (x - 50, y + 40), (x - 80, y + 40)], ["mint"], "main", 8)


# ---------------------------------------------------------------- 6. a few hairs in a cable, as thick as a garden hose
def cable(S):
    t = S.t
    ground(S, 1330, seed=46, buried="sea")
    if t < 14.52:
        S.circle(540, 690, 440, ["dark"], "main", 14)
        S.circle(540, 690, 372, ["orange", ("yellow", 0.5)], "main", 11)
        S.circle(540, 690, 318, "white", "main", 9)
        for i in range(7):
            a = math.radians(-90 + 60 * (i - 1))
            x, y = (540, 690) if i == 0 else (540 + 206 * math.cos(a), 690 + 206 * math.sin(a))
            if t >= 12.80 + 0.2 * i:
                S.circle(x, y, 92, [RAIN[i]], "main", 9)
                eyes(S, x, y - 14, 58, 18, ((540 - x) / 300, (690 - y) / 300), blinks(t, 2.0, i * 0.3))
                mouth(S, x, y + 28, 40, "open" if i % 2 else "smile")
        return
    # the cable and a garden hose, the same thickness
    for i in range(5):
        S.line([(600, 330), (740, 330 + 34 * (i - 2)), (880, 330 + 90 * (i - 2)), (1000, 330 + 104 * (i - 2))], RAIN[i], 22, curve=True)
        S.circle(1006, 330 + 104 * (i - 2), 22, "yellow", "red", 6)
    S.shape(band([(-60, 330), (460, 330)], 190), ["dark", ("blue", 0.35)], "main", 11)
    S.shape(band([(460, 330), (560, 330)], 150), ["orange", ("yellow", 0.5)], "main", 10)
    S.shape(band([(560, 330), (630, 330)], 110), "white", "main", 9)
    if t > 14.9:
        P = catmull([(-60, 1120), (160, 1130), (330, 1010), (430, 850), (600, 790)])
        S.shape(band(P, 190), ["green", ("mint", 0.5)], "main", 11)
        for u in (0.16, 0.34, 0.52, 0.70, 0.86):
            x, y = along(P, u)
            S.line(ell(x, y, 40, 40, 200, 300, 8), "white", 9)
        with S.at(620, 784, 1, -8):
            S.shape([(-30, -104), (50, -110), (150, -62), (150, 62), (50, 110), (-30, 104)], ["yellow", ("orange", 0.35)], "main", 11)
        for i in range(12):                                                   # water for a very happy flower
            u = (t * 1.5 + i / 12) % 1
            x, y = 790 + 170 * u, 770 + 330 * u * u + (i % 3 - 1) * 26
            S.shape([(x, y - 22), (x + 13, y + 6), (x, y + 18), (x - 13, y + 6)], ["sky"], "blue", 5, curve=True)
        S.line([(950, 1326), (954, 1230), (946, 1170)], "green", 16, curve=True)
        for i in range(6):
            a = math.radians(60 * i)
            S.shape(ell(946 + 46 * math.cos(a), 1130 + 46 * math.sin(a), 32), ["pink"], "main", 6)
        S.circle(946, 1130, 32, ["yellow"], "main", 6)


# ---------------------------------------------------------------- 7. laid across the ocean floor
def floor(S):
    t = S.t
    ground(S, 1330, seed=47, buried="sea")
    q = clamp((t - 15.86) / 1.7)
    sx = 470 + 380 * q
    x = np.linspace(-20, 1100, 70)
    S.line(np.stack([x, 392 + 14 * np.sin(x / 42)], 1), "sky", 13, amp=0)
    C = catmull([(-60, 1306), (sx - 480, 1306), (sx - 300, 1290), (sx - 190, 1080), (sx - 150, 700), (sx - 150, 330)])
    S.line(C, "white", 34, amp=0.5)
    S.line(C, "red", 22, amp=0.5)
    lights(S, C[::-1], t, 5, 0.35, 15)
    with S.at(sx, 370, 1.15):                                                  # the ship paying it out
        S.shape([(-210, -70), (230, -70), (170, 44), (-160, 44)], ["red"], "white", 10)
        S.rect(0, -170, 130, -72, ["yellow"], "white", 9)
        for k in (36, 92):
            S.circle(k, -124, 17, ["sky"], "white", 6)
        S.rect(44, -240, 84, -172, ["pink"], "white", 8)
        S.circle(-120, -96, 54, ["orange"], "white", 9)
        S.circle(-120, -96, 20, ["dark"], "white", 6)
    with S.at(800, 860, 1.12):                                                 # a whale, supervising
        S.shape([(-250, 10), (-200, -92), (-60, -130), (90, -96), (190, -10), (262, -66), (300, -120), (322, -40), (290, 30), (210, 70), (60, 120), (-130, 116), (-226, 76)], ["blue", ("sky", 0.4)], "white", 11, curve=True)
        S.line([(-236, 46), (-150, 66), (-70, 40)], "white", 8, curve=True)
        eyes(S, -130, -24, 74, 22, (-0.8, 0.5), blinks(t))
        S.circle(-60, 34, 20, ["pink"], None, knock=False)
    fish(S, 150, 640, 0.8, 1, "orange", "wow", (0.6, 0.4))
    for k, (x, y) in enumerate(((90, 960), (150, 900), (560, 560), (1000, 620))):
        S.circle(x, y, 18 + 5 * (k % 2), None, "sky", 7, knock=False)


# ---------------------------------------------------------------- 8. about 99% between continents
def most(S):
    t = S.t
    presenter(S)
    ground(S, 1330, seed=48, buried="sea")
    C = [catmull([(330, 210 + 46 * k), (540, 260 + 66 * k), (750, 210 + 46 * k)]) for k in range(3)]
    for k, P in enumerate(C):
        t > 18.7 + 0.12 * k and S.draw(18.7 + 0.12 * k, 0.4, lambda P=P, k=k: S.line(P, ("red", "blue", "violet")[k], 20))
        if t > 19.5:
            lights(S, P if k % 2 else P[::-1], t + k * 0.3, 3, 0.6, 15)
    land(S, 175, 250, 0.92, "green", -1)
    t > 18.84 and land(S, 905, 250, 0.92, "mint", 1)
    S.draw(17.76, 0.6, lambda: S.big("99%", 350, 740, 420, "yellow"))


# ---------------------------------------------------------------- 9. not through satellites
def sat(S):
    t = S.t
    ground(S, 1330, seed=49, buried="sea")
    for k, (x, y) in enumerate(((120, 180), (330, 330), (900, 220), (1000, 520), (90, 760), (960, 1040), (240, 1130), (640, 150))):
        S.star(x, y, 30 + 8 * (k % 2), ("yellow", "pink", "sky")[k % 3], "white")
    with S.at(540, 700, 1.25, -14):
        for q in (-1, 1):
            S.line([(q * 110, 0), (q * 190, 0)], "white", 16)
            S.rect(q * 280 - 96, -88, q * 280 + 96, 88, ["blue", ("sky", 0.4)], "white", 10)
            for k in (-1, 0, 1):
                S.line([(q * 280 + 48 * k, -86), (q * 280 + 48 * k, 86)], "white", 6)
            S.line([(q * 280 - 94, 0), (q * 280 + 94, 0)], "white", 6)
        S.rect(-112, -130, 112, 130, ["yellow", ("orange", 0.3)], "white", 11, r=18)
        S.line([(0, -132), (0, -190)], "white", 12)
        S.shape(np.vstack([ell(0, -200, 84, 50, 180, 360, 16)]), ["pink"], "white", 9)
        eyes(S, 0, -30, 84, 24, (0, 0.8), blinks(t))
        S.line(ell(0, 72, 36, 26, 200, 340, 12), "dark", 11)                   # not invited
    if t > 21.12:
        S.draw(21.12, 0.35, lambda: (S.line([(200, 380), (890, 1030)], "pink", 34), S.line([(880, 370), (210, 1040)], "pink", 34)))


# ---------------------------------------------------------------- 10. watching from another continent
def globe(S):
    t = S.t
    ground(S, 1330, seed=50, buried="sea")
    S.circle(540, 760, 480, ["sky", ("blue", 0.45)], "blue", 16)
    S.shape([(130, 640), (190, 500), (330, 420), (440, 470), (420, 600), (470, 700), (380, 830), (300, 960), (220, 880), (200, 760)], ["green", ("yellow", 0.25)], "main", 10, curve=True)
    S.shape([(660, 480), (780, 410), (900, 500), (972, 650), (960, 800), (860, 900), (760, 850), (700, 720), (610, 620)], ["mint", ("yellow", 0.25)], "main", 10, curve=True)
    S.shape([(500, 1130), (620, 1080), (760, 1110), (700, 1190), (560, 1205)], ["green"], "main", 9, curve=True)
    P = catmull([(330, 640), (440, 860), (640, 880), (800, 660)])
    t > 23.0 and S.draw(23.0, 0.6, lambda: S.line(P, "red", 24))

    def pin(x, y, col):
        S.shape([(x, y), (x - 62, y - 108), (x - 46, y - 176), (x, y - 200), (x + 46, y - 176), (x + 62, y - 108)], [col], "main", 10, curve=True)
        S.circle(x, y - 126, 26, "white", "main", 6)
    pin(330, 640, "pink")
    S.draw(21.86, 0.35, lambda: S.big("me", 230, 260, 260, "pink"))
    if t > 22.56:
        pin(800, 660, "yellow")
        S.draw(22.56, 0.4, lambda: S.big("you", 830, 260, 260, "yellow"))


# ---------------------------------------------------------------- 11. this video just crossed an ocean
def finale(S):
    t = S.t
    P = seabed_page(S)
    lights(S, P, t, 7, 0.32, 15)
    land(S, 60, 170, 0.62, "green", 1)
    land(S, 890, 170, 0.62, "mint", -1)
    u = clamp((t - 23.8) / 1.3)
    card(S, 110 + 640 * u, 318 - 6 * abs(math.sin(t * 9)), 0.86)


SCENES = [dict(t0=0.0, lay="room", fn=hook, theme="sea"),
          dict(t0=2.86, lay="person", fn=fiber, theme="sea", trans="slide", dir=(-1, 0)),
          dict(t0=5.34, lay="full", fn=bounce, theme="sea"),
          dict(t0=8.42, lay="full", fn=bends, theme="sea", trans="slide", dir=(1, 0)),
          dict(t0=9.38, lay="person", fn=flash, theme="sea"),
          dict(t0=11.54, lay="full", fn=data, theme="sea"),
          dict(t0=12.66, lay="full", fn=cable, theme="sea", trans="slide", dir=(-1, 0)),
          dict(t0=15.84, lay="full", fn=floor, theme="deep", trans="glitch", glitch_out=True),
          dict(t0=17.60, lay="person", fn=most, theme="sea"),
          dict(t0=20.84, lay="full", fn=sat, theme="deep", trans="glitch"),
          dict(t0=21.72, lay="full", fn=globe, theme="sea", trans="slide", dir=(1, 0)),
          dict(t0=23.74, lay="room", fn=finale, theme="sea")]
