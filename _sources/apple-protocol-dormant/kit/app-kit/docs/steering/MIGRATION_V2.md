# Consolidation and migration from the previous kit

This edition supersedes the steering/skill/automation layer of `Apple_First_App_Agent_Kit_2026-09-06.zip`. Original product research, specifications, partial native starter, portable core, backup/commerce guidance and optional-backend examples were retained unless explicitly updated.

| Previous material | Unified destination/change |
|---|---|
| `skills/<name>/SKILL.md` | `.agents/skills/<name>/SKILL.md`, expanded with workflow and generated requirement/source coverage |
| Skill lists scattered across docs | `.agents/registry.json` plus generated `SKILLS_MAP.md` |
| Apple requirement checklist | `compliance/release-gates.json`, explicit ownership/applicability/evidence; generated maps |
| Source list | `research/sources.json`, provenance/freshness plus generated URLs and skill links |
| Root onboarding/context | Short steering plus `docs/steering/` and task-selected workflows |
| Old release “file exists” checks | Candidate/build/commit/artifact/evidence/source binding; still a cooperative checker, not authentication |
| Nested legacy ZIP/history copies | Removed from active package to avoid contradictory duplicate context |
| Original synthetic report | Retained unchanged as an illustration, not new native execution evidence |

The seven user-specified publishing categories are mapped explicitly. New skills cover repository setup, engineering loops, evidence, XcodeBuildMCP, dependencies, source maintenance and owner account setup. Documentation coverage is checked; app implementation gaps remain listed and release remains blocked.

Do not copy this edition over an active project blindly. Adopt with dry-run setup, preserve existing instructions and review diffs. Installed client layouts may differ; skill symlinks/adapters need actual discovery tests. No vendor's full source, runtime, models or font files are redistributed.

Original v1 archive SHA-256 (provenance, not a bundled duplicate): `17628ee233890da06bfbe65b129bbbf7ad82f692bdedcf93c1317f0b48b22b1f`.
