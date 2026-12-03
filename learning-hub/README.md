# Learning

See the [release history](CHANGELOG.md) for version details.

Where to read next: [docs/README.md](docs/README.md) indexes this app's own documentation — how
generation works, how it asks the tutor for teaching audio, the animation policy, the models, the
guides, the GUI and the install boundary — so a question can be answered by the right file instead of
by whichever one happens to be open.

The narration engine is Qwen3-TTS with its own speakers (Serena for English and German,
Serena / Ryan for the two-voice podcast); the OS voice remains the shipped fallback, and Kokoro,
Chatterbox, Higgs and VoxCPM2 stay installed and switchable.

The bundled Learning Protocol connects 13 course workspaces across mathematics, statistics,
programming, databases, AI, computing, languages, communication and interdisciplinary studies.
Each course includes a study guide and practice materials. Media support depends on the installed course worker.

**Runs executable code: trust this app alone.** It ships a backend process and in-gateway Python route hooks, which KiroCrew refuses to run for a third-party app until you trust it: add `learning-hub` to `agent.apps_trusted` (and to `agent.apps_trusted_local` when installed from a local directory). Do not set `agent.apps_allow_third_party=true`, which admits every third-party app's code (KiroCrew App Kit publishing guide, section 9).

## Architecture

Learning Protocol owns curriculum and immutable StateStore snapshots. KiroCrew
owns native conversations, private member memory, model execution and approvals.
This existing app owns navigation, validated reusable artifact rendering and a
narrow authenticated adapter. There is no copied curriculum engine, global graph
search, shell or general file tool exposed to a course tutor.

Each course has sessions, source roles, attempts, assistance, confidence,
learner-confirmed evidence, reviews and an exact next action. Confirmation does
not automatically award mastery. Starting history is learner-reported, never a
fabricated assessment. Degree inventory is planning data; current official
assessment requirements remain to be checked. Missing source roles stay visible.
The original six-course catalog is preserved; a validated canonical merger adds
the two families. See [new family admission](docs/FAMILY_ADMISSION.md).

### Optional Antigravity Tutor

When the gateway defaults to Antigravity or another backend outside course isolation,
course conversations use the configured Claude Code member backend for their native
session. The gateway's default still applies outside Learning Hub. The course Tutor
picker can then select a separately approved Antigravity model for text turns.

The owner can add an `antigravity_tutor` object to the installed app’s
`data/config.json`. Set `home` to an absolute, private directory dedicated to the
Tutor’s Antigravity CLI login and `models` to the approved families
`gemini-4-hydrogen` and/or `gemini-4-neon`. The app uses `agy` on the gateway’s
PATH, or the owner can set `binary` to an absolute path. Sign in with the CLI from
that dedicated home and set its `.gemini/config/config.json` to
`{"plugins":{"swarm":{"enabled":false}}}`. Keep hooks, MCP servers, skills and
additional plugins out of that profile.

