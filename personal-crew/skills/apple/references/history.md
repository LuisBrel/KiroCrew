# apple: history

Moved verbatim from `../SKILL.md` on 2026-10-02 (round 14, R13-Q-D6), when SKILL.md
became a router. The write gate, the safety invariants and the error categories stay
in `../SKILL.md`; read them first.

## Historical E2E verification (2026-09-17, evening pass)

These dated observations are not current host, account or delivery acceptance.
Recheck the authorized installation before use; this source cleanup made no
live calls and changed no credentials, permissions or schedules.

Live-tested end to end, all test artifacts cleaned up (every delete recoverable):
- Notes: search (index-based), create (multi-line body), delete -> verified the
  note landed in **Recently Deleted**.
- Calendar: create, update, cancel, restore, cancel again on a throwaway event.
- Mail: send to self, mark-unread, mark-read, move to Archive, move back, trash
  (gone from INBOX, sitting in Deleted Messages).
- Reminders: app path add/complete (delivery test visible in the app), lists,
  find; legacy CalDAV path still functional but warns.
- Day snapshot: `--mail` returns calendar + **app** reminders + unread count
  (reminders_source: app).

## 2026-11-14 capability probe (Reminders.sdef + live writes)

The app-Reminders surface was extended from reads + add/complete/due to full
item and list control. What was actually probed, on macOS 26.6.2 with a
throwaway list per test (everything deleted afterwards):

- **Works:** create list (plain and with `#RRGGBB` colour), rename list,
  recolour list, delete list (empty and non-empty), add with priority/flagged/
  body, edit name/body/priority/flagged, move between lists, reorder to top or
  bottom, complete, reopen (completed -> false), delete a reminder, bulk
  complete/reopen/delete via one `every ... whose` specifier, list completed
  items with completion dates.
- **Apple does not script:** tags, URL, recurrence, sections, attachments,
  sub-tasks (a reminder cannot be used as a container: -10024), and an alert
  time separate from the due time -- setting `remind me date` also moves
  `due date`, so the two mirror each other. `duplicate` is refused (-1717).
- **-1728 trap:** `delete` on a list reference captured from
  `repeat with l in lists` fails with "Can't get item N of every list" while
  the same delete through `first list whose name is X` succeeds. Every
  list-level mutation therefore resolves its target as a name specifier.
- **Bulk shape:** `set completed of (every reminder ... whose ...) to true` and
  `delete (every reminder ... whose ...)` work; assigning through a resolved
  *list* of reminders does not (-10006), which is why bulk verbs keep the
  whose-specifier and count first.
- **Bridge:** back-to-back CLI runs still stall occasionally; a stalled WRITE
  now reports `write_outcome_unknown` instead of implying nothing changed.
