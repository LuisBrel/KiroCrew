# google-workspace: command reference and recipes

Moved verbatim from `../SKILL.md` on 2026-10-02 (round 14, R13-Q-D6), when SKILL.md
became a router. The hard rules (secret safety, write-path gates, `--confirm` policy)
stay in `../SKILL.md`; read them first.

Writes are gated as `../SKILL.md` ("Write-path gates") says; a `[--confirm]` below is
an execution latch, never approval.

## Command reference

Every command prints JSON; errors print `ERROR: ...` (stderr) and exit non-zero.
Run `gapi <group> -h` for the full flag list at any time.

### Gmail
```bash
gapi gmail list --max 10 [-q QUERY]        # id / date / from / subject / snippet
gapi gmail get MESSAGE_ID                  # full text (plain or html) + attachment names
gapi gmail labels
gapi gmail send --to A --subject S --body B [--cc C] [--confirm]   # preview unless --confirm
gapi gmail draft --to A --subject S --body B [--cc C]              # creates a real draft immediately
gapi gmail modify MSG_ID [--add L1,L2] [--remove L1,L2]            # --remove UNREAD (mark read), --remove INBOX (archive)
gapi gmail attach MSG_ID ATTACHMENT_ID [--out PATH]                # ids from: gapi gmail get MSG_ID
gapi gmail label-create NAME
gapi gmail drafts [--max 10]
gapi gmail draft-send DRAFT_ID [--confirm]                         # real send; preview without --confirm
gapi gmail filters                                                 # list Gmail filters
gapi gmail vacation                                                # auto-reply status + text
gapi gmail vacation --on|--off [--subject S --message M] [--confirm]   # set or clear the auto-reply (gated; verified live)
```
Gmail query syntax works in `-q`: `is:unread newer_than:2d`,
`from:someone@x.com has:attachment`, `-category:promotions`, `label:inbox`,
`subject:"invoice"`.

### Drive
```bash
gapi drive about
gapi drive ls [--query Q] [--max 20] [--page TOKEN]
gapi drive download FILE_ID [--out PATH] [--mime MIME]   # Google-native files export (pdf default); without --out it never overwrites
gapi drive download FILE_ID --format FMT [--out PATH]     # named format instead of a mime:
                                                          # pdf|docx|xlsx|pptx|csv|tsv|txt|md|html
gapi drive upload PATH [--parent FOLDER_ID] [--name N] [--mime M]
gapi drive mkdir NAME [--parent FOLDER_ID]
gapi drive trash FILE_ID [--confirm]                      # recoverable trash, preview unless --confirm
gapi drive info FILE_ID                                   # name, mime, size, parents, link, shared
gapi drive cp FILE_ID [--name N] [--parent FOLDER_ID]
gapi drive move FILE_ID --to FOLDER_ID
gapi drive rename FILE_ID NEW_NAME
gapi drive share FILE_ID --user EMAIL [--role reader|commenter|writer] [--quiet] [--confirm]   # preview unless --confirm; emails them unless --quiet
gapi drive share FILE_ID --anyone [--role reader|commenter|writer] [--confirm]   # public link: preview unless --confirm
gapi drive perms FILE_ID
gapi drive unshare FILE_ID PERMISSION_ID [--confirm]
gapi drive untrash FILE_ID [--confirm]                    # restore from trash (trashed: false)
gapi drive revisions FILE_ID                              # Drive v2 (v3 has no revisions)
gapi drive comments FILE_ID                               # Drive v2 (v3 has no comments)
gapi drive update FILE_ID PATH [--mime M] [--confirm]     # replace content in place; same id and permissions
```
Drive query syntax (use with `--query`): `name contains 'report'`,
`mimeType='application/vnd.google-apps.spreadsheet'`, `'me' in owners`,
`fullText contains 'x'`, `modifiedTime > '2026-09-01'`, `trashed=false`.

### Calendar
```bash
gapi cal calendars
gapi cal events [--calendar ID] [--days 7] [--max 25]
gapi cal create --summary S --start WHEN --end WHEN [--calendar ID] [--attendees a@x,b@y] [--description D] [--notify none|all|externalOnly] [--confirm]   # with --attendees: preview unless --confirm
gapi cal get EVENT_ID [--calendar ID]
gapi cal update EVENT_ID [--summary S] [--start WHEN] [--end WHEN] [--location L] [--description D] [--attendees a@x,b@y] [--notify none|all|externalOnly] [--confirm]   # preview unless --confirm, or --notify none with no --attendees
gapi cal quick "Text like: lunch with Ana tomorrow 12:30"
gapi cal create-calendar TITLE [--description D]           # new calendar (verified live)
gapi cal acl [CALENDAR_ID]                                 # sharing rules (verified live)
gapi cal delete EVENT_ID [--calendar ID] [--confirm]
```
`--attendees` on `create` invites them by default (sendUpdates=all); `--notify none`
adds them silently. Without `--attendees` nothing is ever sent.
Either way an event with `--attendees` previews unless `--confirm`. `cal update`
emails the event's existing attendees by default (`--notify all`), so it previews
unless `--confirm`, or `--notify none` with no `--attendees` (R13-Q-D1).
`WHEN` is `YYYY-MM-DD` (all-day) or RFC3339 `2026-09-20T15:00:00+02:00`.

