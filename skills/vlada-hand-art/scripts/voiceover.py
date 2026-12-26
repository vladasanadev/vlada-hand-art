#!/usr/bin/env python3
"""Text in, timeline out: for a story or script with no recording yet.

  python scripts/voiceover.py story.txt --out myvideo/       # macOS voice -> voice.wav + words.json
  python scripts/voiceover.py story.txt --voice "Ava (Premium)" --rate 170
  python scripts/voiceover.py story.txt --silent             # no voice: reading-pace timings only
  python scripts/voiceover.py --voices                       # list the voices installed on this Mac

Writes into the folder given by --out (default: next to the text):
  voice.wav   the narration (not with --silent), 48 kHz
  words.json  word timings, same format as transcribe.py, so sections can start on their words

Any other voice works the same way: save it as voice.wav (or .m4a) in the project and run transcribe.py on it.
--silent goes with a music bed in sound.json; the subtitles do the talking.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg

HERE = Path(__file__).resolve().parent


def sentences(text):
    """Split into sentences, keeping paragraph breaks as longer pauses."""
    out = []
    for para in re.split(r"\n\s*\n", text.strip()):
        parts = re.split(r"(?<=[.!?…])\s+", " ".join(para.split()))
        out += [(p, i == len(parts) - 1) for i, p in enumerate(parts) if p]
    return out


def silent_timeline(text, wps=2.5, lead=0.6):
    """Reading-pace timings: wps words a second, a beat at commas, a breath between sentences."""
    t, segs = lead, []
    for sent, para_end in sentences(text):
        words, s0 = [], t
        for w in sent.split():
            core = len(re.sub(r"\W", "", w)) or 1
            d = (0.55 + 0.08 * min(core, 12)) / wps          # long words take a little longer
            words.append({"w": w, "s": round(t, 3), "e": round(t + d, 3)})
            t += d
            if w[-1] in ",;:—-":
                t += 0.25
        segs.append({"start": round(s0, 3), "end": round(t, 3), "text": sent, "words": words})
        t += 1.1 if para_end else 0.55
    return {"duration": round(t + 0.6, 3), "segments": segs}


def write(timeline, out):
    out.write_text(json.dumps(timeline, indent=1, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("text", nargs="?", help="a .txt / .md file with the story or script")
    ap.add_argument("--out", default=None, help="folder for voice.wav and words.json (default: the text's folder)")
    ap.add_argument("--silent", action="store_true", help="no narration, just reading-pace timings")
    ap.add_argument("--wps", type=float, default=2.5, help="words per second for --silent (2.2 calm .. 3 brisk)")
    ap.add_argument("--voice", default=None, help='macOS voice, e.g. "Samantha" or "Ava (Premium)"')
    ap.add_argument("--rate", type=int, default=175, help="speaking rate, words per minute")
    ap.add_argument("--model", default="small.en", help="faster-whisper model for the word timings")
    ap.add_argument("--voices", action="store_true", help="list installed macOS voices and exit")
    a = ap.parse_args()

    if a.voices:
        subprocess.run(["say", "-v", "?"])
        return
    if not a.text:
        ap.error("give the text file")
    src = Path(a.text)
    text = re.sub(r"^#+\s*", "", src.read_text(), flags=re.M)       # markdown headings read as plain lines
    out = Path(a.out) if a.out else src.parent
    out.mkdir(parents=True, exist_ok=True)

    if a.silent:
        tl = silent_timeline(text, a.wps)
        write(tl, out / "words.json")
        print(f"{len(tl['segments'])} sentences, {tl['duration']:.1f} s -> {out / 'words.json'} (no audio)")
        return

    if not shutil.which("say"):
        sys.exit("No built-in voice here (macOS `say`). Record yourself or use any TTS, save it as voice.wav, "
                 "then: python scripts/transcribe.py voice.wav words.json   - or use --silent.")
    clean = out / ".voice_text.txt"
    clean.write_text(text)
    aiff = out / ".voice.aiff"
    cmd = ["say", "-r", str(a.rate), "-o", str(aiff), "-f", str(clean)]
    if a.voice:
        cmd[1:1] = ["-v", a.voice]
    subprocess.run(cmd, check=True)
    wav = out / "voice.wav"
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(aiff),
                    "-af", "adelay=500|500,apad=pad_dur=0.6", "-ar", "48000", "-ac", "1", str(wav)], check=True)
    aiff.unlink()
    clean.unlink()
    print("voice ->", wav, flush=True)
    subprocess.run([sys.executable, str(HERE / "transcribe.py"), str(wav), str(out / "words.json"),
                    "--model", a.model], check=True)


if __name__ == "__main__":
    main()
