# Change log

This is the Personal Crew app's change log. Earlier versions are described in the
consolidation round reports, not here.

## 0.21.1 — 2026-12-03: On-demand LinkedIn AI radar

- Expose the bounded LinkedIn AI feed scanner through a dedicated on-demand skill and the Personal Crew agents; retain local evidence, deduplication history and versioned reports. No LinkedIn schedule is registered.

## 0.21.0 follow-up — 2026-12-02: Live checks and safety fixes

- Tested a genuine new-upload notification with an isolated, restored baseline
  through a scheduled host job; production tracked-channel delivery remains unverified.
- Tested a scheduled production transcript draft from a matching publisher-provided
  source; source completeness and draft accuracy remain unverified.
- Expanded bounded library reads and added a native playlist-page handoff. Results
  remain partial; the 11-or-more-choice Laya bucket remains uncalibrated.
- Fixed stop-marker confusion and blocked common purchase controls in the Laya
  read path. These lexical guards do not identify every side-effecting link.

## 0.21.0 follow-up — 2026-12-02: Review and host-schedule corrections

- Keep Radar's four reviewed schedules independently managed on the host; the
  source app manifest does not declare cron jobs. Existing paused legacy app jobs need
  a separate preservation plan before updating an installation that has them.
- Support the current visible YouTube Channels filter layout, while retaining
  URL and uniqueness checks, and keep visible results explicitly partial.
- Support individually reviewed subscription and private-playlist actions with
  readback and explicit recovery; unsupported account changes use handoffs.
- Keep clamped or unverified Laya confidence gated. At this checkpoint, real
  new-upload delivery and a production transcript run remained unverified.

## 0.21.0 — 2026-11-29: Route all YouTube work through Ego Lite and Laya

- Replace Radar and Briefing YouTube collection with bounded visible-page reads
  through the shared local Laya launcher and Ego Lite site pack.
- Remove the Google API bridge, remove YouTube OAuth scopes from new consent,
  and block curated, raw and service-construction YouTube API routes in `gapi`.
- Retire YouTube feeds, direct HTTP scraping and `yt-dlp` caption retrieval;
  transcript notes now accept visible or otherwise authorized supplied text.
- Keep native account changes as exact Ego Lite page handoffs for Luis to perform;
  no app or scheduled lane clicks YouTube controls.
- Reject or mark legacy structured search filters unavailable unless the current
  visible Ego Lite search can run them. Keep all Radar schedules paused.
- Exercise the Ego/Laya boundary in backend and browser fixtures.

## 0.20.16 — 2026-11-29: Close the second YouTube write-safety review

- Stop channel-bound writes when OAuth exposes multiple channels; bind subscription
  previews and read-backs to the subscriber channel returned by YouTube.
- Fail closed on malformed consumed-token ledgers, reject FIFO/symlink state
  paths, keep review-token formats ASCII-stable, and retain an extra minute for
  clock skew.
- Cap every YouTube list page and pagination loop, report incomplete results,
  and distinguish a still-present target from an incomplete read-back.
- Put leading-dash search text and video IDs after argparse option terminators;
  reject untyped actions and arguments at both the route and bridge.
- Add regressions for multi-channel writes, corrupted ledgers, partial read-backs,
  repeated/oversized pages and parser edge cases. Keep Radar schedules paused.

## 0.20.15 — 2026-11-29: Close networking and review-path gaps

- Make YouTube review previews 15-minute, one-use tokens bound to the freshly
  checked account and target state; store only consumed-token hashes in a private,
  locked local state file and refuse writes if that ledger is unsafe or corrupt.
- Respect the requested subscription and playlist list limits, report truncated
  pages, reject malformed YouTube route payloads before dispatch, and keep every
  write result `partial` when read-back cannot verify the proposed state.
- Reject whitespace-only local summaries and keep public candidate evidence
  summaries clean before persisting them.
- Exercise GitHub owner-profile enrichment in the public-source fixture and keep
  same-name records distinct when they have separate source evidence.
- Verify manual-review approval round trips for every Radar scheduled lane.
- Keep all four Radar schedules disabled pending owner-reviewed live evidence.

## 0.20.14 — 2026-11-29: Close the Radar cross-harness audit

- Keep the installed panel cache aligned with the Radar code by publishing this
  release version consistently in the manifest and package README.
- Fix playlist creation argument ordering, verify scoped YouTube write results,
  and retain uncertain outcomes for review after an interrupted response.
- Avoid merging distinct people who share a name, canonicalize versioned arXiv
  identities, validate public profile links, and reject incomplete enrichment.
- Harden private report/state writes, feedback-action pairs, run identity, and
  historical-report ordering; expand backend and browser regressions.
- Keep all four Radar schedules disabled pending reviewed manual evidence.

## 0.20.13 — 2026-11-29: Preserve the tested LinkedIn approval wording

- Keep the router below its byte cap while retaining the established sentence
  that autopost skips only hand-off and still requires exact-draft approval. The
  router is 8,034 bytes, leaving 158 bytes below the 8 KiB limit.

## 0.20.12 — 2026-11-29: Leave room in the Ego router byte budget

- Tighten repeated router wording while preserving vendor provenance, the local
  summary privacy boundary, approval rules and recovery guidance. The router is
  now 8,002 bytes, leaving 190 bytes below the 8 KiB limit.

## 0.20.11 — 2026-11-29: Keep page summaries local and reject private DNS answers

- Check every resolved A/AAAA address before a real browser read and reject a
  hostname if any answer is private or reserved.
- Use an HTTP client with environment proxy discovery disabled for page summaries,
  so visible DOM is sent only to the validated loopback model endpoint.
- Added regressions for mixed public/private DNS answers and the proxy-free summary
  client; verified the public-page Ego→Laya→local-summary flow again.

## 0.20.10 — 2026-11-29: Load the local page summarizer from the shared runtime

- Add the app's pinned Briefing dependency bundle to the import path when an
  Ego/Laya read requests a local summary. This keeps the summarizer usable from
  Laya's separate Python environment while preserving the loopback-only check.
- Re-tested a real public-page read through the installed Ego Lite executor.

## 0.20.9 — 2026-11-29: Close Ego read privacy and safety findings

- Keep page snapshots inside the local executor, screen the verified page before
  releasing its TaskSpace, and return only a bounded summary from a loopback model.
  Fail closed when the local summarizer is unavailable; redact credential-like
  query parameters from returned URLs.
- Reject browser-canonical local IP spellings and intranet names, normalize
  Unicode/underscore action candidates, and block more account-changing links.
- Verify path and query parity after both page reads and link navigation. Correct
  Google Flights/Pepe Energy routing and clarify the mailctl preview prompt.
- Added regressions for privacy, post-readback injection, TaskSpace hand-off and
  cleanup, routing, URL parsing, and normalized write-action labels.

## 0.20.8 — 2026-11-29: Align Ego Lite reads with the shared Laya executor

- Route authorized read-only Ego pages through `laya.sh ego-read`; clarify that
  `route-site` and `laya_driver.py run-loop` select actions but do not execute them.
- Added a regression check across the router, site guidance and assistant prompt.

## 0.20.7 — 2026-11-29: Normalize YouTube feed channel IDs

- Restore YouTube's `UC` prefix when the public Atom feed supplies only the
  22-character channel-ID suffix, so Radar accepts upload alerts from real
  channel scans and builds canonical feed links.
- Added a regression for the observed live-feed ID shape.

## 0.20.6 — 2026-11-29: Complete the Radar end-to-end audit

- Initialize and reuse one Radar state snapshot in Research; read historical
  reports through no-follow, regular-file and size checks. Grouping or muting a
  channel now resolves all known handle/ID aliases, and people/transcript/
  discovery order is normalized to UTC.
- Manual review writes the lane result once, after its durable artifact is
  saved. Failed upload-notification acknowledgements now fail the lane, while
  pending alerts can still be delivered and acknowledged when a full outbox
  pauses scanning. Scanner staging descriptors close safely on errors and the
  final state rename syncs its directory.
- Reject incomplete subscription reads before unsubscribe; paginate channel
  and playlist discovery with honest incompleteness at the raw item cap; accept
  the supported `caption=none` filter; report post-write read-back failures as
  partial and verify the exact inserted playlist item. Reject negative reorder
  positions.
- Prevent stale panel loads from rendering after navigation or view removal.
- Added regressions for these paths, including the Research panel flow that
  caught and fixed an uninitialized snapshot during browser testing.

## 0.20.5 — 2026-11-29: Close end-to-end audit findings

- Playlist deletion now reports verification as incomplete when pagination reaches its cap. Playlist moves retain recovery details on post-write read-back errors, verify the exact inserted copy, and report unknown source retention honestly.
- Subscription-library reads are now filtered to the selected owned channel, matching the account shown in the YouTube panel.
- Upload notifications now use a durable local outbox. A failed scanner-state commit can replay a pending notification; successful delivery is marked, channel/video mutes suppress pending notices, and pending records are preserved until reviewed or delivered.
- Reject invalid or over-precise timestamps, falsy playlist privacy values and empty rename titles; reject empty successful API responses. Sort upload alerts by their UTC instant.
- Prevent stale YouTube reads from overwriting write refreshes, guard stale error messages, and describe partial write refresh failures accurately. Reordering to the current position is a no-op and rechecks the exact item state.
- Use no-follow research report discovery, deterministic UTC handling for naive timestamps, bounded scanner-state reads from one snapshot, close scanner temp descriptors on permission errors, and fsync review artifacts before recording them.
- Recheck the latest scheduled approval snapshot after artifact verification and avoid redundant version/state reads.
- Added regressions for pagination caps, interrupted playlist moves, alert outbox recovery, state commit failures, stale responses, invalid inputs, timestamp offsets, scanner FD cleanup, and research symlinks.

## 0.20.4 — 2026-11-29: Close Neon High Radar review findings

- Guard YouTube library loads, playlist contents, account checks and post-write
  refreshes against account switches, view changes, and stale responses.
- Reject reversed saved-filter date ranges and video-only filters on non-video
  searches; require strict RFC-3339 timestamps and validate playlist privacy
  types before building YouTube CLI arguments.
- Serialize manual and scheduled runs per lane, fail stale review state closed
  when the installed app version is unknown, and avoid redundant state reads.
- Harden scanner state, networking inbox and review-artifact reads against
  symlinks, FIFOs and oversized files; write scanner state atomically with
  private permissions and seed a valid first-run state.
- Suppress channel-muted uploads even when a mute is added during a scan,
  rebuild safe watch links from video IDs, and report only alertable uploads.
- Added delayed-response browser coverage for account switching and post-write
  refreshes, plus regression cases for filter validation, lane serialization,
  muted uploads, scanner state and notifications.

