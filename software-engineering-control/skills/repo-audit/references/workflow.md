# Repository assessment workflow

## 1. Identify repository and question

Record the repository root, current branch/HEAD, requested scope, and as-of
timestamp. If no repository exists, stop with a manual checklist.

## 2. Snapshot local state

Read status before everything else. Record:

- branch and detached-HEAD state;
- HEAD commit;
- clean/dirty/unavailable worktree;
- upstream, ahead/behind from existing refs;
- changed and untracked paths without opening sensitive files unnecessarily;
- recent commits relevant to the request; and
- existing local CI/release configuration.

Use `references/native-git.md`.

## 3. Probe remote coverage

Check whether a configured GitHub MCP or client already exists. Do not install
or authenticate. Inspect only dimensions needed by the request:

- issues: stale/high-impact/unowned/blocking;
- pull requests: review state, conflicts, required checks, age;
- CI: latest relevant runs, failed jobs, failure evidence;
- releases: latest release, unreleased changes, blockers, tag state.

Record unavailable dimensions explicitly.

For each dimension marked `checked`, add at least one `coverage_evidence`
record containing `type`, `source`, timezone-aware `observed_at`, and `detail`.
The observation cannot occur after the report's `captured_at`. Keep an empty
evidence list for unavailable or not-applicable dimensions.

## 4. Build findings

One finding equals one actionable condition. Rank:

1. security/data-loss/release integrity;
2. failing required CI or blocked merge;
3. user-facing defect or active incident;
4. stale/unowned work that blocks progress;
5. maintenance and hygiene.

Do not turn every observation into a finding. Name impact and the smallest
useful action.

## 5. Propose, do not silently act

Create an action envelope for any mutation. Show exact content and target, then
wait for approval. Recompute the hash after every edit. Do not create an action
envelope for amend, rebase, reset, force/history rewrites, branch-protection
changes, or repository-secret changes; provide explicit manual instructions
instead.

## 6. Validate and report

Run `validate_repo_report.py`. If coverage is unavailable, the report can still
pass only when limitations say so.

## Good and bad finding

Good:

> High, CI: required `windows-py313` failed on commit `abc123` at 2026-07-29
> because the wheel build cannot find `libpq`; merge remains blocked. Evidence:
> run URL and failing step excerpt. Action: fix the Windows dependency path,
> then request a rerun.

Bad:

> CI looks broken. Rerun it.

The bad finding has no commit, job, evidence, cause boundary, or approval.
