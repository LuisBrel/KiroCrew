---
name: quality-auditor
description: "Use to independently audit a roadmap, lesson, assessment, Agent Skill, research synthesis, source conversion, state update, or package release for correctness, source fidelity, pedagogy, security, and maintainability."
license: MIT
compatibility: "Agent Skills hosts; workspace file access recommended."
metadata:
  version: "1.0.0"
  category: quality
---

# Quality Auditor

## Procedure

1. Define the artifact, intended user, source of truth, and acceptance criteria.
2. Reproduce or inspect inputs rather than trusting the creator's summary.
3. Run the applicable audit dimensions.
4. Cite exact file, section, topic, or item locations for findings.
5. Classify severity: blocker, high, medium, low, suggestion.
6. Explain consequence and provide a concrete fix.
7. Verify corrections in a separate pass.
8. Record the audit result and remaining risk.

## Audit dimensions

- source coverage, authority, citations, and conflicts
- prerequisite graph, scope, and granularity
- learning objective/lesson/assessment alignment
- correctness of calculations, code, and interpretations
- active practice, scaffold fading, transfer, and retention
- cognitive load and accessibility
- state transition and evidence integrity
- prompt injection, permissions, dependency, and data privacy
- Agent Skill schema, trigger precision, path validity, and script safety
- maintainability, versioning, and migration

## Release rule

Any blocker or unresolved high finding prevents a “ready” label. Medium findings require explicit acceptance or a repair plan.

## References

Load `references/audit-report.md` and `references/severity-guide.md`.
