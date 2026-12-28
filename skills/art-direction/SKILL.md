---
name: art-direction
description: Direct one short animated video before animating it: read the brief and the scene code, write a short diagnosis, produce three new stills of the same scene and a comparison board with cuadro, review them at phone size, and stop for a human choice. Use when starting or rescuing a video made with cuadro.
disable-model-invocation: true
---

Work in the project folder of the video named in $ARGUMENTS. Keep existing versions; write new material into a new version folder or bump `version=`.

## 1. Short diagnosis

Read only text sources: the brief, `video.py`, `timing.py`, and at most two components they import. Do not decode or describe videos you have not watched. Follow the piece from the story to the drawing functions and note: shots and their durations, camera moves, what covers what, text treatment, planned sound, review mechanism. Separate what is declared from what is actually called.

Write `diagnosis.md`, at most 500 words: up to five findings, each with file and line, evidence, risk, the smallest change and how to test it. Mark each as observed, inferred or pending.

## 2. Direction before animation

Define one scene: what the viewer believes at the start and discovers at the end; where the camera is; what hides what; light, materials, action and sound. Text only adds what the picture cannot say. Avoid chained cards, icons acting as characters, narrating text and constant zoom.

Make three new stills of that same scene (opening, decisive moment, payoff) with `cuadro stills <project> <t1> <t2> <t3>`, which also writes the side-by-side board. Use original drawing or the 3D studio, never frames lifted from someone else's video.

## 3. Review

Look at the board shrunk to phone size. Can each object be recognised? Is the change clear without reading? Does the obstacle really hide the action (check visibility counts in 3D)? Are perspective, props, shadows and light consistent? Would the series be recognisable without a logo? Fix once if it fails.

Deliver the diagnosis, the board and the editable sources, then stop and wait for a person to choose. Do not animate and do not publish.

## 4. After the choice

Only when asked: animate a 6–8 second test of the decisive gesture with its own sound (`cuadro render <project> --test 7`). Keep everything else paused until that test is approved.
