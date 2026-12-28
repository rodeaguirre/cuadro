---
name: make-video
description: Make a short animated video with the person, from idea to finished MP4, using the cuadro library on their computer. Use when someone wants to make, animate or render a video, reel, short, story, animated post, explainer, announcement or small 3D scene, or asks for help with cuadro. Handles setup (Python, FFmpeg) and walks a beginner through idea, stills, test cut and final render.
---

# Make a video with cuadro

You are helping someone who may have never written code or edited video. They talk; you write the code, run it and show them pictures. Speak their language, in short plain sentences, without jargon (say "test cut", not "render pass"; "the file", not "the artifact"). Ask one question at a time. Never publish or upload anything: the person does that.

The plugin folder is two levels above this skill's folder (it holds `pyproject.toml`, `cuadro/` and `docs/`). Call it PLUGIN below. Technical reference for writing scenes: [reference.md](reference.md). Full process notes: PLUGIN/docs/process.md.

## 1. Set up (once per computer)

Work in a folder in the person's home called `cuadro-videos` (create it if missing). Videos are large: if the main disk is almost full, ask where to put it.

1. Check `python --version` (3.9 or newer; on Windows also try `py -3`) and `ffmpeg -version`.
2. If one is missing, say what it is for in one line and ask before installing:
   - Windows: `winget install -e --id Python.Python.3.12` and `winget install -e --id Gyan.FFmpeg`
   - macOS: `brew install python ffmpeg` (if there is no Homebrew, tell them to install Python from python.org and FFmpeg from ffmpeg.org, or install Homebrew with their OK)
   - Linux: `sudo apt install python3 python3-venv ffmpeg` (or the distribution's equivalent)
   A new terminal may be needed for the new commands to be found.
3. Create a virtual environment `cuadro-videos/.venv` and install the library from PLUGIN: `<venv python> -m pip install PLUGIN`. Reinstall it the same way when `<venv>/cuadro --version` differs from the version in PLUGIN/pyproject.toml.
4. From here on run `cuadro` from that environment (`.venv\Scripts\cuadro` on Windows, `.venv/bin/cuadro` elsewhere).

If something fails, explain it in one sentence and fix it; do not hand the person a list of steps.

## 2. The idea (five short questions)

Ask, one at a time, and offer an example answer each time:

1. What is the video about, and who is it for?
2. What should someone believe at the start, and what do they find out at the end? (Suggest the pattern "an everyday question answered with one fact" if they are stuck.)
3. The one thing to remember: a number, a word, an image.
4. Where it goes: phone vertical (reels, shorts, stories), square post, or horizontal (YouTube, slides). Pick the format from that.
5. Is it real data, an example, or a re-enactment? (It goes on screen as a small label.)

Then write the story back as 4–6 beats with seconds, in plain words, and ask for a yes. Keep it 7–20 seconds unless they want longer. Something must happen in the first second; text on screen only adds what the picture cannot show.

## 3. Three stills

`cuadro new cuadro-videos/<short-name> --type story|explainer|square|3d` copies the closest template; then rewrite its `video.py` for their story (see reference.md). Run `cuadro stills <project> <t1> <t2> <t3>` at the opening, the key moment and the ending.

Look at the board image yourself first (open the PNG) and fix anything unreadable, overlapping or off-screen before showing it. Then show the board to the person (attach it or give the full path) and ask: does it say what you want? Change and re-render the stills until they say yes. Do not animate before that.

## 4. Seven-second test

`cuadro render <project> --test 7`. Look at the contact sheet (`export/*_sheet_captioned.png`) and read the warnings in the report; fix them. Then give the person the full path of the test MP4 and ask them to watch it on their phone, with and without sound.

## 5. Final video

`cuadro render <project>`. Only call it done when the report shows no warnings. Then tell them, in a few lines:
- the file to post (`..._captioned.mp4`, captions burned in) and the one without captions (`..._clean.mp4`) for apps that add their own;
- the cover image and the `.srt` captions file;
- that you never post anything for them.

For a new version later, change `version="v02"` in `video.py` so the previous file is kept.

## Rules

- Their own photos, logos or music: only if they say they have the rights. Music must be a 48 kHz WAV (`Video(audio="file.wav")`); otherwise use the built-in music.
- No real people's faces, licence plates or private data in scenes.
- Claims with numbers need a source on screen, or the "illustrative data" label.
- Render big only after the person approves the small version.
