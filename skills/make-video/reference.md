# cuadro reference for writing `video.py`

A project is a folder with `video.py` defining `build() -> Video`. Read the template that `cuadro new` copied before changing it; the four templates are in PLUGIN/cuadro/examples/.

## Timeline

```python
from cuadro import Video
from cuadro.components import title, caption, badge, data_card, bars, counter, corners, \
    lower_third, clock, freeze, rewind, fast_forward, wipe, end_card
from cuadro.ease import seg, smooth, back, cubic_bezier, lerp, with_alpha, Path2D

def build():
    v = Video("Title", 12, fmt="vertical", theme="light",          # vertical | portrait | square | landscape
              badge="EXAMPLE", badge_icon="circle", badge_until=9.5, # circle | dashed | half | square
              music="playful")                                       # playful | bright | suspense | tender | calm
    v.theme = v.theme.with_(signature="Channel name", tagline="optional line")

    @v.scene(0, 9.5)            # world space; c.view(zoom, ox, oy) to push in or pan
    def s(c, lt, t): ...        # lt = seconds since the scene started, t = video time

    @v.layer(0, 2)              # screen space, drawn over scenes
    def q(c, lt, t): title(c, "Question?", p=lt / c.theme.enter_s)

    @v.layer(9.5, 12)           # closing inside the last picture
    def end(c, lt, t): end_card(c, v.snapshot(9.5 - 1 / 30), lt, "Question to the viewer?", conclusion="The fact.")

    v.say(2, 4.5, "Caption text")         # 1–6 s, ≤ 2 lines of ~32 chars, ≤ 20 chars/s
    v.sound(5, 6.5, "door creaks")        # caption for a sound, shown in [brackets]
    v.sfx(5, "click", gain=0.8, pan=0.2)  # tick click cloth whoosh rewind clink ice beep thud pop chime step
    return v
```

## Canvas (`c`)

Sizes are pixels of the output frame (short side 1080). `c.W`, `c.H`, `c.safe.left/top/right/bottom`. Colours by role: `c.C("ink")`; roles bg, surface, card, ink, muted, line, primary, on_primary, accent (accent never for text).

`rect(x0,y0,x1,y1, fill, outline, width, r)`, `ellipse(cx,cy,rx,ry, fill, outline, width)`, `arc`, `pie`, `poly(pts, fill)`, `line(pts, color, width)`, `dashed`, `hatch`, `text(x,y, txt, px, weight, color, anchor="mm", max_width, leading, tracking)`, `text_width`, `cover(pil_image)`, `blend_layer(progress, draw_fn)` (fade panel and text together), `pixelate(block)`.

Animate with progress values: `seg(t, a, b)` gives 0..1 between a and b; pass through `smooth`, `cubic_bezier` or `back`. Components take `p` (0..1) for their entrance.

## Components

- `title(c, text, y=None, p, px=88, panel=True)` one idea, up to 3 lines
- `data_card(c, [("Label", "Value"), ...], y, p, row_h=120)`; keep it above the caption zone (bottom of card < `c.H - c.safe.bottom - 180`)
- `bars(c, x0,y0,x1,y1, [("label", value[, True to highlight])], p, value_fmt)`; `counter(value, p, fmt)` → text
- `corners(c, x0,y0,x1,y1, p)` frame what matters; `lower_third(c, name, role, p)`; `clock(c, seconds, label, highlight)`
- `fast_forward(c, factor, text)`, `rewind(c, t)`, `freeze(c, p, label)`, `wipe(c, lt)` (cut at 12/25 of its duration)
- `end_card(c, scene_image, lt, question, conclusion=None)` the recommended ending

## Checks before showing anything

- Nothing important outside the safe margins; captions and cards do not overlap (captions sit just above `c.H - c.safe.bottom`).
- Each object is recognisable at phone size; the change between stills is visible without reading.
- Badge ends before the end card (`badge_until`).
- Report warnings: fix captions that are too fast, too long or past the end.

## 3D

See PLUGIN/docs/3d.md and the `scene_3d` template: build a `World`, render frames with `FrameJob` (`python scene.py --test --width 270 --frames 0,60,110`, then `--width 540 --resume`), compose them in `video.py` with `c.cover(image)`.
