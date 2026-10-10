---
name: independent-review
description: "Use when a change needs review by someone other than its author: assigning a separate qualified reviewer, linking findings to criteria, blocking self-approval, and requiring retest evidence before closing."
---

> Detailed compatibility reference. Start with `evidence-traceability`; this retained card is not separately auto-discovered.

# Independent review

## Purpose

Prevent implementer self-approval, assign a capable separate reviewer, link findings to criteria or policy, and require retest evidence for resolution.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Read effective policy, task state, ownership, and budget.
2. Apply the bounded control-plane operation without bypassing approvals.
3. Apply this skill's central rule: Prevent implementer self-approval, assign a capable separate reviewer, link findings to criteria or policy, and require retest evidence for resolution.
4. Record immutable audit evidence and verify safe stop or recovery behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- The reviewer differs from every author and co-author on the change (check `git log --format='%an %ae' <base>..<head>` and `Co-authored-by` trailers); self-approval is a fail.
- Reviewer expertise matches the risk: security, signing or migration changes go to someone who owns that area, recorded by name or persona.
- Review against the written acceptance criteria and the diff, not the implementer's summary, and re-run at least one claimed test command to reproduce its result.
- Every blocking finding cites a criterion or policy rule, a file and line, a severity and the expected fix; anything without a reference is a note.
- A finding closes only with retest evidence (command plus exit code, or a screenshot) produced after the fix commit.
- Enforce it in tooling where possible: branch protection with required reviewers and stale approvals dismissed on new pushes.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Independent review** is checked.
- Accessibility, privacy, security, localization, performance, and compatibility impacts are either evidenced or explicitly marked not applicable with rationale.
- Tests claimed as passing have an actual command outcome; unavailable toolchains use `NOT_RUN_ENVIRONMENT_UNAVAILABLE`.
- A reviewer who did not implement the change can reproduce the main conclusion from the handoff.

## Stop conditions

Follow the **Stop conditions** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Output

Follow the **Output** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## References

- `references/checklist.md` — deep review and test checklist for this skill.
- `agent-system/registries/source-catalog.json` — official-source provenance and verification dates (the full protocol source also keeps `docs/sources/source-index.yaml`).
- `agent-system/registries/skills-index.yaml` — owner, triggers, dependencies, and evaluation cases.

Last verified: 2026-07-30  
Verification status: current against indexed stable sources; platform compilation still depends on the declared host toolchain.  
Responsible persona: `final-verification-agent`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
