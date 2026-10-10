# Repository health report

## Order

1. **State** - repository, branch, HEAD, worktree, captured time.
2. **Top actions** - at most three, ordered by impact.
3. **Findings** - verified evidence and consequence.
4. **Coverage** - Git, issues, PRs, CI, releases, with timestamped evidence for
   every dimension marked checked.
5. **Limitations** - stale refs, unavailable adapters, skipped sensitive scope.
6. **Proposed actions** - exact envelopes, all unexecuted unless approved.

Every evidence timestamp and completed action must be at or before the report's
`captured_at`; approval must precede execution.

## Severity

- `critical`: active security/data-loss/release-integrity risk.
- `high`: blocks merge/release or likely user-facing failure.
- `medium`: material maintenance or delivery risk.
- `low`: hygiene with bounded impact.
- `info`: context, not a problem.

## Good report excerpt

> State: `main` at `abc123`, worktree dirty (2 tracked, 1 untracked), captured
> 2026-07-29T10:20:00+02:00. Existing `origin/main` ref was last updated
> 2026-07-27; no fetch performed.
>
> Top action: fix required Windows CI before merge. Issue/PR and remote release
> coverage are unavailable because no GitHub adapter is configured.

## Bad report excerpt

> Repo mostly healthy. A few old branches could probably be deleted.

The bad report has no evidence, as-of state, impact, or coverage boundary.
