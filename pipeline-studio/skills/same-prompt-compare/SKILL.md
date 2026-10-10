---
name: same-prompt-compare
description: Plan a same-prompt comparison across models: fixed prompt, seed and reference, one column per model, a receipt per cell. Use when choosing a model for a shot.
---

# Same-prompt compare

This plans what the Compare run tab executes. You write the plan; Luis presses Start.

## Plan

1. One reference (a still or keyframe from the board) and one prompt, fixed.
2. One seed, fixed, and the same duration tier where the models allow it.
3. Columns: the main model first, then the alternatives the model record lists as
   installed. Mark any cloud column "needs approval": each one is G4 Paid call.
4. Note each model's setting changes the run tab will show (size multiples, frame counts)
   so nobody reads a resized result as a model difference.

## Reading the results

1. Only cells with a receipt count. A missing cell is `not run`, never a loss.
2. Compare on the shot spec's acceptance notes: identity, motion, artefacts, timing.
   Record wall time per cell from the receipt.
3. Write the comparison sheet: one row per model, the receipt path, what passed and
   failed, and your pick with one reason.
4. Picking a take is recorded in the run tab ("use this take"); you name the pick, Luis or
   the director records it.
