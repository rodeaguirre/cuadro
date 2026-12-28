# Video types

Four starter projects, each in `cuadro/examples/` and available with
`cuadro new <name> --type <type>`.

| Type | Example | Format | Built from |
|---|---|---|---|
| `story` | Who finished the coffee? | 9:16, 14 s | flat 2D scene, suspects, fast-forward, fact card, end card |
| `explainer` | Where does a workday go? | 16:9, 12 s | bar chart, counter, highlight corners, lower third |
| `square` | New episode every Friday | 1:1, 8 s | kinetic type, rhythm shape, date chip |
| `3d` | Did it go behind the box? | 9:16, 7.5 s | ray-marched frames, occlusion count, scored music |

## Other formats with the same parts

- **Tutorial / how-to (16:9 or 9:16):** one scene per step, `title` for the step
  number, `corners` on the part that matters, `lower_third` for the tool name.
- **Before / after:** two scenes with a `wipe` between them; cut at the frame where
  the wipe covers the screen.
- **Timeline or time-lapse:** `fast_forward` badge, `clock` panel, `rewind` to jump
  back to the key moment, `freeze` on it.
- **Quote or testimonial card (1:1 or 4:5):** `title` without panel, `end_card` with
  the attribution as `conclusion`.
- **Data update (4:5 feed):** `bars` or `data_card`, a `badge` saying whether the
  data is real or illustrative, the source in small type on screen.

## Choosing a format

| Format | Size | Use |
|---|---|---|
| `vertical` | 1080×1920 | reels, shorts, stories |
| `portrait` | 1080×1350 | feed posts |
| `square` | 1080×1080 | feed posts, ads |
| `landscape` | 1920×1080 | YouTube, presentations, web |

Safe margins in `cuadro/formats.py` keep text clear of the buttons and captions
that apps draw over the video. They are conservative; adjust per platform.
