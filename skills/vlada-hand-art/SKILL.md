---
name: vlada-hand-art
description: Vlada Hand Art - turn a spoken idea into a vertical video that looks drawn by hand with crayons, one full drawing per sentence, in stop motion. The person who filmed it sits in front of the drawing (hung as a page in their own room, or cut out standing before it); with no footage a doodle presenter does. Kid-style characters with faces, marker letters drawn stroke by stroke (no fonts), real gadget cut-outs with drawings on their screens, your own drawings brought in from a phone photo, a short POV hook and plain yellow subtitles. Works from a talking video, a voice recording or just text; renders 1080x1920 MP4 locally for Shorts, Reels and TikTok. Use whenever someone asks for "Vlada Hand Art", a hand-drawn, crayon, kids-drawing or doodle video, a drawn explainer or story with one picture per idea, wants their talking head with drawings behind it, or wants their own drawings animated into a video - even if they never name the skill. For one long sheet of notes and diagrams with a camera moving over it, use color-ink-stop-motion instead.
---

# Vlada Hand Art

Every sentence gets its own drawing, big enough to read on a phone with the sound off. Drawings are Python functions,
redrawn 10 times a second, so lines draw on, characters blink and lights run down a cable; the person runs at 30 fps
in front. Everything renders on the user's computer.

## Setup (once)

```bash
bash <skill>/setup.sh
PY=<skill>/.venv/bin/python        # scripts below are in <skill>/scripts
```

## 1. Make a project folder

| they have | run | you get |
| --- | --- | --- |
| a talking video | `$PY scripts/prepare.py raw.mov myvideo/` | pauses out, 1.1x, `talk.mov`, `words.json`, masks |
| a voice recording | `$PY scripts/prepare.py raw.m4a myvideo/` | `voice.wav`, `words.json` |
| only text | `$PY scripts/voiceover.py story.txt --out myvideo/` | a macOS voice (or `--silent`), `words.json` |

With retakes in the recording, run `prepare.py ... --list` first, read the words with their times, and pass
`--drop from-to` for every take that is said again later. Then read the final word list: it is your timeline. Fix names
the transcriber misheard in `words.json`, one entry per spoken word.

## 2. Storyboard before you draw

Read [references/style.md](references/style.md), it is what makes this look drawn and not generated. Then write one row
per idea: when it starts (the time of the word that names it), what is said, what we see, what moves, who is in it.

- **One idea, one picture.** 1.5 to 4 seconds each, 10 to 14 scenes in 30 seconds. If you need two labels to explain a
  picture, find a better picture.
- **Draw what the words mean, not the words.** "Light bounces along the inside" is a little light with legs running
  through a tube, not the text "total internal reflection".
- **Something happens in every scene**, on the word it belongs to: the bulb goes on at "on".
- **First shot**: the real thing or the clearest drawing of the whole idea, and a hook that starts with a situation
  ("POV: you find out the internet is underwater"). Last shot: the first layout again, with the story's last beat on it.
- Check facts before you draw them. A wrong number in crayon is still a wrong number.

Show the user this table and the hook before drawing when they are there to answer; if they asked for the finished
video, go on.

## 3. Draw it: scenes.py

Copy the shape of [examples/underwater-internet/scenes.py](examples/underwater-internet/scenes.py), 12 scenes that use
almost everything.

```python
from hand import *

END = 5.6                                          # the last word ends just before
HOOK = "POV: your watch\nis full of rocks"         # two short rows at most, yellow, up from the first frame
HOOK_TO = 2.4                                      # subtitles start here
SUBS = "your watch|is full of rocks|this is quartz"   # the script in short lines; leave it out for automatic ones

def hook(S):                                       # a page of 950 x 780 in the room
    clock(S, 475, 400, 260, S.t * 6)

def quartz(S):                                     # a full sheet of 1080 x 1920
    ground(S, 1330)                                # the subtitles live on it: draw above y = 1330
    rocky(S, 340, 1320, 2.0, arms="wave")
    S.draw(3.1, 0.4, lambda: S.big("quartz", 540, 420, 230))      # writes itself from 3.1 s, in 0.4 s

SCENES = [dict(t0=0.0, lay="room", fn=hook),
          dict(t0=2.4, lay="person", fn=quartz, trans="slide", dir=(-1, 0))]
```

- `lay`: `"room"` the drawing is a page on the wall behind them; `"person"` they stand in front of the drawing, bottom
  right; `"full"` only the drawing. Open and close in the room, go full when the drawing needs the space, and don't
  leave them out for more than about 8 seconds.
- `theme`: `riso`, `sea` (cream paper) for most scenes, `velvet`, `deep` (dark paper) for one or two big moments.
- `trans`: `cut` for most, `slide` for a new chapter, `glitch` into a dark sheet once or twice.
- All drawing functions: [references/drawing.md](references/drawing.md). All settings, sound and masks:
  [references/project.md](references/project.md).

**Their own drawings.** Ask if they have some. A phone photo of a drawing on white paper becomes a transparent picture
with `$PY scripts/cut_art.py photo.jpg myvideo/art/cat.png`, and `S.art(load(HERE / "art/cat.png"), x, y, w)` puts it in a
scene. Use it as it is: never redraw, trace or "clean up" somebody's drawing.

## 4. Look, fix, look again

```bash
$PY scripts/render.py myvideo/ check                    # subtitles, long scenes, sound cues
$PY scripts/render.py myvideo/ board board.jpg          # every scene at its start and its end
$PY scripts/render.py myvideo/ stills 3.0,3.2,3.4 look.jpg --scale 0.6
```

Open the pictures and look at them like a viewer would. The usual problems: a drawing hidden behind the person (they
cover about x > 480, y > 850 in `person`), text too small or too much of it, a face cut by the edge, an empty first
frame of a scene, letters touching the edge, drawings under the subtitles.

## 5. Sound, then render

`sound.json` holds a quiet music bed and the effects (schema in [references/project.md](references/project.md)). Bring
sounds the user is allowed to use; the skill ships none. An effect per idea, matched to what happens (paper for a page,
a crunch for rock), at least 0.25 s apart, never the same one twice in a row, always under the voice.

```bash
$PY scripts/render.py myvideo/ video                    # -> myvideo/out/myvideo.mp4
```

Before you hand it over, watch frames across the whole file, listen for words cut short, and check the length. Tell
the user in one line if you changed their hook or their words.
