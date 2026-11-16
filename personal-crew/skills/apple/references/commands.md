# apple: commands and procedures

Moved verbatim from `../SKILL.md` on 2026-10-02 (round 14, R13-Q-D6), when SKILL.md
became a router. The write gate, the safety invariants and the error categories stay
in `../SKILL.md`; read them first.

## Quick reference — reads within the authorized account scope

| Goal | Command |
|---|---|
| Today brief | `python3 scripts/day_snapshot.py --mail` (reminders come from the app; `--reminders caldav\|off` to change) |
| Calendar events | `python3 scripts/calendars.py events [--from 2026-09-15 --to 2026-09-20] [--calendar "Kroko's"]` |
| List calendars | `python3 scripts/calendars.py calendars` |
| Reminder lists (real) | `python3 scripts/reminders_app.py lists` |
| Reminders search (real) | `python3 scripts/reminders_app.py find -q "text" [--list "NAME"]` |
| Reminders list dump (real, open + due dates) | `python3 scripts/reminders_app.py list --list "Daily To-Do's"` |
| Completed reminders in a list | `python3 scripts/reminders_app.py list --list "Daily To-Do's" --completed` |
| Reminders regression gate (run after ANY script change) | `python3 tests/test_applescript_gate.py` (static, no bridge calls) |
| Calendar cancel caveat (real, recurring series) | `--uid` targets one VEVENT; RECURRING instances share one uid -> cancelling it cancels the WHOLE series (CalDAV semantics). Probed on a disposable event 2026-09-23; a disposable write test also needs explicit authorization. `restore --uid` undoes a cancel (proven). |
| Reminders due (legacy CalDAV only) | `python3 scripts/reminders.py today` -- see the caveat in `references/reminders.md` |
| One reminder | `python3 scripts/reminders.py show --id <uid>` |
| Reminder lists | `python3 scripts/reminders.py lists` |
| Search mail | `python3 scripts/mail_search.py --unread --limit 10 [--sender x] [--subject y] [--body]` |
| Search notes | `python3 scripts/notes.py search --query "..." [--folder X] [--body]` (title match by default; `--body` scans text, slow) |

All read scripts print bounded JSON (`{"ok": true, "backend": "caldav", ...}`).
Run them from this skill's directory (the folder holding this SKILL.md). Dates
accept `YYYY-MM-DD` or full ISO; `events` defaults to today.

## Quick reference — writes (ALWAYS `--confirm`)

Every command below refuses without `--confirm`; the rule is in `../SKILL.md`
("Writes"). `--confirm` is an execution latch, never approval.

| Goal | Command |
|---|---|
| Reminders due-date update (real, non-destructive) | `python3 scripts/reminders_app.py due --title-match "TEXT" --list "NAME" (--due YYYY-MM-DD or --due-at ISO-DATETIME) --confirm`; partial due/alarm writes report an error for inspection |
| Create reminder (real list) | `python3 scripts/reminders_app.py add --title "..." [--list "Reminders"] [--due 2026-09-20 \| --due-at 2026-09-20T17:00] [--notes ...] [--priority 0-9] [--flag] --confirm` |
| Edit reminder metadata | `python3 scripts/reminders_app.py update --title-match "..." [--list X] [--name NEW] [--notes B] [--priority P] [--flag \| --unflag] [--all] --confirm` |
| Complete reminder (real list) | `python3 scripts/reminders_app.py complete --title-match "..." [--list X] [--all] --confirm` |
| Reopen a completed reminder | `python3 scripts/reminders_app.py reopen --title-match "..." --list X [--all] --confirm` |
| Reopen every completed item | `python3 scripts/reminders_app.py reopen --completed --list X --confirm` |
| Delete reminders (PERMANENT) | `python3 scripts/reminders_app.py delete --title-match "..." --list X [--all] --confirm` |
| Delete every completed item | `python3 scripts/reminders_app.py delete --completed --list X --confirm` |
| Move reminders between lists | `python3 scripts/reminders_app.py move --title-match "..." --from A --to B [--all] --confirm` |
| Reorder inside a list | `python3 scripts/reminders_app.py order --title-match "..." --list X --to top\|bottom --confirm` |
| Create a reminder list | `python3 scripts/reminders_app.py create-list --name "..." [--color "#FF0000"] --confirm` |
| Rename / recolour a list | `python3 scripts/reminders_app.py update-list --list "..." [--name NEW] [--color "#00FF00"] --confirm` |
| Delete a list (PERMANENT) | `python3 scripts/reminders_app.py delete-list --list "..." [--force] --confirm` |
| Create reminder (legacy CalDAV) | `python3 scripts/reminders.py create ... --confirm` -- writes a list the app never shows, see `references/reminders.md` |
| Complete reminder | `python3 scripts/reminders.py complete --id <uid> --confirm` (or `--list X --title-match "..."`) |
| Cancel reminder | `python3 scripts/reminders.py cancel --id <uid> --confirm` → STATUS:CANCELLED, reversible |
| Restore reminder | `python3 scripts/reminders.py restore --id <uid> --confirm` → back to NEEDS-ACTION |
| Create event | `python3 scripts/calendars.py create --title "..." --start ISO --end ISO [--calendar "Kroko's"] [--allday] [--location ...] [--notes ...] --confirm` |
| Update event | `python3 scripts/calendars.py update --uid <uid> [--title t] [--start s --end e] [--location l] [--notes n] --confirm` |
| Cancel event | `python3 scripts/calendars.py cancel --uid <uid> --confirm` → STATUS:CANCELLED, reversible |
| Restore event | `python3 scripts/calendars.py restore --uid <uid> --confirm` |
| Create note | `python3 scripts/notes.py create --folder "Inbox" --title "..." --body "..." --confirm` |
| Delete note | `python3 scripts/notes.py delete --id <id> --confirm` → Recently Deleted, ~30d |
| Send email | `python3 scripts/mail_send.py --to a@x.com --subject "..." --body "..." --confirm` |
| Mark mail read | `python3 scripts/mail_manage.py mark-read --uid <uid> --confirm` |
| Move mail | `python3 scripts/mail_manage.py move --uid <uid> --to "Archive" --confirm` |
| Trash mail | `python3 scripts/mail_manage.py trash --uid <uid> --confirm` → Deleted Messages, recoverable |

