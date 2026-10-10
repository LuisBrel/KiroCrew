---
name: look-bible
description: Write one look bible per project: palette, style preset, lens and light language, negative prompts, technique. Use before any style frame or keyframe.
---

# Look bible

Read `configs/style-presets/library-v1.json`, `VISUAL_STYLES.md` and
`docs/ART_DIRECTIONS_VS_TECHNIQUES_2026-09-29.md` in the configured video-pipeline repository.

## Sections

1. **Preset**: the base style preset id from the library, and what you change.
2. **Palette**: 5-7 named colours with their role (key, shadow, accent, skin, sky).
3. **Light**: time of day, key direction, contrast, practicals.
4. **Lens and camera language**: focal range, depth of field, movement style.
5. **Texture**: grain, line weight, material (for a stop-motion look: clay, felt, wood).
6. **Negative prompt**: what must never appear, shared by every shot.
7. **Technique**: which generation technique each shot type uses, from the repository's
   technique table.
8. **Style frames**: 3-6 prompts for the generation operator, each naming what it proves.

## Rule

Art direction is free; a different animation technique is not. A look the table lists as
not available today is reported as a gap, not faked with a different technique.
