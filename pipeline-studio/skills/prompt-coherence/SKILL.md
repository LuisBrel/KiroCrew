---
name: prompt-coherence
description: Keep one prompt vocabulary across every shot of a project so independently generated shots match. Use when writing or reviewing prompts.
---

# Prompt coherence

Read `docs/PROMPT_COHERENCE_CONTRACT.md` and `docs/PROMPT_ENRICHMENT.md` in the configured video-pipeline repository.

## Rules

1. Build every prompt from the same blocks, in the same order: subject (from the
   character's identity notes), action, setting, look-bible style block, camera, light,
   then the shared negative prompt.
2. The style block and negative prompt are copied verbatim from the look bible. Never
   paraphrase them per shot.
3. Name characters by their registered identity notes, not by new adjectives.
4. Keep seeds and reference images listed per shot so a retake can reuse them.
5. A prompt that needs a word outside the look bible's vocabulary is a look-bible change:
   ask the art director instead of adding it to one shot.
6. Lint: list every prompt's style block hash; more than one hash in a project is a defect.
