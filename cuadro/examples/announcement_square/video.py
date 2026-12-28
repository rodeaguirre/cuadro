"""Announcement (1:1, 8 s): kinetic typography for a feed post.

Short, loud and readable without sound: three beats of text, a shape that
carries the rhythm, and a date. Dark theme.
"""
import math

from cuadro import Video
from cuadro.ease import back, cubic_bezier, seg, smooth, with_alpha

DUR = 8.0
WORDS = [(0.3, "New"), (0.9, "episode"), (1.5, "every"), (2.1, "Friday.")]


def build():
    v = Video("New episode every Friday", DUR, fmt="square", theme="dark", music="bright", music_gain=0.8)

    @v.scene(0, DUR)
    def stage(c, lt, t):
        T = c.theme
        c.rect(0, 0, c.W, c.H, fill=T["bg"])
        # rotating ring keeps the beat
        r = 380 + 20 * math.sin(t * math.pi * 92 / 60)
        k = smooth(seg(t, 0, 0.6))
        for i in range(24):
            a0 = i * 15 + t * 22
            col = T["accent"] if i % 6 == 0 else with_alpha(T["line"], 255)
            c.arc(c.W / 2, c.H / 2, r * k, r * k, a0, a0 + 9, col, 10)
        # words pop in, stacked left
        y = 300
        for t0, w in WORDS:
            p = back(seg(t, t0, t0 + 0.35))
            if p > 0:
                size = 132 * min(1.0, p)
                c.text(170, y, w, size, 800, T["ink"] if w != "Friday." else T["accent"], anchor="lm",
                       tracking=-0.03)
            y += 150
        # date chip
        q = cubic_bezier(seg(t, 3.0, 3.3))
        if q > 0.01:
            x0, y0 = 170, 300 + 4 * 150 - 20
            c.rect(x0, y0 + 30 * (1 - q), x0 + 470 * q, y0 + 90 + 30 * (1 - q), fill=T["primary"], r=12)
            if q > 0.8:
                c.text(x0 + 30, y0 + 46, "Starting 9 January", 40, 600, T["on_primary"], anchor="lm")

    for t0, _ in WORDS:
        v.sfx(t0, "pop", 0.9)
    v.sfx(3.0, "chime", 0.8)
    return v


if __name__ == "__main__":
    build().render()
