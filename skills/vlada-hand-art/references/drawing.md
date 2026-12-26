# Drawing functions

`from hand import *` gives you everything here, plus `np`, `math` and `skia`. A scene is `def name(S):`. `S.t` is the time
in seconds of the whole film, `S.W, S.H` the size of the sheet (950 x 780 in the room, 1080 x 1920 otherwise), y goes down.

**Colours** by name: `main` (the lead pen), `red pink rose orange yellow gold green mint sky blue violet steel skin white
dark ground soil paper`, or any `(r, g, b)`. **Fills**: `"yellow"` or `["yellow"]` felt tip, `("sky", 0.45)` crayon covering 45 %
of the paper, `["orange", ("red", 0.6)]` crayon over felt tip.

## Lines and shapes
| | |
| --- | --- |
| `S.line(pts, col, w, curve=False, closed=False)` | a stroke through points, `curve=True` smooth |
| `S.shape(pts, fill, line="main", w=7, curve=False)` | a closed outline with a fill; covers what is behind it. `line=None` for no outline |
| `S.circle(x, y, r, fill, line, w, ry=None)`, `S.rect(x0, y0, x1, y1, fill, line, w, r=0)`, `S.dot(x, y, r, col)` | |
| `S.arrow(p0, p1, col, w, bend=0)`, `S.rays(x, y, r0, r1, n)`, `S.bolt(x, y, s)` | |
| `S.star(x, y, r, col)`, `S.heart(x, y, s, col)`, `S.note(x, y, s, col, two=False)`, `S.twinkle(x, y, r, col)` | |
| `ell(cx, cy, rx, ry, a0, a1)`, `rrect(x0, y0, x1, y1, r)`, `catmull(pts)` | points of an ellipse or arc, a rounded box, a smooth curve |

## Letters
| | |
| --- | --- |
| `S.big("me", x, y, size, "pink", "main")` | thick marker letters over one highlighter swipe, centred on x, y = baseline; `None` for no swipe |
| `S.text("8 mm", x, y, size, col, align="l", hl=None)` | a thinner handwritten line |

The pen knows A-Z, a-z, 0-9 and `, . ! ? ' - + = × ÷ / : % ~`. Add a letter in `engine/pen.py`: it is a list of strokes.

## Time
| | |
| --- | --- |
| `S.draw(t0, dur, fn)` | everything `fn` draws appears stroke by stroke from `t0`, nothing before it |
| `if S.t > 3.2:` | put something down at 3.2 s |
| `with S.at(x, y, s, rot):` | draw around (0, 0), moved, scaled and turned |

Line wobble is fixed per stroke, so nothing shimmers. For movement change the coordinates with `S.t`.

## Characters and things
| | |
| --- | --- |
| `girl(S, x, y, s, look, mouth_, arm_l, arm_r, hair, jacket, glasses)` | the doodle engineer, (x, y) = waist, 520 tall; arms are lists of points; change her colours to make someone else |
| `presenter(S)` | the same person standing in for missing footage in a `person` scene. Draws nothing when there is footage |
| `rocky(S, x, y, s, mood, mouth_, look, arms, hat)` | quartz crystal, (x, y) = feet. arms: `down up hips wave tada point` |
| `chip(S, x, y, s, mood)`, `lobster(S, x, y, s, guitar=True)`, `bulb(S, x, y, s, on)`, `battery(S, x, y, s)` | |
| `clock(S, x, y, r, sec)`, `watch(S, x, y, r, inside)`, `fork(S, x, y, s, amp, phase)`, `can(S, x, y, s)` | |
| `phone(S, x, y, s, screen)`, `laptop(S, x, y, s, screen)` | `screen` draws in it, around (0, 0) |
| `palm(S, x, y, d)`, `finger(S, x, y, s)`, `chopsticks(S, x, y, s)`, `zigs(S, x, y, r)` | hands and vibration marks |
| `ground(S, 1330, seed, buried)` | the dark ground under a full sheet, with `rocks`, `parts` or `sea` buried in it |
| `eyes(S, x, y, gap, r, look, blinks(S.t), mood)`, `mouth(S, x, y, w, kind)` | a face for anything. mood: `happy angry wow sleep squeeze`; kind: `smile open o wavy flat` |
| `limb(S, pts)`, `hand(S, x, y)`, `shoe(S, x, y, d)` | arms and legs for anything |

## Pictures
| | |
| --- | --- |
| `S.art(load(path), x, y, w, rot)` | your own drawing, cut out by `scripts/cut_art.py`; inside `S.draw` it is wiped on like a marker |
| `S.img(load(path), x, y, w, rot)` | a real photo cut-out with a soft shadow, no outline; the paper grain stays off it |
| `gadget(S, load(path), (x0, y0, x1, y1), x, y, w, inside)` | a photo of a device; the box is its screen in the photo, `inside()` draws on that screen, 200 units wide |

Load pictures once, at the top of `scenes.py`: `CAT = load(HERE / "art/cat.png")`. `HERE` is the project folder.

## A look of your own
```python
THEMES["forest"] = dict(THEMES["riso"], ground=(18, 62, 44), soil=(40, 104, 74), edge=("green", "mint"))
```
`paper`, `main`, `ground`, `soil`, `edge` change the most.
