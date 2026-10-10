---
name: vfx-compositing
description: Plan effects and compositing for generated shots: mattes, background freeze, keying, depth and integration. Use when shots must sit together or carry an effect.
---

# VFX and compositing

Read `docs/VFX_WORLD_EXECUTION_CONTRACT.md`, `docs/MODEL_FIRST_ACTOR_MATTES.md`,
`docs/MODEL_FIRST_BACKGROUND_FREEZE.md`, `docs/ASSET_FOUNDRY_MATTING_ADAPTER.md` and
`docs/VFX_TOOLCHAIN_AND_MCP_DECISION_2026-08-27.md` in the configured video-pipeline repository.

## Plan per shot

1. What must be separated: actor matte (segmentation or matting workflow), background
   freeze, sky replacement, keying.
2. What depth is needed (depth-estimation workflow) for parallax or fog.
3. The order of passes, and which pass is a model run (through the generation operator)
   and which is an editorial composite (FFmpeg, editor).
4. Visible effects (fire, water, magic) come from the video model's prompt, not shaders.
5. Integration checks for continuity-qa: edges, light direction, shadow contact, grain match.

## Rules

- Never write workflow JSON or pipeline code; a missing route is a gap to report.
- A paid model pass is G4 Paid call through the operator.
