---
name: session-continuity
description: "Use at the start or end of a learning session, after an interruption, when the learner asks “where are we?”, or when reconstructing the exact next step from persistent state."
license: MIT
compatibility: "Agent Skills hosts; workspace file access recommended."
metadata:
  version: "1.0.0"
  category: state
---

# Session Continuity

## Start protocol

1. Locate the workspace and active learner profile.
2. Read the last session receipt and state files.
3. Verify that referenced curriculum and roadmap versions still exist.
4. Identify due reviews that are prerequisites for today's topic.
5. Report: active track, last completed evidence, current status, exact next action, and any uncertainty.
6. Ask for clarification only when state cannot resolve the ambiguity.

## Interruption recovery

- preserve the unfinished step and learner's last response
- do not mark the objective complete
- create a checkpoint with what was shown versus what the learner executed
- resume at the smallest incomplete action, not at the beginning of the whole topic

## End protocol

1. Record evidence and status updates.
2. Capture the learner's decisive error or insight.
3. Schedule reviews.
4. Write the exact next prompt/action.
5. Produce a concise receipt the learner can read.

## Failure handling

If state files disagree, do not choose silently. Compare timestamps, evidence IDs, and curriculum versions; route unresolved contradictions to `quality-auditor` or the Progress Steward.

## References

Load `references/resume-report.md`.
