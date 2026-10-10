# Owner execution handoff: finish Neural Rule Packing Lab preservation

> **Historical (2026-09-20). Do not run.** The retirement this describes is complete: both
> repositories were deleted, and `capture_neural.py` and `audit_neural_local.py` were removed
> on 2026-10-02. See `docs/consolidation/retirement/STATUS.md`.

Perform the remaining preservation and dependency checks for ONLY
nibelung-vault/neural-rule-packing-lab (repository ID 1346771072).
The goal is retirement; this instruction authorizes preparation, not deletion.

**Current complete execution sequence:** read [FINAL_LOCAL_PASS.md](FINAL_LOCAL_PASS.md).
It combines the existing capture/independent-restore tool with the new tested
`tools/repository_retirement/audit_neural_local.py`. No ChatGPT ZIP attachment is
needed; the actual archive is created directly from the source using existing
owner Git/gh access and retained outside all source and deletion targets.

Use the latest kirocrew_apps/main instructions in this directory, AGENTS.md and
 tools/repository_retirement/README.md. Preserve any existing local edits; do not
force-reset, stash-drop, clean, switch another active worktree or re-enable Actions.
Use a fresh isolated checkout when necessary. No new app/dashboard/runtime is wanted.

Run the selected tests in VERIFICATION_20260920.md and the new local-audit suite.
Confirm the repaired model_research imports resolve within kirocrew_apps, without
an installed neural_rule_lab checkout. Do not install/download a foundation model
or run paid training to do this audit.

Run capture_neural.py first in preview, then with --execute against a NEW directory
under the existing external backup root, outside all source checkouts. Default
capture budget: 2 GiB, 1800 seconds; check actual free space first. Use existing
owner Git/gh authentication only. Missing permission is a blocker, not a reason
to broaden scopes. This does not need delete_repo. Capture all current refs rather
than trusting the historical count of 162. Preserve source history and archived
research intact; do not decode/execute untrusted archive programs during capture.

Inspect the capture outputs and resolve remaining preservation blockers. Separate
GitHub metadata/settings/integration checks from Git objects. A passing mirror
restore is not a complete account-settings backup. Keep backup files in owner
custody; do not rely on a hypothetical attachment in another chat.

Inspect only authorized known local project roots for positively identified neural
clones/worktrees. Record exact resolved paths, remotes, local refs/stashes, local-only
commits, changes, untracked/ignored files, large data and shared-worktree dependencies.
Run the explicit-path local audit against the verified backup and independent
restore. Preserve unique work before giving a local retirement verdict. Do not
broadly search private journals, mail or unrelated sessions. Do not touch other
repositories or similarly named Nibelung infrastructure.

Check live dependencies in relevant KiroCrew configuration/tasks/skills and the
actual apps checkout. Distinguish historical citations from runtime references.
No remote or local directory is to be deleted during this preparation step.

Return short bullets plus an exact-path table with:
- tested apps commit and test counts/scope;
- actual source repo ID, branch/ref count and before/after snapshot identity;
- backup resolved path, bundle checksum, restore result and metadata coverage;
- remaining preservation/dependency uncertainties;
- each positively identified local clone and unique-work disposition;
- GitHub retirement-ready: YES/NO, with reasons;
- local retirement-ready: YES/NO PER EXACT PATH, with reasons.

Save the audit/receipt through normal KiroCrew mechanisms. Do not claim a native
artifact or verified backup exists until its real save/readback succeeded.
Stop after reporting; the owner will issue the separate deletion instruction.
