"""Original sound made with NumPy: instruments, effects and a stereo track.

No samples and no third-party recordings, so nothing here needs a licence.
Sound rules that kept reviewers happy (see docs/audio.md): no hiss or ambience
beds under the whole video, no harsh synthetic tones (square-gated rhythms,
naked sine beeps). Prefer soft, harmonic, decaying notes.
"""
from __future__ import annotations

import numpy as np

SR = 48000
TAU = 2 * np.pi


def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def _t(d):
    return np.arange(int(d * SR)) / SR


def env(t, dur, attack=0.004, release=0.05):
    """Linear attack and release envelope over times `t`."""
    return np.clip(t / attack, 0, 1) * (1 - np.clip((t - dur + release) / release, 0, 1))


def decay(n, attack=0.005, fall=0.3):
    t = np.arange(n) / SR
    return np.clip(t / max(attack, 1e-4), 0, 1) * np.exp(-t / max(fall, 1e-4))


def lowpass(x, k=8):
    return x if k <= 1 else np.convolve(x, np.ones(k) / k, mode="same")


_rng = np.random.default_rng(7)


def noise(d, k=1, rng=None):
    """Short noise burst material (for transients only, never as a bed)."""
    rng = rng or _rng
    return lowpass(rng.standard_normal(int(d * SR)), k)


# ---- instruments -------------------------------------------------------
def tone(f, d, partials=((1, 1.0), (2, 0.35), (3, 0.12)), fall=0.4, attack=0.004):
    t = _t(d)
    y = sum(a * np.sin(TAU * f * m * t) for m, a in partials)
    return y * decay(len(t), attack, fall)


def piano(m, dur, bright=1.0):
    """Soft piano-like note: slightly inharmonic partials with per-partial decay."""
    t = _t(dur)
    f = hz(m)
    s = sum(a * np.sin(TAU * k * f * t * (1 + .0004 * k * k)) * np.exp(-t * (1.6 + 1.3 * k))
            for k, a in [(1, 1), (2, .45 * bright), (3, .2 * bright), (4, .08 * bright)])
    return s * env(t, dur, .003, .08)


def music_box(m, dur=1.4):
    t = _t(dur)
    f = hz(m)
    s = np.sin(TAU * f * t) * np.exp(-t / .55) + .25 * np.sin(TAU * 3.01 * f * t) * np.exp(-t / .12)
    return s * env(t, dur, .002, .08)


def bell(m, dur=1.6):
    return tone(hz(m), dur, ((1, 1.0), (2.76, 0.4), (5.4, 0.2), (8.9, 0.08)), fall=0.55, attack=0.002)


def bass(m, dur=0.6):
    return tone(hz(m), dur, ((1, 1.0), (2, 0.5), (3, 0.18), (4, 0.06)), fall=0.28, attack=0.008)


def pluck(m, dur=0.5):
    return tone(hz(m), dur, ((1, 1.0), (2, 0.3), (3, 0.1)), fall=0.18, attack=0.002)


def pad(notes, dur, gain=1.0):
    """Sustained soft chord (string-like): detuned harmonics with slow swell, no noise."""
    t = _t(dur)
    s = np.zeros_like(t)
    for m in notes:
        f = hz(m)
        for d in (-.0015, .0015):
            ph = TAU * f * (1 + d) * t + .3 * np.sin(TAU * 5 * t)
            s += (np.sin(ph) + .25 * np.sin(2 * ph) + .08 * np.sin(3 * ph)) / 2
    swell = np.clip(t / .6, 0, 1) * (1 - np.clip((t - dur + .5) / .5, 0, 1))
    return gain * s / max(1, len(notes)) * swell


# ---- effects -----------------------------------------------------------
def tick():
    return 0.5 * tone(2600, 0.05, ((1, 1.0), (1.5, 0.4)), fall=0.012, attack=0.0005)


def click():
    return 0.9 * noise(0.03, 2) * decay(int(0.03 * SR), 0.0005, 0.004) + 0.4 * tone(1800, 0.03, fall=0.006)


def cloth():
    n = int(0.45 * SR)
    return 0.3 * lowpass(_rng.standard_normal(n), 6) * np.sin(np.linspace(0, np.pi, n)) ** 2


