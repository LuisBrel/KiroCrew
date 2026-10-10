# Shared delivery contract

Use one requirement-to-change-to-test ledger. Each record identifies the
requirement, affected files, expected behavior, test command, observed result,
limitations, independent review and applicable approval/receipt.

Before writes, capture repository identity, HEAD and worktree/index status.
Unknown changes belong to the user. Never clean, reset, stash, switch branches,
stage everything, rewrite history or amend unrelated work as convenience.

Completion states are distinct: proposed, scaffold, implemented-unverified,
static-checked, tests-passed, runtime-checked, independently-reviewed, published.
A state requires evidence; never infer execution from a generated command or
successful startup, or publication from a local commit. State missing coverage.

Prototype promotion requires production validation/error paths, security and
privacy review, accessibility/state coverage for UI, tests, removal of temporary
routes/data, and an explicit decision that it is no longer throwaway code.

Store evidence in the repository-owned output area. Redact secrets. Large
artifacts stay outside versioned source unless intentionally designated fixtures.
Any external or destructive operation uses the host's exact scoped approval,
not a model-supplied flag pretending to be a human decision.
