# cuadro

Python library for code-first animated video (Pillow + NumPy + FFmpeg). Package in `cuadro/`, starter projects in `cuadro/examples/`, docs in `docs/`, Claude Code plugin manifests in `.claude-plugin/`, skills in `skills/`.

- To make a video for someone, follow `skills/make-video/SKILL.md`.
- Install for development: `pip install -e .[dev]`; tests: `pytest`.
- Render an example: `cuadro render cuadro/examples/story_reel --test 7`. The 3D example needs `python cuadro/examples/scene_3d/scene.py --width 540 --resume` first.
- Every render writes a report; a change is done when the examples render with no warnings and tests pass.
- Keep the library brand-neutral: no product names, logos or palettes from any company in code, themes or examples.
