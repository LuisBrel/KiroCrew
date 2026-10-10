# Repository action approval

## Actions requiring an envelope

- commit, amend, rebase, reset, stash, branch switch/delete;
- fetch/pull when it changes local refs or files;
- push, force push, tag, release;
- create/edit/comment/close an issue;
- create/edit/review/merge/close a pull request;
- rerun/cancel CI;
- change labels, assignees, milestones, permissions, secrets, or protections.

Read-only queries do not require approval.

## Envelope

Use `assets/templates/action-envelope.json` and record:

- stable ID;
- local or remote scope;
- action kind;
- exact repository/branch/issue/PR/run/release target;
- exact payload or command;
- SHA-256 of that exact payload;
- approved boolean and timestamp;
- executed boolean and timestamp; and
- resulting URL/commit/ref when executed.

Approval applies once. If target or payload changes, set `approved` and
`executed` false, recompute the hash, and ask again.

When `approved` is false, `approved_at` must be null. When `executed` is false,
`executed_at` and `result` must be null. When execution occurs, approval must
come first and both timestamps must be no later than the report's
`captured_at`.

The desk never executes amend, rebase, reset, force/history rewrites,
branch-protection changes, or repository-secret changes. Do not put these in an
action envelope; explain the risk and leave exact manual steps to the user.

## Pre-execution checks

- worktree state has not changed unexpectedly;
- target still exists and refers to the same object;
- required CI/review policy still holds;
- action is not broader than approved; and
- no secret or private data appears in the outbound payload.

## Good and bad envelopes

Good:

> Action: comment on PR 42 with the exact five-line test summary shown to the
> user. SHA-256 recorded. Approved once at 2026-07-29T10:30:00+02:00.

Bad:

> User said "go ahead" earlier, so I also merged the PR after editing the
> comment.
