"""3D short (9:16, 7.5 s): composes the rendered frames with graphics, captions and score.

Render the frames first:  python scene.py --width 540 --resume
Then:                     cuadro render examples/scene_3d
"""
import json
from functools import lru_cache
from pathlib import Path

from PIL import Image

from cuadro import Video
from cuadro.audio import Track, bed, music_box, piano
from cuadro.components import corners, data_card, end_card, title
from cuadro.ease import seg
from timing import DURATION, END_S, FPS, ROLL, STOP, TOTAL

HERE = Path(__file__).resolve().parent
BALL = "1"


@lru_cache(maxsize=4)
def frame_image(n):
    p = HERE / "frames" / f"{n:04d}.png"
    if not p.exists():
        raise SystemExit(f"Missing {p}. Run: python scene.py --width 540 --resume")
    return Image.open(p).convert("RGB")


def hidden_frames():
    """Frames where not a single pixel of the ball is visible, read from the render records."""
    out = []
    for n in range(TOTAL):
        d = json.loads((HERE / "control" / f"{n:04d}.json").read_text(encoding="utf-8"))
        if d["visible"].get(BALL, 0) == 0:
            out.append(n)
    return out


def score(dur):
    """Music written against the timing: a piano step per roll beat, a music box at the stop."""
    tr = Track(dur)
    tr.add(bed("tender", dur) * 0.6, 0)
    notes = [65, 69, 72, 69, 67, 70, 74, 70]
    for i, f in enumerate(range(ROLL[0], STOP, 12)):
        tr.add(piano(notes[i % len(notes)], 0.5, 0.8), f / FPS, pan=-0.4 + 0.8 * i / 8, gain=0.16)
    for k, m in enumerate((77, 81, 84)):
        tr.add(music_box(m), STOP / FPS + 0.12 * k, gain=0.14)
    return tr.mix


def build():
    hidden = hidden_frames()
    secs = len(hidden) / FPS
    v = Video("Did it go behind the box?", DURATION, fmt="vertical", theme="light",
              badge="3D RE-CREATION", badge_icon="half", badge_until=END_S, audio=score)
    v.theme = v.theme.with_(signature="Tiny Physics")

    @v.scene(0, END_S)
    def picture(c, lt, t):
        c.cover(frame_image(min(TOTAL - 1, int(round(t * FPS)))))

    @v.layer(0, 1.8)
    def question(c, lt, t):
        title(c, "Did it go behind the box?", p=lt / c.theme.enter_s)

    if hidden:
        a, b = hidden[0] / FPS, (hidden[-1] + 1) / FPS

        @v.layer(a - 0.2, b + 0.4)
        def frame_box(c, lt, t):
            corners(c, 270, 800, 810, 1270, p=seg(lt, 0, 0.3))

    @v.layer(STOP / FPS + 0.2, END_S)
    def fact(c, lt, t):
        data_card(c, [("Ball out of sight", f"{secs:.1f} s"), ("Frames hidden", str(len(hidden)))], y=1190,
                  p=lt / c.theme.enter_s, row_h=100)

    @v.layer(END_S, DURATION)
    def closing(c, lt, t):
        end_card(c, v.snapshot(END_S - 1 / FPS), lt, "Would you have looked behind the box?",
                 conclusion=f"Hidden for {len(hidden)} frames.")

    v.sound(STOP / FPS, STOP / FPS + 1.2, "cup clinks")
    v.sfx(STOP / FPS, "clink", 0.8)
    v.sfx(END_S, "whoosh", 0.5)
    return v
