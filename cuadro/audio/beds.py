"""Generated music beds. Each style is a short original composition that loops
to any duration and fades in and out. They are starting points: for a finished
piece, write the score against the picture's events (see examples/scene_3d).
"""
from __future__ import annotations

import numpy as np

from .synth import SR, bass, bell, music_box, pad, piano, pluck


def _sequence(dur, bpm, steps, voice, gain, length=1.6):
    """Place (midi | None, beats) steps one after another until `dur`."""
    y = np.zeros(int(dur * SR) + SR * 3)
    beat = 60.0 / bpm
    t, i = 0.0, 0
    while t < dur:
        m, beats = steps[i % len(steps)]
        if m is not None:
            for note in (m if isinstance(m, (tuple, list)) else (m,)):
                s = voice(note, beat * beats * length)
                j = int(t * SR)
                y[j: j + len(s)] += gain * s[: len(y) - j]
        t += beat * beats
        i += 1
    return y[: int(dur * SR)]


def _chords(dur, bpm, chords, beats, gain):
    y = np.zeros(int(dur * SR) + SR * 3)
    step = 60.0 / bpm * beats
    t, i = 0.0, 0
    while t < dur:
        s = pad(chords[i % len(chords)], step + 0.6, gain)
        j = int(t * SR)
        y[j: j + len(s)] += s[: len(y) - j]
        t += step
        i += 1
    return y[: int(dur * SR)]


def playful(dur, bpm=104):
    """Major arpeggio over a walking bass. Light, curious."""
    arp = [(60, .5), (64, .5), (67, .5), (71, .5), (69, .5), (67, .5), (64, .5), (62, .5)]
    low = [(36, 2), (41, 2), (43, 2), (36, 2)]
    return _sequence(dur, bpm, arp, lambda m, d: piano(m, d), 0.11) + _sequence(dur, bpm, low, bass, 0.16)


def bright(dur, bpm=92):
    """Bell melody in G with a simple bass. Festive."""
    mel = [(67, 1), (71, .5), (74, .5), (72, 1), (69, 1), (71, 1), (67, .5), (64, .5), (66, 2),
           (62, 1), (66, .5), (69, .5), (71, 1), (74, 1), (72, 1.5), (71, .5), (67, 2)]
    low = [(43, 2), (38, 2), (40, 2), (38, 2)]
    return _sequence(dur, bpm, mel, bell, 0.09) + _sequence(dur, bpm, low, bass, 0.13)


def suspense(dur, bpm=96):
    """Comic suspense in D minor: plucked walking bass, sparse piano answers."""
    low = [(38, 1), (41, 1), (45, 1), (48, 1), (46, 1), (45, 1), (41, 1), (40, 1)]
    hi = [(None, 3), (74, .5), (72, .5), (None, 3), (69, .5), (70, .5)]
    return _sequence(dur, bpm, low, pluck, 0.24) + _sequence(dur, bpm, hi, lambda m, d: piano(m, d, .7), 0.09)


def tender(dur, bpm=84):
    """Soft chords with a music-box line in F. Warm, for reveals and endings."""
    chords = [(53, 57, 60), (50, 53, 57), (46, 50, 53), (48, 52, 55)]
    line = [(72, 1), (69, 1), (70, 1), (67, 1), (69, 2), (65, 2), (67, 1), (69, 1), (72, 2), (None, 2)]
    return _chords(dur, bpm, chords, 4, 0.10) + _sequence(dur, bpm, line, lambda m, d: music_box(m, 1.4), 0.08)


def calm(dur, bpm=72):
    """Slow piano chords for explainers: stays out of the way of the voice or text."""
    prog = [((48, 55, 64), 4), ((45, 52, 60), 4), ((41, 48, 57), 4), ((43, 50, 59), 4)]
    return _sequence(dur, bpm, prog, lambda m, d: piano(m, d, .6), 0.07, length=1.2)


STYLES = {"playful": playful, "bright": bright, "suspense": suspense, "tender": tender, "calm": calm}


def bed(style, dur, fade=None):
    """Mono bed of `dur` seconds in a named style, with fades at both ends."""
    if callable(style):
        y = np.asarray(style(dur), float)
    else:
        try:
            y = STYLES[style](dur)
        except KeyError:
            raise ValueError(f"Unknown music style {style!r}. Use one of {sorted(STYLES)}") from None
    n = len(y)
    k = int(min(1.0, dur / 4) * SR) if fade is None else int(fade * SR)
    if k:
        y[:k] *= np.linspace(0, 1, k)
        y[n - k:] *= np.linspace(1, 0, k)
    return y
