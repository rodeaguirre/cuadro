"""Data explainer (16:9, 12 s): one chart, one highlighted finding, one takeaway.

The numbers below are illustrative, and the badge says so on screen. Replace
them with your own data and its source; keep the source visible.
"""
from cuadro import Video
from cuadro.components import bars, corners, counter, end_card, lower_third, title
from cuadro.ease import seg, smooth

DUR = 12.0
END = 9.5
DATA = [  # hours in a typical 8-hour workday (illustrative)
    ("Meetings", 2.6),
    ("Email & chat", 2.1),
    ("Focused work", 1.9, True),
    ("Admin", 0.8),
    ("Breaks", 0.6),
]


def build():
    v = Video("Where does a workday go?", DUR, fmt="landscape", theme="light",
              badge="ILLUSTRATIVE DATA", badge_icon="dashed", badge_until=END, music="calm", music_gain=0.8)
    v.theme = v.theme.with_(signature="Chart Minute")

    @v.scene(0, END)
    def chart(c, lt, t):
        T = c.theme
        c.rect(0, 0, c.W, c.H, fill=T["bg"])
        p = seg(t, 1.6, 4.6)
        bars(c, 160, 290, 1260, 760, DATA, p=p, value_fmt="{:.1f} h", px=38)
        # the finding: focused work, framed
        if t > 5.0:
            corners(c, 140, 290 + 2 * 94 + 6, 1290, 290 + 3 * 94 - 6, p=seg(t, 5.0, 5.4), length=50, width=8)
        # side note with a counter
        x = 1360
        c.rect(x, 290, c.W - 120, 760, fill=T["card"], outline=T["line"], width=1, r=16)
        c.text(x + 50, 360, "Focused work", 36, 600, T["muted"], anchor="lm")
        c.text(x + 50, 470, counter(24, seg(t, 5.2, 6.4), "{:.0f}%"), 140, 700, T["ink"], anchor="lm",
               tracking=-0.03)
        c.text(x + 50, 580, "of the day", 36, 600, T["muted"], anchor="lm")
        c.rect(x + 50, 630, x + 130, 638, fill=T["accent"])
        c.text(x + 50, 670, "Less than meetings,\nless than messages.", 34, 500, T["ink"], anchor="la")
        c.text(160, 800, "Source: illustrative example data. Replace with yours.", 26, 500, T["muted"], anchor="lm")

    @v.layer(0, END)
    def heading(c, lt, t):
        title(c, "Where does a workday go?", y=c.safe.top + 70, p=lt / c.theme.enter_s, px=72, panel=False)

    @v.layer(7.6, END)
    def strap(c, lt, t):
        lower_third(c, "One hour back", "Move one meeting to a message", p=smooth(seg(lt, 0, 0.3)),
                    y=c.H - c.safe.bottom - 150)

    @v.layer(END, DUR)
    def closing(c, lt, t):
        end_card(c, v.snapshot(END - 1 / 30), lt, "How much of your day is focused work?",
                 conclusion="In this example: under two hours.", y_panel=260)

    v.say(1.8, 4.4, "Eight hours, five buckets.")
    v.say(5.0, 7.4, "Focused work gets less than two.")
    for k in range(5):
        v.sfx(1.6 + 0.36 * k, "tick", 0.6)
    v.sfx(5.0, "beep", 0.8)
    v.sfx(END + 0.5, "chime", 0.6)
    return v


if __name__ == "__main__":
    build().render(test=7)
