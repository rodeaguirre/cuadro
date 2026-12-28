# The process

cuadro is a renderer, but most of what makes a short video work happens before
the first full render. This is the workflow the library was built around. Each
stage ends in a review gate: someone other than the author looks at the output
and says yes or no. Nothing moves forward on its own, and nothing is published
by the tool.

```
brief → story → three stills → 7-second test → master → technical check → review → publish → clean up
```

## 0. Brief

Write five lines before touching code:

1. **Who is it for?** One audience. "Everyone" makes a video for no one.
2. **What does the viewer believe at the start, and what do they find out at the end?**
   If the two are the same, there is no video yet.
3. **The single thing to remember.** Usually one number or one image.
4. **Format and length.** 9:16 reel, 1:1 post, 16:9 explainer; 7–20 s for social.
5. **What footage type it is.** Concept, re-enactment, simulation, illustrative data,
   real data. Say it on screen with `badge=` for the whole video.

A pattern that works well for social video: *an everyday question people have asked
themselves, answered with one fact.* The question is the hook, the scene creates a
little tension (suspects, a hidden moment, a race), the fact is the payoff, and the
closing turns it back to the viewer.

## 1. Story

Write the beats with times, one line each, in a `timing.py` or at the top of
`video.py`. Keep every time in one place: picture, captions and sound all read it,
so moving a beat moves everything.

Checklist:

- Something happens in the first second. A still opening loses people.
- There is a character or an object with intent, and some tension. A clean, correct
  scene with nothing at stake is boring.
- Text adds information the picture cannot give (a time, a count, a name). It never
  narrates what is already on screen.
- No chains of cards, no icons pretending to be actors, no constant zoom.

**Gate:** the story is approved as text before any drawing.

## 2. Three stills (direction)

Render three new stills of the same scene: the opening, the decisive moment and the
payoff. `cuadro stills <project> 1.0 6.0 10.5` saves them and a side-by-side board.

Review the board **at phone size** and answer:

- Can you recognise every object without reading?
- Can you tell what changed between the stills without reading?
- If something is supposed to be hidden, is it really hidden? (In 3D, check the
  per-frame visibility counts, see docs/3d.md.)
- Are perspective, props, shadows and light consistent between stills?
- Would someone recognise the series without the logo?

Fix once if it fails. Do not mark a sketch as final art.

**Gate:** pick one direction. Do not animate before this.

## 3. Seven-second test

Animate only the decisive gesture, with its own sound:
`cuadro render <project> --test 7`. Seven seconds is enough to judge timing,
readability and sound, and cheap enough to throw away.

**Gate:** approved test, or notes and another test.

## 4. Master

`cuadro render <project>` writes:

| File | What for |
|---|---|
| `<slug>_<version>_clean.mp4` | no burned captions; for platforms that add their own |
| `<slug>_<version>_captioned.mp4` | captions burned in; most viewers watch muted |
| `<slug>_<version>.srt` | sidecar captions |
| `<slug>_<version>_cover.png` | cover / thumbnail |
| `<slug>_<version>_mix.wav` | the normalised soundtrack |
| `<slug>_<version>_sheet_*.png` | contact sheets for a one-glance review |
| `<slug>_<version>_report.json` | technical check (below) |

`--review` burns in the safe area and a frame counter, so notes can say
"frame 212" instead of "around the middle".

Bump `version=` for every new cut instead of overwriting the previous one.

## 5. Technical check

Every render opens each file it wrote, decodes it fully and measures it. A render is
not done because the encoder exited; it is done when the report has no warnings.

- duration matches the timeline (±0.1 s), size and codec are right;
- decodes without errors;
- loudness −17…−13 LUFS (target −15), true peak at or below −1 dBTP;
- captions: at most two lines of ~32 characters, on screen 1–6 s, at most 20
  characters per second, none past the end;
- brightness of the last frame (catches black or blank endings).

`cuadro verify any.mp4` runs the same checks on a file from anywhere.

## 6. Review and publish

A person watches the captioned master on a phone, with and without sound, and
approves it. Publishing is a human action. cuadro never uploads anything.

## 7. Clean up

Once a version is approved, move superseded versions, tests and abandoned stills to
the trash (not a permanent delete). Keep the approved master and its source: the
source regenerates it.

## House rules that came out of real reviews

- **End inside the scene.** A closing on a blank page reads as a different video.
  `components.end_card` blurs the last frame behind a veil and asks the question there.
- **One entrance for everything.** Panels and titles enter in the theme's `enter_s`
  with the same curve. Mixed motion looks accidental.
- **Pillow ignores the alpha of text colours.** To fade a panel with its text, draw
  them with `canvas.blend_layer(progress, draw)`.
- **No identifiable people, licence plates or private data** in generated scenes.
  Faceless figures carry a story fine.
- **Everything is code.** Any frame can be regenerated from source. AI assistants are
  useful for writing scenes and recipes; the render itself is deterministic.
- **Low resolution first.** Stills and test frames at a quarter size; full size only
  after approval.
