"""film.py - puts the drawn scenes, the person (if there is footage) and the yellow subtitles together, frame by frame.

A project is a folder:
  scenes.py      the drawing: SCENES, END, and optionally HOOK, HOOK_TO, SUBS, PERSON_SCALE, SHADE, fix_matte()
  words.json     word timings (scripts/transcribe.py, voiceover.py or prepare.py)
  talk.mov       optional: the person talking, 1080x1920, 30 fps, with masks in .cache/alpha/00000.png (prepare.py)
  voice.wav      optional: just a voice, when there is no footage

Layouts: "room"   the drawing hangs in the room as a page, the person sits in front of it
         "person" the drawing fills the frame, the person stands in front of it, cut out
         "full"   only the drawing
Drawings advance 10 times a second, like a camera over a desk; the person runs at 30 fps."""
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import skia
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import ink  # noqa: E402
import props  # noqa: E402
from ink import Ink  # noqa: E402

W, H, FPS, HOLD = 1080, 1920, 30, 10              # HOLD: drawings a second
FF = imageio_ffmpeg.get_ffmpeg_exe()
PAGE = (54, 104, 1004, 884)                       # where the page hangs in the room: 950 x 780
YELLOW = (250, 246, 140)
FONTS = ("Helvetica Neue", "Helvetica", "Arial", "Liberation Sans", "Nimbus Sans", "DejaVu Sans")
CUBIC = skia.SamplingOptions(skia.CubicResampler.CatmullRom())
MIP = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
TO_RGB = "scale=in_color_matrix=bt709:in_range=tv:flags=accurate_rnd+full_chroma_int+full_chroma_inp+bicubic,format=rgb24"
TO_YUV = "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+full_chroma_inp+bicubic,format=yuv420p"


def toimg(a):
    if a.shape[2] == 3:
        a = np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])
    return skia.Image.fromarray(np.ascontiguousarray(a), colorType=skia.kRGBA_8888_ColorType)


def hang(S, img):
    """The page on the wall of a drawn room (its paper has its grain already)."""
    S.c.drawRect(skia.Rect.MakeLTRB(*PAGE), skia.Paint(ImageFilter=skia.ImageFilters.DropShadowOnly(0, 10, 16, 16, skia.Color(60, 8, 24, 90))))
    S.c.drawImage(img, PAGE[0], PAGE[1])
    S.real(lambda c, p: c.drawImage(img, PAGE[0], PAGE[1], skia.SamplingOptions(), p))


class Words:
    """Plain yellow subtitles: one size, one short line at a time, hard cut. No shadow, glow, outline or box.

    spec: the whole script cut into lines with "|", e.g. "the internet|isn't in the sky". Every spoken word is one word
    here too; when a word on screen is said as several ("99%" = ninety nine percent, heard as 2), write 99%{2}."""
    SIZE, TRACK, WIDE = 66, -0.045, 900

    def __init__(self, spec, words, cx=540, cy=1452):
        ws = [w for sg in words["segments"] for w in sg["words"]]
        self.cx, self.cy, self.lines, i = cx, cy, [], 0
        for g in (spec.split("|") if spec else self.split(words)):
            shown, i0 = [], i
            for tok in g.split():
                m = re.match(r"(.+)\{(\d+)\}(.*)$", tok)
                shown.append(m[1] + m[3] if m else tok)
                i += int(m[2]) if m else 1
            if i > len(ws):
                raise SystemExit(f"subtitles: ran out of spoken words at the line “{g}”\n{self.help(ws)}")
            s = " ".join(shown)
            if self.width(s) > self.WIDE:
                raise SystemExit(f"subtitles: “{s}” is too long for one line, split it with |")
            self.lines.append((s, ws[i0]["s"], ws[i - 1]["e"]))
        if i != len(ws):
            raise SystemExit(f"subtitles: SUBS has {i} words, the voice has {len(ws)}\n{self.help(ws)}")

    def help(self, ws):
        a = " | ".join(f"{s} ({t:.2f})" for s, t, _ in self.lines)
        return f"  lines so far: {a}\n  spoken: {' '.join(w['w'] for w in ws)}"

    def split(self, words):
        """No SUBS given: short lines of up to four words, cut at pauses and punctuation."""
        out = []
        for sg in words["segments"]:
            line = []
            for w in sg["words"]:
                k = re.sub(r"^\W+|[^\w%']+$", "", w["w"]).lower() or w["w"]
                if line and (len(line) == 4 or self.width(" ".join(line + [k])) > 700):
                    out.append(" ".join(line))
                    line = []
                line.append(k)
                if re.search(r"[.,!?;:]$", w["w"]):
                    out.append(" ".join(line))
                    line = []
            if line:
                out.append(" ".join(line))
        return out

    def font(self):
        f = skia.Font(ink.face(*FONTS), self.SIZE)
        f.setSubpixel(True)
        f.setEdging(skia.Font.Edging.kAntiAlias)
        return f

    def width(self, s):
        return self.font().measureText(s) + self.TRACK * self.SIZE * (len(s) - 1)

    def put(self, c, s, y):
        f, x = self.font(), self.cx - self.width(s) / 2
        for ch in s:
            c.drawString(ch, x, y, f, skia.Paint(AntiAlias=True, Color=skia.Color(*YELLOW)))
            x += f.measureText(ch) + self.TRACK * self.SIZE

    def draw(self, c, t):
        for k, (s, a, b) in enumerate(self.lines):
            nxt = self.lines[k + 1][1] if k + 1 < len(self.lines) else 1e9
            if a - 0.04 <= t < min(nxt - 0.04, b + 0.7):
                return self.put(c, s, self.cy + self.SIZE * 0.35)


