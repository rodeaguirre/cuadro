"""Command line.

  cuadro new my-video --type story          copy a starter project
  cuadro stills my-video 1.0 4.5 9.0        direction board: three stills side by side
  cuadro render my-video --test 7           seven-second test cut
  cuadro render my-video                    full master, captions, cover, report
  cuadro render my-video --review           safe area and frame counter burned in
  cuadro verify file.mp4                    check any video file

A project is a folder with `video.py` defining `build() -> Video` (or pass the .py).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import sys
from pathlib import Path

from PIL import Image

from . import __version__
from . import verify as vf

EXAMPLES = Path(__file__).resolve().parent / "examples"
TEMPLATES = {"story": "story_reel", "explainer": "data_explainer", "square": "announcement_square",
             "3d": "scene_3d"}


def load_project(path):
    path = Path(path).resolve()
    f = path if path.suffix == ".py" else path / "video.py"
    if not f.exists():
        sys.exit(f"No video.py in {path}")
    sys.path.insert(0, str(f.parent))
    spec = importlib.util.spec_from_file_location("cuadro_project_" + f.parent.name.replace("-", "_"), f)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    video = mod.build()
    if not video.out_given:
        video.out = f.parent / "export"
    return video


def cmd_new(a):
    src = EXAMPLES / TEMPLATES[a.type]
    dst = Path(a.name)
    if dst.exists():
        sys.exit(f"{dst} already exists")
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("export", "frames", "control", "__pycache__"))
    print(f"Created {dst} from {src.name}. Next: cuadro stills {dst} 1 4 8")


def cmd_stills(a):
    v = load_project(a.project)
    folder = v.out / "stills"
    folder.mkdir(parents=True, exist_ok=True)
    imgs = []
    for t in a.times:
        im = v.frame(t, captions=True)
        im.save(folder / f"{v.slug}_{v.version}_t{t:06.2f}.png")
        imgs.append(im)
    th = 960
    thumbs = [im.resize((round(im.width * th / im.height), th), Image.Resampling.LANCZOS) for im in imgs]
    gap = 24
    board = Image.new("RGB", (sum(t.width for t in thumbs) + gap * (len(thumbs) + 1), th + 2 * gap), (255, 255, 255))
    x = gap
    for t in thumbs:
        board.paste(t, (x, gap))
        x += t.width + gap
    out = folder / f"{v.slug}_{v.version}_board.png"
    board.save(out)
    print(out)


def cmd_render(a):
    v = load_project(a.project)
    rep = v.render(review=a.review, audio_only=a.audio_only, test=a.test)
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    if rep.get("warnings"):
        print(f"\n{len(rep['warnings'])} warning(s).", file=sys.stderr)


def cmd_verify(a):
    rep, warnings = vf.check_file(a.file, a.seconds)
    rep["warnings"] = warnings
    if a.sheet:
        rep["sheet"] = str(vf.contact_sheet(a.file, Path(a.file).with_suffix(".sheet.png"), every_s=a.every))
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    sys.exit(1 if warnings else 0)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="cuadro", description="Code-first animated video.")
    ap.add_argument("--version", action="version", version=f"cuadro {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new", help="start a project from a template")
    p.add_argument("name")
    p.add_argument("--type", choices=sorted(TEMPLATES), default="story")
    p.set_defaults(fn=cmd_new)
    p = sub.add_parser("stills", help="render stills at given seconds plus a side-by-side board")
    p.add_argument("project")
    p.add_argument("times", nargs="+", type=float)
    p.set_defaults(fn=cmd_stills)
    p = sub.add_parser("render", help="render a project")
    p.add_argument("project")
    p.add_argument("--review", action="store_true", help="burn in safe area and frame counter")
    p.add_argument("--test", type=float, help="render only the first N seconds")
    p.add_argument("--audio-only", action="store_true")
    p.set_defaults(fn=cmd_render)
    p = sub.add_parser("verify", help="check a video file")
    p.add_argument("file")
    p.add_argument("--seconds", type=float, help="expected duration")
    p.add_argument("--sheet", action="store_true", help="also write a contact sheet")
    p.add_argument("--every", type=float, default=1.0)
    p.set_defaults(fn=cmd_verify)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
