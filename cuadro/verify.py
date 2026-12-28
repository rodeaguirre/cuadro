"""Technical check of exported files: open, fully decode, measure and compare.

Never call a render done because the encoder exited cleanly; check the file.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path


def _bin(name):
    return shutil.which(name) or name


def probe(path):
    r = subprocess.run([_bin("ffprobe"), "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                       capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 else None


def decodes(path):
    r = subprocess.run([_bin("ffmpeg"), "-v", "error", "-i", str(path), "-f", "null", "-"], capture_output=True, text=True)
    return r.returncode == 0 and not r.stderr.strip(), r.stderr.strip()[:300]


def last_frame_brightness(path, dur):
    r = subprocess.run([_bin("ffmpeg"), "-v", "error", "-ss", f"{max(0, dur - 0.1):.2f}", "-i", str(path),
                        "-frames:v", "1", "-vf", "scale=54:96,format=gray", "-f", "rawvideo", "-"],
                       capture_output=True)
    return round(sum(r.stdout) / len(r.stdout), 1) if r.stdout else None


def loudness(path):
    """Integrated loudness (LUFS) and true peak (dBTP) of the audio stream."""
    r = subprocess.run([_bin("ffmpeg"), "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af",
                        "loudnorm=print_format=json", "-f", "null", "-"], capture_output=True, text=True)
    try:
        m = json.JSONDecoder().raw_decode(r.stderr[r.stderr.rindex("{\n"):])[0]
        return float(m["input_i"]), float(m["input_tp"])
    except (ValueError, KeyError):
        return None, None


def srt_check(path, dur):
    txt = Path(path).read_text(encoding="utf-8")
    blocks = [b for b in txt.strip().split("\n\n") if b.strip()]
    end = 0.0
    for b in blocks:
        m = re.search(r"(\d+):(\d+):(\d+),(\d+) --> (\d+):(\d+):(\d+),(\d+)", b)
        if m:
            h, mi, s, ms = map(int, m.groups()[4:])
            end = max(end, h * 3600 + mi * 60 + s + ms / 1000)
    return {"cues": len(blocks), "last_end_s": end, "within_duration": end <= dur + 0.01}


def check_file(path, expected_s=None, expected_size=None):
    info = probe(path)
    if not info:
        return {"opens": False}, [f"{Path(path).name}: does not open"]
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    dur = float(info["format"]["duration"])
    ok, err = decodes(path)
    lufs, tp = loudness(path) if a else (None, None)
    rep = {
        "file": Path(path).name, "opens": True, "decodes_clean": ok, "error": err,
        "duration_s": round(dur, 3),
        "video": f"{v['codec_name']} {v['width']}x{v['height']} {v['r_frame_rate']} {v.get('pix_fmt')}",
        "audio": f"{a['codec_name']} {a['sample_rate']} Hz {a['channels']} ch" if a else "none",
        "lufs": lufs, "true_peak_db": tp,
        "last_frame_brightness": last_frame_brightness(path, dur),
        "mb": round(Path(path).stat().st_size / 1e6, 2),
    }
    warnings = []
    if not ok:
        warnings.append(f"{rep['file']}: decode errors: {err}")
    if expected_s is not None and abs(dur - expected_s) > 0.1:
        warnings.append(f"{rep['file']}: duration {dur:.2f}s, expected {expected_s:.2f}s")
    if expected_size and (v["width"], v["height"]) != tuple(expected_size):
        warnings.append(f"{rep['file']}: size {v['width']}x{v['height']}, expected {expected_size}")
    # integrated loudness needs a few seconds of programme to mean anything
    if lufs is not None and lufs > -60 and dur >= 3 and not -17 <= lufs <= -13:
        warnings.append(f"{rep['file']}: loudness {lufs} LUFS outside −17..−13")
    if tp is not None and tp > -1.0:
        warnings.append(f"{rep['file']}: true peak {tp} dBTP above −1")
    return rep, warnings


def verify(video, files):
    """Report for a Video render: every file plus caption checks."""
    report = {"title": video.title, "expected_s": video.render_duration, "files": {},
              "warnings": list(video.check_captions())}
    for key, path in files.items():
        rep, w = check_file(path, video.render_duration, video.fmt.size)
        report["files"][key] = rep
        report["warnings"] += w
    srt = video.out / f"{video.base()}.srt"
    if srt.exists():
        report["srt"] = srt_check(srt, video.dur)
    return report


def contact_sheet(path, out, every_s=2.0, cols=6, rows=3, thumb_w=270):
    """Grid of frames sampled every `every_s` seconds: the fastest way to review a cut."""
    info = probe(path)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    th = int(round(thumb_w * int(v["height"]) / int(v["width"]) / 2) * 2)
    subprocess.run([_bin("ffmpeg"), "-y", "-v", "error", "-i", str(path), "-vf",
                    f"fps=1/{every_s},scale={thumb_w}:{th},tile={cols}x{rows}:padding=6:color=white",
                    "-frames:v", "1", "-update", "1", str(out)], check=True)
    return out
