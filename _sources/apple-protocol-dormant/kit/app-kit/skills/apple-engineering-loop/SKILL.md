---
name: engineering-loop
description: Run a bounded inspect-plan-code-test-review loop with explicit evidence and stop conditions.
---

# Engineering Loop

## When to use
Run a bounded inspect-plan-code-test-review loop with explicit evidence and stop conditions.

## Required context
Follow KIT_ROOT/REPO_ROOT definitions in AGENTS.md. Read core steering, current status, the task and its applicable gate/source IDs. Do not read unrelated credentials or all skills at once.

## Procedure
1. Create one task with objective, allowed paths, acceptance/gate IDs, required check profiles and max three attempts. Confirm that dependencies and required skills are satisfied.
2. Inspect current implementation and reproduce the relevant failure. Plan the smallest coherent patch, including rollback and negative cases. Do not invent a failing test result.
3. Implement within the allowed surface. Request a separate scope change for dependencies, account/cloud features, generated project format or permissions.
4. Run the required checks through the receipt runner. For UI work, build, launch, exercise and inspect a real screenshot/log sequence on the selected simulator. Native/device evidence is not replaced by portable tests.
5. Record the result in `task_loop.py`. Fix from concrete diagnostics, not repeated blind regeneration. Stop on repeated identical failure, stale evidence, out-of-scope writes, tool loss or the attempt budget.
6. When all required checks pass on the same current tree, state becomes `ready_for_review`. Obtain independent review and hand off; never make the loop self-approve publication.

## Deliverables and stop conditions
Task/checkpoint JSON, current receipts, changed-file summary and review request. No model API or background agent daemon is started by this helper.

## Verification
Run the appropriate checks with exact command/revision/exit evidence. Record blocked platform work as NOT RUN. Do not authorize publication, account actions or purchases from a skill.

## Workflow
Use `workflows/03_ENGINEERING_LOOP.md` from KIT_ROOT.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G087 | Engineering-loop evidence is current and independent review completed | project_policy |

### Source links to recheck

- [E07 — OpenAI harness engineering](https://openai.com/index/harness-engineering/)
- [E08 — Git worktree manual](https://git-scm.com/docs/git-worktree)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