## 0.20.3 — 2026-11-29: Harden Radar lanes and complete control-panel review

- Deduplicated weekly networking counts across active and archived records,
  validate complete inbox queues before import, and preserve lane approval for
  successful weekly-cap no-ops.
- Bound lane approval checks to the state snapshot while holding its lock,
  include effective YouTube channel targets and aliases in upload approvals,
  and reject unknown app versions.
- Serialize upload-cursor and networking-inbox jobs, bound state reads before
  loading, reject nonregular archives, and harden local Radar reads.
- Stop upload notices for catch-up, muted, or already-recorded videos; handle
  handle-based channel seeds using scanner state; and complete stricter YouTube
  search argument validation.
- Show stale review status, restore saved YouTube date filters, prevent archive
  double-submits, and isolate historical Radar report HTML in its iframe.
- Added fixture and browser coverage for approval drift, archive crash windows,
  full candidate validation, date-filter replay, stale review display, and
  notification filtering.

## 0.20.2 — 2026-11-29: Close Radar review and upload-scan edges

- Fixed sourced candidate imports, counted weekly recommendations across active
  and archived Radar records, and made resolved-card archiving idempotent after
  interrupted writes. Added a private archive count and archive controls.
- Bound manual schedule review to the installed app version and lane inputs;
  stale, failed or missing artifacts revoke approval and fail closed.
- Bounded upload scans to 20 rotating channels and 100 items, seeded each
  channel on its own first scan without catch-up notifications, and commit scanner
  state only after Radar stores the alerts. Oversized or unsafe scanner state
  leaves the cursor untouched.
- Channel discovery now records partial failures as failed while preserving
  successful results. Added full artifact-to-approval-to-scheduled-gate and
  browser route coverage.

## 0.20.1 — 2026-11-29: Register paused Radar schedules

- Registered four independent KiroCrew Radar schedules in Europe/Madrid, all
  paused until their manual run has been reviewed. Each uses the app's checked
  Python launcher and deterministic scheduled-run mode; scheduled runs cannot
  change YouTube or LinkedIn account state.
- Added explicit host job IDs to the Radar schedule definitions and corrected
  the app, README, and cron docs to distinguish app-managed paused Radar jobs
  from unrelated host schedules.
- Fixed stale BriefRunner recovery attribution and made the Personal Crew Radar
  Research report appear in the shared brief history.
- Tightened Research lane success checks to require a fresh saved report.

## 0.20.0 — 2026-11-28: Personal Crew Radar and YouTube review panel

- Expanded the existing AI Radar dashboard into Research, YouTube, and People to
  connect, while preserving the prior `data/ai-radar/` HTML reports and brief history.
- Added private Radar state for tracked channels, topic groups, local mutes, saved
  filters, recommendation review decisions, public-source candidate cards, and
  independent lane run status. Candidate imports use stable IDs and a six-per-week
  cap; LinkedIn profile/feed scraping and invitation sending remain outside the flow.
- Added YouTube Discover, Library, and Review changes with supported search filters,
  current account selection, subscription and playlist reads, and exact preview/recheck
  gates for account writes. Playlist copy and move verify the destination before any
  source removal; native-only controls are shown as manual.
- Added a capability matrix and four disabled Europe/Madrid schedule definitions.
  Schedules remain off until one manual run of each lane is reviewed.
- Reconciled Ego Lite discovery links to the guarded router with reversible backups,
  expanded preflight checks to Antigravity's two skill locations, and added the
  shared local Laya launcher and checkpoint/inference health check.
- Added fixture tests for private Radar state, candidate validation and deduplication,
  saved filters, reversible mutes, and the narrow YouTube command bridge.

## 0.19.7 — 2026-11-16: Canonical Folder/Label Routing & Reliable Ego Lite Gmail Moves

- Upgraded `laya_driver.py` 4-`noul` relative-margin classifier and `mailctl.py` Stage-0
  routing to categorize and move mail directly into canonical folders/labels
  (`Receipts & Bills`, `Orders & Travel`, `Notifications`, `Newsletters`, `Work & Contracts`).
- Fixed `_apple()` in `mailctl.py` to forward `--mailbox` on `move`, `archive`, `mark-read`,
  and `mark-unread` so non-INBOX Apple Mail folders (e.g. `Archive`) resolve UIDs accurately.
- Fixed `_ego_gmail_batch_mutate()` in `mailctl.py` to clear stale selection checkboxes,
  pass single-object `page.evaluate` arguments, and use real `page.click(...)` calls on
  Gmail's `"Move to"` menu and toolbar buttons.

## 0.19.4 — 2026-11-16: Privacy-Isolated Local `auto-triage` & High-Coverage Laya Routing

- Added `mailctl.py auto-triage` which fetches, classifies via Laya + Stage-0 Rules
  (with `0.35` 8-way softmax escalation threshold to local `qwen3.6-35b-a3b-oq4e-mtp`),
  and applies archive/mark-read/trash locally, saving itemized details only to
  `data/mail-triage-latest.json` while returning PII-free aggregate counts to stdout.
- Enforced `laya_driver.py route-site` + `run-loop` and `mailctl.py auto-triage` in
  `agents/personal-assistant.json` (`local-models/occamy-1.0-oq6e-mtp`).

## 0.19.3 — 2026-11-16: Laya Site-Pack Router Across All 16 Ego Lite Sites

- Added `route_site_pack()` (`laya_driver.py route-site`) covering all 16 saved Ego Lite
  site packs (`gmail`, `google-drive-docs`, `google-calendar-tasks-contacts-forms`,
  `google-scholar`, `arxiv`, `youtube`, `sj`, `github`, `linkedin`, `google-flights`,
  `skyscanner`, `opodo`, `booking`, `airbnb`, `pepe-energy`, `generic-site`).
- Enforced mandatory System-1 Laya routing + context-isolated execution in
  `vendor-skills/ego-browser/references/sites/common.md` and `.agents/skills/ego-browser/`.

## 0.19.2 — 2026-11-16: Occamy PA Switch & Context-Isolated Laya Loop

- Switched `agents/personal-assistant.json` from `local-models/qwen3.8-27b-solstice-oq4e`
  to `local-models/occamy-1.0-oq6e-mtp` (updated `tests/test_trip_multisite.py`).
- Added `run_ego_loop()` + `WRITE_ACTION_RE` write gate (`--allow-writes`) to
  `skills/personal-crew/scripts/laya_driver.py` and documented System-1 context isolation
  in `.agents/skills/ego-browser/SKILL.md` so raw DOM snapshots stay out of main LLM context.

## 0.19.1 — 2026-11-16: Laya System-1 Driver, Mail Security Gate & Trip PDF Upgrades

- Added `skills/personal-crew/scripts/laya_driver.py` (`aac6fef/laya-typed-decisions-mlx`)
  plus `tests/test_laya_driver.py`: deterministic safety-wall + System-1 Laya selector
  for Ego Lite browser steps (`12/12`, `13.3 ms/step`) and fast email triage, wired into
  `vendor-skills/ego-browser/SKILL.md` (`8,138` bytes) and `mailctl.py --classifier auto`.
- Hardened `mailctl.py` + `sops/mail-triage.md` + `skills/apple/scripts/mail_search.py`
  (`--snippet`, NFKC + Unicode `Cf` invisible-char stripping, `_INJECTION_RE`, random hex
  nonce `<untrusted_email_data_{nonce}>` fences, transactional keyword veto, and Ego Lite
  Gmail fallback).
- Upgraded `skills/trip-planner` (`render_route_svg.py`, `render_trip_artifact.py`,
  `travel_scan.py`, `trip.py`, `tripdesk/lint.py`, `SKILL.md`): zoomed-out GPS terrain/
  coastline maps, cover/index page, mobile micro-nav pills, Bold Red / Honey-Yellow
  highlights, human-readable timestamps, `Pre-Departure Booking Countdown`, `car_rental`
  scenic drive cards, `car` scan suite, 2-adult private en-suite stay cards with scanned
  alternatives, and deterministic anti-slop + stay linters (`lint_plan`, `lint_stays`).
- Bumped `app.json` to `0.19.1` and verified `1,203 passed, 1 skipped, 1,552 subtests passed`.

## 0.18.0 — 2026-11-13: the Life OS conductor

- New `life-os` agent (pinned to `claude-deepseek-v4-flash`; the local qwen route
  was not serving at deployment, and a local model can be swapped back in from
  the agent editor or the spec's `model` field) with `skills/life-os`: the calibrated
  week, the three alert states, the potato-base nutrition matrix, the 4-day
  upper/lower split, the 14-day IU sprint protocol and the behavioural guardrails
  are reference files, read only when a question needs them.
- `skills/life-os/scripts/lifeos.py` owns every number: GREEN/YELLOW/RED from
  sleep and stress, the current block and next action in Europe/Madrid, sprint
  day and days-per-unit, ECTS pace to 2028-03-17, 7-day weight trend, the
  never-zero streak, and a `kpi.csv` in the exact Google Sheet column order.
- Memory is layered: KiroCrew's episodic store captures the conversation,
  `data/life-os/memory.md` keeps durable lessons (`lifeos.py learn`), and
  `data/life-os/daily/*.json` is the authoritative record. Health, relationship
  and therapy detail never goes to a cloud model.
- `personal-crew-conductor` routes daily check-ins to the new skill instead of
  improvising a state or a schedule.
- `permissions.memory` moves from `""` to `"app-scoped"` (advisory today).
- The four check-in crons are documented in
  `skills/life-os/references/06-checkins.md` and deliberately not declared in
  `app.json`, so an app update cannot create a scheduled job silently.
- New `tests/test_life_os.py` (11 tests) covers the state thresholds, plan
  fallback, sprint math, partial-log merge, JSON flag, lessons and the streak.

## 0.17.15 — 2026-11-11: the travel agent runs on Occamy

- Repinned `travel-agent` from `local-models/nemotron-3.5-bolt-74b-a9b` to
  `local-models/occamy-1.0-oq6e-mtp` (Occamy 1.0 35B A3B oQ6e MTP, 262k context,
  advertised in `local-models/models.yaml` as `claude-local-occamy`). A 35B A3B
  MoE is a much cheaper base for the bounded, read-only scan lanes than a 74B
  dense model, and the pin is now checked instead of assumed.
- `doctor`'s `travel-model` check validates the new pin against
  `models.yaml`; it reports `occamy-1.0-oq6e-mtp is advertised`.
- Updated the README, the travel notes and the wiring test that pinned the old
  route.

## 0.17.14 — 2026-11-11: the vendor is current and the whole suite is green

- Refreshed the vendored ego-browser skill 2.1.0 -> 2.2.0 from the installer's
  canonical store (`tools/refresh_ego_browser.py --from ~/.local/share/ego/ego-skills`);
  the router, site packs, LinkedIn desk and posting controls were untouched, and
  `UPSTREAM.md` now records the new version, sha256 and refresh.
- The three discovery links the Ego Lite installer writes (`~/.agents/skills`,
  `~/.claude/skills`, `~/.kiro/skills`) now point at this guarded router instead of
  the raw vendor folder. That is the one alias the preflight accepts, so
  `travel_scan.py` and the browser path run again; originals are recorded in
  `~/.ego-browser-links-backup-20261111/`.
- The panel and browser suites were never failing - they were missing
  dependencies. With `pytest pyyaml aiohttp jsonschema playwright pydantic httpx`
  installed, **1,197 pass, 6 skip, 0 fail** (the browser suite drives the local
  Google Chrome, no Playwright download). The recipe is in
  `docs/LOCAL_TEST_RUNS.md`.
- `doctor` now runs the preflight with its connection check (and accepts a usable
  preflight by exit code, so `installed` is not mistaken for missing), and gained
  a `travel-model` check: the travel agent's pinned route must still be advertised
  in `local-models/models.yaml` (loadability is not tested).
- Every scan row now carries the currency that was requested; Opodo rows also
  carry `currency_note`, because its URL has no currency parameter and its figures
  stay in the site's own currency.

## 0.17.13 — 2026-11-11: Drive gets the parts it was missing, once

- Added `gapi drive revisions`, `drive comments` (both read the Drive **v2**
  surface, because v3 dropped them) and `drive update` (replace a file's bytes in
  place, same id, link and permissions; previews without `--confirm`).
- Export is now `drive download --format pdf|docx|xlsx|pptx|csv|tsv|txt|md|html`
  instead of a second command. I wrote a separate `drive export` verb first and
  removed it on the spot: `download` already exported Google-native files, and
  shipping both would have been the exact duplication this app keeps auditing
  out. A bad `--format` now fails before the API is touched.
- Documented the three Drive surfaces in `google-workspace/SKILL.md` - browser
  site pack, `gapi drive`, and the external `gdrive` CLI from the Gemini plugin -
  with an explicit rule: reference the external CLI, never vendor it, never
  install it on Luis's behalf, and never copy its `auth.json` (this app keeps
  Google secrets in the Keychain only).
