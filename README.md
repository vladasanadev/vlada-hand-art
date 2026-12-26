<div align="center">

# Vlada Hand Art

**Say an idea. Get it back as a crayon stop-motion video.**<br>
An agent skill for Claude Code (and any agent that reads `SKILL.md`). One drawing per sentence, you in front of it,
plain yellow subtitles. Renders on your laptop, free.

<img src="assets/hook.gif" width="31%" alt="a doodle presenter in a pink room, a drawing of the ocean on the wall, the cloud gets crossed out">&nbsp;
<img src="assets/bounce.gif" width="31%" alt="a small light with legs bounces through a glass fiber, then round its bends">&nbsp;
<img src="assets/ocean.gif" width="31%" alt="on dark blue paper a pink ship lays a cable past a whale">

`npx skills add vladasanadev/vlada-hand-art`

</div>

---

I make videos about how hardware works, drawn the way a kid would draw it. This is that style as a skill: give Claude
your recording, a voice note or a paragraph, and it storyboards the idea, draws every scene in code, puts you in front
of it and cuts the pauses.

Every line above is drawn by a Python function. No generated images, and no font in the drawings: the letters are pen
strokes.

## What goes in

| you have | what you get |
| --- | --- |
| **a video of you talking** | you, cut out, in front of the drawings; the first page hangs in your own room |
| **a voice note** | the same film with a doodle presenter instead of you |
| **a paragraph** | a free macOS voice reads it, or it stays silent with subtitles |
| **your own drawings** | a phone photo of a drawing on paper becomes a character in the film |

## Install

```bash
npx skills add vladasanadev/vlada-hand-art
```

or copy it into `~/.claude/skills/` with the bundled installer:

```bash
npx github:vladasanadev/vlada-hand-art
```

or by hand:

```bash
git clone https://github.com/vladasanadev/vlada-hand-art
cp -r vlada-hand-art/skills/vlada-hand-art ~/.claude/skills/
```

On first use it builds its own Python environment (`setup.sh`).

## Use it

> Make a Vlada Hand Art video from `take.mov`. Hook: "POV: you find out the internet is underwater".

> Turn this paragraph into a hand-drawn video, no footage: *"Your watch has a rock in it..."*

> Here are three photos of my drawings. Make them the characters.

You get a storyboard, then pictures of every scene to check, then the film.

<img src="assets/board.jpg" alt="all twelve scenes of the example, each at its start and its end">

The film above is [examples/underwater-internet](skills/vlada-hand-art/examples/underwater-internet/scenes.py): 25 seconds,
12 scenes, one Python file.

## The cast

They blink, hold things, get angry and wear hats. Everything can have a face.

<img src="assets/cast.jpg" alt="a doodle engineer, a quartz crystal, an angry chip, a lobster with a guitar, a light bulb, a battery, a clock, a laptop, a phone and a tuning fork">

## House rules

The skill follows a short list of rules about what makes a drawing look made by a person
([style.md](skills/vlada-hand-art/references/style.md)):

- one idea, one picture, very little text
- letters are drawn, never typed
- nothing pulses, zooms or bounces to look alive; things move because of the story
- no tape, stickers or borders around real objects
- subtitles are plain yellow: one size, one line, no glow
- nobody's face gets filtered

<!--
## Drawn by me

Put pictures in the art/ folder, then list them here and remove the comment marks around this section:

<img src="art/first-drawing.jpg" width="400" alt="what it shows">
-->

## Without an agent

```bash
cd skills/vlada-hand-art && bash setup.sh
PY=.venv/bin/python
$PY scripts/render.py examples/underwater-internet board board.jpg      # look at it
$PY scripts/render.py examples/underwater-internet video                # render it, a minute or two

$PY scripts/prepare.py take.mov myvideo/                                # your turn: pauses cut, words timed, you cut out
$PY scripts/cut_art.py photo.jpg myvideo/art/cat.png                    # a drawing on paper -> a transparent picture
```

Then write `myvideo/scenes.py` ([drawing functions](skills/vlada-hand-art/references/drawing.md),
[settings and sound](skills/vlada-hand-art/references/project.md)).

## Needs

- Python 3.10+. Node only for the installers: 22.20+ for `npx skills`, 18+ for the bundled one.
- macOS with the Xcode command line tools to cut you out of your video, and for the free voice. The drawings, subtitles and
  sound are plain Python, but I have only run them on a Mac.
- Your own music and sound effects. None are included.

## Its sister

[color-ink-stop-motion](https://github.com/vladasanadev/color-ink-stop-motion) draws one long sheet of notes and diagrams
with a camera moving over it, in any format. This one tells a story, one full drawing at a time, vertical.

## License

The code is MIT. The pictures in [`art/`](art) are mine: please ask first. Made by
[@vladasanadev](https://github.com/vladasanadev). If you make something with it, tag me, I'd love to see it.
