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
