# The project folder

```
myvideo/
  scenes.py        the drawing and the settings below
  words.json       word times (made by the scripts)
  talk.mov         the person, 1080x1920, 30 fps (prepare.py), or
  voice.wav        only a voice, or neither
  sound.json       music and effects, optional
  art/             your drawings and cut-outs
  .cache/alpha/    the masks of the person, one grey PNG per frame
  out/             the finished film
```

## Settings in scenes.py
| | |
| --- | --- |
| `SCENES` | list of `dict(t0, lay, fn, theme="riso", trans="cut", dir=(1, 0), dx=0, glitch_out=False)`; the first at 0, each lasts until the next |
| `END` | length of the film in seconds |
| `HOOK`, `HOOK_TO` | the first line and when the subtitles take over (default: the end of the first scene) |
| `SUBS` | the spoken words in short lines, split with a bar (below). One word here is one entry in `words.json`; `99%{2}` counts as two. Leave it out and lines are made for you |
| `PERSON_SCALE` | size of the person in `person` scenes, default 0.82 of the video; never over 1 |
| `SHADE` | `(strength, (r, g, b))` darkness over their clothes behind the subtitles, default 0.5 of the ground colour |
| `room(S)` | your own drawn room, for films with no footage; call `S.page()` where the page hangs |
| `fix_matte(rgb, a, lay)` | repairs a mask; `matte.hair_edge` and `matte.drop_plate` are there for dark rooms behind warm hair and for a chair |

```python
SUBS = "the internet|isn't in the sky|it's at the bottom|of the ocean"
```

## sound.json
```json
{"music": {"file": "bed.mp3", "start": 12.0, "under": 14},
 "sfx": [{"at": 1.02, "file": "sounds/swish.wav", "start": 0.2, "dur": 0.32, "level": -22}]}
```
`under`: how far the music sits below the voice, in LU. `level`: how loud the loudest moment of an effect is, in dB. -19 is
clear, -25 is felt more than heard. The voice is levelled to -14 LUFS and peaks are kept low enough for the apps' own
compression.

## prepare.py
`--drop 44.6-52.0` leaves out a retake, `--quiet -34` cuts more (a higher number) or less, `--speed 1.0` keeps the pace,
`--no-masks` stops before the slow part. iPhone HDR is converted to normal colour. Film vertical; a horizontal video is
cropped to the middle.

## Masks
Made with Apple Vision on macOS, about a minute for every 5 to 10 seconds of video. `scripts/masks.py myvideo/ --mode subject`
keeps what the person holds up. On another system write the same files with any tool: `.cache/alpha/00000.png`, white =
the person, 1080x1920, one for each frame.

## What it can't do
Vertical 1080x1920 only. For horizontal and square, or one long sheet with a moving camera, use
[color-ink-stop-motion](https://github.com/vladasanadev/color-ink-stop-motion).
