# apple: backends, layout and one-time setup

Moved verbatim from `../SKILL.md` on 2026-10-02 (round 14, R13-Q-D6), when SKILL.md
became a router. The write gate, the safety invariants and the error categories stay
in `../SKILL.md`; read them first.

## Backends and distinct permission requirements

| Data | Backend | macOS permission | Works remotely |
|---|---|---|---|
| Mail (read/search/triage/send) | IMAP + SMTP `mail.me.com` | none | yes |
| Calendar (read/write) | **CalDAV** `caldav.icloud.com` | **none** | yes |
| Reminders (read/write) | **Shortcuts bridge** -> Reminders.app (`reminders_app.py`) | one-time Shortcuts->Reminders prompt | no |
| Reminders (legacy CalDAV list) | CalDAV (VTODO) -- frozen pre-upgrade shadow, see `references/reminders.md` | none | yes |
| Notes (search/create/delete) | Shortcuts bridge → Notes.app | none (one-time Shortcuts prompt) | no |

Calendar and the legacy CalDAV reminder shadow use the same iCloud account
and app-specific password as mail. App Reminders instead require the accepted
Shortcuts bridge and its own host permissions; do not describe them as headless
CalDAV support or infer scheduled-job health from source. Notes has no account-level
API, and every KiroCrew process runs under a sandbox that makes macOS refuse
AppleEvents at the kernel (instant `-10004`, no prompt, no TCC record) — so
JXA/osascript can NEVER reach Notes from an agent. The working route is a
**signed Shortcuts bridge** (the `AppleScript Bridge.shortcut` built
by `$HOME/.kiro/crew/workspace/notes-bridge/build_bridge.py`): Shortcuts runs
the AppleScript outside KiroCrew's sandbox, and macOS asks once
(Shortcuts → Notes) — click Allow.

## Layout

```
skills/apple/SKILL.md               ← the router: gates, safety invariants, error categories
skills/apple/references/*.md        ← setup, commands and procedures, reminders, history
skills/apple/scripts/apple_lib.py   ← shared: keychain creds, JXA runner, safety caps
skills/apple/scripts/caldav_lib.py  ← CalDAV client (discovery, ICS parse/serialize, writes)
skills/apple/scripts/day_snapshot.py    ← today across calendar+reminders(+mail)
skills/apple/scripts/mail_search.py     ← read-only IMAP search
skills/apple/scripts/mail_manage.py     ← mark read/unread, move, trash (WRITE)
skills/apple/scripts/mail_send.py       ← send email via SMTP (WRITE)
skills/apple/scripts/calendars.py       ← calendars/events/create/update/cancel/restore (CalDAV)
skills/apple/scripts/reminders.py       ← LEGACY CalDAV list only (lists/today/create/complete/cancel/restore)
skills/apple/scripts/reminders_app.py   ← the REAL lists: read + full write surface (add/update/move/order/complete/reopen/delete, bulk verbs, list create/rename/recolour/delete) via the Shortcuts bridge
skills/apple/scripts/notes.py           ← search/create/delete notes via the Shortcuts bridge
```

Note the filename: `calendars.py`. It is **not** `calendar.py` — a file with
that name shadows the Python standard library module and breaks every
`strptime` call in this folder.

## One-time setup

1. **Mail + CalDAV credentials (macOS Keychain)** — one pair covers mail,
   calendar and the legacy CalDAV reminder shadow:
   ```bash
   security add-generic-password -U -s STUDIO_CREDENTIALS -a ICLOUD_IMAP_USER -w
   security add-generic-password -U -s STUDIO_CREDENTIALS -a ICLOUD_APP_PASSWORD -w
   ```
   (`-w` with no value prompts, so nothing lands in shell history. The
   password is an iCloud **app-specific password** from account.apple.com →
   Sign-In and Security → App-Specific Passwords. There is no file fallback:
   a missing item stops every mail script with `mail_credentials_missing`,
   naming the item and this command.)
2. **Notes and app Reminders — the Shortcuts bridge.** Ticking Automation toggles does
   NOT work from KiroCrew: its sandbox refuses AppleEvents at the kernel, so
   any osascript/JXA Notes call fails instantly with `-10004` and no dialog
   ever appears (fully diagnosed 2026-09-15 — see
   `$HOME/.kiro/crew/workspace/KIROCREW-APP-SIGNATURE-RUNBOOK.md`). Import the
   signed bridge shortcut once (double-click → Add Shortcut), then run
   AppleScript through it:
   `shortcuts run "AppleScript Bridge" -i <script.txt> -o <out.txt>`.
   The first Notes call may prompt once (Shortcuts → Notes): click Allow,
   and once more for Reminders (Shortcuts → Reminders).

   **Bridge rules learned the hard way (2026-09-17):** the slot is a single
   shared file (Notes, Reminders, other sessions) -- one call at a time; the
   scripts take an advisory lock. Always pass `stdin=DEVNULL` to the
   `shortcuts` subprocess: with an inherited pipe it blocks forever (this made
   every automated call hang until it was found). Never put ASCII 0x1E/0x1F in
   the shortcut's OUTPUT: sanitise values ("|" for CR/LF/TAB) and separate
   fields with TAB, records with LF. Keep the `-o` target out of the
   notes-bridge folder. Fetching rich properties (body/id/dates) inside a
   `repeat with x in <whose-result>` loop hangs Notes; materialise the result
   and read by index (`item i of hits`) instead.

   **Reminders RCA (2026-09-23).** Measured with a match-all query, limit 50,
   9 lists: one Reminders AppleEvent property read costs ~0.2-0.4 s. Three
   runtime rules follow:

   1. Do not fetch properties for every reminder in a list. The old
      item-by-item scan blew the 30 s budget on broad queries, and the wedged
      service then made every following bridge call fail with a misleading
      "Reminders Automation permission may be missing" hint (permissions were
      fine; the same call succeeded 2 min later).
   2. Compound `whose` predicates (`completed is false and name contains q`)
      are pathologically slow (>30 s). Use the single fast predicate
      `whose name contains q` (~1 s across all lists) and read name/completed
      per matched item, capped by `--limit`.
   3. Bulk property reads through a whose-specifier (`name of hits`, even the
      sliced `name of (items 1 thru take of hits)`) compile but fail instantly
      at runtime (zero output, `bridge_failed`). Per-item reads by index are the
      only safe pattern. `st` is a reserved spelling locally (osacompile
      -2741), so avoid 2-letter variable names.

   Shipped the same day: `find` scans server-side, then reads matched items
   only (match-all "a" limit 50 measured 29.8 s; the find budget is 60 s, other
   verbs keep the 30 s cap); an unknown `--list` errors cleanly ("ERROR: list
   not found"); `complete` touches at most one open item (the old loop
   completed the first match in every list); `due` requires an explicit date
   and reports either property-write failure instead of claiming success; every
   generated script passes an osacompile pre-flight. `bridge_failed` and
   `bridge_timeout` mean "runtime script error or stalled service": wait ~60 s
   and retry. They are not a permissions problem.
