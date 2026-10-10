---
name: learning-resource-evaluator
description: "Use when comparing books, courses, videos, apps, documentation, problem banks, or tutors for a learner and goal; when deciding whether a source should enter the roadmap; or when auditing resource quality and coverage."
license: MIT
compatibility: "Agent Skills hosts; workspace file access recommended."
metadata:
  version: "1.0.0"
  category: research
---

# Learning Resource Evaluator

## Procedure

1. Define the target outcomes and learner profile.
2. Verify the resource exists, version/date, authorship, and access conditions.
3. Map content coverage to curriculum nodes.
4. Evaluate explanation quality, correctness, examples, practice, feedback, assessment, accessibility, and source transparency.
5. Check prerequisite assumptions and difficulty progression.
6. Identify missing topics, outdated sections, and likely cognitive overload.
7. Assess fit for the learner's tools, language, schedule, and exam format.
8. Recommend a role: primary spine, supplementary explanation, practice bank, reference, or reject.
9. Avoid redundant resources that create switching overhead.

## Scorecard

Use 0–3 ratings for authority/currentness, coverage, sequencing, explanation, active practice, feedback, assessment validity, accessibility, and learner fit. A high aggregate score does not override a critical correctness or scope failure.

## Output

Return a comparison table, the recommended role of each resource, and the exact curriculum gaps still requiring another source.

## References

Load `references/evaluation-rubric.md`.
