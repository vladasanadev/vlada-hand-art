#!/usr/bin/env python3
"""Cuts the person out of every frame of <project>/talk.mov (Apple Vision, macOS), a few frames at a time so the disk
stays free. Writes grey masks to <project>/.cache/alpha/00000.png.

  python scripts/masks.py myvideo/ [--mode person|subject]

person: only the person with the largest face. subject: everything in front, e.g. a person holding something up.
On another system, or with another tool: write the same files yourself, white = keep, one per frame at 30 fps."""
import argparse
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import imageio_ffmpeg
from PIL import Image

CUT = Path(__file__).resolve().parent.parent / "bin/cutout"


def masks(project, mode="person"):
    p = Path(project)
    if not CUT.exists():
        sys.exit("no bin/cutout: run setup.sh on a Mac with the Xcode command line tools, or bring your own masks (see --help)")
    out, tmp, a, n = p / ".cache/alpha", p / ".cache/tmp", 0, 48
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)

    def one(f, base):
        c = f.with_name("c_" + f.name)
        subprocess.run([str(CUT), mode, str(f), str(c)], check=True)
        Image.open(c).getchannel("A").save(out / f"{int(f.stem) + base:05d}.png", compress_level=6)
        c.unlink()
        f.unlink()

    while True:
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True)
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-y", "-ss", f"{a / 30:.5f}", "-i", str(p / "talk.mov"), "-frames:v", str(n),
                        "-vf", "scale=in_color_matrix=bt709:in_range=tv,format=rgb24", "-compression_level", "1", "-start_number", "0", str(tmp / "%05d.png")], check=True)
        fs = sorted(tmp.glob("*.png"))
        with ThreadPoolExecutor(4) as ex:
            list(ex.map(lambda f: one(f, a), fs))
        a += len(fs)
        if len(fs) < n:
            break
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"{a} masks -> {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--mode", default="person", choices=["person", "subject"])
    a = ap.parse_args()
    masks(a.project, a.mode)
