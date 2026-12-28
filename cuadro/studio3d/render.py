"""CPU ray-marcher for World scenes: orthographic camera, sun shadow map,
screen-space contact occlusion, materials, bloom, depth of field, filmic tone map.

    from cuadro.studio3d import World, Camera, Lighting, render
    w = World(); w.sphere((0, .2, 0), .2, ("e4572e", "gloss"))
    res = render(w, Camera(scale=900, y=1300, elevation=.35), width=720, aspect=16/9)
    res.image.save("still.png")

Speed (one process): roughly 1–6 s per frame at 720 px wide depending on how
much of the frame the objects cover. Render video frames at 720 px and let the
compositor scale them; use `cuadro.frames.FrameJob` to spread frames over cores.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import numpy as np
from PIL import Image

from .sdf import V, aces, clamp, gauss, length, normalize, sd_box, sd_capsule, smoothstep, value_noise
from .world import F, I, X, Y, Z, srgb

PI = np.pi


@dataclass
class Camera:
    """Orthographic camera. `scale` is pixels per metre and (x, y) the screen position
    of the world origin, both measured in a frame 1080 pixels wide. `elevation` tilts it
    down (radians; 0 = level, PI/2 = top view)."""
    scale: float = 600.
    x: float = 540.
    y: float = 1500.
    elevation: float = .3

    def basis(self):
        a = max(self.elevation, .005)
        d = V(0, -np.sin(a), np.cos(a))
        return F(self.scale), F(self.x), F(self.y), d, np.cross(d, X)


def planks(hex_color="b47b58", board=(1.52, .215), angle=.27):
    """Wooden floor shader."""
    base = srgb(hex_color)

    def shade(p, esc):
        x, y, z = p.T
        u, v = (x + angle * z) / board[0], (z - angle * x) / board[1]
        u = u + np.floor(v) * .387
        g = np.floor(u) * 19 + np.floor(v) * 47
        grain = np.sin(v * 57 + .8 * np.sin(v * 27) + 2 * value_noise(p, 6) + g)
        joint = np.minimum(abs((u + .5) % 1 - .5) * board[0], abs((v + .5) % 1 - .5) * board[1])
        tone = (.92 + .115 * np.cos(g) + .057 * grain + .07 * value_noise(p, 65)) * (.63 + .37 * smoothstep(0, .0035 / esc, joint))
        return base * tone[:, None]
    return shade


def solid_floor(hex_color="d9d4cc"):
    c = srgb(hex_color)
    return lambda p, esc: np.broadcast_to(c, p.shape).copy()


def sky(top="203461", horizon="71485b"):
    """Backdrop for the 'window' material: gradient by height."""
    a, b = srgb(top), srgb(horizon)
    return lambda p: a + b * clamp(1.6 - p[:, 1])[:, None]


@dataclass
class Lighting:
    sun: tuple = (-.68, 1., -.62)                    # direction towards the sun (y > 0)
    sun_color: tuple = (1.05, .9, .74)
    ambient: tuple = (.23, .18, .19)
    sky_fill: tuple = (.21, .23, .31)                # from above
    front_fill: tuple = ((.26, .19, .135), (.35, .45, -1.))
    side_fill: tuple = ((.29, .34, .49), (.9, .4, .52))
    lamp: tuple | None = ((1.09, 1.52, 1.6), (1.72, .76, .25))   # (position, colour) point light
    specular: tuple = (1.77, 1.26, .78)
    rim: tuple = (.51, .31, .16)
    floor: Callable = field(default_factory=planks)
    backdrop: Callable = field(default_factory=sky)
    extra: Callable | None = None                    # f(p, n) -> rgb added to the ambient term
    dof: tuple | None = (1.7, 3.1, 1.9)              # blur from z_near to z_far, max radius (px at 1080)
    bloom: bool = True
    exposure: float = .78
    vignette: float = .18
    grain: float = .005
    shadow_min: tuple = (-2.8, -2.7)                 # floor area (x, z) covered by the sun shadow map
    shadow_size: float = 8.

    def sun_vec(self):
        s = V(*self.sun)
        return s / s[1]

    def sun_dir(self):
        return normalize(self.sun_vec())


NIGHT = dict(sun_color=(1.41, .92, .49))


@dataclass
class Result:
    image: Image.Image
    ids: np.ndarray        # per pixel: 0 floor, i = object index (1-based)
    groups: np.ndarray     # per pixel: group of the visible object

    def visible(self):
        """Pixels per group: proves what the viewer can actually see."""
        g, n = np.unique(self.groups, return_counts=True)
        return {int(a): int(b) for a, b in zip(g, n)}


CORNERS = V(*[[a, b, c] for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)])


def _project(p, cam):
    px, cx, cy, _, U = cam
    return np.stack([cx + px * (p @ X), cy - px * (p @ U)], -1)


def _bounds(obj, sun, esc, cam, sol, offset):
    _, c, b, r, *_ = obj
    pts = c + (CORNERS * b) @ r.T
    if sun:
        uv = (pts[:, [0, 2]] - pts[:, 1:2] * sol[[0, 2]] + offset) * esc
    else:
        uv = _project(pts, cam) * esc
    return (*np.floor(uv.min(0) - 1).astype(int), *np.ceil(uv.max(0) + 1).astype(int))


def _intersect(obj, o, d, lim, sun):
    """Indices, depths and normals of rays hitting one primitive (inside its box)."""
    kind, c, b, r, color, mat, g, a = obj
    p = (o - c) @ r
    v = d @ r
    if kind == "e":
        vo, po = v / b, p / b
        aa = np.sum(vo * vo, 1)
        h = -np.sum(vo * po, 1) / aa
        delta = (1 - np.sum((po + vo * h[:, None]) ** 2, 1)) / aa
        t = h - np.sqrt(np.maximum(0, delta))
        j = np.flatnonzero((delta > 0) & (t > 0) & (t < lim))
        if sun or not len(j):
            return j, t[j], None
        return j, t[j], normalize((p[j] + v[j] * t[j, None]) / (b * b)) @ r.T
    inv = 1. / np.where(abs(v) < 1e-8, 1e-8, v)
    lo, hi = (-b - p) * inv, (b - p) * inv
    tin = np.minimum(lo, hi).max(1)
    tout = np.minimum(lim, np.maximum(lo, hi).min(1))
    ix = np.flatnonzero((tin < tout) & (tin > 0))
    if not len(ix):
        return ix, tin[ix], None
    if kind == "c":
        h = b[1] - b[0]

        def field_(q):
            return sd_capsule(q, -h * Y, h * Y, *a)
    elif kind == "k":
        radius, rel, wave = a
        red = min(.1 * radius, .15 * b[1])
        slope = (1 - rel) * radius / (2 * b[1])

        def field_(q):
            rr = np.hypot(q[:, 0], q[:, 2])
            u = np.cos(np.arctan2(q[:, 0], q[:, 2]) * 10)
            ra = radius * wave * u
            dr = (rr - radius + slope * (q[:, 1] + b[1]) - ra * (rr / radius) + red) / np.sqrt(1 + slope ** 2)
            dy = np.abs(q[:, 1]) - (b[1] - red) + .48 * (radius * wave - ra) * rr / radius
            return (np.hypot(np.maximum(dr, 0), np.maximum(dy, 0)) + np.minimum(0, np.maximum(dr, dy)) - red) * .8
    elif kind == "h":
        def field_(q):
            u, vv, w = q[:, 0] / b[0], q[:, 1] / b[1], q[:, 2] / a
            f = w - .69 * u * u + .65 * vv * vv + .29 * np.exp(-np.abs(u) * 15)
            return (np.sqrt((np.abs(u) + .27 * vv * vv) ** 2 + vv * vv + f * f) - 1) * a * .94
    elif kind == "d":
        def field_(q):
            dx = np.hypot(q[:, 0], q[:, 2]) - b[0] + a
            dy = np.abs(q[:, 1]) - b[1] + a
            return np.hypot(np.maximum(0, dx), np.maximum(0, dy)) + np.minimum(0, np.maximum(dx, dy)) - a
    else:
        def field_(q):
            return sd_box(q, V(0, 0, 0), b - a) - a
    t, end = tin[ix], tout[ix]
    act = np.arange(len(ix))
    hit = np.zeros(len(ix), bool)
    eps = min(.00085 if sun else .00038, min(b) * .09)
    for _ in range(32):
        k = ix[act]
        dist = field_(p[k] + v[k] * t[act, None])
        ok = dist < eps
        hit[act[ok]] = True
        t[act] += .96 * dist
        act = act[(~ok) & (t[act] < end[act])]
        if not len(act):
            break
    j = ix[hit]
    t = t[hit]
    if sun or not len(j):
        return j, t, None
    q = p[j] + v[j] * t[:, None]
    if kind in ("h", "k"):
        n = normalize(np.stack([field_(q + .00045 * ax) - field_(q - .00045 * ax) for ax in I], 1))
    elif kind == "b":
        n = normalize(q - np.clip(q, a - b, b - a))
    elif kind == "d":
        rad = np.hypot(q[:, 0], q[:, 2])
        n = q * np.maximum(0, 1 - (b[0] - a) / np.maximum(rad, 1e-9))[:, None]
        n[:, 1] = q[:, 1] - np.clip(q[:, 1], a - b[1], b[1] - a)
        n = normalize(n)
    else:
        n = q.copy()
        n[:, 1] -= clamp(q[:, 1], -h, h)
        n = normalize(n)
        n[:, 1] -= np.where(abs(q[:, 1]) < h, (a[1] - a[0]) / (2 * h), 0)
        n = normalize(n)
    return j, t, n @ r.T


def _rays(w, y0, y1, esc, cam, sun, sol=None, origin=None):
    yy, xx = np.mgrid[y0:y1, 0:w].astype(F) + .5
    if sun:
        o = sol * 9 + (xx[..., None] / esc + origin[0]) * X + (yy[..., None] / esc + origin[1]) * Z
        return o, np.broadcast_to(-sol, o.shape)
    px, cx, cy, D, U = cam
    o = -D * 32 + X * ((xx[..., None] / esc - cx) / px) + U * ((cy - yy[..., None] / esc) / px)
    return o, np.broadcast_to(D, o.shape)


def _trace(job):
    sun, w, h, y0, y1, items, esc, cam, sol, origin = job
    o, d = _rays(w, y0, y1, esc, cam, sun, sol, origin)
    t = -o[:, :, 1] / d[:, :, 1]
    if not sun:
        nor = np.broadcast_to(Y, d.shape).copy()
        ids = np.zeros(t.shape, np.int32)
    for num, obj, (l, u, r, bt) in items:
        sl = np.s_[max(0, u - y0):min(y1, bt) - y0, max(0, l):min(w, r)]
        width = min(w, r) - max(0, l)
        act, z, n = _intersect(obj, o[sl].reshape(-1, 3), d[sl].reshape(-1, 3), t[sl].ravel(), sun)
        if len(act):
            a, c = np.divmod(act, width)
            t[sl][a, c] = z
            if not sun:
                nor[sl][a, c] = n
                ids[sl][a, c] = num
    if sun:
        return 9 - t
    return t, nor, ids


def _pass(world, width, height, mapper, sun, cam, light):
    sol = light.sun_vec()
    origin = V(*light.shadow_min)
    if sun:
        esc = min(width, 960) / 4.3 * 8 / light.shadow_size
        w = h = int(light.shadow_size * esc)
    else:
        esc = width / 1080
        w, h = width, height
    table = [(i, obj, _bounds(obj, sun, esc, cam, sol, -origin)) for i, obj in enumerate(world.obj, 1)]
    jobs = []
    for y0 in range(0, h, 96):
        y1 = min(y0 + 96, h)
        items = [(i, o, b) for i, o, b in table if b[2] > 0 and b[0] < w and b[1] < y1 and b[3] > y0]
        jobs.append((sun, w, h, y0, y1, items, esc, cam, sol, origin))
    out = list(mapper(_trace, jobs))
    if sun:
        return np.vstack(out), esc, -origin
    return tuple(np.vstack(part) for part in zip(*out))


def _shadow(p, n, smap, sol):
    heights, esc, offset = smap
    q = p + n * .005
    uv = (q[:, [0, 2]] - q[:, 1:2] * sol[[0, 2]] + offset) * esc
    h, w = heights.shape
    a, b = uv.T

    def tap(u, v):
        return heights[clamp(v, 0, h - 1).astype(np.int32), clamp(u, 0, w - 1).astype(np.int32)]
    block = clamp(tap(a, b) - q[:, 1], .0, 2.5)
    radius = 1.25 + esc * .18 * block
    s = np.zeros(len(p), F)
    for i in range(21):
        r = radius * F((i / 21) ** .5)
        diff = tap(a + r * F(np.sin(2.4 * i)), b + r * F(np.cos(2.4 * i))) - q[:, 1]
        s += smoothstep(.001, .009 + 1 / esc + r / esc, diff)
    return clamp(1 - s / 21.)


def _occlusion(p, n, w):
    """Contact occlusion sampled on a spiral in screen space."""
    ac = np.zeros(p.shape[:2], F)
    for i in range(20):
        r = (.005 + .067 * (i / 20) ** 2) * w
        ax, ay = int(round(r * np.cos(i * 2.4))), int(round(r * np.sin(i * 2.4)))
        v = np.roll(p, (ay, ax), (0, 1)) - p
        ln = length(v)
        ac += clamp((v * n).sum(2) / (ln + .0004) - .08) * clamp(1 - ln / .46)
    return np.maximum(.33, 1 - 3.8 * gauss(ac / 20, 2.65 * w / 1080))


def _shade(p, n, ids, ao, esc, pal, smap, D, light):
    albedo, kinds = pal
    color = albedo[ids]
    m = kinds[ids]
    floor = ids == 0
    if floor.any():
        color[floor] = light.floor(p[floor], esc)
    x, y, z = p.T
    soft = (m == "cloth") | (m == "wool")
    color[soft] *= (1 + .13 * value_noise(p[soft], 535) + .06 * value_noise(p[soft], 121))[:, None]
    wool = m == "wool"
    color[wool] *= (.97 + .043 * np.sin(445 * x[wool] + 6 * np.sin(y[wool] * 183)))[:, None]
    wood = m == "wood"
    color[wood] *= (1 + .19 * value_noise(p[wood] * V(.18, 2, 1), 46))[:, None]
    L = light.sun_dir()
    sun = _shadow(p, n, smap, light.sun_vec())
    nl = clamp(.09 + .91 * (n @ L))
    up = clamp(.5 + .5 * n[:, 1])
    (fc, fd), (sc, sd) = light.front_fill, light.side_fill
    side = clamp(n @ normalize(V(*sd)))
    amb = V(*light.ambient) + V(*light.sky_fill) * up[:, None]
    amb = amb + V(*fc) * clamp(n @ normalize(V(*fd)))[:, None]
    amb = amb + V(*sc) * side[:, None]
    if light.lamp:
        pos, col = light.lamp
        delta = V(*pos) - p
        lamp = (.32 + .68 * clamp((n * normalize(delta)).sum(1))) / (1 + 3 * (delta ** 2).sum(1))
        amb = amb + V(*col) * lamp[:, None]
    if light.extra:
        amb = amb + light.extra(p, n)
    total = amb * ao[:, None] ** 1.52
    total = total + V(*light.sun_color) * (sun * nl * (.42 + .58 * ao))[:, None]
    out = color * total
    nv = clamp(n @ (-D))
    metal = m == "metal"
    shiny = (m == "gloss") | metal
    ks = np.where(shiny, .83, np.where(soft, .014, .055)).astype(F)
    out += V(*light.specular) * (ks * sun * clamp(n @ normalize(L - D)) ** np.where(shiny, 105, 43).astype(F))[:, None]
    out += V(*light.rim) * (((1 - nv) ** 3) * ao * (.13 + .87 * side))[:, None]
    if metal.any():
        rr = D + 2 * n[metal] * nv[metal, None]
        env = V(.28, .23, .22) + V(.82, .69, .57) * smoothstep(.01, .28, rr[:, 1])[:, None]
        env = env + V(2.35, 1.92, 1.36) * smoothstep(.14, .052, abs(rr[:, 1] - .43))[:, None]
        out[metal] = out[metal] * .28 + env * color[metal] * ao[metal, None]
    window = m == "window"
    if window.any():
        out[window] = light.backdrop(p[window])
    out[m == "light"] = color[m == "light"] * 7
    out[m == "screen"] = color[m == "screen"] * 2.7
    return out


def _compose(world, cam, res, smap, light):
    t, n, ids = res
    h, w = t.shape
    esc = w / 1080
    o, d = _rays(w, 0, h, esc, cam, False)
    p = o + d * t[..., None]
    del o, d
    ao = _occlusion(p, n, w)
    base = p[:, :, 1] < .035
    px, pz = p[base, 0], p[base, 2]
    cont = np.ones_like(px)
    for x, z, rx, rz, weight in world.contact:
        cont *= 1 - weight * np.exp(-((px - x) / rx) ** 2 - ((pz - z) / rz) ** 2)
    ao[base] *= cont
    colors = np.stack([V(0, 0, 0)] + [srgb(obj[4]) for obj in world.obj]) if world.obj else V(0, 0, 0)[None]
    for i, k in world.glow.items():
        colors[i] *= k
    pal = colors, np.array(["floor"] + [obj[5] for obj in world.obj])
    groups = np.array([0] + [obj[6] for obj in world.obj])[ids]
    col = np.empty_like(p)
    for i in range(0, h, 80):
        j = np.s_[i:i + 80]
        col[j] = _shade(p[j].reshape(-1, 3), n[j].reshape(-1, 3), ids[j].ravel(), ao[j].ravel(),
                        esc, pal, smap, cam[3], light).reshape(-1, w, 3)
    if light.bloom:
        col += .36 * gauss(np.maximum(col - 1.2, 0), 6 * esc) + .28 * gauss(np.maximum(col - 1.15, 0), 24 * esc)
    img = col
    if light.dof:
        z0, z1, k = light.dof
        coc = smoothstep(z0, z1, p[:, :, 2]) * k
        prev, img = col, col.copy()
        for a, b in zip([0, 1.5, 4, 9], [1.5, 4, 9, 20]):
            sig = gauss(col, b * esc)
            sel = (coc >= a) & (coc < b)
            kk = (coc[sel] - a) / (b - a)
            img[sel] = prev[sel] * (1 - kk[:, None]) + sig[sel] * kk[:, None]
            prev = sig
    img = aces(img * light.exposure) ** (1 / 2.2)
    if light.vignette:
        yy, xx = np.ogrid[0:h, 0:w]
        img *= (1 - light.vignette * (((xx / w - .51) / .77) ** 2 + ((yy / h - .55) / .79) ** 2))[..., None]
    if light.grain:
        img += np.random.default_rng(60).normal(0, light.grain, img.shape).astype(F)
    return Image.fromarray((clamp(img) * 255 + .5).astype("uint8")), groups


def render(world, camera=None, width=720, aspect=16 / 9, lighting=None, mapper=map):
    """Render a World. `aspect` is height / width (16/9 for vertical video).
    `mapper` can be a pool's map to split bands across processes."""
    camera = camera or Camera()
    light = lighting or Lighting()
    cam = camera.basis()
    height = int(round(width * aspect))
    smap = _pass(world, min(width, 960), height, mapper, True, cam, light)
    res = _pass(world, width, height, mapper, False, cam, light)
    img, groups = _compose(world, cam, res, smap, light)
    return Result(img, res[2], groups)
