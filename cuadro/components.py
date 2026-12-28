"""Reusable on-screen graphics. All read colours, radii and margins from the
canvas theme and format, so they work in every preset.

Design rules baked in (see docs/process.md):
- flat panels with a 1 px border, no drop shadows;
- `accent` draws graphics only, never body text;
- one entrance for everything: `theme.enter_s` with the house curve;
- text adds what the picture cannot say; it never narrates the picture.
"""
from __future__ import annotations

from PIL import Image, ImageFilter

from .ease import clamp, cubic_bezier, with_alpha

BADGE_ICONS = ("circle", "dashed", "half", "square")


def _enter(c, p):
    e = cubic_bezier(p)
    return e, (1 - e) * c.theme.enter_offset


def _icon(c, kind, cx, cy, col, a=13):
    if kind == "circle":
        c.ellipse(cx, cy, a, outline=col, width=4.3)
    elif kind == "dashed":
        c.dashed([(cx - a, cy - a), (cx + a, cy - a), (cx + a, cy + a), (cx - a, cy + a), (cx - a, cy - a)],
                 col, 4.3, 8.1, 5.4)
    elif kind == "half":
        c.ellipse(cx, cy, a, outline=col, width=4.3)
        c.pie(cx, cy, a, a, 270, 450, col)
    elif kind == "square":
        c.rect(cx - a, cy - a, cx + a, cy + a, fill=col)


def badge(c, text, icon=None):
    """Persistent label in the top-left safe corner, e.g. "CONCEPT", "SIMULATION", "LIVE".
    Use it to tell viewers what kind of footage they are watching."""
    c.screen()
    T = c.theme
    x, y = c.safe.left, c.safe.top
    pad_icon = 70 if icon else 30
    w = c.text_width(text, 32, 600) + pad_icon + 30
    c.rect(x, y, x + w, y + 70, fill=T["ink"], r=T.radius_label)
    if icon:
        _icon(c, icon, x + 40, y + 35, T["bg"])
    c.text(x + pad_icon, y + 36, text, 32, 600, T["bg"], anchor="lm")


def title(c, text, y=None, p=1.0, px=88, panel=True, max_lines=3):
    """One idea, up to `max_lines` lines; shrinks the size until it fits."""
    if p <= 0:
        return
    c.screen()
    T = c.theme
    a, dy = _enter(c, p)
    y = c.safe.top + 90 if y is None else y
    x0, x1 = c.safe.left, c.W - c.safe.right
    pad = 32 if panel else 0
    while True:
        lines = c.wrap(text, px, 700, x1 - x0 - 2 * pad)
        if len(lines) <= max_lines or px <= 48:
            break
        px -= 4
    lh = px * 1.2
    h = len(lines) * lh + 2 * pad
    if panel:
        c.rect(x0, y + dy, x1, y + dy + h, fill=with_alpha(T["card"], 255 * a),
               outline=with_alpha(T["line"], 255 * a), width=T.border, r=T.radius_panel)
    c.text(x0 + pad, y + dy + h / 2, "\n".join(lines), px, 700, with_alpha(T["ink"], 255 * a),
           anchor="lm", leading=1.2, tracking=-0.025)


def split_caption(text, max_chars=32):
    """Split a caption into at most two balanced lines of up to `max_chars`."""
    if "\n" in text or len(text) <= max_chars:
        return text.split("\n")
    words = text.split(" ")
    best = None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        cost = max(len(a), len(b)) + (0 if len(a) <= max_chars and len(b) <= max_chars else 100)
        if best is None or cost < best[0]:
            best = (cost, [a, b])
    return best[1] if best else [text]


def caption(c, text):
    """Burned-in caption box above the bottom safe margin."""
    c.screen()
    T, cap = c.theme, c.theme.caption
    lines = split_caption(text, cap["max_chars"])[: cap["max_lines"]]
    x0, x1 = c.safe.left, c.W - c.safe.right
    y1 = c.H - c.safe.bottom
    y0 = y1 - (176 if len(lines) > 1 else 116) * cap["px"] / 44
    c.rect(x0, y0, x1, y1, fill=T["ink"], r=T.radius_label)
    c.text(x0 + 32, (y0 + y1) / 2, "\n".join(lines), cap["px"], cap["weight"], T["bg"],
           anchor="lm", leading=60 / 44)


