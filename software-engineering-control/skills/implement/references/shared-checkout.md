# Landing a change on a shared checkout

Read this before you commit in a local repository whose main checkout other sessions also use, with
uncommitted files of their own in it.

## Rules

- When the main checkout holds other people's uncommitted files, do not work in it. Add a new worktree on a new
  branch from main for each round (`<topic>-r1`, `<topic>-r2`), and touch the main checkout only for the final
  fast-forward.
- When you commit, do not run a bare `git commit`: it takes whatever anyone staged in the shared index. Name
  your paths: `git add -- <paths>`, then `git commit -F <message file> -- <paths>`. Check `git show --stat`
  lists only your files.
- When main moved while you worked, do not land with a merge commit. Rebase your branch onto main, run the same
  tests again on the rebased tree (old logs no longer count), then `git merge --ff-only <branch>`.
- Before that fast-forward, list the files your branch changes (`git diff --name-only main...<branch>`) and
  check none of them is modified or untracked in the main checkout. If one is, stop and ask its owner; an
  untracked file blocks the fast-forward too.
- When git refuses, do not reach for `git stash` (all worktrees share one stash stack), `reset --hard`,
  `clean` or a forced worktree removal. Each can destroy someone else's work.
- After the merge, prove the other sessions' dirty files did not change: hash them before and after and compare.
  That proves only that you left them alone, not that your change works.
- When cleaning up, remove your worktree and delete your branch only after `git merge-base --is-ancestor
  <branch> main` succeeds and the worktree has no changes.

## Report

Name three states apart: committed on local main, pushed, released. A tool installed from an older build keeps
the old behaviour until the next release.
