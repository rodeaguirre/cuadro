"""Signed-distance toolkit in NumPy: vector helpers, primitives and image filters.

Units are metres. Functions work on batches of points p with shape (N, 3), float32.
"""
from __future__ import annotations

import numpy as np

f32 = np.float32


# ---- helpers -----------------------------------------------------------
def V(*a):
    return np.array(a, f32)


def normalize(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def length(v):
    return np.sqrt(np.sum(v * v, axis=-1))


def clamp(x, a=0.0, b=1.0):
    return np.minimum(np.maximum(x, a), b)


def smoothstep(a, b, x):
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def smin(a, b, k):
    """Smooth union of two distances."""
    h = clamp(0.5 + 0.5 * (b - a) / k)
    return b * (1 - h) + a * h - k * h * (1 - h)


def value_noise(p, s=1.0):
    """Cheap continuous pseudo-noise (sum of offset sines), about −0.6..0.6."""
    x, y, z = p[:, 0] * s, p[:, 1] * s, p[:, 2] * s
    return (np.sin(x * 1.7 + np.sin(z * 2.3) * 1.3) * np.sin(z * 1.9 + np.sin(y * 2.9)) +
            0.5 * np.sin(x * 3.9 + z * 3.1 + y * 2.7)) * 0.4


def rot_x(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], f32)


def rot_y(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], f32)


def rot_z(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], f32)


# ---- primitives --------------------------------------------------------
def sd_sphere(p, c, r):
    return length(p - c) - r


def sd_ellipsoid(p, c, r):
    q = (p - c) / r
    k0 = length(q)
    k1 = length(q / r)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)


def sd_capsule(p, a, b, ra, rb=None):
    rb = ra if rb is None else rb
    pa, ba = p - a, b - a
    h = clamp((pa @ ba) / float(ba @ ba))
    return length(pa - h[:, None] * ba) - (ra + (rb - ra) * h)


def sd_box(p, c, half):
    q = np.abs(p - c) - half
    return length(np.maximum(q, 0)) + np.minimum(np.max(q, axis=1), 0)


def sd_slab(p, c, rx, rz, h, rr, ang=0.0, waves=0.0, phase=0.0):
    """Rounded elliptical slab (slice, puddle, stain); `waves` ripples the edge."""
    q = p - c
    ca, sa = np.cos(ang), np.sin(ang)
    x = q[:, 0] * ca - q[:, 2] * sa
    z = q[:, 0] * sa + q[:, 2] * ca
    th = np.arctan2(z / rz, x / rx)
    edge = 1.0 + waves * (np.sin(th * 3 + phase) * 0.6 + np.sin(th * 7 + 2 * phase) * 0.4)
    k = np.sqrt((x / rx) ** 2 + (z / rz) ** 2) / edge
    dr = (k - 1) * min(rx, rz) + rr
    dy = np.abs(q[:, 1]) - h + rr
    return length(np.stack([np.maximum(dr, 0), np.maximum(dy, 0)], 1)) + np.minimum(np.maximum(dr, dy), 0) - rr


def seg2(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    h = clamp(((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy))
    return np.hypot(px - ax - h * dx, py - ay - h * dy)


def sd_lathe(q, ax, az, profile, thickness):
    """Oval solid of revolution (stadium footprint) with an exact distance.
    `profile` is [(radius, y), ...] up to radius ax; the long axis gets a straight stretch."""
    e = max(ax - az, 0.0)
    k = az / ax
    r = np.hypot(np.maximum(np.abs(q[:, 0]) - e, 0), q[:, 2])
    y = q[:, 1]
    d = np.full(len(q), 1e9, f32)
    for a, b in zip(profile, profile[1:]):
        d = np.minimum(d, seg2(r, y, a[0] * k, a[1], b[0] * k, b[1]))
    return d - thickness


# ---- image filters -----------------------------------------------------
def box_blur(img, r):
    if r < 1:
        return img
    r = int(r)
    out = img
    for axis in (0, 1):
        for _ in range(3):
            c = np.cumsum(np.pad(out, [(r + 1, r) if a == axis else (0, 0) for a in range(out.ndim)], mode="edge"),
                          axis=axis)
            hi = [slice(None)] * out.ndim
            lo = [slice(None)] * out.ndim
            hi[axis] = slice(2 * r + 1, None)
            lo[axis] = slice(0, -(2 * r + 1))
            out = (c[tuple(hi)] - c[tuple(lo)]) / (2 * r + 1)
    return out


def gauss(img, sigma):
    """Gaussian approximation by three box passes."""
    return box_blur(img, max(0, round(sigma * 0.58)))


def aces(x):
    """ACES filmic tone curve."""
    return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14))
