# Google API coverage — `gapi` vs the full discovery surface (2026-09-17)

Generated from Google's own discovery documents on 2026-09-17: **345 methods
across 11 APIs**. The raw method inventories live in
`~/.kiro/crew/workspace/google-coverage/20260917/<api>.<ver>.methods.txt`;
coverage is recomputed with `fetch_methods2.py` + `coverage_diff.py` in that
folder, and the table below is reviewed by hand against them.

Legend: **curated** = dedicated `gapi` verb; **raw** = reachable today via
`gapi raw SERVICE VERSION METHOD`; **await next consent** = verb wired, the
scope lands at the next browser consent (a weekly token expiry triggers it, or
run `google-auth-setup.sh` sooner); **✗** = deliberately not exposed (see reason).

## Cross-cutting rules

- Granted since the 2026-09-17 consent (18): `gmail.modify`,
  `gmail.settings.basic`, `drive`, `drive.activity.readonly`, `documents`,
  `spreadsheets`, `presentations`, `calendar` (full), `tasks`, `contacts`,
  `contacts.other.readonly`, `forms.body`, `forms.responses.readonly`,
  `youtube`, `youtube.upload`, `youtube.force-ssl`, `yt-analytics.readonly`,
  `postmaster.readonly` (v1 — Google retired it mid-race; superseeded below).
- Awaiting the next consent: `postmaster.traffic.readonly` (the v2 Postmaster
  scope; both scope lists already request it).
- **No curated verb destroys anything permanently.** Every API below has
  `delete`-shaped methods; no curated verb calls them, but `raw` with
  `--confirm` can reach any of them (see `SKILL.md`, "Recoverability").
  Recoverable alternatives are named per API. Agent-created test artifacts were removed with explicit
  `--confirm` raw calls and are disclosed in the history.
- `gapi` refreshes with the TOKEN's granted scopes, so the expanded `SCOPES`
  constant never breaks existing calls (verified 2026-09-17 after an
  `invalid_scope` was observed mid-change).

## Gmail v1 (79 methods)

- **curated**: `messages.list/get/send/modify`, `messages.attachments.get`,
  `drafts.create/list/get/send`, `labels.list/create`, `settings.filters.list`
  (verified live), `settings.getVacation/updateVacation` (round-tripped live:
  set -> verified -> unset).
- **raw**: `threads.get/list/modify`, `users.history.list`, `messages.insert/import`,
  `messages.batchModify`, `settings.*` (IMAP/POP, sendAs, delegates, forwarding).
