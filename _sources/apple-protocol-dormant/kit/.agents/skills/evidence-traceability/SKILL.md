---
name: evidence-traceability
description: Link requirements, skills, code tasks, tests and release evidence; reject missing or stale coverage.
---

# Evidence Traceability

## When to use
Link requirements, skills, code tasks, tests and release evidence; reject missing or stale coverage.

## Required context
Follow KIT_ROOT/REPO_ROOT definitions in AGENTS.md. Read core steering, current status, the task and its applicable gate/source IDs. Do not read unrelated credentials or all skills at once.

## Procedure
1. Read the canonical gate registry and selected skill registry. Every gate needs applicability, one primary skill, source IDs, an owner/reviewer and acceptance evidence appropriate to its nature.
2. Generate catalog views from the registries; do not maintain disconnected copies. Check the seven user requirement groups as well as conditional capabilities.
3. Separate documentation coverage from implementation state and verified behavior. Map each code change to acceptance IDs and use original command receipts as attachments.
4. Validate build/revision identity, current source review, artifact/log hashes, success/skip distinctions and independent reviewer notes. An existing filename alone is not evidence.
5. Run negative tests for omitted gates, empty approval text, stale source review, outside paths and mismatched hashes. Record genuine gaps rather than claiming all future requirements covered.

## Deliverables and stop conditions
Coverage matrix, generated skill routing, integrity report and explicit remaining gaps. A machine check cannot authenticate a human or guarantee legal/security completeness.

## Verification
Run the appropriate checks with exact command/revision/exit evidence. Record blocked platform work as NOT RUN. Do not authorize publication, account actions or purchases from a skill.

## Workflow
Use `workflows/08_INDEPENDENT_REVIEW.md` from KIT_ROOT.

## v2.1 evidence invariants

Receipts bind both kit and selected app source trees, require meaningful nonzero test output and current timestamps, and record the actual subject tested. Candidate feature flags must match declared scope; an enabled conditional feature cannot retain an inactive gate. Review records must match the named reviewer but are not authenticated human signatures. See [repairs](../../FIXES.md) and [native verification](../../docs/engineering/NATIVE_VALIDATION.md).

## Visual evidence (v2.2)
Bind the [visual review](../../docs/design/VISUAL_REVIEW.md) to repo/commit/build/fingerprint. Hashes prove unchanged files, not truthful visual content or independent human identity. Release G063 must reference a validated visual record in addition to normal attachments; incomplete product states continue blocking release.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G083 | Skill routing and requirement coverage validated | project_policy |

### Source links to recheck

- [E01 — Agent Skills specification](https://agentskills.io/specification)
- [E02 — Codex AGENTS.md discovery](https://developers.openai.com/codex/guides/agents-md)
- [E07 — OpenAI harness engineering](https://openai.com/index/harness-engineering/)
- [T01 — XcodeGen ProjectSpec](https://github.com/yonaskolb/XcodeGen/blob/2.46.0/Docs/ProjectSpec.md)
- [E12 — GitHub macOS 15 runner image and installed Xcode versions](https://github.com/actions/runner-images/blob/main/images/macos/macos-15-Readme.md)
- [D13 — Create UI prototypes using agents in Xcode — WWDC26](https://developer.apple.com/videos/play/wwdc2026/227/)
- [D15 — Perform accessibility audits for your app — WWDC23](https://developer.apple.com/videos/play/wwdc2023/10035/)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->

## Apple Protocol supervised packet binding

When this module is integrated, use parent `scripts/prepare_task.py` and
`scripts/verify_task.py` for source-bound supervised tasks. A Git commit alone
cannot capture uncommitted changes. Read `docs/operations/HANDOFF_INTEGRITY.md` relative to PROTOCOL_ROOT,
as defined in the [integration adapter](../../PROTOCOL_ADAPTER.md).
In the KiroCrew app package those parent scripts and `docs/operations/HANDOFF_INTEGRITY.md`
are not shipped: use `templates/TASK_HANDOFF.md` and `scripts/task_loop.py`, and record the
packet binding as NOT RUN.
`CURRENT_NOT_AUTHORIZED` is context consistency, not permission or review approval.
