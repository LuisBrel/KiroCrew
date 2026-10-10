---
name: shot-spec
description: Write the per-shot generation spec: camera, motion, first and last frame, technique and duration tier. Use for every shot before it is generated.
---

# Shot spec

Read `docs/GENERATED_MOTION_WORKFLOW.md`, `docs/MINIMAX_H3_LENGTH_TIERS_2026-09-29.md`,
`docs/FAST_VIDEO_ROUTES_2026-09-27.md` and `docs/SCENE_GAZE_MOTION.md` in the configured video-pipeline repository.

## One spec per shot

| Field | Content |
|---|---|
| `shot_id` | from the shot list |
| `camera` | size, angle, movement (static, pan, tilt, dolly, orbit, handheld) |
| `subject_motion` | what moves, how far, at what pace |
| `technique` | T2V, I2V, FLF2V or depthflow, as the repository lists them as available |
| `first_frame` / `last_frame` | the keyframes it needs (FLF2V needs both) |
| `duration_tier` | the model's supported length tier, not an arbitrary second count |
| `model_preference` | main model first; alternatives only as recorded in the model record |
| `prompt` | built per prompt-coherence |
| `acceptance` | what continuity-qa should check |

## Rules

1. An animator's key poses become first and last frames; the model does the in-betweens.
2. Respect each model's size and frame-count rules from the model record; never promise a
   length the tier does not have.
3. A shot the available techniques cannot make is a gap to report, not a different
   technique dressed up.
