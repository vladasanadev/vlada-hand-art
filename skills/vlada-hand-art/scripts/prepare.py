#!/usr/bin/env python3
"""From a raw recording to a project folder: retakes and pauses cut out, 1.1x, word timings, the person cut out.

  python scripts/prepare.py raw.mov myvideo/                        video: talk.mov, words.json and the masks
  python scripts/prepare.py raw.m4a myvideo/                        only a voice: voice.wav and words.json
  python scripts/prepare.py raw.mov myvideo/ --list                 just print the words with their times, to spot retakes
  python scripts/prepare.py raw.mov myvideo/ --drop 44.6-52.0       leave a retake out (raw seconds, repeatable)

Pauses are found by loudness over 30 ms, not by word times: breaths and room noise count as pause, word ends stay whole.
The picture is only cropped to 9:16 and re-timed, never sharpened, denoised or enlarged past 1080x1920."""
import argparse
import json
import re
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np

from masks import masks
from transcribe import load_audio, show, transcribe

FF = imageio_ffmpeg.get_ffmpeg_exe()


def loudness(x, sr=16000):
    """RMS over 30 ms every 10 ms, in dB, without the hum under 90 Hz."""
    k = sr // 90
    y = x - np.convolve(x, np.ones(k) / k, mode="same")
    hop, win = sr // 100, 3 * sr // 100
    e = np.concatenate([[0], np.cumsum(y.astype(np.float64) ** 2)])
    i = np.arange(max(0, (len(y) - win) // hop)) * hop
    return 10 * np.log10((e[i + win] - e[i]) / win + 1e-10), (i + win / 2) / sr


def takes(x, words, thr=None, longest=0.16, left=0.10, drop=()):
    """[[in, out], ...] in raw seconds: the speech, with every pause over `longest` cut down to `left`."""
    db, t = loudness(x)
    total = len(x) / 16000
    if thr is None:                                     # a pause is well under the voice, but not under its quiet word ends
        thr = max(np.percentile(db, 90) - 14, np.percentile(db, 5) + 6)
    quiet, sil, i = db < thr, [], 0
    while i < len(db):
        j = i
        while j < len(db) and quiet[j]:
            j += 1
        if j > i:
            a, b = t[i] - 0.015, t[j - 1] + 0.015
            if b - a >= longest:
                sil.append((max(0, a), min(total, b)))
        i = j + 1
    keep, cur = [], 0.0
    for a, b in sil:
        if a <= 0.02:
            cur = max(0.0, b - 0.08)
            continue
        keep.append([cur, a + left / 2])
        cur = b - left / 2
    keep.append([cur, min(total, sil[-1][0] + 0.25) if sil and sil[-1][1] >= total - 0.05 else total])
    for d in drop:
        x0, x1 = (float(v) for v in d.split("-"))
        keep = [p for a, b in keep for p in ([[a, b]] if b <= x0 or a >= x1 else [[a, min(b, x0)], [max(a, x1), b]])]
    ws = [(w["s"], w["e"]) for sg in words["segments"] for w in sg["words"]]            # a click or a breath is not speech
    keep = [[round(a, 3), round(b, 3)] for a, b in keep if b - a >= 0.08 and any(min(b, e) - max(a, s) > 0.06 for s, e in ws)]
    return keep, float(thr)


def probe(src):
    return subprocess.run([FF, "-hide_banner", "-i", str(src)], capture_output=True, text=True).stderr


def cut(src, keep, out, speed, video):
    fc, lab = [], []
    for k, (a, b) in enumerate(keep):
        if video:
            fc.append(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{k}]")
            lab.append(f"[v{k}]")
        fc.append(f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={max(0, b - a - 0.012):.3f}:d=0.012[a{k}]")
        lab.append(f"[a{k}]")
    fc.append("".join(lab) + f"concat=n={len(keep)}:v={int(video)}:a=1" + ("[v0x]" if video else "") + "[a0x]")
    fc.append(f"[a0x]atempo={speed}[a]")
    enc = ["-map", "[a]", "-ar", "48000", "-c:a", "pcm_s16le"]
    if video:
        tone = ""
        if "arib-std-b67" in probe(src):                # iPhone HDR (HLG) is made to be shown as normal video: only the colours change space
            tone = "zscale=tin=bt709:pin=bt2020:min=bt2020nc:rin=tv:t=bt709:p=bt709:m=bt709:r=tv,format=yuv420p,"
            print("  HDR recording: converted to normal colour (bt709)")
        elif "smpte2084" in probe(src):
            raise SystemExit("this is PQ HDR (HDR10 / Dolby Vision): export it as SDR first, or its colours come out grey")
        fc.append(f"[v0x]setpts=PTS/{speed},fps=30,{tone}scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos+accurate_rnd+full_chroma_int,crop=1080:1920,setsar=1[v]")
        enc = ["-map", "[v]", "-c:v", "libx264", "-preset", "medium", "-crf", "8", "-pix_fmt", "yuv420p", "-x264-params",
               "colorprim=bt709:transfer=bt709:colormatrix=bt709:range=tv"] + enc
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", str(src), "-filter_complex", ";".join(fc)] + enc + [str(out)], check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("project")
    ap.add_argument("--speed", type=float, default=1.1)
    ap.add_argument("--drop", action="append", default=[], metavar="FROM-TO")
    ap.add_argument("--quiet", type=float, default=None, help="what counts as a pause, dB (default: measured)")
    ap.add_argument("--model", default="small.en")
    ap.add_argument("--lang", default="en")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--no-masks", action="store_true")
    a = ap.parse_args()
    d = Path(a.project)
    d.mkdir(parents=True, exist_ok=True)
    raw = transcribe(a.src, a.model, a.lang)
    if a.list:
        return show(raw)
    video = bool(re.search(r"Stream .*Video: (?!mjpeg|png)", probe(a.src)))
    keep, thr = takes(load_audio(a.src), raw, a.quiet, drop=a.drop)
    out = d / ("talk.mov" if video else "voice.wav")
    cut(a.src, keep, out, a.speed, video)
    print(f"{raw['duration']:.1f} s -> {sum(b - x for x, b in keep) / a.speed:.1f} s in {len(keep)} pieces at {a.speed}x (pause: under {thr:.0f} dB) -> {out}")
    w = transcribe(out, a.model, a.lang)
    (d / "words.json").write_text(json.dumps(w, indent=1, ensure_ascii=False))
    show(w)
    if video and not a.no_masks:
        masks(d)


if __name__ == "__main__":
    main()
