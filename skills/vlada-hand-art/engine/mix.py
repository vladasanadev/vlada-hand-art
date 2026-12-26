"""mix.py - voice, a quiet music bed and word-matched sound effects under a finished picture.

sound.json, next to scenes.py (every key optional, files relative to the project):
{
  "music": {"file": "bed.mp3", "start": 12.0, "under": 14},
  "sfx":   [{"at": 1.02, "file": "sounds/swish.wav", "start": 0.2, "dur": 0.32, "level": -22}]
}
under: how far the music sits below the voice, in LU. level: how loud the loudest moment of the effect is, in dB."""
import json
import re
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np

FF = imageio_ffmpeg.get_ffmpeg_exe()
VOICE = -14.0                                      # LUFS


def pcm(path, start=0.0, dur=None, sr=48000):
    cmd = [FF, "-loglevel", "error", "-ss", f"{start:.3f}"] + (["-t", f"{dur:.3f}"] if dur else []) + ["-i", str(path), "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, check=True, capture_output=True).stdout, np.float32)


def peak(path, start, dur):
    """The loudest 10 ms of a slice, in dB."""
    x = pcm(path, start, dur)
    n = len(x) // 480
    return -90.0 if not n else float(20 * np.log10(np.sqrt((x[:n * 480].reshape(n, 480) ** 2).mean(1).max()) + 1e-5))


def lufs(path, start=0.0, dur=None):
    cmd = [FF, "-hide_banner", "-ss", f"{start:.3f}"] + (["-t", f"{dur:.3f}"] if dur else []) + ["-i", str(path), "-vn", "-af", "ebur128", "-f", "null", "-"]
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", subprocess.run(cmd, capture_output=True, text=True).stderr)[-1])


def load(proj):
    p = Path(proj) / "sound.json"
    return json.loads(p.read_text()) if p.exists() else {}


def problems(proj, end):
    """What would sound careless: effects on top of each other, the same one twice in a row, missing files."""
    out, root, last = [], Path(proj), None
    cues = sorted(load(proj).get("sfx", []), key=lambda c: c["at"])
    for c in cues:
        if not (root / c["file"]).exists():
            out.append(f"{c['at']:.2f}: no file {c['file']}")
        if not 0 <= c["at"] < end:
            out.append(f"{c['at']:.2f}: outside the film")
        if last and c["at"] - last["at"] < 0.24:
            out.append(f"{c['at']:.2f}: only {c['at'] - last['at']:.2f} s after the one before (leave 0.25)")
        if last and (c["file"], c.get("start", 0)) == (last["file"], last.get("start", 0)):
            out.append(f"{c['at']:.2f}: the same sound twice in a row ({c['file']})")
        last = c
    m = load(proj).get("music")
    if m and not (root / m["file"]).exists():
        out.append(f"music: no file {m['file']}")
    return out


def mix(picture, proj, voice, end, out):
    root, snd = Path(proj), load(proj)
    ins, fc, lab, n = ["-i", str(picture)], [], [], 1
    st = "aresample=48000,aformat=channel_layouts=stereo"
    if voice:
        ins += ["-i", str(voice)]
        fc.append(f"[{n}:a]highpass=f=75,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120,loudnorm=I={VOICE}:TP=-1.5:LRA=9,{st},apad,atrim=0:{end:.3f}[v]")
        lab.append("[v]")
        n += 1
    m = snd.get("music")
    if m:
        a = float(m.get("start", 0))
        gain = VOICE - float(m.get("under", 14)) - lufs(root / m["file"], a, end) if voice else VOICE - 4 - lufs(root / m["file"], a, end)
        ins += ["-stream_loop", "-1", "-ss", f"{a:.3f}", "-i", str(root / m["file"])]
        fc.append(f"[{n}:a]{st},volume={gain:.2f}dB,atrim=0:{end:.3f},afade=t=in:d=0.4,afade=t=out:st={max(0, end - 0.8):.3f}:d=0.8[m]")
        lab.append("[m]")
        n += 1
    for c in snd.get("sfx", []):
        p, a, d = root / c["file"], float(c.get("start", 0)), c.get("dur")
        ins += ["-i", str(p)]
        cut = f"atrim=start={a:.3f}" + (f":duration={d:.3f}" if d else "") + ",asetpts=PTS-STARTPTS"
        if d:
            fo = min(0.12, d / 3)
            cut += f",afade=t=out:st={d - fo:.3f}:d={fo:.3f}"
        fc.append(f"[{n}:a]{cut},{st},volume={float(c.get('level', -21)) - peak(p, a, d):.2f}dB,adelay={int(c['at'] * 1000)}:all=1[s{n}]")
        lab.append(f"[s{n}]")
        n += 1
    if not lab:
        fc.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{end:.3f}[z]")
        lab.append("[z]")
    fc.append("".join(lab) + f"amix=inputs={len(lab)}:duration=longest:normalize=0,atrim=0:{end:.3f},volume=-0.1dB,aresample=192000,"
              "alimiter=limit=0.76:level=false,aresample=48000[a]")           # room for the apps' own re-encode
    subprocess.run([FF, "-y", "-loglevel", "error"] + ins + ["-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
                    "-movflags", "+faststart", "-t", f"{end:.3f}", str(out)], check=True)