def clock(c, seconds, label="TIME", x=None, y=None, highlight=False, hours=False):
    """Time readout panel. `highlight` uses primary fill (accent never carries text)."""
    c.screen()
    T = c.theme
    s = int(seconds)
    value = f"{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}" if hours else f"{s // 60:02d}:{s % 60:02d}"
    w = 330 if hours else 250
    x = c.W - c.safe.right - w if x is None else x
    y = c.safe.top if y is None else y
    bg, ink = (T["primary"], T["on_primary"]) if highlight else (T["card"], T["ink"])
    c.rect(x, y, x + w, y + 106, fill=bg, outline=T["line"], width=T.border, r=T.radius_panel)
    c.text(x + w / 2, y + 30, label, 24, 600, ink)
    c.text(x + w / 2, y + 70, value, 52, 700, ink)


def data_card(c, rows, y=760, p=1.0, row_h=120):
    """Label/value rows in a card: [("Visitors", "1,204"), ...]."""
    if p <= 0:
        return
    c.screen()
    T = c.theme
    a, dy = _enter(c, p)
    x0, x1 = c.safe.left, c.W - c.safe.right
    yy = y + dy
    c.rect(x0, yy, x1, yy + 40 + row_h * len(rows), fill=with_alpha(T["card"], 255 * a),
           outline=with_alpha(T["line"], 255 * a), width=T.border, r=T.radius_panel)
    for i, (label, value) in enumerate(rows):
        cy = yy + 20 + row_h / 2 + i * row_h
        c.text(x0 + 40, cy, label, 34, 600, with_alpha(T["muted"], 255 * a), anchor="lm")
        c.text(x1 - 40, cy, value, 64, 700, with_alpha(T["ink"], 255 * a), anchor="rm")
        if i < len(rows) - 1:
            c.line([(x0 + 40, cy + row_h / 2), (x1 - 40, cy + row_h / 2)], with_alpha(T["line"], 255 * a), T.border)


def bars(c, x0, y0, x1, y1, items, p=1.0, stagger=0.12, value_fmt="{:,.0f}", px=34):
    """Horizontal bar chart that grows with `p`. items: [(label, value), ...]; highlight
    one bar by passing (label, value, True)."""
    T = c.theme
    n = len(items)
    vmax = max(i[1] for i in items) or 1
    row = (y1 - y0) / n
    label_w = max(c.text_width(i[0], px, 600) for i in items) + 30
    for k, it in enumerate(items):
        label, value = it[0], it[1]
        hot = len(it) > 2 and it[2]
        q = cubic_bezier(clamp((p - k * stagger) / max(1e-6, 1 - stagger * (n - 1)))) if n > 1 else cubic_bezier(p)
        cy = y0 + row * (k + 0.5)
        bh = row * 0.56
        bx1 = x0 + label_w + (x1 - x0 - label_w - 170) * value / vmax * q
        c.text(x0, cy, label, px, 600, T["muted"], anchor="lm")
        c.rect(x0 + label_w, cy - bh / 2, max(x0 + label_w + 2, bx1), cy + bh / 2,
               fill=T["accent"] if hot else T["primary"], r=6)
        if q > 0.02:
            c.text(bx1 + 18, cy, value_fmt.format(value * q), px + 4, 700, T["ink"], anchor="lm")


def counter(value, p, fmt="{:,.0f}"):
    """Text of a number counting up to `value` as p goes 0 -> 1."""
    return fmt.format(value * cubic_bezier(p))


def corners(c, x0, y0, x1, y1, p=1.0, length=70, width=10):
    """Four accent corners drawing in: frames what the viewer should look at."""
    if p <= 0:
        return
    k = cubic_bezier(p)
    ln = length * k
    for cx, cy, dx, dy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        c.line([(cx, cy + dy * ln), (cx, cy), (cx + dx * ln, cy)], c.theme["accent"], width)


