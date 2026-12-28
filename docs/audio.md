# Sound

All sound is synthesised with NumPy (`cuadro.audio`): no samples, no recordings, no
licences to track. You can also pass your own licensed track as a 48 kHz WAV with
`Video(audio="track.wav")`.

## Three ways to score

1. **A bed by name:** `Video(music="suspense")`. Styles: `playful`, `bright`,
   `suspense`, `tender`, `calm`. Good for drafts and simple pieces.
2. **Effects on the timeline:** `v.sfx(t, "clink", gain, pan)`. Names in
   `cuadro.audio.SFX`: tick, click, cloth, whoosh, rewind, clink, ice, beep, thud,
   pop, chime, step. Any function returning samples works too.
3. **A score written against the picture:** `Video(audio=fn)` where
   `fn(duration)` returns a stereo array built with `Track`, placing notes on the same
   frame numbers as the animation (see `cuadro/examples/scene_3d/video.py`).

## Rules that reviewers asked for

- **No hiss or ambience beds** running under the whole video. Room tone made of noise
  sounds like a fault on phone speakers.
- **No harsh synthetic tones:** square-gated rhythms, naked sine beeps. Use notes
  with a few harmonics and a natural decay (`tone`, `piano`, `bell`, `music_box`).
- **Distant events sound distant.** Fireworks, traffic or crowds go low and soft so
  they do not startle.
- **Silence is allowed** before a reveal.

## Levels

The mix is normalised in two passes with FFmpeg `loudnorm` to −15 LUFS integrated,
−2 dBTP true peak, LRA 8 (`Video(loudness=...)` to change it). The report checks the
encoded file again. Clips under three seconds are not loudness-checked, because
integrated loudness needs a few seconds of programme to be meaningful.
