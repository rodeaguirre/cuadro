"""Output formats. Every preset has a short side of 1080 px, so component sizes
(given in pixels) read the same in all of them.

`safe` margins keep text clear of the interface that platforms draw on top of
the video (buttons, captions, progress bars). They are conservative defaults;
change them per platform.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Safe:
    left: int
    top: int
    right: int
    bottom: int


@dataclass(frozen=True)
class Format:
    name: str
    width: int
    height: int
    fps: int = 30
    safe: Safe = Safe(80, 80, 80, 80)

    @property
    def size(self):
        return self.width, self.height

    @property
    def aspect(self):
        return self.height / self.width


VERTICAL = Format("vertical", 1080, 1920, 30, Safe(90, 240, 90, 340))     # 9:16 reels, shorts, stories
PORTRAIT = Format("portrait", 1080, 1350, 30, Safe(80, 100, 80, 120))     # 4:5 feed
SQUARE = Format("square", 1080, 1080, 30, Safe(80, 80, 80, 80))           # 1:1
LANDSCAPE = Format("landscape", 1920, 1080, 30, Safe(120, 90, 120, 110))  # 16:9

FORMATS = {f.name: f for f in (VERTICAL, PORTRAIT, SQUARE, LANDSCAPE)}


def get(name_or_format) -> Format:
    if isinstance(name_or_format, Format):
        return name_or_format
    try:
        return FORMATS[name_or_format]
    except KeyError:
        raise ValueError(f"Unknown format {name_or_format!r}. Use one of {sorted(FORMATS)}") from None