def freeze(c, p=1.0, label="PAUSE"):
    """Freeze-frame veil with a pause tag."""
    c.screen()
    T = c.theme
    a = clamp(p * 3)
    c.rect(0, 0, c.W, c.H, fill=with_alpha(T["bg"], 90 * a))
    w = c.text_width(label, 26, 600) + 110
    x, y = c.W - c.safe.right - w, c.safe.top + 130
    c.rect(x, y, x + w, y + 56, fill=with_alpha(T["primary"], 255 * a), r=T.radius_label)
    c.rect(x + 26, y + 16, x + 34, y + 40, fill=with_alpha(T["on_primary"], 255 * a))
    c.rect(x + 42, y + 16, x + 50, y + 40, fill=with_alpha(T["on_primary"], 255 * a))
    c.text(x + 72, y + 29, label, 26, 600, with_alpha(T["on_primary"], 255 * a), anchor="lm")


def _arrows(c, x, y, dirx, col, size=26):
    for k in (0, 1):
        ox = x + k * size * 1.1 * dirx
        c.poly([(ox - size * 0.6 * dirx, y - size * 0.7), (ox + size * 0.6 * dirx, y),
                (ox - size * 0.6 * dirx, y + size * 0.7)], fill=col)


def rewind(c, t):
    """Rewind effect: scan lines and a rewind icon. `t` in seconds since start."""
    c.screen()
    T = c.theme
    for i in range(14):
        yy = (i * 151 + t * 2400) % c.H
        c.rect(0, yy, c.W, yy + 6, fill=with_alpha(T["card"], 110))
    cx, cy = c.W / 2, c.H / 2 - 120
    c.rect(cx - 150, cy - 70, cx + 150, cy + 70, fill=T["ink"], r=T.radius_panel)
    _arrows(c, cx + 20, cy, -1, T["bg"], 34)


def fast_forward(c, factor, text="Time-lapse"):
    c.screen()
    T = c.theme
    x, y = c.safe.left, c.safe.top + 90
    w = c.text_width(text, 28, 600) + 150
    c.rect(x, y, x + w, y + 56, fill=T["card"], outline=T["line"], width=T.border, r=T.radius_label)
    _arrows(c, x + 34, y + 28, 1, T["accent"], 14)
    c.text(x + 72, y + 29, f"×{factor}", 28, 700, T["ink"], anchor="lm")
    c.text(x + 136, y + 29, text, 28, 600, T["ink"], anchor="lm")


def wipe(c, tl, duration=25 / 30, fps=30):
    """Full-frame accent wipe. Covers the screen at 12/25 of `duration` (cut there) and leaves."""
    c.screen()
    f = tl / duration * 25
    if f < 12:
        k = cubic_bezier(f / 12)
        x0, x1 = -200, -200 + k * (c.W + 400)
    else:
        k = cubic_bezier((f - 12) / 13)
        x0, x1 = -200 + k * (c.W + 400), c.W + 200
    c.poly([(x0, 0), (x1 + 200, 0), (x1, c.H), (x0 - 200, c.H)], fill=c.theme["accent"])


def lower_third(c, name, role=None, p=1.0, y=None):
    """Name strap for explainers and interviews."""
    if p <= 0:
        return
    c.screen()
    T = c.theme
    a, dy = _enter(c, p)
    x = c.safe.left
    y = (c.H - c.safe.bottom - 150) if y is None else y
    w = max(c.text_width(name, 52, 700), c.text_width(role or "", 32, 500)) + 96
    c.rect(x, y + dy, x + w, y + dy + (150 if role else 100), fill=with_alpha(T["card"], 255 * a),
           outline=with_alpha(T["line"], 255 * a), width=T.border, r=T.radius_panel)
    c.rect(x, y + dy, x + 8, y + dy + (150 if role else 100), fill=with_alpha(T["accent"], 255 * a))
    c.text(x + 48, y + dy + 52, name, 52, 700, with_alpha(T["ink"], 255 * a), anchor="lm", tracking=-0.02)
    if role:
        c.text(x + 48, y + dy + 108, role, 32, 500, with_alpha(T["muted"], 255 * a), anchor="lm")


