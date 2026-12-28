"""A scene: a list of primitives standing on the floor plane y = 0.

Axes: X right, Y up, Z away from the camera. Units in metres.
Materials are given as a hex colour, or (hex, material) with material one of
MATERIALS. Each primitive also records the current `group`, so a render can
tell how many pixels of each character or prop are visible (useful to prove an
obstacle really hides something).
"""
from __future__ import annotations

from contextlib import contextmanager

import numpy as np

from .sdf import V, length, normalize

F = np.float32
I = np.eye(3, dtype=F)
X, Y, Z = I

MATERIALS = ("matte", "cloth", "wool", "wood", "gloss", "metal", "window", "light", "screen")


def axes_along(v, ref=X):
    """Orthonormal frame whose Y follows v (for elongated solids)."""
    y = normalize(v)
    z = normalize(np.cross(Z if abs(y @ ref) > .98 else ref, y))
    return np.stack([np.cross(y, z), y, z], 1)


def srgb(hex_color):
    """Hex colour to linear RGB."""
    return (V(*bytes.fromhex(hex_color.lstrip("#"))) / 255.) ** 2.2


class World:
    def __init__(self):
        self.obj = []          # (kind, centre, half extents, rotation, colour, material, group, params)
        self.group = 0
        self.contact = []      # soft contact shadows on the floor: (x, z, rx, rz, weight)
        self.glow = {}         # object index (1-based) -> intensity multiplier

    @contextmanager
    def grouped(self, g):
        """with world.grouped(3): ... tags everything added inside as group 3."""
        prev, self.group = self.group, g
        try:
            yield self
        finally:
            self.group = prev

    def _add(self, kind, c, half, rot, mat, params):
        if isinstance(mat, str):
            mat = (mat, "matte")
        if mat[1] not in MATERIALS:
            raise ValueError(f"Unknown material {mat[1]!r}; use one of {MATERIALS}")
        self.obj.append((kind, V(*c), V(*half), np.asarray(rot, F), mat[0].lstrip("#"), mat[1], self.group, params))
        return len(self.obj)

    # ---- primitives ----------------------------------------------------
    def ellipsoid(self, c, radii, mat, rot=I):
        return self._add("e", c, radii, rot, mat, 0.)

    def sphere(self, c, r, mat):
        return self.ellipsoid(c, (r, r, r), mat)

    def box(self, c, half, mat, bevel=.009, rot=I):
        return self._add("b", c, half, rot, mat, min(bevel, min(half) * .99))

    def cylinder(self, c, radius, half_height, mat, bevel=.004, rot=I):
        return self._add("d", c, (radius, half_height, radius), rot, mat,
                         min(bevel, .99 * half_height, .99 * radius))

    def capsule(self, p, q, r, mat, r2=None):
        r2 = r if r2 is None else r2
        p, q = V(*p), V(*q)
        if length(q - p) < 1e-4:
            return self.sphere(p, r, mat)
        u = max(r, r2)
        return self._add("c", (p + q) * .5, (u, .5 * length(q - p) + u, u), axes_along(q - p), mat, (r, r2))

    def tube(self, pts, r, mat):
        for a, b in zip(pts, pts[1:]):
            self.capsule(a, b, r, mat)

    def curve(self, pts, r, mat, n=8):
        """Bezier curve through control points, built from capsules."""
        v = np.linspace(0, 1, n + 1, dtype=F)[:, None]
        p = V(*pts)
        while len(p) > 1:
            p = (1 - v) * p[:-1, None, :] + v * p[1:, None, :] if p.ndim == 2 else (1 - v) * p[:-1] + v * p[1:]
        self.tube(p[0], r, mat)

    def cone(self, c, radius, half_height, mat, top=.1, wave=0.):
        """Truncated cone with a rounded rim; `top` is the top radius ratio, `wave` frills the side."""
        return self._add("k", c, (radius * (1 + wave), half_height, radius * (1 + wave)), I, mat, (radius, top, wave))

    def leaf(self, c, half, mat, rot=I):
        """Curved thin leaf/petal/sheet."""
        return self._add("h", c, (half[0], half[1], half[2] * 2.7), rot, mat, half[2])

    # ---- extras --------------------------------------------------------
    def contact_shadow(self, x, z, rx, rz, weight=.5):
        self.contact.append((x, z, rx, rz, weight))

    def emit(self, index, intensity):
        """Make object `index` (as returned by an add call) glow."""
        self.glow[index] = intensity

    def place(self, other, at, scale=1., rot=I, origin=(0, 0, 0), group=None):
        """Copy another World into this one, moved, scaled and rotated (keeps glows and shadows)."""
        at, origin = V(*at), V(*origin)

        def co(v):
            return at + rot @ (v - origin) * scale

        base = len(self.obj)
        for kind, c, b, g, col, m, grp, a in other.obj:
            if kind == "k":
                a = (a[0] * scale, *a[1:])
            elif kind == "c":
                a = tuple(t * scale for t in a)
            else:
                a = a * scale
            self.obj.append((kind, co(c), b * scale, rot @ g, col, m, grp if group is None else group, a))
        for x, z, u, v, w in other.contact:
            q = co(V(x, 0, z))
            self.contact.append((q[0], q[2], u * scale, v * scale, w))
        self.glow.update({base + i: v for i, v in other.glow.items()})
