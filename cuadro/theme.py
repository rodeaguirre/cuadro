"""Themes: palette, typeface, radii, motion and caption rules.

A theme is the only place where a visual identity lives. Components read from
it, so swapping the theme restyles every video without touching scene code.
Load a preset by name or a JSON file with the same keys (see docs/themes.md).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from pathlib import Path

FONTS = Path(__file__).resolve().parent / "fonts"
DEFAULT_FONT = FONTS / "PlusJakartaSans-VF.ttf"


def hex2rgba(h, a=255):
    if isinstance(h, (tuple, list)):
        return tuple(h) if len(h) == 4 else (*h, a)
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


# Interface roles. `accent` is for graphics (lines, corners, wipes), not for body text.
ROLES = ("bg", "surface", "card", "ink", "muted", "line", "primary", "on_primary", "accent")


@dataclass
class Theme:
    name: str
    colors: dict
    font: Path = DEFAULT_FONT
    radius_label: int = 12
    radius_panel: int = 16
    border: int = 1
    enter_s: float = 0.24          # entrance duration of panels and titles
    enter_offset: int = 24         # px they rise while entering
    caption: dict = field(default_factory=lambda: dict(
        px=44, weight=600, max_lines=2, max_chars=32, max_cps=20, min_s=1.0, max_s=6.0))
    signature: str | None = None   # text shown on the end card, e.g. a channel name
    tagline: str | None = None

    def __post_init__(self):
        self.colors = {k: hex2rgba(v) for k, v in self.colors.items()}
        missing = [r for r in ROLES if r not in self.colors]
        if missing:
            raise ValueError(f"Theme {self.name!r} lacks colours: {missing}")
        self.font = Path(self.font)

    def __getitem__(self, role):
        return self.colors[role]

    def with_(self, **kw):
        """Copy with some fields changed: theme.with_(signature='My channel')."""
        return replace(self, **kw)


LIGHT = dict(bg="#F7F7F5", surface="#ECECE8", card="#FFFFFF", ink="#16181D", muted="#5B606B",
             line="#D9DAD6", primary="#1F2A44", on_primary="#F8F8F6", accent="#E4572E")
DARK = dict(bg="#101216", surface="#1A1D23", card="#20242B", ink="#F2F3F5", muted="#A3A9B5",
            line="#343944", primary="#E9ECF1", on_primary="#101216", accent="#3FC7B5")
WARM = dict(bg="#FBF4EA", surface="#F2E6D6", card="#FFFDF9", ink="#2B1F17", muted="#6E5B4D",
            line="#E4D5C2", primary="#5A2E1B", on_primary="#FFF8EF", accent="#E2A03F")

THEMES = {"light": LIGHT, "dark": DARK, "warm": WARM}


def load(theme="light") -> Theme:
    """Preset name, path to a JSON theme, a dict, or a Theme (returned as is)."""
    if isinstance(theme, Theme):
        return theme
    if isinstance(theme, dict):
        data = dict(theme)
    elif isinstance(theme, str) and theme in THEMES:
        return Theme(theme, dict(THEMES[theme]))
    else:
        p = Path(theme)
        data = json.loads(p.read_text(encoding="utf-8"))
        if "font" in data and not Path(data["font"]).is_absolute():
            data["font"] = str(p.parent / data["font"])
    base = data.pop("extends", None)
    colors = dict(THEMES[base]) if base else {}
    colors.update(data.pop("colors", {}))
    return Theme(data.pop("name", "custom"), colors, **data)
