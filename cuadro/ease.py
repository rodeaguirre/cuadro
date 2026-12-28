"""Easing curves and small helpers for animation.

Every curve takes a progress value and clamps it to 0..1, so you can feed raw
`seg(t, a, b)` results without checking bounds.
"""
from __future__ import annotations

import math


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def seg(t, a, b):
    """Progress 0..1 of t between a and b (instant step if b <= a)."""
    if b <= a:
        return 1.0 if t >= b else 0.0
    return clamp((t - a) / (b - a))


def lerp(a, b, p):
    return a + (b - a) * p


def smooth(p):
    """Smoothstep."""
    p = clamp(p)
    return p * p * (3 - 2 * p)


def ease_out(p):
    p = clamp(p)
    return 1 - (1 - p) ** 3


def ease_in(p):
    p = clamp(p)
    return p ** 3


def back(p, k=1.70158):
    """Overshoot and settle."""
    p = clamp(p) - 1
    return 1 + (k + 1) * p ** 3 + k * p ** 2


def cubic_bezier(p, x1=0.2, y1=0.0, x2=0.0, y2=1.0):
    """CSS-style cubic-bezier. The default (.2, 0, 0, 1) is the house curve used by components."""
    p = clamp(p)
    if p <= 0 or p >= 1:
        return float(p)
    lo, hi = 0.0, 1.0
    for _ in range(30):
        t = (lo + hi) / 2
        x = 3 * (1 - t) ** 2 * t * x1 + 3 * (1 - t) * t ** 2 * x2 + t ** 3
        if x < p:
            lo = t
        else:
            hi = t
    t = (lo + hi) / 2
    return 3 * (1 - t) ** 2 * t * y1 + 3 * (1 - t) * t ** 2 * y2 + t ** 3


standard = cubic_bezier


def mix(c1, c2, p):
    """Interpolate two colour tuples."""
    return tuple(int(round(lerp(a, b, p))) for a, b in zip(c1, c2))


def with_alpha(c, a):
    """Same colour with alpha 0..255."""
    return (c[0], c[1], c[2], int(max(0, min(255, a))))


def rotate(x, y, ang):
    c, s = math.cos(ang), math.sin(ang)
    return x * c - y * s, x * s + y * c


class Path2D:
    """Position over time from keyframes (t, x, y), smoothly interpolated.

    >>> walk = Path2D().at(0, 100, 900).move(1.0, 2.0, 600, 900)
    >>> walk.pos(2.0)
    """

    def __init__(self):
        self.keys = []

    def at(self, t, x, y):
        self.keys.append((t, x, y))
        self.keys.sort(key=lambda k: k[0])
        return self

    def move(self, t, duration, x, y):
        px, py = self.pos(t) or (x, y)
        self.keys += [(t, px, py), (t + duration, x, y)]
        self.keys.sort(key=lambda k: k[0])
        return self

    def pos(self, t):
        if not self.keys or t < self.keys[0][0]:
            return None
        for (t0, x0, y0), (t1, x1, y1) in zip(self.keys, self.keys[1:]):
            if t0 <= t <= t1:
                p = smooth((t - t0) / (t1 - t0)) if t1 > t0 else 1
                return lerp(x0, x1, p), lerp(y0, y1, p)
        return self.keys[-1][1], self.keys[-1][2]

    def moving(self, t):
        return any(t0 <= t <= t1 and (x0, y0) != (x1, y1)
                   for (t0, x0, y0), (t1, x1, y1) in zip(self.keys, self.keys[1:]))