- Verified live: export to xlsx (197,795 B) and csv (4,043 B), 75 revisions on a
  real Sheet, comments list, and an in-place update (size 5 -> 28) on a file that
  was then trashed.

## 0.17.12 — 2026-11-11: the conductor runs the doctor first

- The conductor rulebook and its prompt now say to run
  `skills/personal-crew/scripts/doctor.py` before explaining or retrying any
  capability that "does not work": it names the failing surface (iCloud, Google,
  the Ego Lite preflight, the briefing runtime, the ledger mode) and the fix, and
  exits 1 when something is missing.

## 0.17.11 — 2026-11-11: one command that says what actually works

- Added `skills/personal-crew/scripts/doctor.py`. It reads Python, the iCloud IMAP
  and CalDAV credentials, every Google surface through `gapi status`, the Ego Lite
  preflight (with the unmanaged-copy case named), the briefing runtime and the
  finance ledger mode. Each line carries `ok` / `degraded` / `missing` / `unknown`
  plus the exact next step; `--json` for machines and `--offline` to skip the
  connection checks. It reads only - nothing is written, sent or changed.
- Exit code 1 when anything is missing, so an agent or a shell can gate on it.

## 0.17.10 — 2026-11-11: a killed scan keeps what it already read

- Each site streams its row the moment it finishes. If the overall timeout kills
  the pass, the scanner now returns `stage: timeout`, `partial: true`, the sites
  that answered and the ones that did not, instead of losing everything to a
  generic error.
- A `stage: preflight` refusal caused by unmanaged ego-browser copies now carries
  `reason: unmanaged_ego_copy` and a two-step `remedy`, so the fix is in the
  output rather than in someone's memory.

## 0.17.9 — 2026-11-11: the stay search checks the party it priced

