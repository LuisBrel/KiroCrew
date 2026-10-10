# How to back up, archive and permanently erase research data

Research Studio keeps its database and project workspaces in a data home, separate from the app code. This guide covers four separate jobs: an encrypted backup and restore of the whole data home, archiving and restoring one project, previewing which archived projects are old enough to consider removing, and permanently erasing one project. Backup and restore are command-line steps with the controller stopped; the rest happen in the **Data & recovery** view. Allow 15-20 minutes. No model or network is needed, and none of it needs KiroCrew.

**Permanent erasure cannot be undone.** The only way back is a backup you made beforehand.

## Goal

Have a tested, encrypted copy of your data home, archive a project you have finished, and erase a project only when you mean to.

## Before you start

- Know your data home. In KiroCrew it is `RESEARCH_STUDIO_HOME` if set, otherwise `<KIROCREW_HOME>/research-studio-data`; standalone it is the folder you passed to `--home`.
- Encrypted backups need the optional `cryptography` package pinned in `requirements/encryption.txt`. Review it and install it into a separate virtual environment, not into the host gateway's Python.
- Choose a passphrase of 12-1024 characters and put it in your password manager. There is no recovery key.
- Pause, cancel or resolve every run first. Archive and erasure refuse while work is active or uncertain.

## Steps

### A. Make an encrypted backup

1. Stop Research Studio (quit KiroCrew, or stop the standalone server) and close any editor that has files in the data home open.
2. In a terminal, change to the app folder (the one holding `tools\data.py`).
3. Run, with your own absolute paths:
   `python tools/data.py backup --home YOUR_DATA_HOME --output D:\private\backup.rsb --encrypted`
4. At **Backup passphrase (not stored):** type the passphrase, then type it again at **Repeat passphrase:**.
5. The tool prints a JSON report with `archive`, `sha256`, `encrypted: true` and the file count. Keep the SHA-256 with the backup.

Leave out `--encrypted` for a plain ZIP backup. A plain backup is not encrypted, so protect it yourself.

### B. Restore a backup

1. With the controller stopped, choose an EMPTY target folder that does not exist yet.
2. Run `python tools/data.py restore --archive D:\private\backup.rsb --home NEW_EMPTY_HOME --encrypted` and enter the passphrase once.
3. Point Research Studio at the new home only after you have reviewed it. Restore clears native links and promoted prompts, invalidates approvals and leaves old active work interrupted; nothing is replayed. Keep the old home until you are sure.

### C. Archive or restore one project

1. Open the project, then **Data & recovery** in the sidebar.
2. Choose **Archive this project**. In **Why archive this project?** write the reason and choose **Archive; do not delete**.
3. A banner now reads "This project is archived. Restore it in Data & recovery before changing records." Normal changes are blocked.
4. To work on it again, choose **Restore archived project**. Paused runs stay paused.

### D. Preview retention

1. In **Data & recovery**, choose **Preview archived projects older than 90 days**.
2. The dialog **Retention preview — no automatic deletion** lists each eligible project's ID, title and archive date. Nothing is deleted; each project still needs its own erasure preview.

### E. Permanently erase one project

1. Make a backup first (section A).
2. Archive the project (section C), then choose **Preview permanent erasure**.
3. The dialog **Permanent local erasure** shows exactly what will go: the record count, file count, workspace path and a notice that native sessions, exports and backups are not erased.
4. Under **Type the exact project title** type it exactly, tick the acknowledgement and choose **Erase the previewed project**.

This deletes the project's records, history, learner records and workspace. It cannot be reversed, and it is not secure media erasure.

### F. If erasure was interrupted

Stop the controller, then run `python tools/data.py recover-erasure --home YOUR_DATA_HOME`. It restores an uncommitted move or finishes a committed deletion. Never merge the staged files into another project by hand.

## What you should see

- The backup report prints as JSON, and the output file did not exist before the run.
- After erasure the app switches to your first remaining project.

## Common errors and fixes

- **"Install the reviewed optional cryptography dependency to use encrypted backups. No plaintext fallback."** -- install `requirements/encryption.txt` into the environment that runs `tools\data.py`.
- **"Passphrases did not match."** or **"Use a unique passphrase of 12–1024 characters."** -- run the command again.
- **"Wrong passphrase or modified archive. Nothing was restored."** -- check the passphrase; if it is right, the file has been changed or damaged.
- **The passphrase prompt never appears in a scheduled job** -- encrypted backup needs an interactive terminal; the passphrase is never read from the command line.
- **"Restore requires a new directory."** -- give `--home` a folder that does not exist yet.
- **"Pause or cancel active work first."** or **"Inspect and resolve interrupted work first."** -- handle the run in **Research runs**, then retry.
- **"Archive the project before previewing permanent deletion."** -- do section C first.
- **"Project or workspace changed. Preview deletion again."** -- something changed after the preview. Preview again.
- **"The project folder could not be moved. Close programs or KiroCrew sessions using it, then preview again."** -- close whatever has the workspace open.
- **"An earlier erasure is pending cleanup; use the recovery tool."** -- run section F.
- **"Legacy request receipts cannot be attributed safely..."** -- with the controller stopped and after a backup, run `python tools/data.py retire-legacy-receipts --home YOUR_DATA_HOME --confirm`.

## Where to go next

- [Import a private archive](IMPORT_PRIVATE_ARCHIVE.md) to continue an exported project in a new home.
- [Run control and recovery](RUN_CONTROL_RECOVERY.md) for runs that block archiving.
- [Operations](../OPERATIONS.md) for upgrade, rollback and backup limits.
- [Known limitations](../KNOWN_LIMITATIONS.md).

<!-- Verified against: tools/data.py:180-260; backend/backup_crypto.py:24,38-70; backend/lifecycle.py:19-37,61-150; backend/admission.py:32-38; ui/extensions.mjs:31,46-48,108-109,113-114,122-123; ui/app.mjs:237; ui/presentation.mjs:463-482; requirements/encryption.txt:1-2; docs/OPERATIONS.md:9-41; docs/KIROCREW_WIRING.md:85-87 (Research Studio 0.5.1) -->
