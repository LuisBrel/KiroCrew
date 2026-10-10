# Course Factory Operating Playbook

> **One course-building skill:** Learning Hub builds every course with the course-factory skill (`../../../skills/course-factory/SKILL.md`): sources, contract, the gated HTML guide and `aion course quality`. This file is an older Learning Protocol copy of that procedure; where they differ, course-factory wins.

## Stage 1 — Establish the project

- Select a stable slug.
- Fill `COURSE_PROJECT.md` from the official source, not memory.
- Record the actual assessment mode and course type.
- Set current edition and source authority.

## Stage 2 — Intake and transcription

- Run pending-media detection before intake.
- Read every supported source completely.
- Exclude prior outputs.
- Check the manifest for skipped, corrupt, encrypted, or untranscribed items.
- Do not proceed with a false completeness claim.

## Stage 3 — Synthesis handoff

`prepare_synthesis_job.py` creates a Markdown and JSON job with exact paths, sources, gates, output contract, and stop conditions. The agent should work from this packet and the complete corpus.

## Stage 4 — Contract review

Review the contract in this order:

1. official hierarchy;
2. course metadata and source policy;
3. section coverage and source locators;
4. course-type teaching depth;
5. assessment alignment;
6. recall/practice answers;
7. numerical, symbolic, code, and data verification;
8. unresolved limitations.

## Stage 5 — Artifact build

Build all default documents together to prevent drift. Use isolated output directories for comparisons. Do not compare wording to an old pack until the new contract is complete.

## Stage 6 — QA

Run fast OOXML scan first, then full render. Page-level inspection is manual or vision-agent work; rendering alone is not inspection. Record the latest render version used for release.

## Stage 7 — Runtime publication

Publication is an additive state operation. It creates missing nodes and updates course manifests, but preserves evidence. Review draft prerequisite edges before relying on them for compression or skipping.

## Stage 8 — Learning operations

- Start with diagnostic placement.
- Resolve due prerequisite reviews before new dependent content.
- Teach one unit at a time.
- Record support used in every evidence item.
- Promote only after required evidence.
- Schedule delayed retention.
- End sessions with exact next action.

## Stage 9 — Audit and update

Back up the workspace. Diff new sources and contracts. Rebuild and republish. Revalidate changed topics, not necessarily the entire course, unless scope changes make broad re-placement necessary.

## Common failure modes

| Failure | Prevention |
|---|---|
| Roadmap built from headings only | full intake + content-contract review |
| Old generated notes contaminate synthesis | explicit output exclusion |
| Official scope mixed with enrichment | authority/conflict map |
| Formula or code looks plausible but is wrong | independent tool verification |
| Study Guide becomes a wall of solutions | separate workbook + index |
| DOCX passes text checks but renders badly | page-level visual QA |
| New edition erases progress | stable IDs + review-required migration |
| Assistant “remembers” incorrect progress | workspace files are authoritative |
