---
name: retake-protocol
description: Turn a review note into retakes without losing evidence: what to change, which run path, what goes stale. Use after continuity-qa returns a retake list.
---

# Retake protocol

Read `docs/RETAKE_LIFECYCLE.md` and `docs/REVIEW_AND_REGENERATION.md` in the configured video-pipeline repository.

## Steps

1. Take the retake list (shot ids and reasons) from continuity-qa's hand-off.
2. For each shot, change one thing at a time: prompt wording, seed, reference, model, or
   the keyframe. Write the change and why.
3. Prepare the retake request for the run tab (frame retake or motion retake with a note).
   A cloud retake is G4 Paid call again: one approval per call.
4. Name what goes stale: a new still makes that shot's motion and any in-between link
   stale. Nothing reruns on its own; list what needs a new run.
5. Never delete a failed take or its receipt. Keep the old take; the pick moves.
6. After the run, hand the new receipt back to continuity-qa. Two failed retakes of one
   shot with the same approach: change the approach or raise it to the director.
