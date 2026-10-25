---
name: resolving-merge-conflicts
description: "Finish a merge or rebase that is already in progress, keeping what both sides meant and every unrelated change."
---

# Resolving merge conflicts

1. Look first: `git status`, which operation is running, the conflicted files,
   what is staged, and the repository's rules. When no merge or rebase is under
   way, do not start one just to use this skill, unless the user asked for it.
2. Read both sides and the commits or specs behind them. Combine what both meant,
   without adding behaviour of your own. Write down every point where the two
   cannot both hold.
3. When the intent of either side is unclear, or a required check fails, stop and
   show the evidence. Going on, aborting or restoring is the user's decision, made
   with a plan for exactly what it touches.
4. Run the checks that cover the resolved files. Stage only those files, then read
   the staged diff and what is left in `git status` before you go on.
5. Continue or commit only when the user and the repository's policy allow it.

While resolving, do not run `git add .`, force-push, clean files you did not
touch, or rewrite history. This skill changes files; it does not widen
`repo-audit`, which stays read-only.