A **timed** reminder (`--due-at`) is written with a matching display alarm, so Apple Reminders actually notifies at that minute. A date-only `--due` differs by script: the legacy CalDAV `reminders.py` writes it all-day with no alarm, while `reminders_app.py` sets it to 09:00 that day with an alert and refuses a time already past (`--due <today>` after 09:01).

**Which list does a write land in?** With exactly one calendar (or one
reminder list) the scripts use it and `--calendar`/`--list` may be omitted.
With several, pass `--calendar "<name>"` / `--list "<name>"` — read the list
first with `calendars.py calendars` / `reminders.py lists`. A name that
matches several entries returns `<kind>_name_ambiguous`; nothing is written.

## Procedures

**Morning brief:** run `day_snapshot.py --mail`, summarize calendar + due
reminders + unread count in 5 lines. Offer follow-ups (e.g. create reminders).

**Email triage:** `mail_search.py --unread`, summarize senders/subjects; for
each suggest triage (mark-read, reply via send, create reminder). Never move
or reply without the user seeing the exact command.

**Meeting prep:** `calendars.py events` for the slot, `mail_search.py
--sender <attendee-domain-or-address>`, compose a 5-line brief.

**Receipt scan:** `mail_search.py --sender receipts` style searches, extract
amounts into a note (`notes.py create`).

**Capture:** anything the user says "remember" → `notes.py create` (folder
"Inbox") or `reminders_app.py add` for reminders (the real list).

## Reminders (app store): write semantics and limits

Reads (`lists`, `list`, `find`) are safe and unbounded by approval. Every write
refuses without `--confirm` and runs exactly once (`retries=0`).

- **Dry runs are real.** `delete` and `delete-list` without `--confirm` do a
  read-only count and print it, so the exact blast radius is visible first.
- **Destructive verbs are permanent.** `delete` and `delete-list` have no undo:
  Reminders keeps no Recently Deleted. `complete` is the reversible option and
  `reopen` undoes it.
- **Bulk is bounded and refuses rather than truncates.** `--all` / `--completed`
  act on one list at a time, are capped by `--limit` (default 25, max 100) and
  return `too_many_matches` when the match set is larger.
- **Targets are single-predicate.** A text match and a state filter are never
  combined (compound `whose` is pathologically slow). `--completed` therefore
  means "every completed item in the list", not "completed items matching X".
- **`reopen` and `move` require explicit list arguments**, so neither can sweep
  every list by accident. `delete` always requires `--list`.
- **`delete-list` refuses a non-empty list** unless `--force` is also passed.
- **Apple does not script these reminder properties** (probed on
  Reminders.sdef, 2026-11-14): tags, URL, recurrence, sections/columns,
  attachments, sub-tasks, and an alert time independent of the due time
  (`remind me date` mirrors `due date`). Lists can be renamed/recoloured but
  not reordered; reminders can be reordered with `order`.
