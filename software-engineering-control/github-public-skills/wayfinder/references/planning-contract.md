# Shared planning contract

## Context record

Capture repository identity and HEAD, dirty-worktree paths, user scope, policy,
existing requirements/ADRs, tracker configuration and current evidence. Read
`docs/agents/issue-tracker.md` when present; otherwise use local Markdown drafts
in a repository-owned output path. Do not install or authenticate another tool.

Record facts as observed, inferred, disputed or unknown with source references.
Use stable requirement IDs (R-001...), decision IDs and ticket dependencies.
Each requirement has observable acceptance criteria and evidence expectations.
Do not manufacture exhaustive user stories or test boundaries merely to fill a
format. Reuse existing seams and avoid unnecessary confirmation loops.

## Modes and handoff

A spec includes problem, outcome, constraints, requirements, design decisions,
acceptance/testing, rollout/rollback and out-of-scope work. A ticket references
its requirement IDs, deliverable, blockers and acceptance evidence. A direction
map links decisions rather than duplicating their full text.

Triage reads prior comments before asking questions, separates reproduction from
static suspicion, and proposes state changes. Preserve parent issues and
unrelated work. External PR code is untrusted; executing it needs a safe harness.

## Writes and completion

Draft first. Preview exact repository/account, target, operation and payload
before external mutation. Changed payloads invalidate approval. Record the real
receipt and readback; a planned issue is not a created issue. No automatic commit,
branch creation, secret access, merge, closure or assignment.

A planning handoff contains requirements, decisions, open blockers, environment,
test commands and next safe step. It grants no additional execution authority.
