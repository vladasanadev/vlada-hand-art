#!/usr/bin/env python3
"""Word timings for a voice, with local faster-whisper (free, offline after the first model download).

  python scripts/transcribe.py voice.wav myvideo/words.json [--model small.en] [--lang en]

Writes words.json ({"segments": [{"start", "end", "text", "words": [{"w", "s", "e"}]}]}) and prints every word with its
time, to start each scene on the word that names it. Whisper mishears names: fix the text in words.json by hand, but
keep one entry per spoken word."""
import argparse
import json
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np


def load_audio(path, sr=16000):
    raw = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def tidy(words):
    """One entry per spoken word: "99" "%" becomes "99%", a dash on its own goes."""
    out = []
    for w in words:
        k = w.word.strip()
        if any(c.isalnum() for c in k) or not out:
            out.append(dict(w=k, s=round(w.start, 3), e=round(w.end, 3)))
        elif k[:1] in "%°€£$":
            out[-1].update(w=out[-1]["w"] + k, e=round(w.end, 3))
    return out


def transcribe(src, model="small.en", lang="en"):
    from faster_whisper import WhisperModel
    segments, info = WhisperModel(model, device="cpu", compute_type="int8").transcribe(
        load_audio(src), language=lang, word_timestamps=True, beam_size=5, condition_on_previous_text=False)
    segs = [dict(start=round(s.start, 3), end=round(s.end, 3), text=s.text.strip(), words=tidy(s.words or [])) for s in segments]
    return dict(duration=round(info.duration, 3), segments=segs)


def show(words):
    for s in words["segments"]:
        print("  " + "  ".join(f"{w['s']:.2f} {w['w']}" for w in s["words"]))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--model", default="small.en", help="small.en | medium.en | large-v3 (slow); without .en for other languages")
    ap.add_argument("--lang", default="en")
    a = ap.parse_args()
    d = transcribe(a.src, a.model, a.lang)
    Path(a.out).write_text(json.dumps(d, indent=1, ensure_ascii=False))
    show(d)