class Hook(Words):
    """The hook line: the same plain yellow, one or two short rows, up from the very first frame, still."""

    def __init__(self, text, cx=540, cy=1440):
        self.rows, self.cx, self.cy = text.split("\n"), cx, cy
        if len(self.rows) > 2 or any(self.width(r) > self.WIDE for r in self.rows):
            raise SystemExit(f"hook: two short rows at most (put \\n where it breaks): {text!r}")

    def draw(self, c, t):
        for k, r in enumerate(self.rows):
            self.put(c, r, self.cy + self.SIZE * (0.35 + 1.16 * (k - (len(self.rows) - 1) / 2)))


def glitch(a, seed):
    r = np.random.default_rng(seed)
    out = a.copy()
    for _ in range(9):
        y = int(r.integers(0, H - 60))
        h = int(r.integers(14, 130))
        out[y:y + h] = np.roll(out[y:y + h], int(r.integers(-120, 120)), 1)
    out[..., 0] = np.roll(out[..., 0], 14, 1)
    out[..., 2] = np.roll(out[..., 2], -14, 1)
    return out


class Film:
    def __init__(self, proj):
        self.dir = Path(proj).resolve()
        if not (self.dir / "scenes.py").exists():
            raise SystemExit(f"{proj}: no scenes.py yet, that is the drawing (see SKILL.md, step 3)")
        spec = importlib.util.spec_from_file_location("scenes", self.dir / "scenes.py")
        self.m = m = importlib.util.module_from_spec(spec)
        m.HERE = self.dir
        spec.loader.exec_module(m)
        self.sc = [dict(s) for s in m.SCENES]
        for a, b in zip(self.sc, self.sc[1:]):
            a["t1"] = b["t0"]
        self.sc[-1]["t1"] = self.end = m.END
        for k, s in enumerate(self.sc):
            if s["lay"] not in ("room", "person", "full") or s["t1"] <= s["t0"] or (k == 0 and s["t0"] != 0):
                raise SystemExit(f"SCENES[{k}]: check lay ('room', 'person', 'full') and t0 (first scene at 0, then rising): {s}")
        self.talk = self.dir / "talk.mov"
        self.person = self.talk.exists()
        if self.person and not (self.dir / ".cache/alpha/00000.png").exists():
            raise SystemExit("talk.mov has no masks yet: python scripts/masks.py <project>")
        self.voice = self.talk if self.person else next((p for p in (self.dir / f"voice.{x}" for x in ("wav", "m4a", "mp3", "aiff")) if p.exists()), None)
        w = self.dir / "words.json"
        self.words = Words(getattr(m, "SUBS", None), json.loads(w.read_text())) if w.exists() else None
        self.hook = Hook(m.HOOK) if getattr(m, "HOOK", None) else None
        self.hook_to = getattr(m, "HOOK_TO", self.sc[0]["t1"]) if self.hook else 0
        self.scale = getattr(m, "PERSON_SCALE", 0.82)
        self.cache, self.wall = {}, {}

    def scene(self, t):
        return next((k for k, s in enumerate(self.sc) if s["t0"] <= t < s["t1"]), len(self.sc) - 1)

    def draw(self, fn, w, h, theme, ts, seed):
        S = Ink(w, h, theme, ts, seed=seed)
        S.person = self.person
        fn(S)
        return toimg(S.array())

    def room(self, k, ts):
        """No footage: a drawn room with the page of scene k on the wall and a drawn presenter in front of it."""
        img = self.sheet(k, ts)

        def fn(S):
            S.page = lambda: hang(S, img)
            getattr(self.m, "room", props.room)(S)
        if (k, ts) not in self.wall:
            self.wall = {(k, ts): self.draw(fn, W, H, self.sc[k].get("theme", "riso"), ts, 900 + k)}
        return self.wall[k, ts]

    def sheet(self, k, ts):
        """The drawing of scene k at (held) time ts, as a skia image."""
        s = self.sc[k]
        key = (k, round(ts, 3))
        if key not in self.cache:
            if len(self.cache) > 3:
                self.cache.clear()
            w, h = (PAGE[2] - PAGE[0], PAGE[3] - PAGE[1]) if s["lay"] == "room" else (W, H)
            self.cache[key] = self.draw(s["fn"], w, h, s.get("theme", "riso"), ts, k + 1)
        return self.cache[key]

    def frame(self, f, rgb=None, alpha=None):
        """Frame f as RGB uint8. rgb, alpha: the person's frame and mask (None when there is no footage)."""
        t = f / FPS
        k = self.scene(t)
        s = self.sc[k]
        n = int((t - s["t0"]) * HOLD + 1e-6)
        ts = s["t0"] + n / HOLD
        img = self.sheet(k, ts)
        surf = skia.Surface(W, H)
        c = surf.getCanvas()
        lay, tr, person = s["lay"], s.get("trans", "cut"), None
        if lay != "full" and self.person:
            a = np.clip((alpha.astype(np.float32) / 255 - 0.30) / 0.62, 0, 1)
            if hasattr(self.m, "fix_matte"):
                a = self.m.fix_matte(rgb, a, lay)
            px = np.empty((H, W, 4), np.uint8)
            px[..., :3] = (self.clean(rgb, a) + 0.5).clip(0, 255).astype(np.uint8)
            px[..., 3] = (a * 255 + 0.5).astype(np.uint8)
            px[..., :3] = self.shade(px[..., :3], s)
            person = skia.Image.fromarray(px, colorType=skia.kRGBA_8888_ColorType)
        if lay == "room" and not self.person:
            c.drawImage(self.room(k, ts), 0, 0)
        elif lay == "room":
            c.drawImage(toimg(self.shade(rgb, s)), 0, 0)
            c.drawRect(skia.Rect.MakeLTRB(*PAGE), skia.Paint(ImageFilter=skia.ImageFilters.DropShadowOnly(0, 12, 20, 20, skia.Color(0, 0, 0, 150))))
            c.drawImage(img, PAGE[0], PAGE[1])
            self.shadowed(c, person, 0, 0, 1.0)
        else:
            if tr == "slide" and n < 2 and k:                                  # the next sheet is laid on top
                p = self.sc[k - 1]
                te = p["t0"] + int((p["t1"] - p["t0"] - 0.02) * HOLD) / HOLD
                c.drawImage(self.sheet(k - 1, te) if p["lay"] != "room" else toimg(rgb) if self.person else self.room(k - 1, te), 0, 0)
                dx, dy = s.get("dir", (1, 0))
                q = (0.46, 0.09)[n]
                c.save()
                c.translate(dx * W * q, dy * H * q)
                c.rotate((3.0, -0.8)[n] * (dx or 1))
                c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(ImageFilter=skia.ImageFilters.DropShadowOnly(-10 * dx, 6, 26, 26, skia.Color(40, 0, 10, 150))))
                c.drawImage(img, 0, 0)
                c.restore()
            else:
                c.drawImage(img, 0, 0)
            if person:
                self.shadowed(c, person, W - W * self.scale + s.get("dx", 0), H - H * self.scale, self.scale)
        if lay == "full" and (tr == "glitch" and (t - s["t0"]) * FPS < 2.5 or s.get("glitch_out") and (s["t1"] - t) * FPS < 2.2):
            a = glitch(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType), f)
            c.drawImage(toimg(a[..., :3]), 0, 0)
        if t < self.hook_to:
            self.hook.draw(c, t)
        elif self.words:
            self.words.draw(c, t)
        return surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3]

    def shade(self, rgb, s):
        """The light falls off over the clothes, well under the face, so plain yellow words read over a white tee."""
        k, col = getattr(self.m, "SHADE", (0.5, ink.THEMES[s.get("theme", "riso")]["ground"]))
        y0, y1 = (1270, 1420) if s["lay"] == "room" else (1230, 1420)
        if s["lay"] == "person":                                               # (scaled down, so it stands lower)
            y0, y1 = (y0 - H + H * self.scale) / self.scale, (y1 - H + H * self.scale) / self.scale
        g = np.clip((np.arange(H, dtype=np.float32) - y0) / (y1 - y0), 0, 1)
        g = (k * g * g * (3 - 2 * g))[:, None, None]
        out = rgb.copy()
        i = int(y0)
        out[i:] = (rgb[i:] * (1 - g[i:]) + np.array(col, np.float32) * g[i:] + 0.5).astype(np.uint8)
        return out

    @staticmethod
    def clean(rgb, a):
        """Hair edges carry the room behind them: where the mask is soft, take the colour of the hair next to it.
        Everything the mask is sure about (the face, the clothes, a prop) is untouched."""
        out = rgb.astype(np.float32)
        soft = (a > 0) & (a < 0.985)
        if not soft.any():
            return out
        core = (a >= 0.985).astype(np.float32)
        q = 4
        small = np.dstack([out[::q, ::q] * core[::q, ::q, None], core[::q, ::q] * 255])
        im = skia.Image.fromarray(np.ascontiguousarray(small.astype(np.uint8)), colorType=skia.kRGBA_8888_ColorType)
        s = skia.Surface(W, H)
        s.getCanvas().scale(q, q)
        s.getCanvas().drawImage(im, 0, 0, skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(ImageFilter=skia.ImageFilters.Blur(4, 4)))
        b = s.toarray(colorType=skia.kRGBA_8888_ColorType).astype(np.float32)
        ok = soft & (b[..., 3] > 6)
        k = (1 - a[ok] ** 1.5)[:, None]
        out[ok] = out[ok] * (1 - k) + b[..., :3][ok] * k
        return out

    @staticmethod
    def shadowed(c, im, x, y, k):
        c.save()
        c.translate(x, y)
        c.scale(k, k)
        c.drawImage(im, 0, 0, MIP, skia.Paint(ImageFilter=skia.ImageFilters.DropShadowOnly(-12, 8, 18, 18, skia.Color(30, 0, 10, 105))))
        c.drawImage(im, 0, 0, CUBIC if k != 1 else skia.SamplingOptions())
        c.restore()

    def reader(self, f0, n):
        """(frame number, the person's frame, their mask) for n frames from f0; Nones when there is no footage."""
        if not self.person:
            yield from ((f, None, None) for f in range(f0, f0 + n))
            return
        p = subprocess.Popen([FF, "-loglevel", "error", "-ss", f"{f0 / FPS:.5f}", "-i", str(self.talk), "-frames:v", str(n), "-vf", TO_RGB,
                              "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
        last = None
        for f in range(f0, f0 + n):
            b = p.stdout.read(W * H * 3)
            if len(b) == W * H * 3:
                last = np.frombuffer(b, np.uint8).reshape(H, W, 3)
            if last is None:
                raise SystemExit(f"talk.mov has no 1080x1920 frame at {f / FPS:.2f} s")
            g = f
            while not (m := self.dir / f".cache/alpha/{g:05d}.png").exists():
                g -= 1
            yield f, last, np.asarray(Image.open(m))
        p.stdout.close()
        p.wait()

    # ---- what the scripts call
    def stills(self, times, scale=0.5, cols=4):
        """One picture with the frames at these times side by side."""
        ims = [self.frame(*x) for t in times for x in self.reader(int(t * FPS + 1e-6), 1)]
        w, h = int(W * scale), int(H * scale)
        cols = min(cols, len(ims))
        o = Image.new("RGB", (cols * (w + 8) - 8, -(-len(ims) // cols) * (h + 8) - 8), "white")
        for i, im in enumerate(ims):
            o.paste(Image.fromarray(im).resize((w, h), Image.LANCZOS), ((i % cols) * (w + 8), (i // cols) * (h + 8)))
        return o

    def clip(self, t0, t1, out, crf=12):
        """The film from t0 to t1, no sound."""
        f0, f1 = int(round(t0 * FPS)), int(round(min(self.end, t1) * FPS))
        enc = subprocess.Popen([FF, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf", TO_YUV,
                                "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-x264-params", "colorprim=bt709:transfer=bt709:colormatrix=bt709:range=tv", str(out)], stdin=subprocess.PIPE)
        for x in self.reader(f0, f1 - f0):
            enc.stdin.write(self.frame(*x).tobytes())
        enc.stdin.close()
        if enc.wait():
            raise SystemExit(f"ffmpeg could not write {out}")
        return f1 - f0
