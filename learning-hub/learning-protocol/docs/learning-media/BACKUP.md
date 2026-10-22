# Learning-only local backups

The owner command `python3 scripts/learning_backup.py` creates a new private ZIP under this checkout's ignored `output/backups/`. It does not register a tutor tool, restore files, change configuration, or upload anything. Run it through the owning repository session runner. Source selection reads only the installed Learning Hub's `~/.kiro/crew/apps/learning-hub/data/config.json`; the configured state root is the app's learner workspace (the supported layout is `~/Library/Application Support/LearningHub/learner-state`; an explicit state root inside the protocol tree is still accepted).

## Coverage and consistency

- All regular files beneath **every course the merged catalog lists** (the six original
  courses plus the authored families, currently eight) `.learning-state` directories,
  including CURRENT, content-addressed objects, transaction records, decisions and
  handoffs. The course set is derived from that catalog, not hard-coded: a course the
  app can write must never be silently left out, and a catalog that cannot be read is a
  refusal rather than a partial snapshot. Empty directories are reconstructible. Every
  listed course's StateStore lock is held together in shared mode, blocking cooperating
  StateStore writers during the copy. Missing course state, busy locks, changed files
  and symlinks fail the snapshot.
- Only `protocol_root`, `state_root` and `learner_id` from app configuration. Other keys are discarded.
- The Learning app's `publications.sqlite3`, when present, using SQLite's consistent backup API and an integrity check. This holds owner-reviewed proposals and receipts, not the shared Knowledge graph. Its snapshot is separate from the StateStore snapshot; there is no cross-store atomic transaction guarantee.

The archive manifest records each included file's SHA-256 and byte size, explicit coverage and gaps. ZIP publication uses an atomic, non-replacing hard link from staging, with mode 0600. Existing filenames and symlink paths are rejected. Both expanded content and final archive are capped at 100 MiB. Temporary snapshot files remain inside project output and are removed on failure.

## Verification

`python3 scripts/learning_backup.py --verify /absolute/path/to/learning-snapshot.zip` checks manifest coverage, paths, expanded size and every file's bytes/hash without extracting or restoring. `--name unique-name.zip` selects a new filename; it cannot replace an earlier backup. Hashes detect corruption; this is not a signed or encrypted archive, and same-user programs can still read it. Keep the private learner archive out of Git.

Eight fixture tests cover complete state/config/SQLite readback, collisions, source and destination symlinks, a missing course, size admission, altered bytes and a busy StateStore lock. Run `python3 -m unittest discover -s tests -p test_learning_backup.py -v`.

## Verified local snapshot — 2026-09-14

- Filename: `learning-20260914T024056Z-f4f63c1f.zip`.
- Delivered copy: canonical `output/backups/learning-20260914T024056Z-f4f63c1f.zip`, byte-verified, mode 0600.
- Original destination: new owned session `output/_sessions/learning-media-2e07d9347a/repo/learning-protocol/output/backups/`.
- 130 payload files; 314,755 archive bytes.
- SHA-256: `0decf52c7fec2b9c3c6cfde2c8efe5e2968fd67c6d29beb401017d4b6ae6f6b7`.
- Captures the configured canonical Learning state and publication database; verified after atomic publication. This evidence is a byte-verified local snapshot, not a completed restore rehearsal or off-device backup.

## Deliberate gaps

Source books, generated study guides, reusable interactive artifacts, models and media are excluded. Native KiroCrew chat transcripts and private V2 member memory live outside these StateStores and are excluded because their storage may be shared with unrelated sessions. Global credentials/configuration, shared Knowledge graph databases and tutor runtime settings are excluded. Thus this snapshot preserves Learning's explicit progress records and checkpoints, not a full KiroCrew installation or every conversational memory. A future separately reviewed restore tool and encrypted off-device backup are still needed before claiming disaster recovery. Existing system backups were not audited.