def safe_guide(c):
    """Review builds only: draw the safe area."""
    c.screen()
    s = c.safe
    c.rect(s.left, s.top, c.W - s.right, c.H - s.bottom, outline=(255, 0, 120, 150), width=3)


def end_card(c, scene, tl, question, conclusion=None, signature=None, tagline=None, veil=0.62, y_panel=None):
    """Closing that stays inside the story: the last frame blurs behind a veil and a
    card asks the question (with an optional one-line conclusion above it).

    scene: PIL image of the last scene frame. tl: seconds since the closing started (2–3 s).
    signature/tagline default to the theme's. A closing on a blank page reads as a
    different video and loses the viewer, so this is the recommended ending.
    """
    T = c.theme
    signature = T.signature if signature is None else signature
    tagline = T.tagline if tagline is None else tagline
    k = cubic_bezier(min(1.0, tl / 0.4))
    small = scene.convert("RGB").resize((max(1, c.W // 3), max(1, c.H // 3)), Image.Resampling.LANCZOS)
    small = small.filter(ImageFilter.GaussianBlur(0.5 + 7 * k))
    c.img.paste(small.resize(c.img.size, Image.Resampling.BICUBIC), (0, 0))
    c.screen()
    c.rect(0, 0, c.W, c.H, fill=with_alpha(T["primary"], 255 * veil * k))
    x0, x1 = c.safe.left, c.W - c.safe.right
    y_panel = c.safe.top + (c.H - c.safe.top - c.safe.bottom) * 0.22 if y_panel is None else y_panel

    def panel(dy):
        px, pad = (96 if c.H > c.W else 80), 56
        lines = c.wrap(question, px, 700, x1 - x0 - 2 * pad)
        lh = px * 1.15
        y0 = y_panel + dy
        y = y0 + pad
        sub = []
        if conclusion:
            for part in conclusion.split("\n"):
                sub += c.wrap(part, 36, 500, x1 - x0 - 2 * pad)
            y_sub = y
            y += len(sub) * 46 + 4
            y_rule = y + 22
            y = y_rule + 8 + 44
        h = (y - y0) + len(lines) * lh - (lh - px) + pad
        c.rect(x0, y0, x1, y0 + h, fill=T["card"], outline=T["line"], width=T.border, r=T.radius_panel)
        if conclusion:
            for i, ln in enumerate(sub):
                c.text(x0 + pad, y_sub + 29 + i * 46, ln, 36, 500, T["muted"], anchor="ls")
            c.rect(x0 + pad, y_rule, x0 + pad + 80, y_rule + 8, fill=T["accent"])
        for i, ln in enumerate(lines):
            c.text(x0 + pad, y + px * 0.78 + i * lh, ln, px, 700, T["ink"], anchor="ls", tracking=-0.025)

    def sign(dy):
        y0 = c.H - c.safe.bottom - 150 + dy
        c.rect(x0, y0, x1, y0 + 150, fill=T["card"], outline=T["line"], width=T.border, r=T.radius_panel)
        c.text(x0 + 48, y0 + 75, signature, 60, 700, T["ink"], anchor="lm", tracking=-0.025)
        if tagline:
            sx = x0 + 48 + c.text_width(signature, 60, 700) + 40
            c.rect(sx, y0 + 40, sx + 1, y0 + 110, fill=T["line"])
            c.text(sx + 34, y0 + 75, tagline, 30, 500, T["muted"], anchor="lm", max_width=x1 - sx - 60)

    c.blend_layer(cubic_bezier(min(1.0, (tl - 0.15) / 0.24)) if tl > 0.15 else 0, panel)
    if signature:
        c.blend_layer(cubic_bezier(min(1.0, (tl - 0.45) / 0.24)) if tl > 0.45 else 0, sign)
