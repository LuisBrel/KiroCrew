# W24 — Quality Audit and Release

## Trigger

Before releasing a roadmap, course pack, Agent Skill, major assessment, generated source course, package update, or claiming a system is ready.

## Participants

Quality Auditor independent of the creator, relevant domain expert, Source Grounding.

## Steps

1. Define artifact version, intended user, source of truth, and acceptance criteria.
2. Run package/schema/script validation as applicable.
3. Audit source fidelity, scope, conflicts, and citations.
4. Audit prerequisites, outcomes, lessons, assessments, transfer, and retention.
5. Recompute calculations/run code and tests.
6. Audit state transitions, security, privacy, and prompt-injection handling.
7. Audit Agent Skill format, triggering, paths, and maintainability.
8. Report findings by severity with exact locations and fixes.
9. Repair and re-run the audit.
10. Release only with no blocker/high findings; record residual risk and version.

## Outputs

Audit report, test logs, repaired artifact, release verdict, and changelog entry.

## Completion gate

All blockers/high findings are resolved and the released version is reproducible from recorded files/tests.
