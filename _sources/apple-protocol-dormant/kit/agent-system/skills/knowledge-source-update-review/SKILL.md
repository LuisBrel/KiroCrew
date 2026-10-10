---
name: knowledge-source-update-review
description: "Use when refreshing guidance from external sources: an Apple documentation or SDK change, a new OS beta, or a stale source-catalog entry whose provenance, date, hash or stable/beta status needs rechecking."
---

> Detailed compatibility reference. Start with `source-maintenance`; this retained card is not separately auto-discovered.

# Knowledge-source update review

## Purpose

Verify official-domain provenance, dates, hashes, stable or beta status, affected guidance, copyright-safe excerpts, proposed patches, and human decisions.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Read effective policy, task state, ownership, and budget.
2. Apply the bounded control-plane operation without bypassing approvals.
3. Apply this skill's central rule: Verify official-domain provenance, dates, hashes, stable or beta status, affected guidance, copyright-safe excerpts, proposed patches, and human decisions.
4. Record immutable audit evidence and verify safe stop or recovery behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Confirm each source URL is on an official domain (such as developer.apple.com or swift.org) and record its retrieval date and a content hash.
- Label each source stable or beta, and do not change default guidance for beta-only behavior without marking the guidance as beta.
- Diff the refreshed source against the cached version and list exactly which skills, checklists or rules cite the changed part.
- Keep quotations short and attributed; restate guidance in original words rather than copying documentation text into the kit.
- Propose the change as a patch with before and after text, and leave acceptance to a named human reviewer.
- Update the Last verified date and verification status only after the review is accepted, and flag entries past their recheck interval.
- A finding is a guidance line citing a source that no longer says it, or a catalog entry missing its date or hash.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Knowledge-source update review** is checked.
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
Responsible persona: `knowledge-curator`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