- Booking.com and Airbnb now state their occupancy in the scan row ("2 adults ·
  0 children · 1 room", "2 guests"), and the run compares it with `--adults`,
  `--rooms` and `--children`. A mismatch fails that row as `traveller_basis`, the
  same way a Google Flights one-adult fare already did. Captured from the live
  pages on 2026-11-11.
- The number match refuses the tail of a longer number, so a year like "2027
  Guests" is not read as a guest count.
- Documented the occupancy read-back in the `travel-scan` contract.

## 0.17.8 — 2026-11-11: verify where the mail actually is

- Added `mailctl.py verify <id> --expect inbox|trash|archived`. It reads the real
  state for Gmail (labelIds) and iCloud (INBOX vs the resolved Trash mailbox) and
  exits 1 on a mismatch, so a browser attempt cannot be reported as done on the
  strength of a click.
- Measured the Gmail toolbar honestly: `[title="Archive"]` resolves to one
  visible node and the click reports success, but the message keeps `INBOX`; same
  for `[title="Mark as unread"]`. The reading pane renders in an iframe, which is
  the likely reason the dispatch does not reach Gmail's handler. Recorded in
  `docs/MAIL_WRITE_PATH.md`; the recipe still stops before acting.

## 0.17.7 — 2026-11-11: the browser fallback stops instead of guessing

- `mailctl.py browser` now returns an executable recipe: it searches, reads a
  snapshot, resolves the conversation row's ref, opens it, prints a full-page
  snapshot and stops before any destructive click. Run live against Gmail on
  2026-11-11 (row ref resolved, thread opened).
- `--execute` refuses with `browser_action_unverified` (exit 3) instead of
  clicking. Measured on the same day: the packs' `"<ref: Archive button>"` is
  agent shorthand, not a selector (`Invalid selector` from `page.click`), and the
  thread toolbar was absent from a full-page snapshot while the only
  `[aria-label="Archive"]` node had a zero-size box. A blind click there acts on
  the wrong mail, so the CLI hands the confirmed ref decision to the agent.
- Recorded both findings in `docs/MAIL_WRITE_PATH.md`; the travel notes now say
  the preflight problem is skill routing, not a broken runner.

## 0.17.6 — 2026-11-11: the app compiles on the Python version it claims

- Fixed two renderers that only compiled on Python 3.12: they used PEP 701
  syntax (a nested quote and a backslash inside an f-string expression). On a
  3.11 runtime - the documented minimum - `financebook/artifact.py` and
  `render_trip_artifact.py` failed with a SyntaxError before any code ran, so the
  finance dashboard and the trip render were dead on 3.11 while every other check
  was green.
- `trip.py` and `finance.py` now explain an old interpreter in one line instead
  of raising an ImportError traceback when macOS `python3` (3.9) is used.
- Added a test that compiles the whole app with `python3.11` when that
  interpreter exists, and asserts both CLI guards.
- Gave `browser-unavailable` an owner: the Conductor renders with
  `--degradation`, the travel worker only reports it. The skill said "the agent
  that knows" while the travel agent is told never to render.

## 0.17.5 — 2026-11-11: one broken site no longer discards the run

- Each site in the scan script now runs inside its own try/catch. A timeout or a
  navigation failure becomes a row with `stage: site_error` for that site instead
  of aborting the pass and losing the rows already read. The partial result is
  returned with `ok: false`, `failed_sites` and the surviving sites intact.
- Documented `site_error` in the `travel-scan` contract next to `traveller_basis`
  and `no_results`.
- Verified live the last untested mail verb: Gmail move (label + remove INBOX),
  then reversed it and deleted the test label.

## 0.17.4 — 2026-11-11: a browser fallback you can inspect before it runs

- Added `mailctl.py browser` for Gmail. Without `--execute` it prints the exact
  Ego Lite recipe: the Gmail search URL, the documented click targets from
  `references/sites/gmail.md`, and the pack path. With `--execute --confirm` it
  drives `run_ego.py`, reads the page back and verifies with a native search,
  reporting `verified: true|false|null` instead of claiming success.
- Three gates: the Ego Lite preflight must pass, `--execute` must be explicit, and
  `--confirm` must accompany it. While the preflight fails (unmanaged ego-browser
  copies on this host), it refuses and prints the handoff.
- Apple is refused for the browser path: iCloud Mail has no curated site pack.

## 0.17.3 — 2026-11-11: one definition per rule

- The trip renderer now reads the ten research lanes from
  `tripdesk/full_comparison.py` instead of keeping a second copy that had already
  drifted ("Availability and booking" vs "Availability and booking routes").
- The skill's freshness gate lists all five windows the engine enforces, adding
  the 30-day background bound it had dropped, and says outright not to restate a
  different set.
- The plans wording matches the gate: three complete plans by default, 3-4
  accepted, with the legacy 2-4 alternative shortlist named as legacy.
- Parity tests now fail when a second copy of these rules reappears.

## 0.17.2 — 2026-11-11: calendar and drive writes verified end-to-end

- Fixed Apple calendar writes on CDATA responses. iCloud sometimes returns
  `calendar-data` inside `<![CDATA[ ... ]]>`; the parser kept the wrapper, so
  `cancel`, `restore` and `update` failed with `caldav_component_not_found` while
  every read still worked. A freshly created event reproduced it exactly.
- Added `gapi drive untrash <file_id>` next to `drive trash`, so a wrong trash is
  reversible from the CLI instead of through `raw`.
- Verified live, then restored or removed: Google calendar create -> delete,
  Apple calendar create -> cancel -> restore -> cancel, Drive mkdir -> trash ->
  untrash -> trash, Gmail label create -> apply -> remove -> delete.

## 0.17.1 — 2026-11-11: the travel scanner stops overstating its read

- Threaded the scan parameters that only reached the URL builders by hand:
  `--currency` now reaches Google Flights and Booking, `--region` disambiguates
  the Airbnb city (a same-named city could resolve to the wrong place), and
  `--property-type hostels|apartments` plus `--children` reach Booking. Skyscanner
  still receives its own currency parameter; Opodo has none.
- Replaced the single union blocked-regex with a per-site pattern. The old one
  contained a bare `robot`, so any page mentioning robots.txt read as blocked.
- A dry run now runs the Ego Lite preflight and reports it. It previously printed
  five links with no check, so a preview could promise links a live run could not
  open. The preview stays `ok: true` and carries a `warning` when the preflight
  fails.
- Documented both in the `travel-scan` contract, including the two failure stages
  a live run reports instead of a price (`traveller_basis`, `no_results`).

## 0.17.0 — 2026-11-11: mail writes that actually land

- Fixed Gmail dying after the cached access token expired. The Keychain blob
  written by the older auth path stores `access_token` (not `token`) and one
  space-delimited `scopes` string; google-auth iterated the string per character
  and every refresh failed with `invalid_scope`. `gapi` now normalizes both
  shapes before building the credentials, so refresh works again.
- Added curated Gmail write verbs instead of sending the agent through `raw`:
  `gmail trash <ids...>`, `gmail untrash <ids...>`, `gmail archive <ids...>`
  (batchModify, up to 1000) and `gmail batch <ids...> --add/--remove`. Each
  previews without `--confirm`, reports every id, and exits 1 on a partial
  failure. `gmail delete` is refused: there is no permanent deletion.
- Added iCloud bulk and restore to `mail_manage.py`: `--uids` (up to 25 per
  call), the `restore` mode (Trash back to INBOX or `--to`), a read-only
  `trash-name` mode, per-message results, and `new_uid` - the UID a message
  receives in its destination after a MOVE, so a later restore no longer uses a
  UID that no longer exists.
- Fixed subject search on iCloud: the server answers `SUBJECT`/`HEADER Subject`
  with nothing even when the header matches. `mail_search.py` now asks for
  `TEXT` candidates and confirms the subject on those headers, bounded to 40
  candidates.
- Added `skills/personal-crew/scripts/mailctl.py`: one mail path over both
  providers. It infers apple or google from the id shape, resolves
  `--query` selections, previews without `--confirm`, and when the native route
  is unusable (Keychain, OAuth, IMAP, missing library) prints the exact Ego Lite
  site pack and action id to fall back to, exiting 3. `capabilities` prints the
  provider matrix. There is no permanent-delete verb anywhere.

## 0.16.2 — 2026-11-02: accurate Trip Desk stage reporting

- Fixed `trip.py advance` reporting the history before the stage it had just
  appended. A successful call now shows that stage as finished and removes it
  from the remaining list.

## 0.16.1 — 2026-11-02: reliable Trip Desk startup and climate research

- Fixed climate-normal fetches against Open-Meteo's current API vocabulary. The
  client now requests daily temperature and precipitation values and aggregates
  them into calendar-month normals, rather than sending an invalid monthly
  `precipitation_sum` request that returned HTTP 400.
- Made `trip.py init` reject incomplete intake instead of creating an empty
  workspace that could be mistaken for a ready trip. A numbered budget is still
  required by default.
- Added the explicit `budget.basis: research_first` mode for plans that must
  present price bands before the owner chooses a budget.
- Made the trip skill's command root and bounded-command rules explicit. Shell
  cwd resets no longer strand relative commands, and agents must use the
  documented CLI rather than inline Python, hand-built HTTP calls or endpoint
  matrices.
- Clarified that complete multi-phase plans belong to Personal Crew Conductor;
  the travel agent is a bounded research worker. Removed the misleading Skill
  loader path and shipped the missing Trip Desk README.
- Kept the Daily brief source-note badge aligned with the overview wording so
  the browser contract reads the same count on both surfaces.

## 0.16.0 — 2026-10-29: dedicated Daily brief reading room

- Added **Daily brief** directly beneath Overview in the Personal Crew navigation.
  The dedicated page owns the latest edition, stored-brief history, Run brief
  action, run status and the full section tabs.
- Overview now shows a focused latest-edition preview with the lead story,
  verification, source count, change count, saved-edition count and direct
  actions to open the tabbed reader or read the lead story in app.
- Kept the complete story, weather, changes and evidence organization on the
  Daily brief page, with responsive behavior preserved from phone through large
  desktop.

## 0.15.1 — 2026-10-29: responsive app shell

- Versioned the panel module and stylesheet URLs so an updated app cannot keep
  rendering the previous UI from the browser's ES-module or stylesheet cache.
- Centered the wider reading frame on large desktop displays and increased the
  available reading width, removing the uneven empty column beyond the brief.
- Kept the iPad and phone layouts on single-column breakpoints: iPad navigation
  wraps into complete rows, phone navigation becomes a clean swipe rail, all five
  brief tabs fit on the phone, category filters retain their own horizontal
  scroll, and the article reader uses the available pane width without
  page-level horizontal overflow.
- Added browser coverage for large desktop, iPad 9th-generation and iPhone-sized
  viewports across the main brief tabs.

## 0.15.0 — 2026-10-29: tabbed brief and in-app source reader

- Reorganized the stored brief reader into keyboard-accessible **Overview**,
  **News**, **Weather**, **Changes**, and **Evidence** tabs. News has category
  filters and no longer requires expanding a long page to reach the full set.
- Added a **Read in app** action to every story. The popup keeps the saved brief
  summary and “Why it matters” context visible while it loads a readable view of
  the story’s cited public page.
- Added a dashboard-user-only `GET /briefing/article` route. It accepts only a
  story ID from the selected stored brief, fetches only public HTTP(S) sources,
  validates every DNS answer and redirect, pins the connection to the validated
  address, limits the response to 768 KB, and returns plain text blocks rather
  than publisher HTML.
- Publisher failures fail visibly without losing the saved brief. The popup
  always retains an explicit original-source link, and the UI never interprets
  fetched markup as HTML.
- Added backend security/extraction tests, route coverage, and browser
  regressions for tab keyboard navigation, category filtering, popup success,
  extraction failure, focus restoration, plain-text rendering, and narrow
  layouts.

## 0.14.1 — 2026-10-29: clean run-status rendering

- Fixed the brief-run status strip rendering a literal `null` when no technical
  output block was present.
- Added a browser regression that checks the running and failed states never
  display that placeholder.

## 0.14.0 — 2026-10-29: run the brief from Overview

- Added an explicit **Run brief** button to the brief reader. It starts the
  existing app-managed `run_brief.py` pipeline for the selected morning,
  afternoon or night slot and reports running, completed or failed state in the
  page without holding the HTTP request open.
- A confirmation states that the run fetches enabled sources but does not send
  mail, post, book, pay or change source settings. The dashboard polls a private
  local state record, exposes a bounded technical log on failure, and refreshes
  the stored brief reader when a new brief is saved.
- Only one brief process may run at a time. The runner uses the app's managed
  Python launcher, has a 60-minute safety limit, recovers a finished create from
  disk after a gateway restart, and refuses recovery as a false success when no
  new brief exists.

## 0.13.0 — 2026-10-29: brief-first overview

- Rebuilt the Personal Crew overview around the newest stored brief instead of
  a diagnostics-first card grid. The page now shows a lead story, two compact
  highlights, weather for configured places, what changed since the prior run,
  source-verification counts, suggested next steps and honest source notes.
- Added a stored-brief selector for the last 30 JSON briefs. The reader accepts
  only the documented brief directories and filenames, refuses symlinks and
  files over 4 MB, strips HTML from summary text and exposes only HTTP(S)
  source links.
- Moved the full skill catalogue behind a compact library summary. Readiness,
  source/topic setup and parameter controls are now grouped by the decision
  they support instead of competing with the brief for attention.
- Fixed theme detection for both `data-theme` and `data-color-theme` hosts and
  corrected the responsive grid so the narrow KiroCrew pane actually switches
  to its mobile navigation and stacked reading layout.

## 0.12.4 — 2026-10-28: runtime-independent filing

- The scanner resolves KiroCrew's Python 3.12 runtime from the installed CLI
  path instead of trusting the shell command's `python3`. A Bolt live turn that
  omitted the contract's runtime-Python wrapper otherwise inherited macOS 3.9
  and failed at the managed-MCP filing bridge before any site was opened.

## 0.12.3 — 2026-10-28: complete trip-folder path

- The scanner now passes the complete
  `Personal/travel-agent/<YYYY-MM>-<origin>-<destination>` path to the dashboard,
  so a trip folder is created inside the Travel Agent desk rather than as a
  sibling at the sidebar root.
- The manifest now pins KiroCrew `0.12.0`, the installed release that provides
  the signed managed-MCP filing path used by the scanner.

## 0.12.2 — 2026-10-28: sandbox-safe session filing

- `travel_scan.py` now files a dashboard session through KiroCrew's managed MCP
  gateway instead of importing the dashboard server inside the agent sandbox.
  The direct import was fail-closed but could not read the gateway governance
  files, so Bolt sessions stayed at the top level.
- Filing names the complete `Personal/travel-agent/...` path, so the trip folder
  cannot be created as a sibling at the sidebar root.
- Filing remains deterministic and fail-closed for preview and live scans.
  Background workers have no sidebar slot and remain untouched.

## 0.12.1 — 2026-10-28: deterministic session filing

- `travel_scan.py` now files a dashboard session into its
  `Personal/travel-agent/<YYYY-MM>-<origin>-<destination>` folder before preview
  or live browser work. Filing uses KiroCrew's mounted dashboard tool and no
  longer depends on Bolt remembering a separate tool call.
- Dashboard filing is fail-closed. Background workers have no sidebar slot and
  are skipped, so conductor research lanes retain their existing session model.
- Added regression coverage for successful filing, background-worker skipping
  and a refused dashboard filing.

## 0.12.0 — 2026-10-28: Bolt becomes the Travel Agent default

- Travel Agent now defaults to the advertised local
  `local-models/nemotron-3.5-bolt-74b-a9b` route. The private finance and general
  personal-assistant routes remain on their existing local models.
- A live read-only five-site qualification completed with Bolt for BCN-LIS,
  2027-03-21 through 2027-03-28, 2 adults and 1 room. Google Flights, Skyscanner,
  Opodo, Booking.com and Airbnb all returned results with no blocked site, and
  Bolt reported the correct dates and price caveats.
- The Travel Agent contract now requires a direct trip-folder call before using
  the scanner or a site tool, rather than relying on a later session-hygiene
  pass.

## 0.11.2 — 2026-10-28: unambiguous travel preview command

- The travel-scan contract now leads with one canonical five-site `all` command
  that changes to the installed app folder and carries `--dry-run` directly.
  The previous contract led with separate live `flights` and `stays` examples,
  so a model could copy a live command while claiming it was previewing.
- Travel Agent now classifies preview and qualification requests before calling
  the scanner, requires `--dry-run`, and rejects split or live command shapes
  before execution.
- Added a regression test that pins the canonical working directory, `all`
  operation, preview flag and agent-side command guard.

## 0.11.1 — 2026-10-27: nested travel sessions and deterministic scans

- Travel-agent chats now file themselves under
  `Personal/travel-agent/<YYYY-MM>-<origin>-<destination>`; an
  `Personal/travel-agent/Unsorted` child holds chats that have not reached intake.
- Existing travel readiness canaries are filed into their own
  `2027-03-BCN-LIS` trip folder instead of appearing as top-level sessions.
- Travel work now uses a preflight-checked, deterministic five-site scanner that
  builds documented deep links, sets the Google traveller count, reads one
  result page per site and returns JSON. The model no longer hand-writes Ego
  selectors or browser form steps.

## 0.11.0 — 2026-10-27: dedicated travel agent

- Added `travel-agent` as a first-class read-only Trip Desk worker, with its own
  `Personal/travel-agent` sidebar folder and a pinned local
  `local-models/qwen3.8-27b-solstice-oq4e` route.
- The agent must open the installed Trip Desk and ego-browser files with
  `fs_read` before quoting travel workflow, websites or price rules. Its flight
  set is Google Flights, Skyscanner and Opodo; its stay set is Booking.com and
  Airbnb; airline and property direct pages are reserved for finalists.
- Added one compact, always-on `travel-scan` skill: its contract is injected into
  the dedicated agent before it answers, while the exact site pack is still read
  before driving that site. This keeps price basis, sponsorship, membership,
  taxes and fee rules in one verified source instead of relying on the model's
  general knowledge.
- Added `travel_scan.py`, the bounded deterministic runner the agent must use
  instead of hand-building browser scripts. It preflights Ego Lite, builds the
  documented links, sets Google's traveller count, reads one
  Google/Skyscanner/Opodo or Booking/Airbnb suite in one read-only TaskSpace,
  writes no submission and returns JSON with source-pack paths and read time.
- Unsupported comparison sites are refused, shell reads do not substitute for
  instruction receipts, and booking, price holds, payment, sign-in and challenge
  bypasses remain outside the agent.

## 0.10.0 — 2026-10-27: multi-site travel scans and managed browser discovery

- Trip Desk now provides a multi-site best-fare scan across Google Flights,
  Skyscanner and Opodo, and a best-stay scan across Booking.com and Airbnb.
  Normal/member prices, sponsored placements, traveller counts, taxes, cleaning
  and service fees stay separately labelled; a blocked source is recorded rather
  than bypassed.
- Added the Opodo Spain site pack and `opodo_flights_search` deep-link builder for
  round-trip and one-way searches. Route, dates and adult count are URL state;
  itinerary cards expose separate Prime/member and normal per-passenger prices.
- Re-probed the flight and stay packs on Ego Lite 0.6.1.13. Google Flights returned
  30 rows, Skyscanner redirected to the Spain market with two travellers and
  sponsored placements first, Booking.com returned 25 property cards, Airbnb
  returned 48 listings, and Opodo returned live itinerary cards for one and two
  adults in both round-trip and one-way searches.
- Price cards now tell the owner to compare the same sites, dates, party and
  trip type instead of accepting one comparison-site headline.
- The Personal Crew browser preflight is green with no duplicate-skill warning.
  The Ego Lite installer-created discovery links in the agent homes now point to
  the guarded Personal Crew router; the original vendor links are retained in a
  timestamped recovery folder.
- Added a dry-run/apply discovery-link repair helper. It repoints only existing
  symlinks, backs up each original link with a manifest, refuses real directories,
  and makes the post-Ego-update repair repeatable instead of machine-state-only.

## 0.9.1 — 2026-10-24: reproducible briefing runtime

- Added an explicit app-owned Python dependency bootstrap for the briefing
  engine. It installs the exact versions in
  `scripts/requirements-briefing.lock` into a versioned tree under preserved
  `data/.deps/briefing/`, validates the lock hash and imports, and switches a
  relative `current` link atomically. A missing or stale lock fails closed.
- Added `scripts/personal_python.sh`, which runs briefing commands under the
  KiroCrew Python with that managed dependency path and fails closed when the
  profile is missing or stale.
- The dashboard now distinguishes gateway and app-managed briefing modules and
  reports whether the Google `gapi` launcher and venv are present. Authentication
  and Keychain contents remain unread by the panel.
- Network package installation remains an explicit bootstrap action; app
  enablement does not install packages or change the signed KiroCrew bundle.

## 0.9.0 — 2026-10-24: local finance desk and versioned dashboard

- Added local finance-document extraction: native PDF text first, bounded macOS
  Vision OCR for scanned/image pages, page-level method/confidence/time/source
  SHA, Spanish date/number parsing, invoice charge/period/reading/tariff fields,
  a private review draft and explicit promotion. No cloud OCR or model is used.
- Fixed missing usage being rendered as zero. Missing windows are `null`; partial
  absence/protection-off coverage keeps its observed percentage. Month-resolution
  provider totals are no longer spread into invented days or hours.
- Added schema-2 ledger fields for current service terms, protection-off periods,
  provider messages, hourly aggregate profiles, invoice adjustments and payment
  state. Schema-1 ledgers remain readable.
- Added one stable, owner-only `personal-finance-overview` HTML artifact with
  mobile-first semantic tables, inline SVG trends, freshness labels, evidence
  gaps, savings candidates and a READ ONLY / OWNER APPROVAL REQUIRED / BLOCKED
  queue. The localhost KiroCrew CLI updates it in place and reads it back.
- Added private CSV/JSON previews and review-before-promotion, plus a field-
  allowlisted Pepe API adapter that reconciles the same invoice across API and PDF
  evidence instead of duplicating it.
- Added the Pepe Energy Ego Lite site pack and offline state/download helpers:
  bounded read-only API capture, native invoice downloads, login/2FA/CAPTCHA
  handoff, shadow-DOM guidance and no payment/complaint/tariff/bank controls.
- Added an executable high-risk boundary and a disabled finance watcher source.
  Thresholds, schedule and owner-only destination must be exactly configured and
  approved; the app still registers no cron.

## 0.8.3 — 2026-10-24: separate programme and cultural field guides

- Price freshness now uses the exact retrieval timestamp instead of the display
  date. A 22-hour-old read no longer becomes stale at midnight merely because
  `as_of` names the previous calendar day.
- The compact pocket print keeps the route, booking essentials, programme,
  compact slot and whole-day alternatives, pace choices and cultural quick
  cards. Full alternative detail, raw source ids and the research appendix stay
  available in the interactive HTML. Printed continuation pages repeat the
  day, date and base beside each period heading, so a page is never an
  anonymous `MIDDAY` fragment, and local cross-file navigation is hidden from
  PDFs while public place links remain clickable.
- Added `trip.py render --edition culture`: a focused `trip-culture.html` keeps
  complete sourced history, people, customs, daily life, stories, phrases and
  micro-places without repeating the itinerary, so one readable PDF no longer
  has to carry both artifacts.
- Structured schedules now reject overlapping stops in every pace variant,
  whole-day swap and slot alternative, and stop a same-day item from running
  past the day's `hard_end`. Genuine overnight travel must say `overnight: true`
  and may record its next-day `arrival_date`.

## 0.8.2 — 2026-10-24: loopback finance review without subagent routing

- Added `finance.py review-local`: it performs the deterministic analysis, starts
  the pinned model through the localhost supervisor, verifies the served oMLX model,
  and writes a private Markdown explanation. Its stdout contains only the exact
  model receipt and artifact path, never ledger values.
- The Conductor no longer sends finance work through KiroCrew's generic subagent
  route. The subagent model field rejects provider-qualified IDs and its fallback
  resolves to the global background model, so that route cannot safely carry private
  finance values.
- A configured KiroCrew Crew entry for `finance-analyst` now pins the same local
  model for optional direct sessions. The direct folder is hidden on this host.

## 0.8.1 — 2026-10-24: force the local finance model on delegated work

- The first delegated-model attempt made the local pin explicit. Runtime validation
  exposed KiroCrew's incompatible subagent model schema; 0.8.2 replaces that route.
- Finance work remains an opaque Conductor worker by default. The required
  `Personal/finance-analyst` folder remains for KiroCrew's structure, but the agent
  refuses ledger reads when its session is not on the exact local model.
- A bounded ACP canary completed on the exact Qwen model. The app still does not scan
  Pepe Energy, a bank or any bill account during setup.

## 0.8.0 — 2026-10-24: culture, finance and session hygiene

- Travel guides now carry deep sourced cultural cards for every chosen city and
  day-trip place: history, people, customs, daily life, sensory details, respectful
  etiquette, practical phrases, stories and a tell-it-in-60-seconds explanation.
- Place, town and activity names are clickable when a verified official/source URL
  exists; map/search links are clearly labelled fallbacks. The HTML remains
  self-contained for offline reading.
- Added `finance-analyst`, pinned to the advertised local
  `qwen::qwen3.8-27b-solstice-oq4e` model. It routes every bill, consumption,
  expense, debt, instalment, budget, savings and electricity task and refuses remote
  fallback for sensitive values.
- Added `household-finance`: deterministic ledger imports, bill-change and usage
  analysis, spending/commitment/debt views, versioned JSON/Markdown artifacts, and a
  formal Spanish electricity-dispute evidence and complaint workflow.
- Finance records stay under `data/finance/`, with mode 0700 directories, 0600 files,
  document hashes and no credential/IBAN/card/full-account storage. No account scan,
  payment, provider change or complaint send is part of setup.
- The generic opportunity watcher remains the only registered host cron. The
  standalone Narvik SJ watch was intentionally paused after the tickets were bought.
- Existing idle personal-assistant canaries were renamed and filed under
  `Personal/Archive/Assistant runs`; future conductor work uses ephemeral background
  workers. Direct specialist chats remain host-managed and cannot be deleted by an
  app-scoped agent.

## 0.7.13 — 2026-10-24: one conductor and research-first customization

- `personal-crew-conductor` is now the single user-facing front door. It can start
  bounded Personal Crew background tasks, collect their results and keep the person in
  one chat instead of telling them to open or copy context to another agent.
- The conductor records durable phase, next action, worker ids and artifact pointers
  in KiroCrew's session ledger. Detailed travel facts remain in the protected
  `data/trips/<slug>/` workspace.
- Travel discovery now runs across every research lane before the conductor asks three
  to six informed customization questions. The answers can change cities, pace,
  experiences, stays, prices and booking work before a shortlist is created.
- Reusable traveller preferences now persist in the private
  `data/trips/_planner-profile.json` store through `trip.py preferences`, with an
  allow-listed schema that never accepts passport numbers, payment details or
  credentials.
- Trip plans can record researched customization choices and an
  accounts/contacts/registrations ledger naming the official provider or person, why
  the connection is needed, its status, owner and next action. Secrets and payment
  details are never stored.
- Background workers are ephemeral and do not create extra sidebar sessions. Kept
  workers must be released when their phase closes, and completed tasks record a
  terminal ledger state. A wave is capped at eight workers, ten turns each and 16
  child runs before another owner approval; the non-budgeted blocking spawn tool is
  no longer granted.
- `trip.py approve-final` hash-locks the reviewed request, profile, skeleton, options,
  plan, evidence spine and stay records. The full HTML audit edition is refused when
  that approval is absent, any approved input changes or price, venue or advisory
  evidence becomes stale. A full-route holiday also needs three to six recorded
  research-informed choices, and current blocked or unverified facts stop approval.
- `render` remains the compact pocket review by default. The full report is a final,
  owner-approved product rather than a side effect of initial research.
- The pocket review no longer advertises an older, unapproved full edition. Print CSS
  keeps route, contact, stay and comparison cards whole across PDF page boundaries.
  The renderer's direct entry point uses the same approval gate as the CLI.
- Dependency cards accept only credential-free public HTTPS links and reject local,
  loopback, link-local and private-network targets.

## 0.7.12 — 2026-10-23: phased trip delivery

- Trip Desk now has explicit delivery phases: intake, route hypotheses, priced
  shortlist, selected-route research, validation, compact review and an optional
  full audit edition.
- `trip.py render <slug>` now produces the compact pocket review edition by
  default. The complete HTML audit edition requires the explicit
  `--edition full` step after review.
- Full HTML, `PROVENANCE.md`, the evidence appendix, PDF and dashboard
  publication are no longer implied by intake, research or a saved workspace.
- A pocket page links to the complete edition only when that file exists;
  otherwise it says the audit edition is available on request, so phased
  delivery cannot create a broken link.
- The conductor explains and routes the phases but never runs trip research or
  generates artifacts. `personal-assistant` performs the trip work.

## 0.7.11 — 2026-10-23: carried field guide and 21-day range

- `trip.py render <slug> --edition pocket` writes a separate offline
  `trip-pocket.html`: route, stay decisions, programme and compact source
  markers without repeating the full city gallery, option tables, stay
  comparisons and evidence claims.
- The complete `trip.html` remains the audit edition. The pocket edition links
  back to it and keeps each activity's source id and read date beside the item.
- Pocket print rules let short transfer and rest days share pages instead of
  reserving a mostly blank sheet, and remove the full evidence appendix. The
  carried edition now scales with useful travel content rather than the size of
  the research record.
- A 15–21 day route may explicitly declare up to eight overnight bases; the
  default remains six for shorter searches.
- Route-atlas ledger cards wrap longer themes and all researched day-trip names
  inside the card rather than clipping or hiding them.
- The timeline reports when the chosen planning total exceeds the intake budget
  instead of relying on the reader to compare two distant numbers.
- Trip Desk now documents a 14–21 day range and richer anime/culture-linked
  day-trip alternatives alongside the existing gentle-walk and low-incline
  gates.

## 0.7.10 — 2026-10-23: document the full alert budget

- The opportunity-alert contract now states both enforced limits: 24 lines and
  3,500 characters.
- A regression test proves that long direct links cannot push the footer or the
  no-booking line past the character ceiling.

## 0.7.9 — 2026-10-23: keep alternative cards together

- A printed chill or active alternative card stays on one page instead of
  splitting its heading and choices across two sheets.
- The two compact alternative cards print side by side, so a day with both
  variants no longer needs a mostly empty continuation sheet.
- The compact alternative summary hides the slot-alternative block that already
  appears in the recommended programme, so both variants fit where space allows.

## 0.7.8 — 2026-10-23: alternatives use the remaining printed space

- Chill and active alternatives now follow the recommended programme when they
  fit, instead of always starting a new page with mostly empty space.
- Individual alternative cards still avoid being split across pages.

## 0.7.7 — 2026-10-23: dense days stay on one printed sheet

- Printed day cards now use a compact A4 rhythm for their heading, safety line,
  travel brief, period blocks and slot alternatives. Dense four-stop days no
  longer spill one evening item onto a mostly empty continuation page.
- The city activity and source index now follows the last city card directly
  instead of forcing a new sheet, removing the near-empty Nara-card page.
- The compacting applies only to day cards in print. Screen typography, the
  plans, stays, maps and evidence tables keep their existing sizes.
- The activity catalogue no longer forces a page break when the preceding city
  card leaves usable print space.
- Long activity-index cards can continue in the remaining space while each
  activity item stays intact, so a short city card cannot leave a mostly blank
  page.

## 0.7.6 — 2026-10-23: bounded prose everywhere

- Long narrative text can no longer bypass the readable-block limit just because
  it lacks a full stop, colon or semicolon; it falls back to word-boundary
  splitting without losing or changing words.
- Evidence claims are split into readable paragraphs, and evidence/provider
  tables become labelled cards on phones instead of wide horizontally scrolling
  tables. The print appendix keeps complete claims in stable columns.
- Opportunity-alert price drops print one clean signed percentage instead of a
  doubled sign such as `−-36.7%`.
- Alert messages now enforce their documented 24-line and 3,500-character bounds
  while keeping whole option blocks, the direct action link, check time and the
  “No booking was made.” footer.
- Chat guidance now asks for short labelled lines, one fact per line, rather than
  long paragraph dumps.

## 0.7.5 — 2026-10-23: readable compact booking facts

- Print-only booking facts now keep a space between each label and value, so
  compact lines read `Route Rail...` and `Language Japanese...` instead of
  joining the words together.

## 0.7.4 — 2026-10-23: print sections stay with their content

- Plan cards now start cleanly without a blank separator page, city cards keep
  their photographs and summaries intact, and source-only city placeholders no
  longer print as oversized empty blocks.
- The activity catalogue moves into a dedicated print index, while screen cards
  keep their expandable source sections. Images and stay comparisons paginate in
  readable groups instead of leaving a heading or caption alone.
- Timed programme continuations use compact booking facts, keep each stop together
  where possible, and place pace alternatives on a clean page. The 14-day Japan
  print edition fell from 143 pages with blank and orphaned pages to under 90
  pages without a blank page.

## 0.7.3 — 2026-10-23: dated route ledgers

- The selected route atlas and city ledger now derive each stay's date window from
  the recorded inbound arrival date plus its stated nights. Explicit check-in and
  check-out dates still take precedence, and a stop without a supported start keeps
  the honest “dates not recorded” label.
- The derived windows appear consistently in both the SVG city ledger and the
  reader's city-by-city route cards, so a complete itinerary no longer shows a
  missing-date placeholder beside known dates.
- Structured days can now carry complete timed whole-day swaps, with the same
  source, effort, local-experience and low-incline gates as the recommended day.
- The route summary reports researched day-trip leads instead of counting
  ambiguous transfer flags, and slot alternatives no longer leave a stray nested
  list marker in the print edition.
- The Ego Lite preflight now fails closed on an unmanaged second `ego-browser`
  copy instead of merely warning, so a newer app-written copy cannot silently
  bypass Personal Crew's guarded router. Symlinks back to the managed router stay
  accepted.

## 0.7.2 — 2026-10-23: accurate transfers, clean print and reader parity

- The selected route's transfer cards now derive duration from timezone-aware
  departure and arrival timestamps when no explicit `minutes` field is present.
  This removes the misleading `? min` shown for flight and rail legs in the print
  edition while keeping “duration not recorded” for genuinely incomplete legs.
- Long multi-stop route graphics keep city callouts and numbered pins while transfer
  timings move entirely to the adjacent leg table, avoiding overlap on the map.
- Provider and citation tables use stable print columns and rows stay together across
  pages; source summaries replace raw scraped listing cards.
- The dashboard reader now carries the full daily programme with times, durations,
  effort, local experiences, slot alternatives and every accommodation comparison.

## 0.7.1 — 2026-10-23: readable route decisions and truthful evidence history

- **The first screen now states the trip shape.** Days, bases, places in play and the
  recommended total appear before the long brief.
- **Alternative cards use readable route lines.** The detailed atlas appears once for
  the selected route instead of being shrunk three times into narrow columns.
- **The atlas labels cities and keeps context.** Collision-aware labels, a compass,
  city pins, a route ledger and a city-by-city card grid now show date windows,
  themes and day trips together.
- **Low-incline limits cover every variant.** The ascent and gradient gates now apply
  to chill, balanced and active days, plus any alternative with its own effort data.
- **Research-lane citations count.** Coverage-matrix and city-card evidence is no
  longer falsely reported as uncited; destination-profile URLs also resolve to their
  matching evidence records.
- **Historical reads are explicit.** Earlier 8-day-route prices and blocked reads can
  remain in the audit appendix without being presented as current or creating false
  freshness warnings. Current evidence is counted separately.
- **Blank day-card form noise is gone.** Exact booking references appear only when a
  real booking exists; emergency numbers get their own readable line.

## 0.7.0 — 2026-10-23: executable 14-day programmes and richer route visibility

- **Structured day programmes.** `schedule_schema: 2` adds a day title, summary and
  type; morning, midday, afternoon, evening and night periods; exact starts and
  durations; local experiences; slot alternatives; and an effort object for walks,
  hikes and shrines.
- **Low-incline limits are gates.** `max_ascent_m` and `max_gradient_percent` in the
  brief are enforced across the programme. A steep walk cannot pass by wording it
  as “optional” unless it is genuinely outside the default schedule.
- **The holiday programme is visible before the cards.** A day jump table shows the
  whole morning-to-night shape, then each day renders a readable timeline plus
  explicit chill and active alternatives.
- **The route diagram is now an atlas.** It preserves geographic direction when
  coordinates exist, shows entry/exit, transfer mode and time, each stay's nights
  and date window, and a detailed city ledger with day trips. Dense nearby stops
  stay readable through numbered pins and the ledger rather than overlapping text.
- **Print columns stay readable.** Provider and evidence tables use stable column
  widths; evidence rows avoid page splits; and short card summaries replace raw
  scraped listing text in the citation appendix.
- **Longer trips can be deep rather than rushed.** Guidance now covers 10-day-plus
  itineraries, day trips, local experiences, night options and lower-effort choices
  without forcing a hotel change every second day.
- **Lodging can require known cancellation.** `require_free_cancellation` removes a
  cheaper card whose cancellation was never read. Incomplete totals and unverified
  cancellation can no longer masquerade as the safest choice.
- **Google is browser-first in practice.** The current Ego Lite 2.1 vendor bootstrap
  was imported while preserving the local router, site packs, LinkedIn desk and
  posting controls. Normal Gmail and Workspace work uses the signed-in browser
  session; a stale OAuth refresh token is a fallback limitation, not a prerequisite.
- **The Japan acceptance plan is now 14 days, 13 nights and five cities.** Three
  different routes compare Tokyo 3–5 nights, Kyoto 3–5, Osaka 3 and optional
  Kanazawa/Hiroshima nights. The selected route has morning-to-night programmes,
  local food and neighbourhood blocks, Nara and Osaka day trips, Miyajima, and a
  protected Hiroshima-to-KIX transfer.
- **Fresh evidence and resolved blocks.** Flight and stay cards were re-read on the
  exact 2027 date windows; the Kanazawa Airbnb URL now resolves to Ishikawa; the
  current Spanish MAEC advisory is readable and states no specific Japan travel
  restrictions; SmartEX's published fare baseline replaces a blind estimate, while
  train-specific availability remains explicitly unheld.

## 0.6.2 — 2026-10-22: structured, readable trip narrative

- **Long rationale paragraphs become numbered decision cards.** Each reason keeps its full sentence, evidence links and read date, but the sources sit in a separate footer instead of interrupting the prose.
- **Long prose is bounded everywhere it appears.** Research notes, plan summaries, coverage reasons and gaps, stay decisions, ruled-out choices and unknown-spend caveats split at sentence or safe clause boundaries. Abbreviations such as “e.g.” and “U.S.” are not mistaken for sentence ends.
- **Research coverage has a bounded research log.** Long scan notes become a scan-first finding list; the duplicated lodging summary in the Japan workspace was removed.
- **Day-card booking details use named facts.** Route, language and no-show terms appear as separate labelled lines, followed by source links.
- **The dashboard artifact carries the complete comparison.** It now includes city hooks/pitches, known-for cues, activity links, image sources, stay totals, fee completeness, cancellation terms, booking/terms links and evidence ids.
- **Accommodation cards can link to their listing photo.** An optional `image` object carries a public listing link, alt text and credit; the page links out instead of hotlinking an unlicensed remote image.
- **Mobile and print remain scannable.** Rationale cards, research notes and booking facts wrap cleanly at phone width without page-level horizontal overflow. Print turns the dense options and stay tables into labelled cards, keeps the evidence table compact, and forces a light colour scheme.

## 0.6.1 — 2026-10-22: distinct-plan gate and phone-readable comparisons

- **All shortlisted routes must differ.** A three-plan comparison now refuses two
  copies, and the signature includes entry, exit, city order and nights.
- **Wide comparisons become cards on phones.** Options and accommodation rows keep
  their labelled fields, totals, terms and links without a cropped horizontal table.
- **Print evidence stays readable.** The source appendix keeps its status and trust
  values inside the page instead of clipping the final column.
- **Destination and brief coverage is explicit.** Portugal, Madeira and a
  Portugal-Spain route use the same pipeline; intake now documents how destination,
  dates, budget, party, pace, stay preferences and deal-breakers change the plan.
- **The contracts match the implementation.** Lodging documents fee-complete
  filtering, and the artifact order plus full-route `stays.json` requirement are
  stated consistently with the gate and renderer.

## 0.6.0 — 2026-10-22: destination-agnostic city cards and per-city stays

- **The full-route contract now works for countries, cities, islands, regions and multi-country trips.** No engine or renderer branch depends on Japan; converted Portugal, Madeira and Portugal-Spain fixtures exercise the same model end to end.
- **Every route stop gets a city card.** The card carries a concrete hook, a plan-specific pitch, best-for statement, at least three known-for cues, at least two evidence-linked activities, and either a licensed embedded photo or a credited public image-source link.
- **Accommodation comparison is now per city.** `stays.json` version 2 supports multiple city/date blocks. Hotel, hostel dorm/private room, private room in a home, apartment/Airbnb, aparthotel, guesthouse, B&B, homestay and camping stay on one comparable total-for-this-stay footing.
- **Links and terms travel with the price.** Candidates can carry provider, room type, beds, distance, included items, rating, booking/search URL and cancellation-terms URL. A generic platform homepage is no longer treated as the only accommodation link.
- **The artifact adds “Cities in play” and “Places to stay, by city”.** Each city shows its visual identity, reason to go, activity disclosure and best-fitting stay; each city stay table carries every compared type, total, features, cancellation reality and usable links.
- **Tweakability is explicit.** Destination, dates, budget, party, pace, stay preferences and deal-breakers are inputs to the same agnostic pipeline; changing them re-runs comparison and ranking rather than editing a destination-specific plan.

## 0.5.0 — 2026-10-22: opportunity alerts and three-plan trip comparison

- **New `opportunity-alerts` skill.** A watch can follow a public ticket, event,
  travel or deal page and fire only on a real transition: an option appears or
  disappears, a price moves past a percentage or amount threshold, a price first
  reaches a target, or a scheduled checkpoint becomes due. Routine checks are
  silent.
- **One clean formatter for every use case.** Travel, ticket, event, deal and
  custom alerts share one plain-text contract: outcome first, one context line,
  compact changed-option blocks, the direct HTTPS action link, check time, and a
  truthful no-booking line. Mixed updates coalesce into one message capped at six
  option blocks and 24 lines.
- **Owner iMessage first, with two honest fallbacks.** A new zero-model host
  runner calls `ctx.notify(..., session="imessage")`; when that native transport
  is disconnected it uses the signed AppleScript Shortcuts bridge to the one
  configured owner handle, then the dashboard bell. State records which route
  actually carried the message. A failed delivery remains pending; it is never
  mislabeled sent.
- **Transitions, not state spam.** State keeps last-good values, per-option
  failure streaks, one-shot checkpoints, a bounded alert ledger and a family
  cooldown. A blocked read cannot become "gone", "sold out", a price, or a
  converted currency. Failure notice waits two consecutive bad reads by default.
- **Safe page reads.** Only public HTTPS targets are accepted. Literal-IP and
  resolved private-network targets, explicit ports and credential-bearing URLs
  are refused. HTTP reads are byte-capped and redirect-guarded; the optional Ego
  Lite lane runs no watch-supplied JavaScript.
- **Agent wiring is real.** `personal-assistant` now loads the skill, holds
  `send_message` for one-off iMessage delivery as well as `send_notification` for
  the dashboard centre, and the manifest declares both. The generic cron scans
  `data/alerts/`, so adding another watch does not add another scheduler entry.
- Verification: 24 focused engine tests plus 4 wiring tests cover validation,
  transitions, price targets, currency refusal, failed delivery, recovery,
  checkpoints, installation, due scheduling and iMessage-to-dashboard fallback.
  Live installation and
  end-to-end gateway delivery are recorded separately in the session evidence.
- **Trip Desk now drafts three complete plans by default for a country, region or
  full holiday.** Each plan carries its own route, cities and nights, researched
  highlights, transport/lodging/activity providers, best-for statement and
  tradeoffs. The two-plan format remains backward compatible.
- **A visual decision board joins the cited itinerary.** The self-contained HTML
  shows responsive plan cards with route diagrams, totals, highlights and
  provider disclosures, marks the selected plan, then expands the chosen route into
  the full day-by-day plan. Mobile and print layouts remain supported.
- **Ten research lanes make “scan everything” testable and honest.** Getting
  there, intercity transport, lodging, activities, events, food, local transport,
  entry/money, safety/health/access and availability/booking are checked, blocked
  or not applicable. A missing lane fails the gate; every checked lane cites
  evidence, and every blocked lane states its gap.
- **The design does not claim omniscience.** Discovery lists remain leads rather
  than facts. The artifact says what was searched, what was blocked and what still
  needs a call or a fresh read; it never claims every activity, event or provider
  in a country was found.
- **Regression cover:** eleven focused comparison tests plus the 71-file Personal
  Crew acceptance scope cover full-route validation, route differentiation,
  visual cards, coverage gaps, script-free offline output and legacy compatibility.

## 0.4.0 — 2026-10-15: Trip Desk — trip planning for any country, with a citation spine

- **New skill `trip-planner` (Trip Desk).** Intake → a destination profile with a coverage gate → a route skeleton (nights per stop, travel days absorbed, open jaw) → a priced shortlist of 2–4 alternatives → day shapes with chill, balanced and active variants plus a weather swap → a budget whose every line is sourced or explicitly an estimate → a self-contained artifact, a PDF and a citation appendix. It works for any city, region or country: every country fact is runtime data with a source and a read date, and a missing category fails the check rather than disappearing.
- **It prepares, and it never books.** Reservations and tickets are prepared to the final step with route, language, deposit and no-show terms surfaced before the user agrees to anything; the click is the user's and payment details are never handled by an agent. No CAPTCHA solving, no stealth, no proxy rotation: a bot check or a login wall hands the page over.
- **Every claim carries a source and a date.** `sources.jsonl` is the citation spine (`fetched` / `owner-read` / `official-doc`; trust `classified` / `heuristic-only`); a price needs a currency and an `as_of`; a blocked read can never carry a price; owner-read is never rendered as fetched. `trip.py check` refuses a plan with an uncited item, an undated price, a day without variants or a weather alternate, a leg without a time-zone offset and an arrival date, a budget line with no provenance or estimate basis, or a budget with no unknown-spend line.
- **Untrusted pages cannot instruct the plan.** Every page becomes one quarantine card through the existing content guard, heuristic pre-flags and tool-less classifier (SI-1/SI-2), cached by content hash and classified only for finalists; raw page text is never written and only allow-listed fields (`name`, `address`, `price`, `currency`, `hours`, `url`, `note`) leave a page. A flagged page contributes nothing at all — including the fields extracted from it. Two distinctions were forced by real pages: a flag *is not* the same as a blocker (urgency wording, invisible text, a long base64 blob and an obfuscated URL are reported, and the page is still read), and the detectors run on the raw text as well as the guard's field pass, because a script-block carrying a fake `tool_calls` payload used to be invisible. Eleven payload classes injected into a real travel page now block 11/11; the same detectors over a 12–15 page corpus of live travel sources withhold none of them.
- **The run is a window, and a broken file is named.** `init` stamps `created_at` and `run_started_at`; `clock` measures the second, `--new-run` starts a fresh window and keeps the previous record as `PARTIAL-<date>.md`, and `check` warns when a partial record is in the workspace. `init --force` moves everything the previous trip held into `superseded-<stamp>/` instead of overwriting three files and leaving the rest. An unreadable, corrupt or wrong-typed workspace file is named ("profile.json is present but not readable as a destination profile") rather than reported as missing, and a shape that cannot be used is refused at the door before anything is written.
- **The page admits what it did not read.** Three degradation labels, which the router says may never be silent: `heuristic-only` and `partial` are derived from the files that prove them, and `browser-unavailable` is declared by the agent that knows the host (`render --degradation browser-unavailable`), because whether Ego Lite is installed and connected is not readable out of the workspace. `render.json` carries the gate's verdict (`check_ok`, `check_errors`), `pages_driven` and the labels, and the page opens with the gate's own problem list when the plan does not pass. Money carries its currency and its date in every cell — including the leg rows and the Where-to-sleep table — and a venue's verified `hours` reach the day card.
- **New engine** in `skills/trip-planner/scripts/`: `trip.py` with nineteen commands — `init`, `profile`, `skeleton`, `check`, `status`, `sources`, `compare`, `passmath`, `stay`, `rules`, `pricecards`, `advance`, `clock`, `render`, `fetch`, `media`, `retention`, `export`, `record` — over fifteen `tripdesk` modules, plus renderers for an inline schematic route diagram (no third-party tiles) and one self-contained page with offline day cards. Pass-versus-point-to-point arithmetic refuses undated or unattributed prices and mixed currencies; rules that change on a date resolve against the traveller's dates, and an uncovered date is reported as a gap, never a fallback. `stay` puts ten kinds of stay on one footing — a dorm bed priced per person per night against an apartment priced per stay — after every candidate states its basis, and its verdict is the cheapest that satisfies the stated preferences plus what the cheaper option gives up; it writes that ranking to `stays.json`, which the artifact renders as a **Where to sleep** table and the provenance note repeats, so the comparison travels with the plan; `pricecards` writes the searches the plan could not read itself, and never writes a price into one; `fetch` records the keyless worldwide facts a plan must not guess (public holidays, climate normals, fx, guide context, POIs); `media` admits an image only with a licence, a source page and a named attribution, inlined as a data URI so the artifact needs no network; `retention` reports only, and deletes nothing.
- **New shared SOP** `sops/venue-verification.md`: the five facts, the source ladder, the recording rule, the unverified label and the no-override rule — linked by `date-planner` and `trip-planner` rather than restated in either.
- **The notification entry the skill promised is now one the agent can actually post.** The row told the agent to finish with `send_notification({title, body, url})`, and no agent spec held that tool — the app's own specs set `includeMcpJson: false` and listed six read tools and `thinking`, so the sentence read as a promise while the runtime had nothing behind it, and nothing failed. `agents/personal-assistant.json` now carries `@kirocrew-core/send_notification`, the host-managed reference the gateway copies into the materialized agent config, the app's declared `mcpTools` names it, and the row says what the route behind it actually is (internal-secret-guarded, session-vetted) instead of calling it "MCP-only by design". `tests/test_trip_delivery_wiring.py` pins the promise and the grant together in both directions, so dropping either side fails rather than being discovered by a reader.
- **A test that had already expired is repaired.** `test_trip_artifact` asserted the page printed `read 2026-10-15` — the day the test was written — while its own fixture stamps records with the day it runs (`tripfix.TODAY`). The assertion therefore passed until the next UTC midnight and failed after it, which is how the installed-app acceptance run found it: the same suite was green from source at 23:35 UTC and red at 00:14 UTC with nothing changed in between. It now compares against the fixture's own date, so the test cannot expire.
- **Four new site packs** in the vendor-managed ego-browser skill, each verified against the live page on 2026-10-15: **Google Flights** (including the traveller dialog that is *not* in the accessibility snapshot — the recipe clicks by accessible name and presses `Done`, verified by the page reading back `2 passengers` and the fares doubling), **Skyscanner** (travellers and dates *are* URL state; the rows matched are largely sponsored placements), **Booking.com** (the verified card price testids, the sponsored-card disclosure, and a property-type filter whose two ids were verified live — anything else is refused rather than guessed, because a filter a site ignores silently returns the unfiltered search) and **Airbnb** (a card states a *total* for the stay while the cleaning and service fees appear later in the flow, so a card total is not the full cost). Each pack records the site's own terms line and a stop-and-hand-over rule; the `sj` pack now records that its terms were not verified rather than implying otherwise.
- Tests: twenty-one new test files plus the `tripfix` fixture — twenty of the files for the skill, and the SOP-link test that keeps the shared contract linked from both planners — with the ego-browser gates updated for 139 table actions at 0 lint findings. The app suite runs **70/70 from source** — `tests/test_*.py` plus `skills/briefing/tests/`, with the two panel files under the gateway's own interpreter. Two acceptance runs against live pages: a Lisbon–Porto plan (Google Flights fares at two adults, Booking rates in both cities, a real blocked read — a keyless fetch of Booking.com answered with a challenge page — and a recorded disagreement, Skyscanner's 87 EUR whose basis the page never states) and a Japan plan built through the CLI alone (thirteen sourced profile categories, four unknowns, Barcelona→Tokyo 2,648 EUR over 30 hours with a 15-hour layover, and a two-city option dearer than the one-city option that was still chosen, with the reason). Both passed `check`, both shipped a self-contained page and a PDF (12 and 14 pages), and both were published to the local library. Outside the repo, the watch (39 tests), the PDF builder (14) and the library publish (13) are green too.
- Known limits, stated rather than hidden: this is source-only until the app is reinstalled and the gateway restarted; the watch reads a client-rendered page through the browser lane and reports `blocked` when a site challenges the read rather than working around it; and no `owner-read` line exists until the user reads a price themselves, which is what the price cards are for.

