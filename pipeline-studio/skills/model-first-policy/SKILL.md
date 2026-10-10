---
name: model-first-policy
description: Pipeline Studio's model-first production rule: picture and motion come from image and video models, never drawn or code-animated routes. Use before any visual decision.
---

# Model-first policy

Owner direction 2026-09-09, carried by the repository's
`docs/MODEL_FIRST_PRODUCTION_POLICY.md` in the configured video-pipeline repository: visual production uses image and
video models, including 2D, cartoon, anime, retro and stop-motion looks.

## Rules

1. Picture comes from an image or video model. Never propose or run the retired SVG,
   vector, textured-strip or authored 2D character routes, including old drafts or
   retakes of them. Historical outputs stay readable.
2. A look is art direction; a technique is something else. "Stop-motion" here is a
   model look, not stop-motion capture (`docs/ART_DIRECTIONS_VS_TECHNIQUES_2026-09-29.md`).
3. FFmpeg does editorial only: cut, conform, colour match, caption burn, mix. It never
   draws or animates picture.
4. New Blender assets are Astra's alone. Write a request; never author a 3D asset.
5. Never ask an image model to render exact text. Titles, labels and captions are added
   in the editorial layer.
6. Main models are recorded in `configs/models/registry.json` and
   `configs/models/licences.json`; alternatives are switchable, not defaults. Read the
   record; do not swap a default on your own.
7. Do not silently fall back to a drawing or a still when a model route fails: report it.
