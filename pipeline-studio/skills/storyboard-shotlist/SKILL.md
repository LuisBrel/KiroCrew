---
name: storyboard-shotlist
description: The phase B shot-list schema and board prompts for Pipeline Studio. Use when turning a locked script into shots.
---

# Storyboard shot list

The schema matches the repository's phase B scene-decomposition output and the boards in
the Storyboard run tab. Reference: `configs/pilots/blueprint-regenerative-braking-v1-storyboard.json`
and `tools/build_storyboard.py` in the configured video-pipeline repository (read only; never run).

## One row per shot

| Field | Content |
|---|---|
| `shot_id` | `s01a`, `s01b` (scene number + letter) |
| `beat` | the script beat it serves |
| `duration_s` | from the beat's speech budget |
| `framing` | wide, medium, close, insert, with the subject |
| `line` | the narration or dialogue line under it |
| `sound_cue` | ambience, effect or music cue, or `none` |
| `link` | to the next shot: `cut`, `continuous` or `in-between` |
| `board_prompt` | a still prompt in the look bible's vocabulary |

## Rules

1. Shot durations add up to the beat's duration; check with
   `docs/MEASURED_TIMING_PREFLIGHT.md`.
2. `continuous` means the next shot starts on this one's end frame; `in-between` needs a
   prompt for the motion between two frames. Do not set both on one link.
3. Board prompts describe picture only: no text to render (model-first-policy).
4. Draft stills are rendered by studio-generation-operator through the run tab, never by you.
