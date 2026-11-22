---
name: session-folders
description: >-
  Create this app's team folders in the KiroCrew sidebar (team, Conductor, one per
  agent) after the app is installed. Use when the person asks to set up, create or
  repair an app's session folders, or right after installing a kirocrew_apps app.
  Creates missing folders only; never moves, renames or deletes a folder or a session.
---

# Session folders for an installed app

Run this from the app's own conductor (`<app-id>-conductor`) when its tools include
`chat_folder_tree` and `chat_folder_create`, or from a core `kirocrew-conductor`
session, which always has both. If you have neither tool, tell the person to open a
`kirocrew-conductor` session and send: `Set up session folders for <app-id>.`

This skill ships identically in every app. The app's own folders are in
`setup/session-folders.json` of that app, and `session_folders.py` beside this file
plans the calls. It reads files only and never contacts KiroCrew.

## Steps

1. **Find the app root.** Use the copy of this skill under `skills/<app-id>/session-folders`
   for the app you were asked about, not the flat `skills/session-folders` link,
   which may belong to another app. The app root is that `SKILL.md`'s real location
   two levels up: `python -c "import pathlib,sys;print(pathlib.Path(sys.argv[1]).resolve().parents[2])" "<path of this SKILL.md>"`.
   If that folder has no `app.json` (the skill was copied, not linked), use the app's
   install folder instead: `~/.kiro/crew/apps/<app-id>` unless the person moved
   KiroCrew's data home.
2. **Check the declaration:** `python "<root>/setup/session-folders/session_folders.py" check --app <app-id>`.
   A `refused` answer ends the skill: report its errors to the person.
3. **Read the tree.** Call `chat_folder_tree` and save its whole output, unchanged,
   to a scratch file, or pass it on stdin as `--existing -`.
4. **Plan:** `python "<root>/setup/session-folders/session_folders.py" plan --app <app-id> --existing "<scratch file>"`.
   - `complete`: go to step 6.
   - `refused`: stop and give the person the `error` line. Do not work around it.
   - `pending`: make each entry of `calls` in order, as
     `chat_folder_create(name=<name>, parent=<parent>)`; leave `parent` out when it is null.
5. **On any create error, stop.** `too many folders created recently` means KiroCrew's
   limit of 10 folder creates per 5 minutes, shared by every agent, is spent: wait
   300 seconds, then go back to step 3. Any other error, including
   `cannot create a folder inside one this app does not own`, goes to the person as
   it is. Otherwise go back to step 3 until the plan says `complete`.
6. **Report** in a few lines: folders created, folders that already existed, and the
   `default_agents` list. `chat_folder_create` cannot set a folder's default agent, so
   tell the person they can set each one in that folder's settings, or leave them.

## Never

- Never call `chat_folder_move`, `chat_folder_move_session`, `chat_folder_file_self`,
  or any rename or delete, for this skill. It only adds missing folders.
- Never create a folder the plan did not list, and never pick a new name when a
  create is refused.
- Never call the dashboard HTTP API, mint or read a token, or edit `folders.json`.
