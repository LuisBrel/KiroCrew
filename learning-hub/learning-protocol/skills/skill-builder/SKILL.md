---
name: skill-builder
description: "Use when a recurring learning capability is missing or unreliable and must be implemented as a standard Agent Skill folder with SKILL.md, references, scripts, assets, trigger tests, and validation; or when updating an existing skill."
license: MIT
compatibility: "Agent Skills hosts; workspace file access recommended."
metadata:
  version: "1.0.0"
  category: engineering
---

# Skill Builder

## Purpose

Create focused, portable, testable Agent Skills. Prefer updating an existing skill or workflow when that solves the gap.

## Build procedure

1. Write the capability gap and evidence that it recurs.
2. Search the installed skill catalog for overlap.
3. Define positive triggers, negative triggers, inputs, outputs, tools, state effects, and failure modes.
4. Choose a lowercase hyphenated name that matches the folder.
5. Write YAML frontmatter with a precise description that says what the skill does and when to use it.
6. Keep `SKILL.md` to core instructions; move detailed material to `references/`, deterministic operations to `scripts/`, and reusable templates to `assets/`.
7. Make every referenced path relative to the skill folder.
8. Add quality gates, boundaries, and safe failure behavior.
9. Add trigger and output evaluation cases.
10. Run package validation and an independent Quality Auditor review.
11. Version the change and record migration implications.

## Trigger discipline

A description should be specific enough to activate on relevant requests and remain silent on adjacent requests. Include domain nouns, task verbs, and distinguishing conditions; avoid “use for anything related to learning.”

## Output format

```text
skill-name/
  SKILL.md
  references/   # optional
  scripts/      # optional
  assets/       # optional
  evals/        # recommended
```

## References

Load `references/skill-spec-checklist.md`, `references/trigger-evals.md`, and `references/versioning.md`.
