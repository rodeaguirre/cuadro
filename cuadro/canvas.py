"""Drawing surface with 2x supersampling and a world-view transform.

Scenes draw in "world" coordinates and can zoom and pan with `view(z, ox, oy)`.
Layers (titles, captions) call `screen()` first so they stay put.
All sizes are in output pixels; the canvas multiplies by the supersampling
factor internally and downsamples in `final()`.
"""
from __future__ import annotations

import math

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .formats import Format, VERTICAL
from .theme import Theme, load

_font_cache: dict = {}


def font(path, px, weight=400):
    """Cached TrueType font; sets the weight axis when the font is variable."""
    k = (str(path), max(1, int(round(px))), int(weight))
    if k not in _font_cache:
        f = ImageFont.truetype(str(path), k[1])
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
        _font_cache[k] = f
    return _font_cache[k]


class Canvas:
    def __init__(self, fmt: Format = VERTICAL, theme: Theme | str = "light", background=None, ss=2):
        self.fmt = fmt
        self.theme = load(theme)
        self.W, self.H = fmt.width, fmt.height
        self.safe = fmt.safe
        self.s = ss
        bg = self.theme["bg"] if background is None else background
        self.img = Image.new("RGB", (self.W * ss, self.H * ss), tuple(bg[:3]))
        self.d = ImageDraw.Draw(self.img, "RGBA")
        self.view()

    # ---- view ----------------------------------------------------------
    def view(self, z=1.0, ox=0.0, oy=0.0):
        """World -> screen: X = (x - ox) * z."""
        self.z, self.ox, self.oy = z, ox, oy

    def screen(self):
        self.view()

    def P(self, x, y):
        return ((x - self.ox) * self.z * self.s, (y - self.oy) * self.z * self.s)

    def L(self, v):
        return v * self.z * self.s

    def _w(self, width):
        return max(1, int(round(self.L(width)))) if width else 0

    def C(self, role):
        """Theme colour by role name."""
        return self.theme[role]

    # ---- shapes --------------------------------------------------------
    def rect(self, x0, y0, x1, y1, fill=None, outline=None, width=0, r=0):
        x0, x1 = min(x0, x1), max(x0, x1)
        y0, y1 = min(y0, y1), max(y0, y1)
        a, b = self.P(x0, y0), self.P(x1, y1)
        if r > 0:
            rr = min(self.L(r), (b[0] - a[0]) / 2, (b[1] - a[1]) / 2)
            self.d.rounded_rectangle([a, b], radius=max(0, rr), fill=fill, outline=outline, width=self._w(width))
        else:
            self.d.rectangle([a, b], fill=fill, outline=outline, width=self._w(width))

    def ellipse(self, cx, cy, rx, ry=None, fill=None, outline=None, width=0):
        ry = rx if ry is None else ry
        self.d.ellipse([self.P(cx - rx, cy - ry), self.P(cx + rx, cy + ry)], fill=fill, outline=outline,
                       width=self._w(width))

    def arc(self, cx, cy, rx, ry, start, end, color, width=3):
        self.d.arc([self.P(cx - rx, cy - ry), self.P(cx + rx, cy + ry)], start, end, fill=color, width=self._w(width))

    def pie(self, cx, cy, rx, ry, start, end, fill):
        self.d.pieslice([self.P(cx - rx, cy - ry), self.P(cx + rx, cy + ry)], start, end, fill=fill)

    def poly(self, pts, fill=None, outline=None, width=0):
        q = [self.P(x, y) for x, y in pts]
        self.d.polygon(q, fill=fill)
        if outline and width:
            self.d.line(q + [q[0]], fill=outline, width=self._w(width), joint="curve")

    def line(self, pts, color, width=3):
        self.d.line([self.P(x, y) for x, y in pts], fill=color, width=self._w(width), joint="curve")

    def dashed(self, pts, color, width=3, dash=18, gap=12):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            dl = math.hypot(x1 - x0, y1 - y0)
            n = 0.0
            while n < dl:
                e = min(dl, n + dash)
                self.line([(x0 + (x1 - x0) * n / dl, y0 + (y1 - y0) * n / dl),
                           (x0 + (x1 - x0) * e / dl, y0 + (y1 - y0) * e / dl)], color, width)
                n = e + gap

    def dashed_ellipse(self, cx, cy, rx, ry, color, width=3, n=16):
        for i in range(n):
            a0 = 360 * i / n
            self.arc(cx, cy, rx, ry, a0, a0 + 360 / n * 0.55, color, width)

    def hatch(self, x0, y0, x1, y1, color, width=4, step=26):
        """45° hatching clipped to a rectangle (e.g. a hidden or redacted zone)."""
        x0, x1 = min(x0, x1), max(x0, x1)
        y0, y1 = min(y0, y1), max(y0, y1)
        c = x0 - y1
        while c < x1 - y0:
            pts = [(px, py) for px, py in ((x0, x0 - c), (x1, x1 - c), (y0 + c, y0), (y1 + c, y1))
                   if x0 - 1e-6 <= px <= x1 + 1e-6 and y0 - 1e-6 <= py <= y1 + 1e-6]
            pts = sorted(set(pts))
            if len(pts) >= 2:
                self.line([pts[0], pts[-1]], color, width)
            c += step

    # ---- text ----------------------------------------------------------
    def font(self, px, weight=400):
        return font(self.theme.font, px * self.z * self.s, weight)

    def wrap(self, txt, px, weight, max_width):
        f = self.font(px, weight)
        out = []
        for para in txt.split("\n"):
            line = ""
            for w in para.split(" "):
                test = (line + " " + w).strip()
                if line and f.getlength(test) > self.L(max_width):
                    out.append(line)
                    line = w
                else:
                    line = test
            out.append(line)
        return out

    def text(self, x, y, txt, px=40, weight=400, color=None, anchor="mm", max_width=None,
             leading=1.22, tracking=0.0):
        """Draw text; returns its height. `anchor` follows Pillow (l/m/r + a/m/s/d).
        `tracking` (em) applies to left-anchored text."""
        color = self.theme["ink"] if color is None else color
        lines = self.wrap(txt, px, weight, max_width) if max_width else txt.split("\n")
        lh = px * leading
        n = len(lines)
        y0 = y - (n - 1) * lh / 2 if anchor[1] == "m" else (y - (n - 1) * lh if anchor[1] in "sd" else y)
        f = self.font(px, weight)
        for i, ln in enumerate(lines):
            if tracking and anchor[0] == "l":
                cx, step = x, tracking * px
                for ch in ln:
                    self.d.text(self.P(cx, y0 + i * lh), ch, font=f, fill=color, anchor="l" + anchor[1])
                    cx += f.getlength(ch) / (self.s * self.z) + step
            else:
                self.d.text(self.P(x, y0 + i * lh), ln, font=f, fill=color, anchor=anchor)
        return n * lh

    def text_width(self, txt, px, weight):
        return self.font(px, weight).getlength(txt) / (self.s * self.z)

    # ---- images --------------------------------------------------------
    def paste(self, im, x, y):
        """Paste an image (already at supersampled scale) with its corner at world (x, y)."""
        px, py = self.P(x, y)
        self.img.paste(im, (int(px), int(py)), im if im.mode == "RGBA" else None)

    def cover(self, im, box=None):
        """Fill the whole canvas with an image (cropped to fit). `box` crops the source first,
        which gives an optical zoom without re-rendering."""
        im = im.convert("RGB")
        if box is None:
            w, h = im.size
            target = self.W / self.H
            if w / h > target:
                nw = h * target
                box = ((w - nw) / 2, 0, (w + nw) / 2, h)
            else:
                nh = w / target
                box = (0, (h - nh) / 2, w, (h + nh) / 2)
        self.img.paste(im.resize(self.img.size, Image.Resampling.BICUBIC, box=box))

    def blur_background(self, radius):
        self.img = self.img.filter(ImageFilter.GaussianBlur(radius * self.s))
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def crop(self, x0, y0, x1, y1):
        a, b = self.P(x0, y0), self.P(x1, y1)
        return self.img.crop((int(a[0]), int(a[1]), int(b[0]), int(b[1])))

    def blend_layer(self, progress, draw):
        """Draw a whole layer and blend it over what is below by `progress` (0..1).

        Pillow ignores the alpha of text colours, so fading a panel with its text
        needs this: `draw(dy)` receives the entrance offset (enter_offset -> 0)."""
        if progress <= 0.001:
            return
        base = self.img.copy()
        draw((1 - progress) * self.theme.enter_offset)
        if progress < 0.999:
            self.img = Image.blend(base, self.img, progress)
            self.d = ImageDraw.Draw(self.img, "RGBA")

    def pixelate(self, block=24):
        w, h = self.img.size
        b = max(1, int(block * self.s))
        small = self.img.resize((max(1, w // b), max(1, h // b)), Image.Resampling.BOX)
        self.img.paste(small.resize((w, h), Image.Resampling.NEAREST))

    def final(self):
        return self.img.reduce(self.s) if self.s > 1 else self.img
