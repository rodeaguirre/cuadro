"""Story reel (9:16, 14 s): a small everyday mystery answered with one fact.

Pattern: a question the viewer has asked themselves -> a scene with suspects
and a bit of tension -> the answer as a single number -> a closing question
inside the scene. Everything is drawn in code; nothing is filmed.

    cuadro stills examples/story_reel 1 6 11     # direction board
    cuadro render examples/story_reel --test 7   # test cut
    cuadro render examples/story_reel            # master
"""
import math

from cuadro import Video
from cuadro.components import corners, data_card, end_card, fast_forward, title
from cuadro.ease import back, cubic_bezier, lerp, seg, smooth, with_alpha

DUR = 14.0
END = 11.5          # closing starts here


def build():
    v = Video("Who finished the coffee?", DUR, fmt="vertical", theme="warm",
              badge="RE-ENACTMENT", badge_icon="circle", badge_until=END, music="suspense", music_gain=0.9)
    v.theme = v.theme.with_(signature="Little Mysteries", tagline="Everyday questions, one number")

    mugs = [  # x, colour, name, cups
        (470, (196, 92, 70, 255), "Red mug", 1),
        (680, (74, 120, 160, 255), "Blue mug", 5),
        (890, (120, 150, 96, 255), "Green mug", 1),
    ]

    def level(t):
        """Coffee left in the pot, 1 -> 0 between 2.5 s and 8 s, in steps (one per cup)."""
        cups = 7
        k = seg(t, 2.5, 8.0) * cups
        whole, frac = int(k), k - int(k)
        return 1 - (whole + smooth(frac * 1.6)) / cups

    def kitchen(c, lt, t):
        T = c.theme
        # slow push-in so the scene breathes without a constant zoom
        z = lerp(1.0, 1.06, smooth(seg(t, 0, END)))
        c.view(z, (c.W - c.W / z) / 2, (c.H - c.H / z) * 0.6)
        c.rect(0, 0, c.W, c.H, fill=T["bg"])
        for i in range(0, c.W, 135):                       # tiles
            c.line([(i, 300), (i, 1150)], T["line"], 2)
        for j in range(300, 1150, 135):
            c.line([(0, j), (c.W, j)], T["line"], 2)
        c.rect(0, 1150, c.W, c.H, fill=(205, 170, 128, 255))   # counter
        c.rect(0, 1150, c.W, 1175, fill=(178, 140, 100, 255))
        # clock on the wall, running fast while the pot empties
        ang = -math.pi / 2 + t * (2.2 if 2.5 < t < 8 else 0.15)
        c.ellipse(860, 460, 95, fill=T["card"], outline=T["ink"], width=6)
        c.line([(860, 460), (860 + 70 * math.cos(ang), 460 + 70 * math.sin(ang))], T["ink"], 6)
        c.line([(860, 460), (860 + 45 * math.cos(ang / 12), 460 + 45 * math.sin(ang / 12))], T["ink"], 8)
        # coffee pot
        px, py = 200, 690
        c.rect(px - 110, py, px + 110, py + 400, fill=(235, 238, 240, 255), outline=T["ink"], width=6, r=30)
        lv = level(t)
        top = py + 380 - 340 * lv
        if lv > 0.002:
            c.rect(px - 94, top, px + 94, py + 384, fill=(92, 56, 36, 255), r=18)
        c.rect(px - 80, py - 60, px + 80, py + 10, fill=T["ink"], r=14)
        c.arc(px + 128, py + 200, 55, 120, -80, 80, T["ink"], 14)
        # mugs slide in as suspects
        for i, (x, col, name, _) in enumerate(mugs):
            k = back(seg(t, 1.0 + 0.35 * i, 1.6 + 0.35 * i))
            if k <= 0:
                continue
            y = 1150 - 170 * k
            bob = 6 * math.sin(t * 6 + i) if 2.5 < t < 8 and i == 1 else 0
            c.rect(x - 70, y + bob, x + 70, y + 170 + bob, fill=col, r=18)
            c.arc(x + 78, y + 85 + bob, 34, 48, -90, 90, col, 16)
            if t > 8.6 and i != 1:   # the innocent ones fade back
                c.rect(x - 80, y - 10, x + 120, y + 180, fill=with_alpha(T["bg"], 150 * smooth(seg(t, 8.6, 9.2))))

    v.scene(0, END)(kitchen)

    @v.layer(0, 2.6)
    def question(c, lt, t):
        title(c, "Who finished the coffee?", p=lt / c.theme.enter_s)

    @v.layer(2.5, 8.0)
    def ff(c, lt, t):
        fast_forward(c, 60, "One morning, sped up")

    @v.layer(8.4, END)
    def answer(c, lt, t):
        corners(c, 590, 955, 790, 1170, p=seg(lt, 0, 0.4))
        data_card(c, [("Blue mug", "5 cups"), ("Everyone else", "2 cups")], y=1195, row_h=105,
                  p=seg(lt, 0.5, 0.5 + c.theme.enter_s))

    @v.layer(END, DUR)
    def closing(c, lt, t):
        end_card(c, v.snapshot(END - 1 / 30, layers=True), lt, "Who drinks the most coffee at your place?",
                 conclusion="5 of 7 cups went to one mug.")

    v.say(3.0, 5.4, "The pot was full at eight.")
    v.say(5.6, 7.9, "By nine, not a drop left.")
    v.sound(8.4, 9.8, "suspicious slurp")
    for i in range(3):
        v.sfx(1.0 + 0.35 * i, "pop", 0.8)
    for k in range(7):
        v.sfx(2.5 + 5.5 * k / 7, "clink", 0.5, pan=0.3)
    v.sfx(8.4, "beep", 0.9)
    v.sfx(END, "whoosh", 0.6)
    v.sfx(END + 0.5, "chime", 0.7)
    return v


if __name__ == "__main__":
    build().render(test=7)
