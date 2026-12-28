"""Single source of timing for picture and sound (frames at 30 fps, 0-based).

Keep every event here: the 3D frames, the overlays and the score all read it,
so moving a beat moves everything together.
"""
from cuadro.studio3d import Camera

FPS = 30
TOTAL = 150                 # 3D frames (5 s)
ROLL = (15, 110)            # ball rolls between these frames
STOP = ROLL[1]              # ball touches the cup -> clink
END_S = 5.0                 # closing card starts (seconds)
DURATION = 7.5              # whole video (seconds)
X0, X1 = -0.6, 0.5        # ball path along x (metres), behind the box


def smooth(p):
    p = min(1.0, max(0.0, p))
    return p * p * (3 - 2 * p)


def ball_x(n):
    return X0 + (X1 - X0) * smooth((n - ROLL[0]) / (ROLL[1] - ROLL[0]))


def camera(n):
    """Slow lateral drift so the frame stays alive without zooming."""
    k = smooth(n / (TOTAL - 1))
    return Camera(scale=640, x=520 - 40 * k, y=1180, elevation=0.36)
