---
name: project-folders
description: Create one sidebar folder per production under Pipeline Studio/Projects/ (decision DL10). Use when studio-director starts a new project. Creates only; never moves, renames or deletes.
---

# Project folders

Decision DL10 (2026-10-06): each production gets its own folder,
`Pipeline Studio/Projects/<project-slug>`. The static folders, including
`Pipeline Studio/Projects`, are declared in `setup/session-folders.json` and created by
the front desk's session-folders skill. This skill adds project folders only.

## Steps

1. **Pick the slug.** Lowercase letters, digits and single hyphens, 3 to 60 characters,
   starting with a letter: `ada-lovelace-short`. Never `root`, never 12 hex characters,
   never a slash. Show it to Luis with the project title.
2. **Read the tree** with `chat_folder_tree`.
   - No `Pipeline Studio/Projects` folder: stop. Tell Luis to open a
     pipeline-studio-conductor session and send `Set up session folders for pipeline-studio.`
   - More than one folder at that path: stop and ask Luis to rename one.
   - `Pipeline Studio/Projects/<slug>` already there: use it; create nothing.
3. **Check the cap.** At most 20 project folders under `Pipeline Studio/Projects`, so the
   app stays within 40 folders. At the cap, ask Luis which finished project he will
   archive by hand; never remove one yourself.
4. **Ask, then create.** One yes-or-no question naming the exact path. After the yes,
   call `chat_folder_create(name=<slug>, parent="Pipeline Studio/Projects")` once.
5. **On an error, stop.** `too many folders created recently` means KiroCrew's limit of
   10 creates per 5 minutes is spent: wait 300 seconds and go back to step 2. Any other
   error goes to Luis as it is.
6. **Record** the slug and folder path in the project's ledger item. Role sessions for the
   project are created with `folder` set to that path.

## Never

- Never call `chat_folder_move`, `chat_folder_move_session`, a rename or a delete.
- Never create a folder outside `Pipeline Studio/Projects`, and never pick a new name when
  a create is refused.
