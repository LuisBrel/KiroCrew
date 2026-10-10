---
name: character-reference-sheets
description: Make character identity from image-model reference sheets and registered view sets; hand any 3D asset to Astra. Use when a recurring or one-off subject needs a stable look.
---

# Character reference sheets

Read `docs/REGISTERED_CHARACTER_VIEW_SET.md`, `docs/CHARACTER_VIEW_REGISTRATION.md`,
`configs/characters/` and `docs/ASSET_FOUNDRY.md` in the configured video-pipeline repository.

## Steps

1. Brief: name, role, age range, silhouette, costume, props, the look bible's palette.
2. Prompts for a front view first, then side, back and 3-5 expressions, each using the
   same identity block.
3. The generation operator renders them through the run tab (the main image route, with
   multi-reference pose edits for the extra views). You never render.
4. Register the set: the file names, the identity notes for prompts, and the reference
   images every later shot of this character must load.
5. Costume and prop sheets follow the same pattern.

## Gates and limits

- A real person's likeness is G8 Likeness or voice clone: stop before any image.
- The set is part of G3 Look and character lock.
- A new 3D or Blender asset is Astra's alone. Write the request with the view set
  attached; never author one.
