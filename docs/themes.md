# Themes

A theme holds the whole visual identity: nine colour roles, the typeface, radii,
entrance motion and caption rules. Components only read roles, so changing the
theme restyles every video without touching scene code.

Presets: `light`, `dark`, `warm`.

## Your own theme

`my-theme.json`:

```json
{
  "name": "my-channel",
  "extends": "light",
  "colors": { "primary": "#0B3C5D", "accent": "#F2A541" },
  "font": "fonts/MyFont-Variable.ttf",
  "signature": "My Channel",
  "tagline": "Short videos about long questions"
}
```

```python
Video("Title", 12, theme="my-theme.json")
# or tweak a preset in code
v.theme = v.theme.with_(signature="My Channel")
```

## Roles

| Role | Used for |
|---|---|
| `bg` | page background, text on dark boxes |
| `surface` | secondary areas |
| `card` | panels and cards |
| `ink` | main text, caption and badge boxes |
| `muted` | secondary text (24 px and up) |
| `line` | 1 px borders and dividers |
| `primary` | strong fills (highlighted clock, end-card veil, bars) |
| `on_primary` | text on `primary` |
| `accent` | graphics only: corners, rules, wipes, highlighted bar. Never body text. |

Variable fonts get their weight axis set per call; static fonts ignore the weight.
The bundled font is Plus Jakarta Sans (SIL Open Font License).
