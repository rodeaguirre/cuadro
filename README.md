# cuadro

**Code-first animated video.** Write a scene in Python and get a verified MP4 with
burned-in and sidecar captions, a cover, original synthesised sound and a
technical report. Vertical reels, square posts, 16:9 explainers and small 3D
scenes, all from the same parts.

![Frames from the four example videos](docs/img/examples.png)

- **2D motion graphics** on a supersampled canvas with a world camera (zoom, pan).
- **Components** driven by a theme: titles, captions, badges, data cards, bar charts,
  counters, lower thirds, clocks, wipes, freeze/rewind/fast-forward, end cards.
- **A small 3D studio** in NumPy: signed-distance primitives, soft sun shadows,
  occlusion, materials, depth of field, and per-object visibility counts.
- **Resumable parallel frame rendering** with a record per frame that is invalidated
  when the source changes.
- **Original sound**: instruments, effects and music beds generated in code, mixed in
  stereo and normalised to −15 LUFS.
- **A process, not just a renderer**: brief → story → three stills → 7-second test →
  master → technical check → human review. See [docs/process.md](docs/process.md).

Requires Python 3.9+, NumPy, Pillow and FFmpeg on `PATH`. Runs on CPU; uses the
NVIDIA encoder when available, otherwise libx264.

## Make a video by talking to Claude

No coding needed. In [Claude Code](https://claude.com/claude-code) (desktop app or terminal), install the plugin once:

```
/plugin install cuadro --marketplace rodeaguirre/cuadro
```

Then just ask: *"Make me a 15-second reel about why cats knock things off tables."*
Claude checks that Python and FFmpeg are installed (and offers to install them),
asks a few short questions, shows you three stills to approve, renders a
7-second test and then the final video with captions, cover and sound. Everything
runs on your computer; nothing is uploaded.

## Install as a library

```bash
git clone <this repository> cuadro
cd cuadro
python -m venv .venv
.venv/bin/pip install -e .          # Windows: .venv\Scripts\pip install -e .
```

## Quick start

```python
# hello/video.py
from cuadro import Video
from cuadro.components import title, end_card

def build():
    v = Video("Hello, cuadro", 6, fmt="vertical", theme="light", music="playful")

    @v.scene(0, 4)
    def ball(c, lt, t):
        c.ellipse(540, 1000 - 300 * abs(((lt * 1.5) % 2) - 1), 90, fill=c.C("accent"))

    @v.layer(0, 4)
    def heading(c, lt, t):
        title(c, "Hello, cuadro", p=lt / c.theme.enter_s)

    @v.layer(4, 6)
    def closing(c, lt, t):
        end_card(c, v.snapshot(4 - 1 / 30), lt, "What will you make?")

    v.say(0.5, 3.5, "A ball, a title and a question.")
    v.sfx(4, "chime")
    return v
```

```bash
cuadro stills hello 1 3 5        # direction board: three stills side by side
cuadro render hello --test 3     # short test cut
cuadro render hello              # master, captions, cover, mix, report
cuadro verify some-file.mp4      # check any video
```

Start from a template instead: `cuadro new my-video --type story|explainer|square|3d`.

## Examples

| Folder | Type | |
|---|---|---|
| [cuadro/examples/story_reel](cuadro/examples/story_reel) | 9:16 story | an everyday question answered with one number |
| [cuadro/examples/data_explainer](cuadro/examples/data_explainer) | 16:9 explainer | animated bar chart, counter, lower third |
| [cuadro/examples/announcement_square](cuadro/examples/announcement_square) | 1:1 post | kinetic typography |
| [cuadro/examples/scene_3d](cuadro/examples/scene_3d) | 9:16 3D short | ray-marched frames, occlusion proven by pixel counts, music scored to the timing |

The 3D example needs its frames first: `python cuadro/examples/scene_3d/scene.py --width 540 --resume`.

## Docs

- [The process](docs/process.md): stages, review gates and house rules
- [Video types](docs/video-types.md): what to build each kind of video with
- [Themes](docs/themes.md): palettes, fonts and your own identity
- [Sound](docs/audio.md): beds, effects, scoring and levels
- [3D](docs/3d.md): the studio, frame jobs and lessons learned
- [skills/art-direction](skills/art-direction/SKILL.md): an agent skill for the stills stage

## Tests

```bash
pip install -e .[dev]
pytest
```

## Licence

MIT. The bundled Plus Jakarta Sans font is under the SIL Open Font License
(`cuadro/fonts/OFL.txt`).
