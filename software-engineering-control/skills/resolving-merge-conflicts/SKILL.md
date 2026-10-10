---
name: resolving-merge-conflicts
description: "Resolve an in-progress merge/rebase within explicit scope, preserving both intents and unrelated work."
---

# Resolve conflicts

1. Inspect status, current operation, conflicts, staged files and repository
   policy. Preserve unknown work. Do not begin a merge/rebase merely to use this
   skill; an operation must already exist or be explicitly authorized.
2. Read both changes and their originating commits/specs. Resolve compatible
   intent without inventing new behavior; record incompatible decisions.
3. For unresolved intent or a failing required check, stop with evidence.
   Continuing, aborting, or restoring are explicit decisions with a scoped plan;
   neither "always resolve" nor "never abort" overrides user data preservation.
4. Run relevant checks. Stage only the exact resolved files/hunks belonging to
   this operation. Review staged diff and remaining status before continuation.
5. Finish/commit/continue only under current authorization and repository policy.
   Never `git add .`, force push, clean unrelated files or silently rewrite history.

This is a mutation utility, not a mode that expands repo-audit's read-only scope.
