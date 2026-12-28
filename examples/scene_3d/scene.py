"""3D frames for the scene_3d example: a ball rolls behind a box and stops at a cup.

    python scene.py --test --width 270 --frames 0,60,110      # quick look
    python scene.py --width 540 --resume                      # all frames (resumable)

Each control/NNNN.json records how many pixels of each group are visible, which
is how video.py proves (and counts) the frames where the ball is hidden.
"""
from pathlib import Path

import numpy as np

import cuadro.studio3d as s3
from cuadro.frames import FrameJob
from cuadro.studio3d import World, render
from timing import TOTAL, ball_x, camera

HERE = Path(__file__).resolve().parent
BALL, BOX, CUP = 1, 2, 3


def world(n):
    w = World()
    with w.grouped(BOX):
        w.box((0.0, 0.24, 0.0), (0.27, 0.24, 0.2), ("d9a441", "matte"), bevel=0.02)
        w.box((0.0, 0.485, 0.0), (0.29, 0.008, 0.22), ("c48f2e", "matte"), bevel=0.006)  # lid
        w.contact_shadow(0.0, 0.0, 0.34, 0.27, 0.45)
    with w.grouped(CUP):
        w.cylinder((0.69, 0.1, 0.45), 0.085, 0.1, ("f3efe8", "gloss"), bevel=0.01)
        w.cylinder((0.69, 0.19, 0.45), 0.07, 0.012, ("4a2b1c", "matte"), bevel=0.005)    # coffee
        w.capsule((0.78, 0.06, 0.45), (0.78, 0.14, 0.45), 0.022, ("f3efe8", "gloss"))
        w.contact_shadow(0.69, 0.45, 0.13, 0.1, 0.5)
    with w.grouped(4):  # books, front left
        w.box((-0.5, 0.04, -0.42), (0.2, 0.04, 0.18), ("2f5d8a", "matte"))
        w.box((-0.48, 0.115, -0.41), (0.17, 0.035, 0.16), ("b5473a", "matte"), rot=s3.sdf.rot_y(0.12))
        w.contact_shadow(-0.5, -0.42, 0.24, 0.2, 0.5)
    with w.grouped(BALL):
        x = ball_x(n)
        r = 0.12
        w.sphere((x, r, 0.45), r, ("3fa7c7", "gloss"))
        # a stripe that turns with the roll, so motion reads as rolling, not sliding
        ang = (x - ball_x(0)) / r
        d = np.array([np.sin(ang), np.cos(ang), 0.0]) * r * 0.86
        w.capsule((x + d[0], r + d[1], 0.45 - 0.07), (x + d[0], r + d[1], 0.45 + 0.07), 0.02, ("f6f1e7", "matte"))
        w.contact_shadow(x, 0.45, 0.13, 0.1, 0.55)
    return w


def render_frame(n, width):
    res = render(world(n), camera(n), width=width, aspect=16 / 9)
    return res.image, {"visible": res.visible()}


SOURCES = [HERE / "scene.py", HERE / "timing.py"] + sorted(Path(s3.__file__).parent.glob("*.py"))

if __name__ == "__main__":
    FrameJob(HERE, TOTAL, render_frame, sources=SOURCES, width=540).cli()
