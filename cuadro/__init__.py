"""cuadro: code-first animated video.

Write scenes in Python, render a verified MP4 with captions, cover, SRT and
original sound. See README.md and docs/process.md.
"""
from .formats import Format, Safe, VERTICAL, PORTRAIT, SQUARE, LANDSCAPE  # noqa: F401
from .theme import Theme, load as load_theme  # noqa: F401
from .canvas import Canvas  # noqa: F401
from .video import Video  # noqa: F401
from . import components, ease  # noqa: F401

__version__ = "0.1.0"