### Tasks
```bash
gapi tasks lists
gapi tasks list [--list ID]                # default list when omitted
gapi tasks add TITLE [--notes N] [--due YYYY-MM-DD] [--list ID]   # the title is positional
gapi tasks done TASK_ID [--list ID]
gapi tasks edit TASK_ID [--title T] [--notes N] [--due YYYY-MM-DD] [--status needsAction|completed] [--list ID]
```

### Docs / Sheets / Slides / Forms
```bash
gapi docs get DOC_ID                       # title + full extracted text
gapi docs create TITLE [--text TEXT]
gapi docs append DOC_ID TEXT
gapi sheets get SHEET_ID [RANGE]           # default A1:Z100
gapi sheets update SHEET_ID RANGE JSON_VALUES [--confirm]   # preview unless --confirm
gapi sheets append SHEET_ID RANGE JSON_VALUES                # JSON list-of-lists
gapi sheets create TITLE                   # new spreadsheet -> spreadsheetId + link
gapi slides get PRESENTATION_ID            # per-slide text
gapi slides create TITLE                   # new deck -> presentationId + link
gapi forms get FORM_ID [--responses]
gapi forms create TITLE [--description D]  # new form -> formId + responderUri
gapi forms add-question FORM_ID TITLE [--type text|paragraph|choice|checkbox] [--options a,b] [--required] [--index N]
gapi forms accepting FORM_ID on|off         # stop/start accepting responses
gapi sheets tabs SHEET_ID
gapi sheets add-tab SHEET_ID TITLE
gapi sheets rename-tab SHEET_ID OLD_TITLE NEW_TITLE
gapi slides add-slide PRES_ID [--title T] [--layout LAYOUT] [--index N]
gapi slides replace PRES_ID FIND REPLACE [--match-case]
gapi slides thumb PRES_ID SLIDE_ID [--size SMALL|MEDIUM|LARGE]
```

### YouTube
```bash
gapi yt search QUERY [--max 10]
gapi yt channel [--id CHANNEL_ID]          # own channel when no --id
gapi yt video VIDEO_ID
gapi yt captions VIDEO_ID                  # caption tracks (verified live)
gapi yt upload PATH [--title T] [--description D] [--privacy private|unlisted|public] [--tags a,b] [--confirm]
                                           # private by default; 1600 of the 10,000 daily quota units (verified live)
gapi yt playlists [--max 25]
gapi yt playlist-create TITLE [--description D] [--privacy private|public|unlisted]
gapi yt playlist-add PLAYLIST_ID VIDEO_ID
gapi yt rate VIDEO_ID like|dislike|none [--confirm]
gapi yt analytics [--days 28] [--metrics M] [--dimensions D] [--sort=-views] [--max-results N] [--filters F]
```

### Contacts (People API)
```bash
gapi contacts list [--max 25]
gapi contacts search QUERY
gapi contacts add --name N [--email E] [--phone P]
gapi contacts update RESOURCE_NAME [--name N] [--email E] [--phone P]   # resourceName from list/search; the new email/phone becomes primary, the others are kept
gapi contacts other [--max 50]                                          # verified live
```

### Postmaster Tools
```bash
gapi postmaster domains            # targets v2; scope postmaster.traffic.readonly lands at the next consent
```

### Escape hatch (`raw`) -- any Google API method
```bash
gapi raw SERVICE VERSION METHOD [--params JSON] [--body JSON] [--confirm]
```
- `METHOD` accepts BOTH forms: the full discovery id (`gmail.users.messages.list`)
  or the service-relative path (`users.messages.list`). A leading
  `SERVICE`/`VERSION` segment is stripped automatically.
- Mutating methods (any non-GET verb, resolved from the live discovery
  descriptor) print a PREVIEW and send nothing unless `--confirm` is added.
- Handy for what the curated verbs don't cover, e.g. create a spreadsheet:
```bash
gapi raw sheets v4 sheets.spreadsheets.create --body '{"properties":{"title":"Nueva hoja"}}' --confirm
gapi raw gmail v1 gmail.users.getProfile --params '{"userId":"me"}'
gapi raw drive v3 drive.files.list --params '{"pageSize":3}'
```

## Recipes

```bash
# Morning digest
gapi gmail list -q 'is:unread newer_than:1d' --max 20
gapi cal events --days 1
gapi tasks list

# Find a file, fetch it into scratch
gapi drive ls -q "name contains 'Study Guide'" --max 5
gapi drive download FILE_ID --out "$KIROCREW_SCRATCH/study.pdf"

# Log a row into a sheet (append is immediate; update would need --confirm)
gapi sheets append SHEET_ID 'Log!A:D' '[["2026-09-17","voice","session","ok"]]'

# Publish agent output as a Doc
gapi docs create "Venture Status 2026-09-17" --text "$(cat report.md)"

# Schedule + task
gapi cal create --summary "Review PR" --start 2026-09-18T10:00:00+02:00 --end 2026-09-18T10:30:00+02:00
gapi tasks add "Send invoice" --due 2026-09-20

# Email a report (gated; preview first). `gmail send` has no attachment argument:
# to send a file, share it with the recipient (`drive share --user`) and put the link in the body.
gapi gmail send --to someone@example.com --subject "Report" --body "Summary: ... File: <drive link>"

# Clean up only explicitly authorized probe artifacts; draft deletion is permanent
gapi raw gmail v1 users.messages.trash --params '{"userId":"me","id":"MSG_ID"}' --confirm
gapi raw gmail v1 users.drafts.delete  --params '{"userId":"me","id":"DRAFT_ID"}' --confirm   # drafts: permanent, agent-made only
```
