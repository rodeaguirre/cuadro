"""Resumable, parallel rendering of expensive frames (3D, simulations) to PNG.

Each frame gets `frames/NNNN.png` and `control/NNNN.json` with its parameters,
render time and a fingerprint of the source files. A frame counts as ready only
if both exist and the fingerprint still matches, so editing the scene code
invalidates exactly what it should and `--resume` skips the rest.

    # scene.py
    def render_frame(n, width):          # top-level: must be picklable
        img, info = ...                  # PIL image, JSON-able dict
        return img, info

    if __name__ == "__main__":           # required on Windows (spawned processes)
        job = FrameJob(here, total=120, render=render_frame, sources=[__file__])
        job.cli()

    python scene.py --test --width 270 --frames 0,60,119   # quick look, separate folder
    python scene.py --width 720 --resume                   # full run, skips finished frames
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path


def fingerprint(paths, extra=None):
    h = hashlib.sha256()
    for p in sorted(str(x) for x in paths):
        h.update(Path(p).read_bytes())
    if extra is not None:
        h.update(json.dumps(extra, sort_keys=True, default=str).encode())
    return h.hexdigest()


def _record_hash(d):
    return hashlib.sha256(json.dumps({k: v for k, v in d.items() if k != "record"}, sort_keys=True,
                                     default=str).encode()).hexdigest()


def _work(render, n, width, frames_dir, control_dir, fp):
    for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[k] = "1"
    t0 = time.perf_counter()
    img, info = render(n, width)
    png = frames_dir / f"{n:04d}.png"
    tmp = png.with_suffix(".part.png")
    img.save(tmp)
    tmp.replace(png)
    d = dict(info or {}, n=n, width=width, size=list(img.size), fingerprint=fp,
             seconds=round(time.perf_counter() - t0, 3))
    d["record"] = _record_hash(d)
    js = control_dir / f"{n:04d}.json"
    tmp = js.with_suffix(".json.part")
    tmp.write_text(json.dumps(d, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    tmp.replace(js)
    return n, d["seconds"]


class FrameJob:
    def __init__(self, folder, total, render, sources=(), params=None, width=720):
        self.folder = Path(folder)
        self.total = int(total)
        self.render = render
        self.sources = [Path(s) for s in sources]
        self.params = params
        self.width = width

    def dirs(self, width, test=False):
        if test:
            base = self.folder / "control" / "tests" / str(width)
            return base, base
        return self.folder / "frames", self.folder / "control"

    def fp(self, width):
        return fingerprint(self.sources, dict(params=self.params, width=width))

    def ready(self, n, width=None, test=False):
        width = width or self.width
        frames_dir, control_dir = self.dirs(width, test)
        png, js = frames_dir / f"{n:04d}.png", control_dir / f"{n:04d}.json"
        if not (png.exists() and js.exists()):
            return False
        try:
            d = json.loads(js.read_text(encoding="utf-8"))
        except ValueError:
            return False
        return d.get("fingerprint") == self.fp(width) and d.get("record") == _record_hash(d)

    def path(self, n):
        return self.folder / "frames" / f"{n:04d}.png"

    def info(self, n):
        return json.loads((self.folder / "control" / f"{n:04d}.json").read_text(encoding="utf-8"))

    def run(self, numbers=None, width=None, test=False, resume=True, processes=None):
        width = width or self.width
        numbers = list(range(self.total)) if numbers is None else list(numbers)
        frames_dir, control_dir = self.dirs(width, test)
        frames_dir.mkdir(parents=True, exist_ok=True)
        control_dir.mkdir(parents=True, exist_ok=True)
        todo = [n for n in numbers if not (resume and self.ready(n, width, test))]
        print(f"{len(numbers) - len(todo)} ready, {len(todo)} to render at {width} px", flush=True)
        if not todo:
            return []
        fp = self.fp(width)
        # One BLAS thread per process; set before spawning so children inherit it.
        for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
            os.environ.setdefault(k, "1")
        procs = processes or min(6, max(1, (os.cpu_count() or 2) - 1))
        done = []
        t0 = time.perf_counter()
        if procs == 1:
            for n in todo:
                done.append(_work(self.render, n, width, frames_dir, control_dir, fp))
                print(f"{n:04d}  {done[-1][1]:.2f} s", flush=True)
        else:
            with ProcessPoolExecutor(procs) as ex:
                futs = [ex.submit(_work, self.render, n, width, frames_dir, control_dir, fp) for n in todo]
                for f in as_completed(futs):
                    done.append(f.result())
                    print(f"{done[-1][0]:04d}  {done[-1][1]:.2f} s  ({len(done)}/{len(todo)})", flush=True)
        print(f"{len(done)} frames in {time.perf_counter() - t0:.0f} s", flush=True)
        return done

    def cli(self, argv=None):
        ap = argparse.ArgumentParser(description="Render frames (resumable).")
        ap.add_argument("--width", type=int, default=self.width)
        ap.add_argument("--frames", help="comma list or ranges, e.g. 0,30,60-90")
        ap.add_argument("--test", action="store_true", help="write to control/tests/WIDTH, not frames/")
        ap.add_argument("--resume", action="store_true", help="skip frames that are already valid")
        ap.add_argument("--processes", type=int)
        a = ap.parse_args(argv)
        nums = None
        if a.frames:
            nums = []
            for part in a.frames.split(","):
                if "-" in part:
                    lo, hi = map(int, part.split("-"))
                    nums += range(lo, hi + 1)
                else:
                    nums.append(int(part))
        return self.run(nums, a.width, a.test, a.resume or a.test, a.processes)
