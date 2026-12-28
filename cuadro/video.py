"""Timeline of a video and its render to MP4, SRT, cover, mix and verification report.

    v = Video("Where did the cake go?", 12, fmt="vertical", theme="light")

    @v.scene(0, 8)                 # world space: may zoom and pan
    def kitchen(c, lt, t): ...

    @v.layer(1, 4)                 # screen space: titles, panels
    def question(c, lt, t): title(c, "Where did the cake go?", p=lt / 0.24)

    v.say(2, 4.5, "It was here a minute ago.")   # caption (also exported as SRT)
    v.sfx(3.2, "clink")
    v.render()

Outputs in `out/`: `<base>_clean.mp4` (no captions), `<base>_captioned.mp4`,
`<base>.srt`, `<base>_cover.png`, `<base>_mix.wav`, contact sheets and
`<base>_report.json`. `render(test=7)` makes a 7-second test cut; `review=True`
burns in the safe area and a frame counter.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
import unicodedata
from pathlib import Path

import numpy as np

from . import components as comp
from . import formats, verify
from .audio import loudness as loud
from .audio.beds import bed
from .audio.synth import SFX, SR, Track
from .canvas import Canvas
from .theme import load

_ENC = None


def ffmpeg():
    return shutil.which("ffmpeg") or "ffmpeg"


def encoder():
    """h264_nvenc when the GPU encoder works, else libx264. Override with CUADRO_ENCODER."""
    global _ENC
    if _ENC is None:
        _ENC = os.environ.get("CUADRO_ENCODER")
    if _ENC is None:
        r = subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
                            "color=c=black:s=256x256:d=0.2", "-c:v", "h264_nvenc", "-f", "null", "-"],
                           capture_output=True)
        _ENC = "h264_nvenc" if r.returncode == 0 else "libx264"
    return _ENC


def _video_args():
    if encoder() == "h264_nvenc":
        return ["-c:v", "h264_nvenc", "-preset", "p6", "-tune", "hq", "-rc", "vbr", "-cq", "18",
                "-b:v", "18M", "-maxrate", "25M", "-bufsize", "36M", "-profile:v", "high"]
    return ["-c:v", "libx264", "-preset", "slow", "-crf", "17", "-maxrate", "25M", "-bufsize", "36M",
            "-profile:v", "high"]


def _ts(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def slugify(text):
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:48] or "video"


class Video:
    def __init__(self, title, duration, fmt="vertical", theme="light", out=None, slug=None, version="v01",
                 background=None, badge=None, badge_icon=None, badge_until=None, music=None, music_gain=1.0,
                 audio=None, loudness=loud.TARGET, cover_t=None):
        self.title, self.dur = title, float(duration)
        self.fmt = formats.get(fmt)
        self.theme = load(theme)
        self.out = Path(out) if out else Path.cwd() / "export"
        self.out_given = out is not None
        self.slug = slug or slugify(title)
        self.version = version
        self.background = background
        self.badge_text, self.badge_icon = badge, badge_icon
        self.badge_until = self.dur - 2.0 if badge_until is None else badge_until
        self.music, self.music_gain, self.audio = music, music_gain, audio
        self.loudness = loudness
        self.cover_t = cover_t
        self.scenes, self.layers, self.cues, self.effects = [], [], [], []
        self._cover = None
        self._test = None
        self._snap = {}

    # ---- building ------------------------------------------------------
    def scene(self, t0, t1):
        """Decorator: fn(canvas, local_t, t) drawn in world space between t0 and t1."""
        def deco(fn):
            self.scenes.append((t0, t1, fn))
            return fn
        return deco

    def layer(self, t0, t1):
        """Decorator: fn(canvas, local_t, t) drawn in screen space over the scenes."""
        def deco(fn):
            self.layers.append((t0, t1, fn))
            return fn
        return deco

    def cover(self, fn):
        """Decorator: fn(canvas) draws the cover image. Default: frame at cover_t."""
        self._cover = fn
        return fn

    def say(self, t0, t1, text):
        """Caption for speech or on-screen dialogue."""
        self.cues.append((t0, t1, text))

    def sound(self, t0, t1, text):
        """Caption describing a sound, shown in brackets for accessibility."""
        self.cues.append((t0, t1, f"[{text}]"))

    def sfx(self, t, name, gain=1.0, pan=0.0):
        """Effect at time t: a name from cuadro.audio.SFX or a callable returning samples."""
        if isinstance(name, str) and name not in SFX:
            raise ValueError(f"Unknown effect {name!r}. Use one of {sorted(SFX)} or pass a function.")
        self.effects.append((t, name, gain, pan))

    def base(self, suffix=""):
        test = f"_test{self._test:g}s" if self._test else ""
        return f"{self.slug}_{self.version}{test}{suffix}"

    @property
    def render_duration(self):
        return min(self._test, self.dur) if self._test else self.dur

    # ---- drawing -------------------------------------------------------
    def canvas(self):
        return Canvas(self.fmt, self.theme, self.background)

    def _draw(self, c, t, layers=True):
        for t0, t1, fn in self.scenes:
            if t0 <= t < t1:
                c.view()
                fn(c, t - t0, t)
        if layers:
            for t0, t1, fn in self.layers:
                if t0 <= t < t1:
                    c.screen()
                    fn(c, t - t0, t)

    def snapshot(self, t, layers=False):
        """The picture at time t without badge or captions (cached). Use it for end cards."""
        k = (round(t, 4), layers)
        if k not in self._snap:
            c = self.canvas()
            self._draw(c, t, layers)
            self._snap[k] = c.final()
        return self._snap[k]

    def frame(self, t, captions=False, review=False):
        c = self.canvas()
        self._draw(c, t)
        if self.badge_text and t < self.badge_until:
            comp.badge(c, self.badge_text, self.badge_icon)
        if review:
            comp.safe_guide(c)
            c.screen()
            c.text(c.W - 40, c.H - 50, f"{t:05.2f}s  f{int(round(t * self.fmt.fps)):04d}", 28, 700,
                   (255, 0, 120, 255), anchor="rm")
        if captions:
            for c0, c1, txt in self.cues:
                if c0 <= t < c1:
                    comp.caption(c, txt)
        return c.final()

    # ---- captions ------------------------------------------------------
    def srt(self, until=None):
        out, i = [], 0
        for a, b, txt in sorted(self.cues):
            if until is not None and a >= until:
                continue
            i += 1
            b = min(b, until) if until is not None else b
            out += [str(i), f"{_ts(a)} --> {_ts(b)}",
                    "\n".join(comp.split_caption(txt, self.theme.caption["max_chars"])), ""]
        return "\n".join(out)

    def check_captions(self):
        cap = self.theme.caption
        warnings = []
        for a, b, txt in self.cues:
            d = b - a
            lines = comp.split_caption(txt, cap["max_chars"])
            if len(lines) > cap["max_lines"]:
                warnings.append(f"More than {cap['max_lines']} lines: {txt!r}")
            for ln in lines:
                if len(ln) > cap["max_chars"] + 4:
                    warnings.append(f"Line over {cap['max_chars']} characters: {ln!r}")
            if d < cap["min_s"] - 1e-6 or d > cap["max_s"] + 1e-6:
                warnings.append(f"Shown {d:.2f}s, outside {cap['min_s']}–{cap['max_s']} s: {txt!r}")
            if len(txt) / max(d, 0.01) > cap["max_cps"]:
                warnings.append(f"Reading speed {len(txt) / d:.1f} chars/s over {cap['max_cps']}: {txt!r}")
            if b > self.dur + 1e-6:
                warnings.append(f"Caption ends after the video: {txt!r}")
        return warnings

    # ---- audio ---------------------------------------------------------
    def mix(self):
        tr = Track(self.dur)
        if self.music:
            tr.add(bed(self.music, self.dur) * self.music_gain, 0)
        if self.audio is not None:
            if callable(self.audio):
                tr.add(self.audio(self.dur), 0)
            else:
                data, sr = loud.read_wav(self.audio)
                if sr != SR:
                    raise ValueError(f"{self.audio}: sample rate {sr}, need {SR}")
                tr.add(data if data.shape[1] == 2 else data[:, 0], 0)
        for t, name, gain, pan in self.effects:
            tr.add((SFX[name] if isinstance(name, str) else name)(), t, pan, gain)
        return tr.mix

    def _write_audio(self, folder):
        raw = folder / f"{self.base('_mix_raw')}.wav"
        final = folder / f"{self.base('_mix')}.wav"
        m = self.mix()
        n = int(round(self.render_duration * SR))
        m = m[:n]
        if self._test and len(m) > SR // 2:
            k = SR // 2
            m[-k:] *= np.linspace(1, 0, k)[:, None]
        loud.write_wav(raw, m)
        if np.max(np.abs(m)) > 1e-4 and self.loudness:
            loud.normalize(raw, final, self.loudness)
            raw.unlink()
        else:
            raw.replace(final)
        return final

    # ---- output --------------------------------------------------------
    def _encoder_proc(self, path, wav):
        W, H, fps = self.fmt.width, self.fmt.height, self.fmt.fps
        samples = int(round(self.render_duration * SR))
        cmd = [ffmpeg(), "-y", "-hide_banner", "-loglevel", "error",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
               "-i", str(wav), "-map", "0:v:0", "-map", "1:a:0", *_video_args(),
               "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
               "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
               "-af", f"apad=whole_len={samples},atrim=end_sample={samples}",
               "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
               "-t", f"{self.render_duration:.3f}", "-movflags", "+faststart", str(path)]
        return subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def render(self, review=False, audio_only=False, test=None, sheets=True, quiet=False):
        """Render everything. Returns the verification report (also saved as JSON)."""
        self._test = float(test) if test else None
        out = self.out
        out.mkdir(parents=True, exist_ok=True)
        wav = self._write_audio(out)
        (out / f"{self.base()}.srt").write_text(self.srt(self.render_duration), encoding="utf-8")
        if not self._test:
            if self._cover:
                c = self.canvas()
                self._cover(c)
                img = c.final()
            else:
                img = self.frame(self.cover_t if self.cover_t is not None else min(1.0, self.dur / 3))
            img.save(out / f"{self.base('_cover')}.png")
        if audio_only:
            return {"audio": str(wav)}
        files = ({"review": out / f"{self.base('_review')}.mp4"} if review else
                 {"clean": out / f"{self.base('_clean')}.mp4", "captioned": out / f"{self.base('_captioned')}.mp4"})
        procs = {k: self._encoder_proc(p, wav) for k, p in files.items()}
        n = int(round(self.render_duration * self.fmt.fps))
        t0 = time.time()
        for i in range(n):
            t = i / self.fmt.fps
            if review:
                procs["review"].stdin.write(self.frame(t, True, True).tobytes())
                continue
            clean = self.frame(t)
            procs["clean"].stdin.write(clean.tobytes())
            has_cue = any(a <= t < b for a, b, _ in self.cues)
            procs["captioned"].stdin.write((self.frame(t, True) if has_cue else clean).tobytes())
            if not quiet and i and i % (self.fmt.fps * 2) == 0:
                print(f"  {i}/{n} frames", flush=True)
        for p in procs.values():
            p.stdin.close()
            p.wait()
        if not quiet:
            print(f"{self.slug}: {n} frames in {time.time() - t0:.0f} s with {encoder()}")
        report = verify.verify(self, files)
        if sheets:
            for k, path in files.items():
                verify.contact_sheet(path, out / f"{self.base('_sheet_' + k)}.png",
                                     every_s=max(0.5, self.render_duration / 18))
        name = f"{self.base('_review_report' if review else '_report')}.json"
        (out / name).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        return report
