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