- **✗**: `messages.delete` / `batchDelete` (permanent — use `gmail` trash via raw,
  recoverable), `labels.delete` (only for test labels, cleanup via raw),
  `drafts.delete` (agent-made drafts only; the user's drafts have no trash).

## Drive v3 (64 methods)

- **curated**: `about.get`, `files.list/get/create/copy/update(name,parents)/trash`,
  `permissions.create/list/delete`. Verified live 2026-09-17: `share --user` with
  the account's own address resolves to the existing owner permission (no dup),
  `share --anyone` + `unshare` round-trip clean.
- **raw**: `comments.*` + `replies.*` (review threads), `revisions.list/get`,
  `changes.list` (incremental sync), `drives.*` (shared drives), `files.export`,
  `files.generateIds`.
- **✗**: `files.delete` (permanent), `files.emptyTrash`, `drives.delete`,
  `revisions.delete`.
- Full `drive` scope covers all of the above.

## Calendar v3 (38 methods)

- **curated**: `calendarList.list`, `events.list/get/insert/patch/quickAdd/delete`
  (attendee invites via `sendUpdates`); `calendars.insert` (`cal create-calendar`,
  verified live — test calendar created then removed) and `acl.list` (`cal acl`,
  verified live).
- **raw**: `freebusy.query`, `events.instances`, `events.move`, `colors.get`,
  `settings.list` (the full `calendar` scope now covers these).
- **✗**: `calendars.delete`, `calendars.clear` (destroys a whole calendar),
  `acl.delete` (revoke sharing — do it in the UI). `calendars.delete` was used
  once, with explicit `--confirm`, to remove the agent-created test calendar.

## Tasks v1 (14 methods)

- **curated**: `tasklists.list`, `tasks.list/insert/patch` (add / edit / done).
- **raw**: `tasks.move` (reorder), `tasklists.insert/update`, `tasks.get`.
- **✗**: `tasks.clear`, `tasks.delete`, `tasklists.delete` — tasks have no trash.
  `tasks.delete` was used once, with explicit `--confirm`, to clean a
  test task this agent created; it is not a verb.

## People v1 (24 methods)

- **curated**: `connections.list`, `searchContacts`, `createContact`,
  `updateContact`; `otherContacts.list` (`contacts other`, verified live — 5
  entries listed).
- **raw**: `contactGroups.*` + `contactGroups.members.modify` (group contacts),
  `people.getBatchGet`.
- **✗**: `deleteContact`, `batchDeleteContacts`, `deleteContactPhoto` —
  irreversible; delete contacts in the Contacts app.

## Forms v1 (10 methods)

- **curated**: `create`, `get`, `responses.list`, `batchUpdate`
  (add-question), `setPublishSettings` (`accepting on|off`).
- **raw**: `responses.get` (single response), `watches.*` (needs Pub/Sub + scope).
- **✗**: `deleteItem` (removes questions and orphans responses), `watches.delete`.

## Docs v1 (3) · Sheets v4 (17) · Slides v1 (5)

- **curated**: docs `get/create` + `batchUpdate(insertText)`; sheets
  `create/tabs/add-tab/rename-tab`, `values.get/update/append`;
  slides `create/get/add-slide/replace(AllText)/thumb`.
- **raw** (the real breadth lives inside `batchUpdate` request catalogs):
  docs formatting/tables/images/headers; sheets `batchUpdate` formatting
  (`repeatCell`, `mergeCells`, `sortRange`), `values.batchGet`,
  `spreadsheets.copyTo`, `developerMetadata`; slides images/shapes,
  `pages.get`.
- **✗**: `docs.deleteContentRange`, `sheets.values.clear/batchClear`,
  `sheets.deleteSheet`, `slides.deleteObject` — all destroy content; keep the
  recoverable `drive trash` as the only removal path.

## YouTube Data v3 (83 methods)

- **curated**: `search.list`, `videos.list` (+`statistics`), `channels.list`,
  `playlists.list/insert`, `playlistItems.insert`, `videos.rate` (gated; real
  write exercised with `rating none`); `captions.list` (`yt captions`, verified
  live) and `videos.insert` (`yt upload`, gated — verified live with a private
  2-second test clip that was then removed).
- **raw**: `playlistItems.list/update`, `subscriptions.list/insert`,
  `commentThreads.list/insert`, `comments.*`, `videoCategories.list`,
  `activities.list`, `thumbnails.set`.
- **✗**: every `delete` on YouTube (videos, playlists, comments, captions —
  permanent). `videos.delete` was used once, with explicit `--confirm`, to
  remove the agent-uploaded test clip; it is not a verb. Live streaming stack,
  channel memberships, watermarks stay unwired.
- **Quota**: 10,000 units/day — `search.list` 100, writes ~50, `list` 1,
  upload 1600. Curated verbs keep normal use in the tens of units.

## Gmail Postmaster Tools (v1: 10 methods — **retired**; v2: current)

- Google **retired v1/v1beta1** on 2026-09-17 (HTTP 429: "This version of the
  Postmaster Tools API is no longer supported"). **v2** is current
  (`domains.create/delete/get/getComplianceStatus/getVerificationToken/list/verify`).
- **curated**: `domains.list` (`gapi postmaster domains`) -- targets v2.
- **await next consent**: `postmaster.traffic.readonly` (v2's read scope; the
  granted v1 `postmaster.readonly` is dead).
- **Notes**: Postmaster returns only domains registered there (bulk senders);
  an empty list is a normal answer.

## Verified clean (2026-09-17, final passes)

All live-test artifacts are gone: Drive files/folders (2 old March-era 'Kiro
test' folders moved to Trash), calendar events deleted, the test calendar
removed, test task/contact/playlist/forms/sheets/slides/note all removed, no
test labels in Gmail, the uploaded test video deleted. Account baseline intact:
3 calendars, 20 playlists. Remaining Drive forms: only the user's own 'Source
Data'.

## YouTube Analytics v2 (8 methods)

- **curated**: `reports.query` with `--dimensions/--sort/--max-results/--filters`.
- **raw**: `groups.*` + `groupItems.*` (asset groups, content owners).
- **Notes**: data lags ~2 days (the verb shifts the window); the channel
  currently has no view data, so `rows` come back empty — that is not an error.
