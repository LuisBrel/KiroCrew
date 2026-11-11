# Mail write path: one router, two providers, one browser fallback

Summary of the whole pass: [CONSOLIDATION_20261111.md](CONSOLIDATION_20261111.md).

Personal Crew v0.17.0 (2026-11-11). Scope: `personal-crew` only. This records why
mail writes failed and what now runs instead, so the next person does not
re-discover it.

## What was broken (evidence, 2026-11-11)

| Symptom | Cause | Where it was fixed |
|---|---|---|
| Every Gmail call failed once the cached token expired (`invalid_scope`) | The Keychain blob from the older auth path stores `access_token` (not `token`) and `scopes` as one space-delimited string. google-auth iterates `scopes`, so each character became a scope. | `gapi.py` `_normalize_credential_blob` |
| Deleting mail meant hand-writing `gapi raw gmail v1 users.messages.trash …` | No curated trash/archive verbs; the docs only mentioned `raw` in a caveat | `gapi.py` `gmail trash/untrash/archive/batch` |
| iCloud subject search returned "0 messages" for a subject that exists | The server answers `SUBJECT` and `HEADER Subject` with nothing (verified against `imap.mail.me.com`); `BODY`/`TEXT`/`FROM` do match | `mail_search.py`: TEXT candidates + local subject confirmation, 40 candidates |
| Trashing many mails needed N calls and one failure stopped the run | Single-UID only, no partial results | `mail_manage.py`: `--uids`, up to 25, per-message results |
| Restoring from Trash failed with `message_not_found` | A MOVE assigns a new UID in the destination | `mail_manage.py`: `new_uid` in the result, plus `restore` and read-only `trash-name` |

## The router

`skills/personal-crew/scripts/mailctl.py`

```
mailctl.py capabilities
mailctl.py search   --provider apple|google --query ... [--limit N]
# apple query grammar: from:x subject:y to:z  (quote a phrase: subject:"Premium Club")
# google query grammar: Gmail's own search syntax
mailctl.py trash    <ids> | --query ... [--confirm]
mailctl.py untrash  <ids> | --query ... [--confirm]      # alias: restore
mailctl.py archive  <ids> | --query ... [--confirm]
mailctl.py move     <ids> --to <mailbox>                  # apple
mailctl.py move     <ids> --label <label>                 # google (labels, no folders)
mailctl.py label    <ids> --add L --remove L              # google
mailctl.py mark-read | mark-unread <ids> [--confirm]
```

- Provider inference: decimal ids are apple UIDs, 16-hex ids are Gmail message
  ids. `--provider auto` (default) refuses a mixed list; unknown shapes ask for
  an explicit provider.
- Without `--confirm` the router resolves the selection and prints the plan; it
  calls **no** provider. With it, it runs the provider's own `--confirm`-gated
  script.
- Exit codes: `0` done, `1` provider failure (partial results still printed),
  `2` usage, `3` native path unusable and a browser handoff was printed.

## Provider matrix

| Verb | apple (iCloud, IMAP) | google (Gmail API) | Browser action when native fails |
|---|---|---|---|
| search | `mail_search.py` (local subject confirm) | `gapi gmail list -q` | — |
| trash | `mail_manage.py trash` (MOVE to Trash) | `gapi gmail trash` (≤100/call) | `gmail.trash` / `generic-site.delete` |
| untrash | `mail_manage.py restore` | `gapi gmail untrash` | `gmail.move-to-inbox` (apple: none) |
| archive | `mail_manage.py move --to Archive` | `gapi gmail archive` (batchModify, ≤1000) | `gmail.archive` |
| move | `mail_manage.py move --to` | label change only | `gmail.label` |
| label | not supported | `gapi gmail batch --add/--remove` | `gmail.label` |
| mark read/unread | `mail_manage.py mark-*` | `gapi gmail batch` (UNREAD) | `gmail.mark-read` |
| permanent delete | **absent** | **absent** (`gmail delete` refuses) | never |
| empty Trash | **absent** (human action) | **absent** (human action) | never |

Site packs: `vendor-skills/ego-browser/references/sites/gmail.md` and
`generic-site.md`. The handoff names the pack, the action id, and that the
preflight plus the owner's yes on the exact site/action/payload are still
required. A verb with no documented browser action returns `available: false`
rather than inventing one.

## Verification

```
python3 -m pytest tests/test_mailctl.py tests/test_apple_mail_bulk.py \
                  tests/test_gapi_mail_verbs.py -q
```

Live checks used on 2026-11-11 (recoverable, each restored afterwards):
iCloud trash + restore with `new_uid` verification (26391 -> 26659 -> 26392),
Gmail trash + untrash, and Gmail archive via batchModify. `gapi status` reports
every service green.

Deployed the same day: `kirocrew app update personal-crew --source <checkout>`
reported `v0.16.2 -> v0.17.0`, 4 agents and 15 skills registered. The installed
rulebook now matches this repository byte for byte.

## Not done here

- Google fallback runs through the site pack by hand (the router prints it); it
  does not drive Ego Lite itself yet. Wiring the actual browser execution is the
  next step, matching how `travel_scan.py` runs its fixed sites.
- Older installs carry the previous copies until `kirocrew app update` runs.
  The 2026-11-11 update resolved the rulebook drift; do not edit an installed
  copy in place.
