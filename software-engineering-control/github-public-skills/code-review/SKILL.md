---
name: code-review
description: "Independently review committed and working-tree changes for standards and requirements, including staged, unstaged and scoped untracked files."
---

# Independent change review

Read `references/review-contract.md`. Keep Standards and Requirements findings
separate; add specialist security/browser reviews without merging their authority.

## Capture the exact scope

Resolve repository identity, HEAD and baseline once; verify refs before diffing.
For committed changes use the requested comparison (`git diff BASE...HEAD` when
merge-base semantics are intended). For working-tree review capture all of:

- `git diff --cached --` for staged changes;
- `git diff --` for unstaged changes;
- `git ls-files --others --exclude-standard` for untracked candidates, then
  inspect only task-relevant nonsecret files inside scope.

Do not conflate these layers or stage untracked files merely to review them.
Missing/empty committed diff does not imply an empty working-tree review.
Record content digests or a snapshot and HEAD; changed inputs require re-review.

## Evaluate and report

Find the actual spec and repository standards from supplied context, issues and
local files. Missing tracker config is a coverage gap, not a demand to run an
unavailable setup command. Review requirements, behavior, regressions and tests;
label architecture/style heuristics separately from correctness findings.

Use independent lenses where available. A reviewer never edits the reviewed
change and then calls the same evidence independent. Cite file/line or hunk,
requirement, observed behavior, impact, remediation and verification for each
finding. Report unavailable coverage; no findings does not prove correctness.