## 0.3.4 — 2026-10-14: YouTube is read again — through the Data API

- The YouTube source works again. YouTube's public Atom feed (`feeds/videos.xml`) has answered 404 to every channel since 2026-10-13, so `fetchers/youtube.py` reads each channel's uploads through the **Data API** via the Keychain-backed `gapi` CLI; the Atom feed stays as the fallback, and the item shape is unchanged so the pipeline, source health and the artifact renderer cannot tell the two routes apart. (The daily brief PDF in `personal-crew-ops/brief-pdf/` was already rebuilt on this route on 2026-10-13.)
- Caption fetches are bounded, paced and 429-aware: a run pulls captions for the newest `transcript_limit` video(s) per channel (`interests.yaml` → 1; the artifact renderer's `--transcript-limit` default → 2), pauses 15 s between fetches, gives a rate-limited (HTTP 429) fetch one paced 60 s retry, and stops attempting captions for the rest of the run once a second 429 lands — the limiter is per-host and rolling, so next run starts clear. The host-side pipeline in `personal-crew-ops/brief-pdf/` already used the retry pattern.
- The artifact footer and description, the fetchers docstring and `youtube_scan.py` now say what the brief actually does (Data API first, channel feed as fallback). arXiv's live fetch gets a 45 s timeout and names both causes when the RSS fallback fails too.

## 0.3.3 — 2026-10-12: local curation wakes up; the morning gets an ops kit

- The briefing curator now actually runs: the empty-ORCH_MODEL gap is filled by a launcher outside the app tree (`personal-crew-ops/run-brief.sh`); "why it matters" lines come from the live local LM Studio model instead of deterministic fallbacks.
- `voice-brief`: the gatherer script shipped into the skill (was missing; the skill stopped with "unavailable").
- Operations kit `personal-crew-ops/`: launcher, one-command health check, runbook; scheduled briefs (07:30 Apple / 08:00 news / 08:15 assemble).
- Cron retries now clear the osascript a timed-out bridge attempt leaks (reminders-wedge hygiene).
- Feed repairs, verified in a live production run: the RSS fetcher follows redirects (The Guardian/Business 302s to /uk/business/rss) and takes an optional per-feed `user_agent` — the project sends `personal-crew-briefing/1.0` (Mozilla Hacks 403s the library default UA) while CISA, which 403s custom bot-style UAs, pins `python-httpx`. The Guardian Business URL was also corrected in `interests.yaml`, the file the live fetch path reads (a `source-registry.yaml`-only edit never reaches it).
- `ego-browser`: the preflight accepted its connection marker only on stdout, while Ego Lite 0.5.1.13 relays the node console output on stderr — a working browser bridge read as "not connected, finish onboarding". It now accepts the marker on either stream (verified live: preflight ready/exit 0, plus a Gmail read through the site pack).

## 0.3.2 — 2026-10-05: the radar needs its Codex pin; the LinkedIn store is as strict as its docs

- The research radar's launcher (`crons/protocol-research-breakthrough-radar/bin/run-scan.sh`) exits 78 when `PROTOCOL_CODEX_EXECUTABLE_SHA256` is unset or empty, before it hashes anything. It used to pin whichever `codex` it found first. Set the pin to the `sha256` that `bin/codex-machine-profile.sh` prints, after reviewing it. The radar is still source only and registered nowhere.
- LinkedIn (`vendor-skills/ego-browser/tools/linkedin/state.py`): `add-correction --remedy delete` refuses without `--approved` at every severity, `harmful` included, and records `approved` / `approved_by`. `rotation-check` fails when none of the last 3 posts is #7 or #8 (it was the last 4). `saturation-check` blocks a hook pattern used in the last 5 posts (was 4) and warns at 2 of the last 5 (was 3). `config_default` is a hook pattern id (post-anatomy.md H4).
- The LinkedIn docs agree with each other and with the tool: `engagement.md` asks for the delete approval first; severity `number` takes `thread_reply` everywhere; every slug rule and example is dated (`YYYY-MM-DD-<kebab-subject>`, 61 characters at most). Tests: `tests/test_r24_picks.py`.

## 0.3.1 — 2026-10-04: news rows show the story's real age

- Each news story carries its source's publish date as `published_at` (UTC ISO, or null): RSS `pubDate` / `dc:date`, Atom `published` (else `updated`), YouTube `published`, arXiv `published`. The row's age chip shows it ("5 h ago", "2 d ago"; a future date shows "just now"), and "new this run" / "updated this run" stays only when the source gave no usable date. Brief files from 0.3.0 still load and dedupe the same.

## 0.3.0 — 2026-10-04: the brief artifact reads in about 15 seconds

- The news-brief artifact (`skills/briefing/scripts/render_brief_artifact.py`) opens with a one-line verdict ("2 items need attention · start with …", or "Nothing urgent · …") and a counts line: current updates, needs attention, new, updated, videos, leads, and Barcelona's temperature and rain window. A jump bar and the category filter follow.
- Tabs are gone. The sections come in a fixed order: Needs attention, News, Local, Economy, Weather, YouTube, Changes since previous, Leads. Each story is listed once, in the first section that claims it, and keeps its overall rank, so the top items come first.
- One row per item: title, source, age, a link, and "Why it matters" (or the evidence label when no model line was made). The summary, the evidence, the change state and, for an updated story, what it said before sit collapsed under the row. A YouTube row's age comes from its publish date; a news row shows "new this run" or "updated this run", because the brief payload carries no publish date.
- Research Studio look ("Pearl / Fieldwork" palette) in light and dark: Auto follows `prefers-color-scheme`, and a Theme button cycles Auto, Light and Dark and remembers the choice. Phone reader at 480 px and below.
- Still one self-contained file: inline CSS from `assets/brief-theme.css`, system fonts, no CDN, fonts or remote assets. The page reads without its script, which only adds the theme toggle, Expand all / Collapse all and the category filter. A link that is not http(s) is shown as "no link" instead of being clickable.
- No field was dropped: `skills/briefing/tests/test_brief_artifact_redesign.py` renders `assets/fixtures/sample-brief.json` through the 0.2.0 renderer (frozen in `tests/fixtures/legacy_render_brief_artifact_v12.py`) and the new one and checks that every field, input string and link the old page showed is on the new page. `tests/test_brief_artifact_panel.py` checks the panel's last-brief preview still reads that file.
- The data path, the publish guard (`news-brief` tag only) and the curation budget are unchanged.
