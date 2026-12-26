#!/usr/bin/env python3
"""Look at a project, then render it.

  python scripts/render.py myvideo/ check                          subtitles, scenes and sound cues, before you render
  python scripts/render.py myvideo/ board board.jpg                every scene, just after its start and at its end
  python scripts/render.py myvideo/ stills 0,1.6,8.9 look.jpg      the frames at these seconds
  python scripts/render.py myvideo/ clip 5.3 8.4 clip.mp4          a piece of the film, no sound
  python scripts/render.py myvideo/ video [out.mp4] [--jobs 4]     the whole film with voice, music and effects"""
import argparse
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "engine"))
import mix  # noqa: E402
from film import FF, FPS, Film  # noqa: E402


def board(F):
    ts = []
    for s in F.sc:
        a, b = s["t0"], s["t1"]
        ts += [a + min(0.5, (b - a) * 0.4), b - 0.07]
    return ts


def check(F):
    bad = mix.problems(F.dir, F.end)
    if F.words and F.words.lines[-1][2] > F.end + 0.02:
        bad.append(f"END is {F.end}, the last word ends at {F.words.lines[-1][2]:.2f}")
    if F.voice is None and not F.words:
        bad.append("no voice and no words.json: nothing to time the scenes to")
    for s in F.sc:
        if s["t1"] - s["t0"] > 5:
            bad.append(f"{s['t0']:.2f}: “{s['fn'].__name__}” stays {s['t1'] - s['t0']:.1f} s: give the next idea its own scene")
    kind = "a person" if F.person else "a voice" if F.voice else "no voice"
    print(f"{len(F.sc)} scenes, {F.end:.1f} s, {kind}, {len(F.words.lines) if F.words else 0} subtitle lines, {len(mix.load(F.dir).get('sfx', []))} effects")
    if F.words:
        print("  " + " | ".join(f"{t:.2f} {s}" for s, t, _ in F.words.lines))
    print("\n".join("  ! " + b for b in bad) if bad else "  nothing to fix")


def video(F, proj, out, jobs):
    out = Path(out) if out else F.dir / "out" / f"{F.dir.name}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = F.dir / ".cache/parts"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    cuts = [0.0]                                               # split where scenes change, about 3 s a piece
    for s in F.sc[1:]:
        if s["t0"] - cuts[-1] >= 3:
            cuts.append(round(s["t0"] * FPS) / FPS)
    cuts.append(F.end)
    parts = [(a, b, tmp / f"{k:03d}.mp4") for k, (a, b) in enumerate(zip(cuts, cuts[1:]))]

    def one(p):
        subprocess.run([sys.executable, __file__, str(proj), "clip", f"{p[0]:.5f}", f"{p[1]:.5f}", str(p[2])], check=True, stdout=subprocess.DEVNULL)
        print(f"  {p[0]:.1f} - {p[1]:.1f} s", flush=True)
    with ThreadPoolExecutor(jobs) as ex:
        list(ex.map(one, parts))
    (tmp / "list.txt").write_text("".join(f"file '{p[2].name}'\n" for p in parts))
    subprocess.run([FF, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"), "-c", "copy", str(tmp / "picture.mp4")], check=True)
    mix.mix(tmp / "picture.mp4", F.dir, F.voice, F.end, out)
    shutil.rmtree(tmp)
    print(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("what", choices=["check", "board", "stills", "clip", "video"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--jobs", type=int, default=max(1, min(4, (os.cpu_count() or 2) // 2)))
    ap.add_argument("--scale", type=float, default=0.35, help="size of the pictures in board / stills")
    ap.add_argument("--cols", type=int, default=6)
    a = ap.parse_args()
    F = Film(a.project)
    if a.what == "check":
        check(F)
    elif a.what in ("board", "stills"):
        ts = board(F) if a.what == "board" else [float(v) for v in a.args.pop(0).split(",")]
        out = a.args[0] if a.args else f"{a.what}.jpg"
        F.stills(ts, a.scale, a.cols).save(out, quality=92)
        print(out)
    elif a.what == "clip":
        F.clip(float(a.args[0]), float(a.args[1]), a.args[2])
        print(a.args[2])
    else:
        video(F, a.project, a.args[0] if a.args else None, a.jobs)


if __name__ == "__main__":
    main()