Choosing an Antigravity model sends the current text conversation and relevant
course excerpts to that account. The Tutor excludes earlier study and accepts
text turns only on this route. One turn runs at a time with a deadline, a pinned
model/effort slug, strict tool permissions and AI credit top-ups disabled. The
current choices are Low, Medium, High and XHigh, with Medium as the default. With
local Tutor models enabled, a requested explorer missing from an Antigravity reply
can be formatted by the local Inkling model. The explanation stays in the original
reply, and the conversation's native host model stays available in the picker. See
[Antigravity CLI headless mode](https://antigravity.google/docs/cli/headless/) and
[CLI settings](https://antigravity.google/docs/settings?tab=cli).

## What the app offers (R13, 2026-10-02)

- **GUI**: zero-build ES modules (`ui/index.mjs` adapter, `ui/app/**`), no build step.
  Tabs Home, Degree, Study, Tutor, Practice, Progress, Library, Content studio; Notes,
  Sources and Owner tools at the side. Focus mode keeps the active view and removes
  navigation chrome. On phones and narrow embedded panes a compact command row opens an
  off-canvas drawer containing every learning mode; dialogs become bounded sheets and
  peer sections use responsive grids. See [GUI](docs/GUI.md).
- **Degree position and learning rate**: private transcript truth, completed versus
  remaining credits, observed versus required pace, timer-confirmed study by day, week,
  30 days and year, scheduled-versus-no-plan graduation scenarios, handbook-backed
  module order, prerequisite availability, recognized equivalents, streak, daily
  minimum and an exact next module. See
  [degree progress](docs/DEGREE_PROGRESS.md).
- **B2 planning checkpoint for the German A1–C1 course**: a compact Home card below the degree position
  shows the roadmap's 450-600-hour planning range, timer-recorded German time, the
  rolling 30-day rate, a current-rate ETA only when that rate is observed, and a
  daily-goal ETA. It counts the published 25-unit/48-section guide without treating
  hours or guide completion as proof of a CEFR level. See
  [degree progress](docs/DEGREE_PROGRESS.md#german-a1-to-b2-planning-pace).
- **Study guides**: `aion course build <slug>` writes one offline, coverage-gated
  `Study_Guide.html`; DOCX is the `--format docx` export. Published guides
  (`data/guides/<course>/`) feed the Study view. See [study guides](docs/STUDY_GUIDES.md).
  The guides are for personal study only and are not to be published publicly: some restate CC BY-NC-ND
  sources (Luis's decision, 2026-10-05).
- **Practice and weak spots**: quizzes and flashcards per section, unit or course, built
  from the guide or saved by a tutor; an engine (`backend/tutor_engine.py`) ranks weak
  topics from attempts and quiz answers and proposes practice. It writes only
  `data/tutor/` and never the Learning Protocol state or a mastery claim.
- **Tutor workspace and Guided Study Loops**: Guided Study opens inline inside Tutor chat,
  with the transcript and composer still available. It is a server-persisted Warm Up →
  Reading → Deep Dive → Quiz → Summary journey, with one-question-at-a-time tutor
  dialogue, visible checked warm-up feedback and a summary derived only from recorded evidence.
- **Course Tutor conversations**: Start a chat on a lesson with optional earlier study from that
  course. Course history shows the study location, conversation titles and brief message previews.
  Normal answers directly, Debate tests a claim, Coach offers help one step at a time, and Apply
  gives a realistic practice task. Paste or attach a PNG, JPEG or WebP image and preview it before
  sending. Inkling and Occamy receive pixels directly. Hosted image turns require an active chat that
  has announced image support. In other chats, review and edit the local transcription before sending.
  Tutor text and code attachments are also supported. To use a model running on the gateway Mac,
  enable `local_tutor_models` in Learning Hub's `data/config.json`, then select **Model** in the
  conversation. The picker discovers the local server on port 8095 and identifies document OCR.
  The same picker is available in KiroCrew on a phone. Open **Apps → Learning Hub → Tutor**.
- **Practice worksheet**: Open a Python or SQL example from a tutor reply, edit and run it locally,
  then draft a follow-up with your result. Statistics and Math provide starters with the standard
  library and SymPy. NumPy and pandas are bundled. Each run uses a fresh isolated browser worker.
  The worksheet uses the tutor's code highlighting and shows elapsed time while a run is active.
- **Six assessment formats**: single choice, multiple select, matching, ordering, numeric
  and rubric-checked open response, all graded by the server with explicit partial-credit
  policies. The course tutor can generate a mixed six-format set from approved sources;
  Guided Study links completion to the review events the server actually recorded.
- **Mock exam recovery and clear entry points**: Home starts Guided Study or the mock
  exam directly. A running timed paper autosaves answers and flags, reopens from
  Practice after reload, and keeps the server deadline.
- **Content generation**: tutor-written scripts become narration, a two-voice podcast,
  an image (local Qwen-Image via Pruna) or narrated slides, all local and all candidates
  until reviewed. See [content generation](docs/CONTENT_GENERATION.md).
- **Library file import**: Add content opens a file picker, links the selected file to the
  whole course, a unit or a section, then lists it with open, download and in-app media
  controls. KiroCrew performs the authenticated upload; Learning Hub keeps a verified,
  app-owned copy and a recoverable trash.
- **Course Radio, on demand**: generated podcast episodes are grouped by course section;
  learners can change speed, download, and jump from transcript cue to audio. The
  `radio-feature` writing method keeps one central question and one concise takeaway.
- **Agents (15)**: `learning-hub-conductor` (explains the app and runs its setup; it
  also holds the two KiroCrew folder tools `@kirocrew-dashboard/chat_folder_tree` and
  `@kirocrew-dashboard/chat_folder_create`), `learning-hub-study-coach` (weak spots and
  proposals) and the 13 course tutors (`agents/<course>.json`). Tutors reach only their
  own course server; read-only knowledge-library search is an opt-in install setting,
  off by default ([tutor knowledge search](docs/TUTOR_KNOWLEDGE_SEARCH.md)).
- **Skills (5)**, all declared in `app.json`: `skills/course-tutor`,
  `skills/learning-protocol`, `skills/study-pack`, `skills/course-factory` and
  `setup/session-folders`.
- **Session folders (30)**. `setup/session-folders.json` declares the grouped KiroCrew
  sidebar tree. Use the tutor folder returned by `list_courses` to find a course chat.
  The German A1 to C1 course keeps its installed `Courses/German/Tutor chats` location.

## Bundled Learning Protocol

The app is self-contained. Its source tree carries the whole Learning Protocol
and the four learning skills below; `app.json` declares them together with
`setup/session-folders` (five skills), so an install registers them:

- `learning-protocol/` — the canonical runtime (curricula, StateStore, tutor
  handoff, course compiler, its own `tests/` and `scripts/check_build.py`).
  Moved here from the `agents` repository on 2026-09-30; lessons, curricula and
  rules are unchanged, only paths and wiring.
- `skills/learning-protocol` — the `$learning-protocol` router; its
  `learning-protocol/...` paths are relative to this app root.
- `skills/study-pack` — the portable arbitrary-folder document adapter; the
  protocol's `tools/sync_portable_visuals.py` keeps its shared renderer in step.
- `skills/course-tutor` — the per-course tutor skill (unchanged).
- `skills/course-factory` — how the conductor explains adding a course from new
  sources (`aion course factory`); see [add a course](docs/ADD_A_COURSE.md).

It bundles no third-party skill. The vendored copy of virgiliojr94/book-to-skill
was dropped in round 2 (2026-10-08): no app agent could run it and nothing used it.
It is an optional external tool now: install a reviewed upstream tag yourself and
run its extractor with `--install-missing no`; see
`learning-protocol/integration/book-to-skill/README.md`.

`prepare_install.py` leaves `learning-protocol/input/` (owner authoring inputs)
and the German morphology migration journal out of the install candidate; both
are source-checkout material the installed runtime never reads, and both exceed
the 8 MiB file bound. It also leaves out `learning-protocol/examples`,
`learning-protocol/docs/history` and `learning-protocol/docs/reports` (`EXCLUDED_PATHS`):
source-checkout material, never runtime. `output/` (learner state, media,
builds) is never packaged.

Learning Protocol checks run from this directory:

```bash
cd learning-protocol && uv sync --locked && uv run --locked python scripts/check_build.py
```

Optional shared-PDF intake needs Agent Core, which ships with the Personal Crew
app since 2026-10-01; set
`LEARNING_PROTOCOL_AGENT_CORE=<kirocrew_apps>/personal-crew/lib/agent-core` (or the
installed `~/.kiro/crew/apps/personal-crew/lib/agent-core`) to enable it. The
default native extractor needs nothing extra.

## Source preparation and installation

First update kirocrew_apps, which holds the canonical contract since 2026-10-01,
to the reviewed source revision. Read
[shared-mode rollout](../docs/TEAM_MODE_ROLLOUT.md) and prepare a Learning candidate
with `tools/prepare_team_modes.py` from the repository root. This adds the one
canonical collaboration contract to the course tutor definitions without
changing their tool grants. It does not install or create another Learning app.

Then use that candidate's `prepare_install.py` with an owner-selected destination
under its private `data/`, the actual installed app root and the existing ambient
MCP registry. This generates absolute launch paths and disables every unrelated
server for each tutor. It excludes private data and old `.team-candidates/` trees.
It does not launch models or modify global MCP configuration. Every generated
launch uses `python3` unless `--python <bare python name | absolute interpreter path>`
is given; the installed tutor admission check expects exactly the interpreter the
candidate's `app.json` declares. Never install the
portable source directly as a proven isolated tutor. Rebuild a fresh candidate
for each update; never overwrite an earlier candidate.

Use `configure.py --protocol-root <installed app>/learning-protocol
--state-root <private state directory> --learner-id <id>` with actual owner
values, not the literal placeholders. `state_root` must stay outside
macOS-protected user folders (Desktop, Documents and Downloads) and outside
`~/.kiro/crew/`: the gateway-spawned backend runs under KiroCrew's TCC identity,
and the host refuses managed app data as a tutor project resource. The supported
layout is the installed `learning-protocol/` runtime as `protocol_root` plus
`~/Library/Application Support/LearningHub/learner-state` as `state_root`. It refuses a protocol missing either
new course before initializing course records, verifies learner identity before
publishing its binding, and seeds starter artifacts idempotently. Configuration
and learner data remain private and outside replaceable app code. Existing source
administration methods register exact approved files, import reported starting
points and resolve review items after demonstrated improvement; course MCP grants
none of those owner operations.

The canonical `register_family_sources.py` previews by default; owner-selected
`--apply` initializes only the two new families and registers exact guide hashes
as authored-unverified. Review its plan and never guess the learner identity.
A multi-course setup is not a distributed transaction; interruption needs an
idempotent retry, not a fabricated success claim.

Install through KiroCrew's app lifecycle and configure the installed app before opening
a tutor. On Core 0.13 the tutor runs as the app's installed course template. An existing
named member keeps its model pin and private history. For a course without a legacy
member, admission checks the registered prompt and model against the installed course
template, then uses its concrete model or the owner's concrete host default. Every course
goes through the same tool and launch checks. A learner can choose a model for an
individual chat. Verify admission and a completed native turn on the installed release.

## Isolation boundary

The browser uses signed app-proxy endpoints for records and narrow native hook
endpoints for tutor resume/send. MCP binds one course at process startup. Callers
cannot select another course, register files, confirm their own assessments or
invoke arbitrary operations. Exact source allowlists use SHA pins and bounded
text extraction; PDF extraction requires the packaged pypdf dependency.

The R13 Tutor view replaced the old Sessions composer. Its model picker is back in the
new GUI — the tutor bar and the Content studio's Write dialog both switch the course
conversation's model from the host's own list. **Open in full chat** hands the same
app-owned slot to KiroCrew's native composer for attachments and dictation; the custom
tutor transcript remains the normal course-specific surface. The app does not mount the
dashboard's ChatEmbed.

Two learner-facing additions stay inside the app's own data: the study prefs now
carry a **weekly and a 30-day target** (the 30-day one measures the same rolling
window the "Last 30 days" figure reports), and the **Notes** view keeps the
learner's own notes per course and section. Notes are browser-local
(`localStorage`), previewed through the app's own escape-first renderer
(`POST /render` to the local backend), and never written into the course record or
sent to a tutor.
The study prefs also carry a **plan per topic**, used ONLY where the Learning
Protocol catalogue authors no `estimated_minutes`: each topic then reports
`estimate_minutes` + `estimate_source` (`catalog` | `plan`) + `invested_minutes`,
so the Learning route can show invested-vs-estimate without presenting a plan as
the course's own figure.

Native admission checks exact tool exposure, launch command/environment, disabled
ambient servers, private member ownership and supported backend/sandbox. It checks
again on every app-route send. Adding an unrelated server blocks tutoring until
review. This is not proof that every generic host chat endpoint runs the same
admission gate, nor an OS sandbox around every course file. Folder labels and
manifest declarations are not universal isolation guarantees. No provider secret,
global memory, new cloud call or schedule is introduced by this expansion.

## Reusable artifacts and publication

Data-only templates include fraction exploration, worked steps, concept maps,
retrieval practice and interactive visual stories. Content remains per-course;
render text, not arbitrary HTML or JavaScript. Validation proves structure, not
facts. Narration is user-triggered, uses only supported local voice/worker
paths, prefers a local female system voice, and never uses a remote voice;
missing capabilities stay unavailable. Watching media never awards mastery.

Native course working directories live beneath the configured Learning state root
in `tutor-workspaces/<course>`. Resume migrates only identified idle legacy app
sessions and preserves protected memory and transcript; it never adopts an
unrelated workspace. The install candidate uses the namespaced member identity
as its native agent name; the host may also prefix its filename.

In Share concept, the owner prepares a concept-only snapshot, reviews all content
and source references, then approves its exact hash. The existing host Knowledge
Library imports immutable educational items and relationships with a durable
receipt; retries do not duplicate items. Source references still need substantive
review. Private progress, struggles and chats are never automatically exported,
and tutors gain no shared graph retrieval or cross-course memory capability.

## Video and visual-story support

**The video model is chosen on the target machine at install.** This package names no video
model, provider or host: the owner sets up the Learning Protocol worker, and the model it uses,
on the machine Learning Hub is installed on. Until then the video actions report the worker as
unavailable.

Video explanations read only the selected course's owner-maintained
`output/media-explainers/catalog.json`. Candidate warnings precede manual loading;
players have controls and no autoplay. Existing authenticated same-origin media
routes retain registered-ID/path/SHA checks, reject symlinks and files above
25 MiB, and return full MP4 responses. Range requests are ignored; no partial
content support is claimed. Missing or altered media fails closed.

Catalog v1 records use id, course_id, title, candidate/reviewed status, video
exactly `{id}/explanation.mp4`, sha256 and captions exactly
`{id}/audio/narration.srt`. Registration and pedagogical review are owner actions.
A matching hash establishes identity, not teaching accuracy. An optional bounded
`topic_id`/`section` string lets the UI group clips under the section they belong
to; the app never invents one. In the R13 GUI the clips appear in the Library, and
the owner's review and delete actions are in Owner tools. Delete is recoverable: it unregisters the clip and moves its
folder into a timestamped `.trash-<utc>` directory in the media root after
backing up `catalog.json`; the media bytes are never unlinked.

Visual stories contain finite shapes/text and learner-controlled steps, with
narration, diagram-in-words descriptions and a written fallback. They cannot
fetch resources or carry executable markup. Previous/next controls do not grade
or advance mastery. Existing Make narrated video / request_video calls only the
owner-configured Learning Protocol worker, using fixed create_job/job_status
entry points. Callers cannot choose a provider, command, voice or filesystem path.
Polling is bounded and never starts playback. Missing worker support is unavailable;
completed clips remain candidates requiring review. This source expansion does
not authorize cloud fallback, new generation services or fabricated media output.

## Host-package tests

`tests/test_gateway_routes.py` and `tests/test_publication.py` drive the real KiroCrew host
package (`kiro_crew`). Under an interpreter that lacks it, the 10 tests that need it are skipped
with "KiroCrew host package not importable"; any other import error still fails. Run them for
real, read-only, in KiroCrew's own bundled Python:

```
python tests/run_host_tests.py
```

On Windows it finds `%LOCALAPPDATA%\KiroCrewInternal\current\resources\backend-dist\kirocrew-backend\python.exe`;
elsewhere pass `--python` or set `LEARNING_HUB_HOST_PYTHON`. That Python has no pytest:
`--pytest-site <dir>` (or `LEARNING_HUB_PYTEST_SITE`) adds one, otherwise `unittest` runs the
files. The script refuses to run when `kiro_crew` cannot be imported; its docstring lists the rest.

## Verification and historical evidence

### UI safety candidate — 2026-09-25

The Sessions UI now remounts on a course/slot change, rejects stale and
out-of-order transcript reads, pauses Send after a failed read, and treats a
timed-out send as delivery-unknown. Retry stays locked until a new transcript
read completes and the learner explicitly checks it. Tutor-admission failures
show a saved-course action rather than suggesting that reloading the course
catalog will fix privacy admission. An unavailable video catalog is no longer
reported as an empty course. These are source/UI safety changes, not evidence
that the installed tutor can execute: the strict Core private-course admission
boundary below remains a separate prerequisite.

### Host compatibility readback — 2026-09-24

The source defines eight course identities, and an earlier UI readback showed
eight cards; neither is tutor admission. Against Core source
`cf90bf239425ffda9a2939fd54bfab927e0331c3`, the Protocol-backed full
`unittest discover -s tests -q` run executed 118 tests and ended with one
error: `test_new_slot_binds_private_memory_before_transcript_save` patches the
removed host helper `_bind_private_slot_memory`, which the app also imports.
Tutor preflight also imports
the absent `private_memory_execution_supported` and `_private_memory_layout`.
Current Core member-memory routing is not the same-host confidentiality
boundary that this app's private tutor admission expects. Do not substitute a
successful compatibility shim, source rebind, or folder label for that gate.

**Superseded 2026-09-28 — read the section below before acting on this paragraph.**
The host/admission contract was then implemented against the APIs Core 0.8.0
actually provides and verified live (admission returns 200 `ready`), so tutor
execution is not kept blocked; what remains owner-gated is each member's explicit
concrete-model pin and the private-member admission checks. The two newer families
also retain their separate authored-content admission gates.

On 2026-09-25, the packaged Core v0.8.0 tutor route reached an incompatible
`_bind_private_slot_memory` call and returned HTTP 500 after the learner session
had started. The app now checks that host call signature immediately after
admission and returns HTTP 409 before learner or native session mutation when it
is incompatible. This is a failure response, not tutor admission; the host still
needs a reviewed owner-authorized, race-safe private-session creation contract
and the strict OS privacy gate before a tutor can run.

Run existing `python -m unittest discover -s tests -v` with KiroCrew installed;
real adapter integration uses the bundled `learning-protocol/` by default
(`LEARNING_PROTOCOL_TEST_ROOT` overrides it) and needs POSIX file locks. Also run `python -m pytest -q tests/test_family_wiring.py
 tests/test_eight_course_preparation.py` as one command for this expansion.
The new tests use isolated synthetic host/installation fixtures, not live tutors.

For UI changes, run `python -m pytest tests/ui -q -p no:cacheprovider` and
`node --check` on each changed `.mjs`; there is no build. The host supplies React and
@kirocrew/app-sdk to `ui/index.mjs` only. `ui.entry` is `index.mjs`, relative to
`ui/` (the React build and its `dist/` entry were retired by the R13 zero-build GUI).

Historical checkpoint: on 2026-09-14, six installed tutors completed read-only
resume_learning calls using their own servers; Mathematics resumed at
P0.5.division. That does not establish current runtime state, universal isolation,
full content certification or acceptance of the two new family tutors. Those
still require connected-host installation, private-member admission and live turns.

## Tutor admission adapted to Core 0.8.0 — 2026-09-28

Core 0.8.0 removed the memory-V2 isolation API this guard imported; the manifest therefore declares `minKiroCrewVersion` 0.8.0, since the repaired guard needs those APIs and a 0.7.0 host could install an app whose tutor admission cannot work. Upstream added
`member_memory_auth.private_memory_execution_supported`, `sandbox._private_memory_layout` and
`chat_runner._bind_private_slot_memory` in `9481302b5` and removed all three in `bc0d2b0cf`
("simplify member memory to one SQLite store"); no current Core (installed 0.8.0, fork HEAD,
`upstream/main`) defines them, so the preflight raised `ImportError` and every tutor open returned
HTTP 409 `blocked` (the reported "tutor could not be opened safely"). See the root-cause record in
`nibelung-vault/agents` memory; this is an upstream API removal, not a fork delta loss.

The guard now uses the APIs 0.8.0 actually provides:

- `isolation.execution_confined(cfg, backend)` reproduces the sandbox half of the removed predicate
  (`sandbox._clamp_sandbox_mode` != "off", no Kiro-internal delegation bypass on macOS,
  `sandbox.detect_backend` in {`namespace`, `sandbox-exec`}); it fails closed on any doubt.
- `gateway_routes._bind_private_slot` binds the tutor session with
  `member_memory_auth.bind_private_session_store` and keeps the retained "no transcript-restored
  grant" guard via `read_private_session_store` + `conversation_log.has_log`.
- `gateway_routes._require_private_binding_contract` verifies that real binder's signature.

Verified 2026-09-28 against installed Core 0.8.0: app `tests` 119 OK (4 skipped) + 69 pytest; live
`inspect_host("math-analysis")` and `_require_private_binding_contract()` pass; `POST
/api/apps/learning-hub/tutor/math-analysis/resume` returns 200 `ready`; the Sessions tab opens on
"session ready" and accepts a message. Member memory remains a Core-owned per-session private store;
the OS-confinement claim is now the host's real, currently-available sandbox rather than the removed
V2 private-memory layout. A live turn then returned a provider quota error ("The monthly usage limit
has been reached") from the configured model — an account/provider limit, not an app or isolation defect.

## Coaching Telemetry & Opt-In macOS Outreach (v0.26.26)

- Derived SQLite telemetry (`<app data>/tutor/metrics.sqlite3`, rebuilt atomically from canonical JSONL stores) tracks inline check attempts, Worksheet runs, study focus time, timed coaching steps, and outreach rate limits without creating shadow mastery authority.
- Optional Apple Reminders & single-handle iMessage study check-ins (`backend/apple_outreach.py`) default to OFF in `Tutor settings` (`<app data>/tutor/outreach-settings.json`), operate strictly on macOS via KiroCrew config + the signed Shortcuts bridge under single-use preview confirmation tokens or KPI-only daily digests, and fail closed cleanly on Linux/Windows.
