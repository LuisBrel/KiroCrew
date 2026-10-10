---
name: agent-orchestration
description: Route tasks to project skills, coordinate worktrees and handoffs, preserve scope and require independent integration evidence.
---

# Agent Orchestration

## When to use
Coordinate bounded tasks, context and independent review across coding agents. Apply only to the relevant milestone; optional services remain off until their activation gate.

## Required context
Read `AGENTS.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_STATUS.md`, then AGENTS.md; agents/TEAM_AND_HANDOFFS.md; agents/CONTEXT_ROUTING.md. Confirm owner decisions and current source versions before release-sensitive work.

## Procedure
1. Load the current context and only relevant skills; inspect the actual workspace before planning edits.
2. Assign bounded PRD-linked tasks with explicit owned files and dependency order; use branches/worktrees where authorized.
3. Require exact evidence and independent review for migrations, security, billing and release changes.
4. Summarize accepted decisions and link artifacts; do not promote third-party content or legacy advice into authority.

## Deliverables
Task assignment, concise decision log and complete handoff with next safe action. Use `templates/TASK_HANDOFF.md` with files, exact commands, exit codes and unresolved items. Update relevant PRD and release-gate evidence; never mark passed based on intention.

## Failure and stop conditions
Do not claim teams are running autonomously or that these Markdown skills are automatically installed in a particular agent product. Do not spend, deploy, publish, sign, notarize, upload to TestFlight or the App Store, install on a physical device, accept terms or expand collection without the owner's explicit authorization. Preserve user data while reporting blockers.

## Verification
Add a success case plus cancellation, invalid input and recovery cases appropriate to the change. Run available tests; record unsupported platform work as NOT RUN. Source IDs: A01. Resolve in `research/SOURCES.md`; API references with incomplete text retrieval need implementation-time verification.

## Task-specific implementation checks
Give one agent ownership of each task and require another review for risky changes. Each task declares inputs, required skills, allowed files, dependency tasks, acceptance IDs, checks and maximum attempts. Use one simulator lease per active UI agent and separate result directories. On restart, load the checkpoint and current git diff rather than assuming prior context. No agent may modify the approval contract or skip a test to self-certify success.

## Workflow
Use `workflows/12_MULTI_AGENT_COORDINATION.md` from KIT_ROOT.

## v2.1 operational corrections

Do not reset a failed task under a new ID to evade budgets. A three-attempt cap remains even when log timestamps prevent identical-failure detection. Treat passing task receipts as ready for independent review, never approval to merge, deploy or publish.

See [repair ledger](../../FIXES.md), [native runbook](../../docs/engineering/NATIVE_VALIDATION.md) and [migration workflow](../../workflows/15_KIT_UPGRADE.md).

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G090 | Coding-agent skill/tool discovery smoke test recorded | project_policy |

### Source links to recheck

- [A01 — App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
- [E02 — Codex AGENTS.md discovery](https://developers.openai.com/codex/guides/agents-md)
- [E03 — Codex skill discovery](https://developers.openai.com/codex/skills)
- [T06 — XcodeBuildMCP client configurations](https://www.xcodebuildmcp.com/docs/clients)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
