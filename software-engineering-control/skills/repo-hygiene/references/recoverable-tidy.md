# A tidy you can undo

Read this before cleaning up a folder, a repository root or a pile of leftover files.

## Order of work

1. Audit read-only first. Put every item in one of three groups: MOVE-SAFE (proven unused), NEEDS-OK (only the
   owner can say), KEEP (something live uses it).
2. Move, never delete. The target is a dated backup folder on the same drive, and every move goes into a
   manifest (old path, new path, sha256) with an undo script. Run the undo on a throwaway copy first.
3. After the moves, run the same health checks as before and compare.

## Rules

- When cleaning anything, do not propose or run a delete. The only action is a move you can undo.
- When a reference search finds nothing, do not call the item unused. It proves absence only in the files you
  searched; code that builds paths at run time, manifests and other repositories can still use it.
- When a file is less than a day old, a lock, a sentinel, or looks like a token, do not move it. Ask. Never open a
  token-shaped file; hash it if you must identify it.
- When a move crosses drives or a synced cloud folder, do not treat it as a rename. It is a copy and a delete;
  verify the copy before the source goes.
- When a folder holds a virtual environment, do not report the move done after fixing outside references. The
  environment stores its own absolute path in its launchers and config.
- When you add a `.gitignore` rule, do not let it hide a file git already tracks. List tracked files that match
  the new rule before and after.
- When you move a git worktree, use `git worktree move`, one at a time, never a plain folder move.
