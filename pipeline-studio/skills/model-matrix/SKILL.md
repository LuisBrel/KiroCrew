---
name: model-matrix
description: Read which model serves which job, its host, licence role and installed state, from the repository's model record. Use before naming a model in a draft or compare.
---

# Model matrix

The record is the data behind the run tabs' model dropdowns:
`configs/models/registry.json`, `configs/models/licences.json` and
`content_pipelines/_shared/workflows/catalog.json` in the configured video-pipeline repository. Read it every time; never
answer from memory.

## Columns to read per model

`task` (t2i, edit, i2v, t2v, flf2v, tts, music, ...), `role` (main, alternative,
retired), `host` (Mac local or cloud route), `installed` (`true`, `false` or `unknown`),
`licence` and `licence_url`, `commercial_ok`, `eu_ok`, catalog status (`production` or
`experimental`) and the risk note.

## Rules

1. Main first, then alternatives. A model with `installed: false` is never offered as
   runnable; installing it is G5 Mac model install.
2. A cloud model is always G4 Paid call, one approval per call, with its quote.
3. Carry the licence note into the hand-off for studio-rights-provenance. The main video
   and image models carry a risk accepted by Luis on 2026-10-05, to revisit before
   monetising; repeat it, never resolve it yourself.
4. A catalog entry is not a runtime qualification: "listed" does not mean "renders well
   on the Mac". Say NOT CHECKED until a receipt exists.