def whoosh(d=0.5):
    n = int(d * SR)
    return 0.4 * lowpass(_rng.standard_normal(n), 14) * np.sin(np.linspace(0, np.pi, n)) ** 3


def rewind(d=1.4):
    t = _t(d)
    f = np.linspace(900, 160, len(t))
    y = 0.22 * np.sin(TAU * np.cumsum(f) / SR) * (0.6 + 0.4 * np.sin(TAU * 11 * t))
    return lowpass(y, 4)


def clink():
    return 0.45 * tone(3150, 0.6, ((1, 1.0), (1.62, 0.5), (2.9, 0.25)), fall=0.12, attack=0.0008)


def ice():
    y = np.zeros(int(0.7 * SR))
    for k in range(5):
        i = int((0.05 + 0.11 * k + _rng.uniform(0, 0.04)) * SR)
        s = 0.3 * tone(_rng.uniform(2200, 3600), 0.15, ((1, 1), (2.3, 0.4)), fall=0.03)
        y[i: i + len(s)] += s[: len(y) - i]
    return y


def beep():
    """Soft notification: two harmonic notes, not a raw sine."""
    a = 0.22 * tone(hz(84), 0.16, ((1, 1), (2, .3), (3, .1)), fall=0.06)
    b = 0.22 * tone(hz(91), 0.22, ((1, 1), (2, .3), (3, .1)), fall=0.08)
    y = np.zeros(int(0.32 * SR))
    y[: len(a)] += a
    y[int(0.1 * SR): int(0.1 * SR) + len(b)] += b[: len(y) - int(0.1 * SR)]
    return y


def thud():
    return 0.5 * tone(80, 0.35, ((1, 1), (2, 0.2)), fall=0.09)


def pop():
    t = _t(0.09)
    f = np.linspace(700, 1400, len(t))
    return 0.35 * np.sin(TAU * np.cumsum(f) / SR) * decay(len(t), 0.001, 0.025)


def chime():
    y = np.zeros(int(1.6 * SR))
    for i, m in enumerate((79, 83, 86)):
        s = 0.18 * bell(m, 1.2)
        j = int(i * 0.09 * SR)
        y[j: j + len(s)] += s[: len(y) - j]
    return y


def step():
    return 0.25 * noise(0.06, 10) * decay(int(0.06 * SR), 0.002, 0.018) + 0.2 * tone(110, 0.06, fall=0.02)


SFX = {
    "tick": tick, "click": click, "cloth": cloth, "whoosh": whoosh, "rewind": rewind, "clink": clink,
    "ice": ice, "beep": beep, "thud": thud, "pop": pop, "chime": chime, "step": step,
}


# ---- stereo track ------------------------------------------------------
class Track:
    """Stereo buffer you place sounds on by time, with equal-power panning."""

    def __init__(self, duration):
        self.n = int(round(duration * SR))
        self.mix = np.zeros((self.n, 2))

    def add(self, x, t0, pan=0.0, gain=1.0):
        x = np.asarray(x, float)
        if x.ndim == 2:
            i = int(round(t0 * SR))
            m = min(self.n - i, len(x))
            if 0 <= i < self.n:
                self.mix[i:i + m] += gain * x[:m]
            return self
        i = int(round(t0 * SR))
        if i >= self.n or i < 0:
            return self
        m = min(self.n - i, len(x))
        a = (pan + 1) * np.pi / 4
        self.mix[i:i + m, 0] += gain * x[:m] * np.cos(a)
        self.mix[i:i + m, 1] += gain * x[:m] * np.sin(a)
        return self

    def sfx(self, t0, name, gain=1.0, pan=0.0):
        return self.add(SFX[name](), t0, pan, gain)

    def fade(self, fade_in=0.0, fade_out=0.0):
        if fade_in:
            k = int(fade_in * SR)
            self.mix[:k] *= np.linspace(0, 1, k)[:, None]
        if fade_out:
            k = int(fade_out * SR)
            self.mix[self.n - k:] *= np.linspace(1, 0, k)[:, None]
        return self
