# Local Git engine behind repo-audit

Division of labor: repo-audit owns the *standards* — read-only assessment,
coverage honesty, "never mutate" rule, 7-64 digit HEAD checks. Local Git is
the *engine*. There is intentionally **no GitHub MCP, no `gh`, no remote
credentials** — per project decision, everything stays local and secure.

Engine status (verified 2026-07-31):
- `git` = Apple Git 2.50.1 at `/usr/bin/git` (system, no homebrew shadowing)
- GitHub MCP: NOT installed, NOT wanted. Do not install `gh`, a GitHub MCP, or
  credentials during a task (repo-audit's never-install rule).
- Remote work is limited to what local refs/config reveal (`git remote -v`,
  packed-refs, reflog). Coverage honesty applies: local Git cannot show current
  issue/PR/CI state.

## Adapter rung ladder

- **Rung 1 — Native Git inline.** All repo-audit read-only commands are the
  engine: `git status`, `git log`, `git branch`, `git diff`, `git show`,
  `git remote -v`, `git reflog`. HEAD validation: `git rev-parse HEAD` must
  return a 7-64 digit hexadecimal ref before "checked" claims are made.
- **Rung 2 — Local CI/release files.** When remote triage is impossible,
  assess only local artifacts (`Makefile`, `.github/workflows` snapshots,
  `CHANGELOG.md`, release tags present locally) and name the limitation.
- **Rung 3 — Static only.** Review repo docs/config as files; no git claims.
- **Rung 4 — Manual.** Produce the numbered git command script for the user to
  run and return output.

## GUI options (user preference: GUI when available)

The desk's commands are CLI-native, but the user prefers a graphical surface.
Options, cheapest first:

1. **VS Code built-in Source Control** (already installed) — zero install,
   handles diff, staging, commit, branch, history. Good enough for most days.
   Enable with the built-in Git extension (default).
2. **Fork** (macOS, `brew install --cask fork`) — dedicated, fast, excellent
   diff/merge UX; proprietary but free-ish (donationware for personal use).
3. **Sublime Merge** (`brew install --cask sublime-merge`) — clean 2-pane
   history, fast, one-time license.
4. **GitKraken** (`brew install --cask gitkraken`) — feature-heavy, free tier
   OK for public repos, account signup required.

Recommendation: start with VS Code built-in (already present); install Fork if
the user wants a dedicated client. The desk itself never launches a GUI — the
user operates the GUI; repo-audit stays CLI read-only.

## Wiring commands

- Self-test, from the repository root: `python skills/repo-audit/scripts/validate_repo_report.py --self-test`
- HEAD check: `git rev-parse HEAD` (validate 7-64 hex before any "checked" claim)

## Failure modes

- **No remote.** `git remote -v` empty → remote dimensions (PRs, issues, CI)
  are Unchecked, not N/A. Say so.
- **Detached/empty HEAD.** `git rev-parse HEAD` fails → no "checked" claims;
  fall back to reflog/static.
- **GUI temptation.** Never mutate state via GUI or CLI on the user's behalf —
  repo-audit reviews; the user acts.
