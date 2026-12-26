#!/bin/bash
# One-time setup: a private Python env (Skia, NumPy, Pillow, a bundled ffmpeg, faster-whisper) and, on macOS, the
# Apple Vision cut-out helper (bin/cutout) that lifts a person out of their video.
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
PY="${PYTHON:-python3}"
"$PY" -c 'import sys; sys.exit(sys.version_info < (3, 10))' || { echo "needs Python 3.10 or newer (PYTHON=/path/to/python3 bash setup.sh)" >&2; exit 1; }
[ -x "$DIR/.venv/bin/python" ] || "$PY" -m venv "$DIR/.venv"
"$DIR/.venv/bin/pip" install -q --disable-pip-version-check -r "$DIR/requirements.txt"
mkdir -p "$DIR/bin"
if [ "$(uname)" = "Darwin" ] && xcode-select -p >/dev/null 2>&1; then
  swiftc -O -swift-version 5 -o "$DIR/bin/cutout" "$DIR/cutout/cutout.swift"
else
  echo "note: cutting a person out of their video needs macOS and the Xcode command line tools (xcode-select --install)." >&2
  echo "      Everything else works without them: drawings, voice, subtitles, your own drawings." >&2
fi
echo "ready: $DIR/.venv/bin/python $DIR/scripts/render.py $DIR/examples/underwater-internet board board.jpg"
