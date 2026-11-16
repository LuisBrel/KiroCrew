# apple: which Reminders store is real

Moved verbatim from `../SKILL.md` on 2026-10-02 (round 14, R13-Q-D6), when SKILL.md
became a router. The write gate, the safety invariants and the error categories stay
in `../SKILL.md`; read them first.

## Reminders: which store is real (diagnosed 2026-09-17)

iCloud Reminders were **upgraded** (2023-04-19) to Apple's current store. The
account's CalDAV home still exposes exactly ONE legacy shadow list
("Reminders <warning>" with Apple's two upgrade notes) -- writes to it succeed
server-side and read back fine, but they NEVER appear in the Reminders app and
no notification fires. The app's real lists (Daily To-Do's, Kroko's Weekly
To-Do's, Research & Ideas, Family Shopping, Entertainment, Krokodile,
Reminders, Weihnachtskonzert in account "iCloud") are not exposed over CalDAV
at all.

So: **use `reminders_app.py` for anything the user must see** (it drives the
app through the Shortcuts bridge, syncs to every device, and notifications
work). Keep `reminders.py` only for the legacy list, and never present its
reads as "the user's reminders".

Bridge notes: the bridge slot (`notes-bridge/current.applescript`) is SHARED
with Notes and other sessions -- one call at a time. The Shortcuts service
stalls on back-to-back runs; `reminders_app.py` takes an advisory lock and
retries once after a pause. If it still times out, wait ~60 s and run again.

## 2026-11-14: the surface is now full item + list control

`reminders_app.py` grew past `list`/`find`/`add`/`complete`/`due`. It now covers
item delete, reopen (completed -> false), move between lists, reorder, metadata
edits, bulk verbs, completed-item listing, and list create/rename/recolour/
delete. `references/commands.md` has the exact commands; `SKILL.md` has the write
gate and the permanent-deletion rule.

Two mechanics the new verbs depend on, both probed on 2026-11-14:

- List targets resolve as `first list whose name is X`, never as a reference
  captured from `repeat with l in lists`. That reference is an index specifier
  and `delete` on it fails with -1728 ("Can't get item N of every list").
- Bulk mutations use a single `every ... whose` specifier. Assigning through a
  resolved *list* of reminders fails with -10006, and compound whose predicates
  are still pathologically slow, so a text match and a state filter stay
  separate flags.
- **App Reminders error categories:** `list_not_empty`, `list_exists`,
  `too_many_matches`, `priority_out_of_range`, `target_required`,
  `bulk_rename_refused`, `write_outcome_unknown` (a WRITE sent once that
  returned no output — re-read before retrying), `bridge_timeout` (a READ whose
  retry was exhausted — wait ~60 s), `shortcut_launch_failed` and
  `osacompile_missing` (nothing sent, safe to retry).
- **Properties Apple does not script** (probed on Reminders.sdef 2026-11-14):
  tags, URL, recurrence, sections/columns, attachments, sub-tasks, a separate
  early-alert offset (`remind me date` mirrors `due date`), and reordering LISTS.
