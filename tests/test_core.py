import json
import shutil

import numpy as np
import pytest

from cuadro import LANDSCAPE, SQUARE, VERTICAL, Canvas, Video, components as comp, ease
from cuadro.audio import SFX, STYLES, Track, bed
from cuadro.studio3d import Camera, World, render
from cuadro.theme import THEMES, load

HAS_FFMPEG = shutil.which("ffmpeg") and shutil.which("ffprobe")


def test_curves_hit_their_ends():
    for f in (ease.smooth, ease.ease_in, ease.ease_out, ease.cubic_bezier, ease.back):
        assert f(0) == pytest.approx(0, abs=1e-9)
        assert f(1) == pytest.approx(1, abs=1e-9)
    assert ease.seg(5, 0, 10) == 0.5


def test_path_interpolates():
    p = ease.Path2D().at(0, 0, 0).move(1, 2, 100, 50)
    assert p.pos(-1) is None
    assert p.pos(3) == (100, 50)
    assert p.moving(2) and not p.moving(5)


def test_caption_split_balances_two_lines():
    lines = comp.split_caption("By nine there was not a single drop of coffee left", 32)
    assert len(lines) == 2 and all(len(x) <= 32 for x in lines)


@pytest.mark.parametrize("name", sorted(THEMES))
def test_themes_load(name):
    t = load(name)
    assert t["accent"][3] == 255


def test_theme_from_dict_extends_preset():
    t = load({"extends": "dark", "name": "mine", "colors": {"accent": "#FF00AA"}, "signature": "Me"})
    assert t["accent"][:3] == (255, 0, 170) and t["bg"] == load("dark")["bg"] and t.signature == "Me"


@pytest.mark.parametrize("fmt", [VERTICAL, SQUARE, LANDSCAPE])
def test_components_draw_in_every_format(fmt):
    c = Canvas(fmt, "light")
    comp.badge(c, "CONCEPT", "circle")
    comp.title(c, "A rather long title that should wrap onto more than one line", p=1)
    comp.caption(c, "A caption long enough to need two lines")
    comp.data_card(c, [("A", "1"), ("B", "2")])
    comp.bars(c, 100, 400, 900, 700, [("x", 3), ("y", 1, True)], p=0.5)
    comp.lower_third(c, "Name", "Role")
    comp.clock(c, 3725, hours=True)
    comp.end_card(c, c.final(), 1.0, "Question?", conclusion="Fact.", signature="Sig", tagline="Tag")
    img = c.final()
    assert img.size == fmt.size


def test_audio_pieces():
    tr = Track(2.0)
    for name in SFX:
        tr.sfx(0.1, name)
    for style in STYLES:
        y = bed(style, 2.0)
        assert len(y) == 96000 and np.isfinite(y).all()
    assert np.abs(tr.mix).max() > 0


def test_caption_checks_flag_problems():
    v = Video("t", 5)
    v.say(0, 0.4, "Too short and much too long to read in that time")
    v.say(4, 6, "Ends late")
    w = v.check_captions()
    assert any("outside" in x for x in w) and any("after the video" in x for x in w)
    assert "00:00:04,000 --> 00:00:06,000" in v.srt()


def test_studio3d_occlusion_is_measurable():
    w = World()
    with w.grouped(1):
        w.sphere((0, .1, .5), .1, ("3fa7c7", "gloss"))
    with w.grouped(2):
        w.box((0, .3, 0), (.3, .3, .2), "d9a441")
    hidden = render(w, Camera(scale=900, y=1300, elevation=.3), width=160)
    assert 1 not in hidden.visible() and hidden.visible()[2] > 0
    w2 = World()
    with w2.grouped(1):
        w2.sphere((0, .1, .5), .1, ("3fa7c7", "gloss"))
    shown = render(w2, Camera(scale=900, y=1300, elevation=.3), width=160)
    assert shown.visible().get(1, 0) > 0


@pytest.mark.skipif(not HAS_FFMPEG, reason="needs ffmpeg")
def test_render_small_video(tmp_path):
    v = Video("Smoke test", 1.5, fmt="square", out=tmp_path, music="calm")

    @v.scene(0, 1.5)
    def s(c, lt, t):
        c.ellipse(540, 540, 100 + 200 * lt, fill=c.C("accent"))

    v.say(0.2, 1.4, "Hello")
    v.sfx(0.5, "pop")
    rep = v.render(sheets=False, quiet=True)
    assert rep["warnings"] == []
    clean = rep["files"]["clean"]
    assert clean["decodes_clean"] and clean["duration_s"] == pytest.approx(1.5, abs=0.05)
    assert clean["video"].startswith("h264 1080x1080")
    saved = json.loads((tmp_path / "smoke-test_v01_report.json").read_text(encoding="utf-8"))
    assert saved["title"] == "Smoke test"
