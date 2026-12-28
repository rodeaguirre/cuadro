"""WAV input/output, spectral noise and two-pass loudness normalisation with FFmpeg."""
from __future__ import annotations

import json
import shutil
import subprocess
import wave

import numpy as np

from .synth import SR

TARGET = "I=-15:TP=-2:LRA=8"     # integrated −15 LUFS, true peak −2 dB: safe for phone speakers


def ffmpeg():
    return shutil.which("ffmpeg") or "ffmpeg"


def read_wav(path):
    with wave.open(str(path)) as w:
        width = w.getsampwidth()
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16 if width == 2 else np.int32)
        x = x.reshape(-1, w.getnchannels()).astype(np.float64)
        return x / (32768.0 if width == 2 else 2147483648.0), w.getframerate()


def write_wav(path, mix, sr=SR, peak=0.89):
    """16-bit WAV. Mono input is written as stereo. Scales down only if it would clip past `peak`."""
    m = np.asarray(mix, np.float64)
    if m.ndim == 1:
        m = np.stack([m, m], axis=1)
    top = np.max(np.abs(m)) if m.size else 0
    if top > peak:
        m = m * peak / top
    with wave.open(str(path), "wb") as w:
        w.setnchannels(m.shape[1])
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(m, -1, 1) * 32767).astype(np.int16).tobytes())
    return path


def shaped_noise(n, profile, rng, sr=SR):
    """Noise with a spectral contour [(Hz, dB), ...], normalised to unit deviation."""
    f = np.fft.rfftfreq(n, d=1 / sr)
    freqs, dbs = np.transpose(profile)
    y = np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) * 10 ** (np.interp(f, freqs, dbs) / 20), n=n)
    return y / np.std(y)


def normalize(src, dst, target=TARGET, sr=SR):
    """Two-pass loudnorm (measure, then linear correction). Returns the first-pass measurement."""
    r = subprocess.run([ffmpeg(), "-hide_banner", "-nostats", "-i", str(src), "-af",
                        f"loudnorm={target}:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = json.JSONDecoder().raw_decode(r.stderr[r.stderr.rindex("{\n"):])[0]
    filt = (f"loudnorm={target}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
            f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
            f"offset={m['target_offset']}:linear=true")
    subprocess.run([ffmpeg(), "-v", "error", "-y", "-i", str(src), "-af", filt, "-ar", str(sr), str(dst)], check=True)
    return m
