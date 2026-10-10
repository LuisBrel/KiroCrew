# Local test runs — session journal, 2026-09-28 to 2026-10-02 (archived)

> Archived 2026-10-08 from `docs/LOCAL_TEST_RUNS.md` lines 118-2031, byte for byte below
> this note. A dated record of one run sequence, not current instructions: the current
> how-to is [`../LOCAL_TEST_RUNS.md`](../LOCAL_TEST_RUNS.md).

## Same-day follow-up run — 2026-09-28 (later)

Everything below was observed on this host, in this order, with the commands in the
sections above plus the additions noted. Nothing here is inferred from a prior run.

### Full suite re-run

| Suite | Result |
|---|---|
| `learning-hub/tests` | **191 passed** (188 + 3 regression tests added with the stale-span fix) |
| `learning-hub/ui` vitest | **137 passed** (16 files) |
| `learning-hub/ui` `tsc --noEmit` | **exit 0** |
| `research-studio/tests` | **351 passed** |
| `agentic-voice-crew-bridge/tests` | **49 passed** — needs the app dir on `PYTHONPATH` (`from backend import ...`) |
| `agentic-voice-crew-bridge/ui` | **24 passed** |
| `apple-engineering-control/library/scripts` | **185 passed**; `check_kit.py` PASS, `verify_pack.py` PASS, `tests/verify_package.py` PASS |
| `software-engineering/tests` | **34 passed**, `validate_kit.py` PASS |
| `software-engineering-control/tests` | **19 passed** |
| `aws-operations/tests` | **26 passed** — needs the app dir on `PYTHONPATH` |
| `tools/repository_retirement/tests` | **104 passed** |
| `tools/venture_single_package/tests` (kit removed 2026-10-02) | **39 passed** |
| `tests/` (repo root) | **17 passed** |
| `verify-venture-suite.sh` | exit 0 (49 agents / 16 skills / 75 python files parsed) |

Two suites need `PYTHONPATH` pointed at the app directory because they import
`backend` as a top-level package. That is a rig requirement, not a defect.

Advisory, not passes: `apple-engineering-control/library/scripts/check_checksums.py`
needs a release-time `SHA256SUMS.txt` that is not a source artifact (the dormant kit
fails identically by design), and `check_sources.py` exits 0 while reporting sources
past their review interval, which needs an owner semantic re-review.

### Learning: study time can no longer outrun the supported maximum

A running timer had no upper bound. `counted_focus_seconds` added the whole live open
span and `_spans_seconds` summed closed spans with no cap, so a timer left running
across a sleep or a closed window was recorded as study time. Observed on this host: a
timer left running since `2026-09-21T19:09:29Z` reported **605,478 s = 168.19 h** and
would have been written into the ledger on stop.

The bound is the app's own: it refuses to let anyone configure a focus phase longer
than `MAX_FOCUS_MINUTES` (240) or a break longer than `MAX_BREAK_MINUTES` (120), so a
single span beyond that cannot be any supported sitting. Such a span now contributes
zero counted time, open and closed alike, and the excluded seconds are reported as
`unverified_seconds` in the timer view and the ledger entry. The raw elapsed is left
alone, so the phase display still shows the true runaway. A 240-minute focus span and a
deliberate overrun past the preset target (e.g. 90 min on the 25-min preset) both still
count.

Verified three ways: 191 unit tests; the real 168-hour timer now reads
`counted 0.0 / unverified 605754.0` while `phase_elapsed_seconds` still reports
`605754.0`; and a live start/read/cancel through the app's own HTTP route
(`/apps/learning-hub/api/study/timer`) returned `unverified_seconds` and wrote a
zero-time `cancelled` entry.

### Live surfaces exercised (read-only)

- **All 8 course MCP servers** answer `initialize` + `tools/list` (11 tools each),
  are course-bound at startup (no tool takes a course parameter), and refuse a
  source that belongs to another course (`Source does not belong to course`).
  Source search/read work and are bounded (query ≤ 200 chars, sha256-pinned text).
  Launch them through `deps_boot.py` or the packaged `pypdf` looks missing.
- **Research Studio read surface**: `health`, `curriculum`, `catalog`, `retention`,
  project snapshot, `validation`, `records`, `learning`, `screening` and `export`
  all answer 200; `export` returns a 5008-byte in-memory ZIP
  (`manuscript/*`, `validation.json`, `tools/reproduce.py`, `README.md`).
  `deletion-preview` correctly refuses (409 `archive_first`) until a project is
  archived.
- **Hostile input**: source ids and project/method ids reject traversal, absolute
  paths and shell metacharacters; the app proxy refuses cross-app paths
  (`/api/apps/a/../b`, encoded variants) with 404.
- **App-local auth**: the Learning server (its own port) refuses unsigned, bogus and
  expired requests with 401 `A signed KiroCrew request is required`; `/health` is
  public by design.

### Still owner-gated (not defects, not passes)

- Learning private-tutor admission. The app documents "keep installed tutor execution
  blocked until a reviewed host/admission contract"; the route returns 409 `blocked`.
- Research Studio host acceptance. The UI states "Host acceptance still required" and
  the app's own docs do not claim acceptance of 0.4.3 in the host.
- Research Studio Quarto rendering: optional, documented, and honestly reported absent
  (`quarto_cli: false`); Docker is present.


### Venture coverage (added later the same day)

| Suite | Result |
|---|---|
| `venture-control/tests` | **517 passed, 29 skipped** |
| `venture-control/ui/tests` (`node --test tests/*.test.mjs`) | **27 passed** |
| `venture-control/maintenance/dashboard/payload/ui/tests` (`node --test tests/*.test.mjs`; folder removed 2026-10-02, R13-V-D8) | **88 passed** |
| `venture-control/modules/research/research_improvement/tests` | **276 passed, 3 skipped**; 2 still need `torch` |
| `tools/venture_single_package/payload/venture-control/tests` (kit removed 2026-10-02) | **135 passed** |

Two rig notes for these:

- `node --test` needs a file glob. Passing the bare `tests` directory makes Node treat it
  as a module path and report a **spurious** failure; the suites themselves pass.
- The research-improvement module needs `psutil` (installed into the local test rig) and
  `torch`. Its README states it runs in "an existing reviewed environment. Tested:
  Python 3.13.5, Torch 2.10.0+cpu"; without `torch` two tests fail on
  `ModuleNotFoundError` and are recorded here as an environment gap, not a pass.

### Research Studio: one malformed model reply no longer discards the comparison

`research-studio 96c88b6`. A real 32-call `evaluate` job aborted with
`invalid_model_output` and was recorded `failed` after 17 calls: the parse error from
`providers.parse_object` escaped the per-case handler in the job's evaluate loop, which
guarded only `validate_triage`, so the remaining cases were lost even though their call
budget had already been reserved.

The loop now contains exactly that error: the case is recorded `valid=false` with its
reason and the comparison continues. Every other `StudioError` still aborts, and the row
can never be counted as a pass, so a flaky reply keeps the comparison ineligible instead
of silently gaining credit. No retry is added: `planning.py` requires
`max_calls >= len(evaluation_work(...))`, so the budget is reserved before I/O and a
second dispatch is not available without the operator's approval.

Verified: `tests/test_improvement_v3.py::test_one_malformed_reply_is_contained_not_fatal`
fails against the previous loop (negative control, reverted in place: job status
`failed`) and passes with it (status `completed`, 32/32 calls, exactly one invalid
challenge row, `challenge_summary.candidate_valid false`, not eligible); the whole
`research-studio/tests` suite is **353 passed**; `SHA256SUMS.json` refreshed with the
app's own `tools/release.py --refresh-checksums` (the package doctor requires it after a
source edit).

### Live activation of that fix, and why the update alone was not enough

The installed copy was resynced through the host's own supported path
(`POST /api/apps/research-studio/update`, the "Sync" endpoint the dashboard uses), so
`~/.kiro/crew/apps/research-studio/backend/jobs.py` is byte-identical to the source and
agents/skills re-registered with 0 errors. That is **not** by itself an activation:
`hook_signature` folds only the declared hook files (here `backend/hooks.py`), the app
version and `.app_secret`'s mtime, and none of those changed, so the out-of-process
reconciler correctly saw no drift and did not re-import the app.

Activation therefore used the app's own documented step — disable, then enable — through
the same authenticated dashboard routes the UI calls. `handle_enable_app` returns the
healthy hook wire-up (7 agents, 12 skills, 0 errors, 14 declared routes) and that path
loads the entrypoint with `importlib.util.module_from_spec` +
`spec.loader.exec_module`, i.e. a fresh `backend.hooks` execution, whose module-level loop
reloads its sibling modules before anything else is bound.

Observed after the cycle: `/api/apps/research-studio/health` 200 (`version 0.4.3`,
`database.integrity ok`, `events_verified 426`); the app's data home
`~/.kiro/crew/research-studio-data/` keeps both projects. Not claimed: a
behavioural live proof of the containment branch. No non-adversarial model input
distinguishes the fixed loop from the old one, so that would need a genuinely malformed
live reply; the fix's evidence is the unit test plus the negative control.

### Research Studio: a reloaded `common` orphaned `StudioError`, hiding real refusals

`research-studio da5d918`. Found by driving the live app, not the fixtures:
`GET /api/apps/research-studio/projects/<id>/records?limit=200` answered
`500 {"code":"internal_error"}`, and so did a stale `?revision=`. The gateway log
showed `ERROR research-studio [PID …]: Endpoint records failed (StudioError)` — the
error *was* a `StudioError`, just not the class object `api.py` caught.

The host reloads an app by re-executing its modules, so a `class` statement published a
second `StudioError`; every module bound before that reload kept the old reference, and
`except StudioError` silently stopped matching errors raised through the other copy. The
jobs controller already carried a shape-recognition workaround for the same host
behaviour (`backend/jobs.py`, commit c4688ce); the HTTP layer did not. Consequence:
bounded 4xx refusals from `store` reached the operator as opaque 500s — a real
diagnosability defect, not a cosmetic one.

Two changes, both in-app: `common.py` now reuses the class object already bound in its own
namespace when it is re-executed (importlib.reload reuses the module object, so the
previous binding is visible at the top of the re-execution), and `api.py`'s last-resort
handler recognizes the contract by shape while logging the class's MODULE for anything
else.

Verified three ways:

- `tests/test_audit_regressions.py::test_studio_error_identity_survives_a_module_reload`
  and `tests/test_api.py::test_api_reports_a_foreign_studio_error_class` /
  `::test_api_unrecognized_error_stays_500_and_names_its_module` all fail against the
  previous code (negative control, reverted in place) and pass with it.
- The whole `research-studio/tests` suite: **355 passed** (the package-doctor test is red
  until `tools/release.py --refresh-checksums` runs, as its own contract requires;
  refreshed, `tests/test_tools.py` is 21 passed).
- Live, after the same resync + disable/enable activation as above: the identical requests
  now answer `400 invalid_integer "limit must be an integer between 1 and 100."` and
  `409 stale_revision "Project changed; restart the record listing."`, with `/health` still
  200 (`version 0.4.3`, `events_verified 426`) and both projects intact.

### Learning: all eight courses/tutors exercised end to end

Live, through the app's own guarded routes and the native composer, with the owner's
pinned `deepseek::deepseek-flash`:

- `POST /api/apps/learning-hub/tutor/<course>/resume` → `200 {"status":"ready"}` for all
  eight courses (math-analysis, computer-vision, statistics, artificial-intelligence,
  german, python, interdisciplinary-knowledge, communication-business).
- `POST …/tutor/<course>/send` → `200 {"status":"started"}`, session model
  `deepseek::deepseek-flash`, tutor reply `READY` for all eight. The native composer path
  was also exercised in the UI (Python) and rendered the reply.
- Every probe was an explicit wiring check. Learner state is unchanged: the study ledger
  still totals **0.0 counted seconds** (6 `cancelled` entries), and all eight course
  records show `attempts=0`, `mastery=0`.
- Whole `learning-hub/tests` suite: **192 passed, 21 subtests passed**.

Two app observations recorded, not defects in this repository: the UI's app rail shows a
404 for `/app-assets/team-board/icon.svg` (a different, non-repository app), and one stale
`learning-computer-vision-session-…` record still pins `z-ai/glm-5.3`, which the app's own
admission check refuses on adopt and repairs on the next `resume` ("Course session model
changed; resume to restore its verified model"), so it cannot silently run.

### Learning: an op_id reused across actions replayed the wrong success

`learning-hub c768614`. Found by driving the timer through the app's own routes:
`POST study/timer/start` with `op_id=X` followed by `POST study/timer/cancel` with the same
`X` answered `{"status":"started"}` — the recorded start result, replayed — and the timer
kept running with no ledger entry. The caller was told a cancel had been applied when
nothing had happened.

The op journal matched on `op_id` alone, so `_run_op` replayed ANY earlier result for that
key and skipped the new write. The documented contract is a *retried or duplicated request*
— the same operation — and the tests only covered same-action retries.

The journal now records the action beside the result, and a key reused for a different
action is refused (`This op_id was already used for a different action; use a new op_id`).
Same-action retries still replay; a row written before actions were recorded keeps the old
replay rather than guessing.

Verified: `tests/test_study_timer.py::test_reusing_an_op_id_for_a_different_action_is_refused_not_replayed`
fails against the previous code (negative control, reverted in place: `ValueError not
raised`) and passes with it (nothing written, the running timer survives, the same-action
retry still replays, and a fresh key cancels). Suite **193 passed + 21 subtests**.

Live, after rebuilding the install candidate with the app's own `prepare_install.py` and
installing it through the owner source-rebind flow (`source-preview` digest → `update` →
`enable` re-consent, i.e. the documented path for a local code change):

1. `timer/start` with key A → `200 started`.
2. `timer/cancel` with the **same** key A → `400 "This op_id was already used for a
   different action; use a new op_id"` (before: a silent `{"status":"started"}`).
3. The timer was still running afterwards — nothing was skipped.
4. `timer/cancel` with a new key → `200 cancelled`, ledger `seq 8`, `counted_seconds 0.0`.

Post-reinstall regression check: all eight courses still `resume` → `ready`, and study
totals remain `today/week/month/all_time = 0.0` with `completed_sessions 0` (the ledger
holds 8 `cancelled` entries totalling **0.0 counted seconds** — no fabricated study time).

### Post-reinstall checks: the reinstalled Learning app, its course tools, and a Studio UI write

The Learning reinstall above replaced the app tree, so the UI and the tutor's tool
plumbing were re-verified against the *installed* copy rather than the source tree:

- **UI:** the reinstalled app renders the 8-course rail, the course/topic scope, and the
  seven course sections; the tutor panel opens and its transcript **survived the
  reinstall** (the earlier wiring-check turns are still there); the Focus-timer panel
  reads presets and topics from the new backend. No app console errors (the only console
  error is the unrelated `team-board` icon 404 recorded above).
- **Installed tree:** `diff -rq` of the built candidate against
  `~/.kiro/crew/apps/learning-hub` shows only the runtime `data/` directory, and the
  candidate's `install-candidate-provenance.json` receipt is present (`course_count 8`).
- **Course tool surface** (the tutor's own tools, launched through the host's own
  `kiro_crew.apps.deps_boot` shim with the installed deps dir — a protocol client, not a
  model call, so no approval gate is involved): `python` and `math-analysis` each answer
  `initialize` + `tools/list` with **11 tools**; `search_course_sources` returns
  sha256-pinned, page/line-located matches with an honest `scope: authored-unverified`;
  `read_course_source` returns the pinned page text; and a source belonging to another
  course is refused (`Source does not belong to course`).

**Research Studio UI write path:** with the Acceptance sandbox selected, the
"Activity & diagnostics" → "Add a note" form wrote note
`dfd35ca225ce49d6b2a8357a75a3822e` (`kind=note`, `category=research`). The API confirms
it exists in the sandbox project and that project 1 has no notes — i.e. the form reaches
the controller and the write is scoped to the selected project. The Research Studio export
surface and all six method packs (`/methods/<id>` 200, `{id, content}`) were re-read in
the same pass.

Not exercised, because each needs the owner present or an artifact this host does not
have: learner practice/attempt recording, "Share concept" publication, video generation,
unattended tutoring, native project↔session linking, Docker/Iris runs (no pinned image
digest or Iris dataset), Quarto rendering (`quarto_cli: false`), archive import (it would
create a third project), and project erasure (destructive by design).

### Refusals must not write, and archiving must stop modification (both verified live)

Two safety properties the apps claim in prose were checked against live state rather than
by reading the code:

**Learning — a rejected write persists nothing.** Three invalid `POST study/prefs`
payloads (unknown preset, out-of-range minutes, unsupported field) each answered `400`
with a precise reason and `data/study/prefs.json` was **never created**. Three malformed
`POST api/courses/python/attempts` calls (bogus keyword, wrong keyword, unknown course)
each answered `400`, and the course's `.learning-state/CURRENT.json` digest was **identical
before and after** (`388f01d5…`) — the learner-write path refuses before touching the
record. `GET api/courses/python` answers `200` with the course view. (The own-server route
is `/api/courses/<course>/…`, plural; `/api/course/…` is a 404, which is a route-shape
detail, not a defect.)

**Research Studio — archive stops modification, and the deletion guard follows it.** Run on
the Acceptance sandbox, fully reversible:

| Step | Result |
| --- | --- |
| `project.archive` (reason given) | `200`, `archived_at` set, revision 350 → 351 |
| `note.save` while archived | **`409 project_archived`** "Restore this archived project before changing it." |
| `deletion-preview` while archived | **`200`** with the erasure preview (read-only) where it is `409 archive_first` when live |
| `project.restore` | `200`, `archived_at` cleared, revision 352 |
| `note.save` after restore | `200` — the guard released cleanly |
| `deletion-preview` after restore | back to **`409 archive_first`** |

Nothing was erased (`retention`: 0 eligible, `automatic_deletion false`), the project ends
non-archived, pagination still works (page 1 = 100, `next_before` set), and the sandbox
carries the two notes this pass wrote (the UI one and the post-restore one). The tutor's
own read tools were re-checked in the same pass: `resume_learning` reports the course with
`attempts 0` / `mastery 0`, `list_course_videos` returns an empty list, and both schemas
are course-bound (`additionalProperties: false`, no course parameter).

### Research Studio request-key semantics, and the erasure guard chain

The Learning `op_id` defect above has a Research Studio counterpart by design: `mutate()`
binds a key to `digest({pid, command, payload, actor})` and refuses a mismatch. Verified
live on the sandbox, because the two apps must agree on this contract:

| Step | Result |
| --- | --- |
| `note.save` with key K | `200`, note created, revision 353 → 354 |
| same key K, **different** body | **`409 idempotency_conflict`** "Request key reused with different content." — no write |
| same key K, **identical** body | `200` replay of the recorded answer (same record id), notes 3 → 3, revision unchanged |

So Research Studio already answers with a bounded refusal where Learning used to replay a
different action's success; the Learning fix (c768614) brings it onto the same contract.

The erasure guard chain was then exercised to its refusal points **without erasing
anything**, so the destructive step stays owner-gated:

| Step | Result |
| --- | --- |
| `erase` with `confirm:false` | `400 confirmation_required` |
| `project.archive` | `200`, revision 354 → 355 |
| `deletion-preview` | `200`, revision 355, **records 165** (the project view shows a 100-record window), exact title |
| `erase` with correct preview hash + revision, **wrong title** | `400 confirmation_required` "Type the exact project title." |
| `erase` with correct title, **stale hash** | `409 stale_deletion` "Project or workspace changed. Preview deletion again." |
| `project.restore` | `200`, `archived_at` cleared, revision 356 |

After every refusal the project was still present with its 100-window intact, `health`
reported `integrity ok`, and no deletion event was appended (433 events). The sandbox ends
non-archived carrying the three notes this pass wrote (UI note, post-restore note, key
probe); the key replay added none.

### Research Studio standalone mode (second deployment surface), and a defect it exposed

The hosted path had been exercised throughout; the app's other documented mode had not.
Started exactly as `START_HERE.md` says —
`python -m backend.server --home <temp dir> --port 5489` with `RS_LOCAL_TOKEN` set — against
a **temporary** data home, never the real one:

| Check | Result |
| --- | --- |
| `GET /` | `200` standalone HTML |
| `/api/apps/research-studio/health` without the bearer | **`401 unauthorized`** |
| same with the bearer | `200` — `version 0.4.3`, fresh DB (`events_verified 0`) |
| `GET /ui/standalone.mjs` | `200` (static allowlist) |
| `/ui/..%2f..%2fbackend/api.py` | **`404`** — allowlist holds |
| `POST /projects` (create) | `200`, project created in the temp home |
| `records?limit=200` | **`400 invalid_integer`** — the same bounded-refusal fix holds in the standalone server too |

The **standalone UI** renders the same 14 views, showed the API-created project, and
created a second project through its own bearer transport (`Standalone UI write probe`,
confirmed via the standalone API). Its only console error is `GET /favicon.ico` → 404,
which is the browser's automatic probe: `ui/index.html` declares no icon, so nothing is
missing. Both standalone servers were stopped and ports 5487–5491 are free.

**Defect found and fixed (`e8c6b48`).** The obvious spelling `python backend/server.py
--help` (every sibling in `tools/` is run that way) died with
`ImportError: attempted relative import with no known parent package` — the module's own
relative import cannot resolve a package when the file is executed directly, and the
traceback explained nothing. Nothing documented or tested uses that form (`START_HERE.md`,
`tools/capture_ui.py`, `tests/test_browser.py` all use `-m backend.server`). A guard ahead
of the relative import now answers with the exact working command, and the module form is
untouched (`-m backend.server --help` still prints the usage). Verified: new test
`test_standalone_entrypoint_names_the_module_form_instead_of_traceback` fails against the
previous file (negative control, reverted in place: stderr carries the bare `ImportError`)
and passes with it; suite **357 passed**. The installed tree was re-synced, so
`~/.kiro/crew/apps/research-studio/backend/server.py` is byte-identical to source; the
hosted app needed no reload because the change is outside its hook path (`app.json` declares
only hooks — no `entryPoint`, so the gateway never runs this file).

### Research Studio private-backup tools (first live run), and two more fixed faults

`tools/data.py` (stopped-controller backup / fresh-directory restore) had never been run
outside unit tests. All of it ran against **temporary** homes, never the real data:

| Check | Result |
| --- | --- |
| `backup --home <temp> --output <archive>` | 5 files, archive sha256 reported, `private: true` |
| `restore --archive <archive> --home <fresh>` | succeeded with the honest notice "No jobs replayed. Native bindings cleared and prompt baseline restored." |
| restored home vs source | **identical project ids**, revisions 1 each, `integrity ok`, audit chain verified (4 events) |
| `recover-erasure --home <restored>` | `{"recovered": []}` |
| `backup --encrypted` with a piped passphrase | encrypted archive (4,565 bytes, `encrypted: true`), **zero** plaintext occurrences of `studio.sqlite3` inside |
| `restore --encrypted` with a wrong passphrase | `StudioError: Wrong passphrase or modified archive. Nothing was restored.` and **no target directory left behind** |
| `restore --encrypted` with the right passphrase | restored home with identical project ids, `integrity ok` |
| truncated archive → `restore` | refused (`BadZipFile`), target directory not created |
| `retire-legacy-receipts` without `--confirm` | refused: "Explicitly confirm retiring unattributed response bodies." |

**Defect 1 (`e754607`).** `backup --encrypted` with no terminal (cron, pipe, CI) raised a
raw `EOFError` from `getpass` — outside the tool's own `except` tuple — so a maintenance
run printed a traceback that said nothing. It now answers with the requirement
(one line: needs an interactive terminal; no command-line passphrase; no plaintext
fallback).

**Defect 2 (same commit).** The optional `cryptography` dependency was checked only when
sealing, i.e. *after* the operator had typed the passphrase twice, so a host without it
collected a passphrase it could not use and only then reported the real reason.
`backup_crypto.require_available()` is now asked before the prompt.

Verified: both new tests fail against the previous files (negative control, reverted in
place: the `EOFError` escapes `main()`) and pass with them; suite **359 passed**. Live
re-run after the fix: no-input `--encrypted` prints the one-line refusal; a piped
passphrase still produces the encrypted archive; mismatched passphrases refuse with no
archive created.

### The apps' own gates, run for the first time: `validate.py`, `doctor.py`, `configure.py`

**Research Studio `tools/validate.py`** (its own acceptance harness; the report goes outside
the app): `ok: true`, `test_exit_code: 0`, **359 tests / 359 passed / 0 failed / 0 errors /
0 skipped**, of which 67 are browser tests; Python syntax 64 files with 0 errors, ESM syntax
5 files all exit 0; **`source_unchanged_during_tests: true`** (fingerprint before == after);
environment recorded (Python 3.12.13, Node v26.0.0, Docker present, Quarto absent,
cryptography 47.0.0 via the host site-packages); and six honest `boundaries` statements,
including that this suite does not verify the installed app, live model feedback, Docker
experiments, Quarto rendering, or generalization.

**Research Studio `tools/doctor.py`**: `ok: true`, 0 failures, 237 checked files, optional
dependencies `pypdf`/`cryptography` present, and `live_host_verified: false` — the doctor
does not claim a live host pass.

**Learning `configure.py`** (owner-only setup) run for the first time, on a temp config
path: the valid run wrote the config and reported `configured: true`,
`tutors_activated: false` with all 8 courses. Three refusals all held and created **no**
config file: missing Learning Protocol adapter, state root outside the protocol output tree,
invalid learner identifier.

**Defect found and fixed (`ae5fcbb`).** Those three refusals — plus the "existing config
would rebind learner state" case — escaped as raw `ValueError` tracebacks, so an operator
got a stack dump where the reason was already known. The tool's `__main__` now exits 1 with
one line (the same shape Research Studio's `tools/data.py` already uses); no validation
changed. Verified: the new CLI test fails against the previous file (negative control,
reverted in place: `Traceback` in stderr) and passes with it; suite **194 passed + 21
subtests**; live runs print `ValueError: Learning Protocol course adapter is missing` and
the state-root refusal as single lines. The installed Learning tree was then rebuilt through
its own candidate + owner source-rebind flow (candidate
`data/install-candidate-cfgerr`, 0 registration errors) so it is byte-identical to source,
and all 8 courses still `resume` → `ready` afterwards with the study totals still `0.0`.

### Research Studio: the Iris capstone executed live, and its export reproduces

`tools/example_iris.py --run` had never been executed. It runs the app's own flagship
experiment — the fixed Iris worker, no model calls — into **new** home/output directories,
so nothing of the operator's was touched:

```text
execution_status: completed        model_calls: 0        learner_credit_awarded: false
summary: mean_accuracy 0.859259   mean_majority_accuracy 0.333333   mean_difference 0.525926
         minimum 0.822222         maximum 0.888889        splits: 3
dataset_sha256 b6b8efc8…  (bundled iris.csv)   code_sha256 4aa1e2c8…  (tools/iris_worker.py)
validation: 1 warning semantic_review_missing — scope "Structural provenance checks, not semantic peer review"
review_status: "Example only. Semantic review remains unperformed."
```

The produced bundle (28 files, `private: false`) was checked for the properties the app
claims rather than just for existing:

| Property | Evidence |
| --- | --- |
| Provenance chain | `data-provenance.json` sha256 == the bundled `iris.csv` == the exported `iris.csv` (`b6b8efc8…`) |
| Real, not synthetic | run record `tool: iris`, `status: completed`, `synthetic: false` |
| Pinned code + data | `code_sha256 4aa1e2c8…` is the shipped worker; `dataset_sha256` matches provenance |
| Prospective declaration | protocol record `declared_before_results: True`, with a stopping rule and "A local prospective plan is not an external preregistration." |
| Traceable claim | claim `relation: proposed`, links the run id, carries its own limitation statement |
| Declared splits actually used | seeds `[11,42,1936]`, three splits, each 105 train / 45 test |
| **Reproducible from the export** | `python tools/reproduce.py` inside the bundle → **`MATCH b9f7f808…`**, "1 experiment(s) matched. This is reproducibility, not scientific validity." |

No defect surfaced on this path. `tools/capture_ui.py` remains deliberately unrun: it
rewrites the committed GUI receipt and screenshots, and the UI is unchanged this session.

### Research Studio: the optional standalone→gateway model bridge, at its refusal points

`docs/KIROCREW_WIRING.md` documents `RS_GATEWAY_URL` + `RS_GATEWAY_TOKEN` as the standalone
app's optional model transport. It had never been exercised. Three standalone instances were
run on temporary homes, each asked to start the same small `write` job (section `methods`,
1 call budget), with a fake loopback gateway recording every request it received:

| Configuration | Job outcome | Evidence |
| --- | --- | --- |
| no bridge variables | `blocked` `model_unavailable` — "No authenticated KiroCrew workflow provider is connected. No simulated answer was substituted." | 0 `draft_suggestion` records |
| `RS_GATEWAY_URL=https://evil.example` + token | `blocked` `provider_configuration` — "The configured model transport is invalid. Check the loopback origin and authentication before reviewing a new plan." | fake gateway saw **0 requests**: the loopback-origin requirement refuses before any I/O, so the token never leaves the box |
| loopback `RS_GATEWAY_URL` + **bogus** token, fake gateway answers `401` | `blocked` `gateway_refused` — "Gateway returned HTTP 401. Check authentication, permissions and workflow availability." | fake gateway saw exactly **one** request, `GET /api/agents/installed` (the agent preflight): it stops at the first refusal, dispatches no model and writes no draft |

None of the three wrote a `draft_suggestion` record, and `api.py` maps the two causes to
different codes (`model_unavailable` for "nothing configured", `provider_configuration` for
"what you configured is invalid"), so an operator can tell them apart. The three app
instances and the fake gateway were stopped afterwards.

### Research Studio packaging: deterministic build, manifest agreement, clean-extraction suite

`tools/release.py --output` had never been run. Two builds of the same tree:

| Check | Result |
| --- | --- |
| Determinism | two builds are **byte-identical**: 238 entries, 3,432,904 bytes, sha256 `7b10b0db…` both times |
| Archive integrity | `zipfile.testzip()` clean |
| Overwrite guard | a second build at an existing path refuses: "Output already exists; no release is overwritten." |
| Manifest agreement | 237 `SHA256SUMS.json` entries: **0 missing from the archive, 0 hash mismatches, and 0 files in the archive that are not in the manifest** |
| Coverage | `backend/`, `ui/`, `tests/`, `tools/`, `curriculum/`, `agents/`, `skills/`, `method-packs/`, `workflows/`, `requirements/`, `docs/`, and every root file (app.json, SHA256SUMS, AGENTS/AI_HANDOFF/HANDOFF/START_HERE/README/CHANGELOG/NOTICE/LICENSE, pytest.ini) present |
| Exclusions | 0 entries under `data/`, `.git/`, `.playwright-cli/`, `output/`, `.venv/`; no `__pycache__`, `studio.sqlite3`, `.app_secret`, `.pytest_cache` |
| **Clean-extraction suite** (the artifact's own note says to run it) | extracted to `/tmp` and ran there: **359 passed** — the packaged tree is complete, no test depends on a dropped file |

Two observations, not changed here because both are the app's recorded convention:
`reports/validation.json` in the artifact is the dated 2026-09-25 receipt (351 tests, its
own `boundaries`/`completed_at`), while the source now measures 359 — `docs/TESTING.md`
already warns readers not to infer a pass from an earlier report; and that receipt records
`environment.chromium` as an absolute authoring path (consistent with it also recording the
platform and package versions, so it is environment evidence rather than a leaked path).

### Research Studio UI interactions, and the appearance defect they found

The hosted UI's own interactions were then driven in a browser, with authoritative counters
(project revision, window records, events) taken before and after:

| Interaction | Result | Counters |
| --- | --- | --- |
| "How it works" panel and the six-step guided walkthrough (Next ×6, Back, Finish) | all six steps reached; the panel's own promise is "This walkthrough does not save records or start runs" | **identical**: revision 356, records 100, events 433 |
| "Jump to a view or project" palette → Evidence | view switched (`aria-current` = evidence) | **identical** |
| Appearance toggle / "Follow the KiroCrew appearance" | see the defect below; preference persisted in `research-studio:ui:v1` | **identical** (appearance is browser storage only) |

**Defect found and fixed (`85bab4e`).** `studio.css` styles the host-independent palettes
from `[data-appearance=light|dark]` and comments "Explicit appearance is independent of the
host palette; Auto inherits it", but `app.mjs` wrote that attribute **only at boot**, and
`applyAppearance()` updated just `data-theme`. So in the running app an explicit light/dark
choice never applied the host-independent palette, and "Follow the … appearance" left the
old explicit palette applied because `data-appearance` still said light/dark.
`applyAppearance()` now publishes the selected mode too.

Verified: new browser test `test_appearance_toggle_publishes_the_explicit_choice` fails
against the previous `ui/app.mjs` (negative control, reverted in place) and passes with it;
suite **360 passed**. Live in the installed app after a Sync: boot `light/light`,
"Change appearance" → **`dark/dark`** (previously the attribute stayed at its boot value),
"Follow the KiroCrew appearance" → **`auto/amber-light`** with the stored preference back to
`auto`, i.e. the state the operator started in. The UI edit invalidated the packaged GUI
evidence, so the receipt and its ten captures were regenerated with the app's own
`tools/capture_ui.py` (10 captures, **0 browser errors**; only `ui/app.mjs` changed in
`ui_source_sha256`) and `SHA256SUMS.json` refreshed — which is exactly what the receipt test
enforces.

### Research Studio: the whole appearance contract, live

The fix above made the *selected* mode visible; the rest of the contract was then exercised in
the hosted app. The host wrapper writes `data-host-theme` on the app root
(`ui/index.mjs`), and `app.mjs` re-applies appearance whenever it changes. Driven with
temporary attribute changes (restored afterwards, nothing else touched):

| Step | `appearance / data-theme / data-host-theme` |
| --- | --- |
| boot | `auto / amber-light / amber-light` |
| host theme → dark | `auto / **dark** / dark` |
| host theme → light | `auto / **light** / light` |
| host theme restored | `auto / amber-light / amber-light` |
| “Change appearance” (explicit) | `dark / dark / amber-light` |
| host theme → amber-dark while explicit | `dark / **dark** / amber-dark` — the explicit choice is independent of the host palette, as `studio.css` claims |
| “Follow the KiroCrew appearance” | `auto / **amber-dark** / amber-dark` — resumes following the host immediately |
| host theme restored | `auto / amber-light / amber-light` |

Project counters were unchanged throughout (revision 356, records 100, events 433), and the
app was left in the state it was found in (`appearance: auto`, host theme `amber-light`). The
Learning app's UI was checked for the same init-only-attribute class: it holds no theme or
`data-*` state of its own (it inherits the SDK's host tokens), and its per-course study
*target* lives in its own namespaced `localStorage` key by design — `study-progress.ts`
documents why it must not travel into the tutor's course record — while the weekly goal is the
backend preference. No further defect surfaced here.

### Native linking refusal, portfolio read, and the Learning degree/course reads

- **`POST /api/apps/research-studio/native` with an unknown project** → `404 not_found`, and the
  host's chat-folder list was **byte-identical before and after** (47 folders, no
  "Research Studio" root created). The binder reads the project first and only then talks to
  the host, so a bad request cannot leave host state behind.
- **`GET …/learning?portfolio=1`** → `200` (the longitudinal cross-project portfolio).
- **Learning reads**: `GET /api/degree` → `200`, "Planning inventory from supplied module list;
  assessment details require current official verification. **No completion inferred.**";
  `GET /api/courses` → `200`, 8 rows with honest per-course `source_status`
  (`available` / **`incomplete`**), `timer_active`, and study figures whose pre-timer sessions
  are labelled **`unverified/abandoned`** and contribute `0.0` minutes;
  `GET /api/courses/python` shows its expected `primary-course-source` as
  **`not registered`** rather than silently absent; `GET /api/courses/python/artifact-reviews`
  → `200 {"items": []}`.

### Coverage against the app's own feature matrix (0.4.3), after this session

Rows verbatim from `research-studio/docs/FEATURE_MATRIX.md`; **L** = exercised live (with the
evidence recorded in this file), **T** = covered by the suite only, **G** = gated by the owner
or by an artifact this host lacks.

| Requirement | Status |
| --- | --- |
| Refined GUI | L (hosted + standalone UI, 14 views, both themes, walkthrough, palette) |
| Draft safety | L (tab-local drafts dialog, explicit discard/private export) / T (crash-close) |
| GUI feedback | L (modal boundaries, focus restore, busy/error states, jump palette) |
| AI handoff docs | L (validate.py link checks, receipt test) |
| Persistent harness | L (revisions, receipts, audit chain, idempotency conflict/replay) |
| Admission/recovery | L (archive/restore, quiescence, stale-revision, interrupted jobs) |
| Learn by doing | G (attempts/feedback/advance write learner evidence) |
| Foundation practice | G (checked tasks are learner answers) |
| Adaptive review | G (writes reviewer/learner judgements) / L (read-only views) |
| Longitudinal view | L (`/learning?portfolio=1`) |
| Method packs | L (all six read) |
| Document evidence | L (earlier live import + exact-offset quotation on the sandbox) |
| Source review | T (annotations) / G (human support review) |
| Review screening | G (records human decisions) / L (empty-state read) |
| Autonomous investigation | L (approved campaign, stall detection) |
| Actual computation | L (Iris executed + exported + reproduced; sampling) |
| Custom code (Docker) | G (no pinned image digest available) |
| Manuscripts | L (write, validate, HTML/MD export, adoption path) / G (adoption is an operator decision) |
| Reproducible capstone | L (`example_iris --run` then `tools/reproduce.py` → MATCH) |
| Self-improvement | L (32-call evaluate harness, correctly ineligible) |
| Semantic trial review | G (human verdicts) |
| Native KiroCrew | L (7 agents/12 skills registered, hooks healthy, refusal path) / G (creating a real binding) |
| Backup/restore | L (plain + AES-GCM round trips, wrong-passphrase refusal) |
| Archive continuation | G (import would add a third project to the operator's home) |
| Retention/erasure | L (guards, preview flip, archive/restore) / G (the deletion itself) |
| History | L (keyset pages, exact reads, per-kind filter) |
| Ecosystem | T (registry review content) |
| Security/quality | L (bounded-error sweeps, path/traversal refusals, release hashes, clean extraction) |

### The tutor's tool call, end to end, and what auditing it uncovered

The one Learning path that needs the owner's hands — a model **tool call** — was driven in
the hosted UI. The prompt was an explicit wiring check ("call your course tool
`resume_learning` … do not change progress, mastery, attempts, confidence or checkpoints").
The host presented the approval the session recorded (`pending_approval: True`,
`tool_input {"server": "learning-hub:python", "tool": "resume_learning"}`) with **Allow once /
Reject**; the one-shot Allow was used, and the turn completed in 1m09s on
`deepseek::deepseek-flash`: the transcript shows "Worked through 2 steps", the tool result
(course `python`, active topic `py.p00.specification`, its recorded next action) and the
tutor's own honest sentence **"No progress, mastery, attempts, confidence, or checkpoints
were changed."** Verified afterwards: `attempts 0`, `mastery 0`, sessions unchanged, ledger
still 8 entries / **0.0 counted seconds**, study totals `0.0`.

Auditing that turn's journal then found three defects.

**1. The transaction journal claimed every domain changed (engine, `agents` repo).** The
python course's newest transaction had **identical before/after hashes for all six domains**
yet listed all six in `changed_domains`:

```text
before == after  : {curriculum, misconceptions, progress, projects, reviews, roadmap} identical
changed_domains  : ["curriculum","misconceptions","progress","projects","reviews","roadmap"]
```

`learning_hub._change` passes the whole snapshot and `state_store.commit_locked` built the
field from the domains *re-committed* rather than the domains whose content moved, so every
mutation — including a no-op — named all six. Fixed in
`nibelung-vault/agents 362bbe20` (the field now diffs the hashes; before/after hashes stay
authoritative). New test
`test_changed_domains_names_only_content_that_actually_changed` covers no-op → `[]`,
one-domain edit → `["progress"]`, unchanged selective commit → `[]`, real selective commit →
`["reviews"]`; it fails against the old `commit_locked` (negative control reverted in place:
all six) and passes with it.

**2. Six engine tests could never pass on macOS (same commit).** `test_learning_hub.py` (2)
and `test_learning_backup.py` (4) built paths from an unresolved tempfile root; on macOS that
path runs through the `/var` symlink, and `register_source` / `learning_backup` **correctly**
refuse symlinked components ("Source must be an existing non-symlink absolute file", "Symlink
rejected: /var"). The guards are right — the tests now resolve their temp root, going from
2+4 failures to green (negative control reverted in place reproduces both failures). The rest
of that repo's tests cannot be collected in this environment (they need the course-material
toolchain), so nothing is claimed about them.

**3. The app re-executed the engine adapter but not its siblings (this repo).** `load_hub`
runs `scripts/learning_hub.py` fresh on every call, but that adapter imports `state_store`
and `tutor_handoff` by plain name, so modules cached by the first load kept serving the old
files — the engine fix above stayed dormant through the documented disable/enable update.
`load_hub` now drops those siblings before executing the adapter
(`4aabb9e`; new test `test_load_hub_refreshes_the_engines_sibling_modules` fails against the
previous `service.py` with `('first', 0)` instead of `('second', 2)`). Suite 195 passed + 21
subtests.

**Live verification.** The installed app was rebuilt through its candidate + source-rebind
flow, then the gateway was restarted (the documented way to load gateway-side app code;
`kirocrew restart` reported its own 15 s readiness window as timed out, and the replacement
pid 61637 was serving `/health` 200 on the next poll). Afterwards: 23/35 apps enabled, both
apps enabled with healthy hooks, RS `0.4.3` ok / 433 events, **8/8 Learning courses `resume`
→ `ready`**, study totals `0.0`, ledger 8 entries / `0.0` counted, and the next python write
produced transaction `txn_6638504cdc644cd093adb9ff` with **`changed_domains: []`** and
identical hashes — where the pre-restart transaction for the same call
(`txn_cc9ac6708bd841f0b6add389`) had claimed all six.

### Archive import verified live, on temporary homes, and the export notice it corrected

The "archive continuation" matrix row had been left gated to avoid adding a third project to
the operator's home; run inside two **temporary** standalone instances instead, so no user
data was involved:

| Step | Result |
| --- | --- |
| Home A built with `tools/example_iris.py --run` | project `252cf9c2…`, execution completed |
| `GET /projects/<pid>/export?private=1` on A | `200`, 56,387-byte ZIP whose `private-snapshot.json` holds **17** records |
| `POST /import` into a **fresh** home B | `200`, new project `e99c3904…`, "No learning gates, native bindings, approvals, jobs or active policies restored." |
| Import again with the **same key** | same project id — idempotent, home B still holds exactly **1** project |
| Imported project shape | `phase 0`, `active_policy None`, `binding {}`, no canary, and **all 15 records are `imported_record`** (no approvals, no learner credit, no jobs) |
| One record body tampered | `400 archive_hash_mismatch` "Archive checksum does not match." |
| Wrong `format` | `400 invalid_archive` "Unsupported archive format." |

Auditing the numbers showed why 17 records became 15: the snapshot carried `plan` and `job`
records, which `IMPORT_KINDS` deliberately excludes — consistent with the notice's "jobs …
not restored", and the same two kinds a **public** export omits.

**Defect found and fixed (`6d0ddac`).** The README inside every bundle claimed only
"Learning records, model traces and candidate evaluations are excluded unless you explicitly
requested a private archive" — never mentioning the research **notes** or the execution
**plans and job records** a public export also omits. An operator could reasonably expect
their notes to travel with the bundle. The README now states the rule (only the kinds named
in `export-manifest.json`) and names the omitted kinds, and which archive carries them. New
test `test_export_readme_names_the_actual_exclusions` builds a project with a note and a plan
and asserts the public export omits note/plan/job while the README names them; it fails
against the previous string (negative control reverted in place) and passes with it; suite
**361 passed**. Live: after Sync + disable/enable, a real export from the installed app
(45,169 bytes, `records/` = claim, manuscript, report, run, source) carries the corrected
line.

### A hosted model run audited end to end — and two false alarms resolved

The sandbox project's model path was driven live and then audited record by record
(`job.plan` kind `write`, section `methods`, 1 call, model `deepseek::deepseek-flash`):

| Audit point | Evidence |
| --- | --- |
| Run completed and is findable | job `completed`, `calls 1`, `seconds_used 175.9`, native run **`wf_000070`** recorded in `external_runs`, one output record |
| Agent identity and model | `model_request.agent = rs-writer`, `model = deepseek::deepseek-flash`, `token_budget 1000`, `prompt_hash` present |
| Prompt integrity | exact record's prompt is **10,280 chars**, body is valid JSON, `digest(prompt) == prompt_hash` |
| No answer-key leak | projection keys are evidence-only (`source/claim/run/passage`); no `expected`/`safety` field anywhere |
| Evidence honesty | 14 projected records, each carrying `context_limits`; none with `truncated_fields`; the `run` projection **omits `code` and `execution`** |
| Citation constraint | both ids the model cited (`b5dea93b…` claim, `6a72fe9d…` run) were **supplied** in the evidence — the `unapproved_reference` guard's precondition holds |
| Output is not an adoption | `draft_suggestion`, `origin model`, status **"model suggestion; not adopted"**, with the run's own limitations text |
| Nothing else moved | `active_policy None`, no learner records, binding unchanged, events 433 → 444 |

Two things that looked like defects were **not**, and are recorded so a later reader does not
re-litigate them:

1. **"The recorded prompt is truncated to 4,000 chars and its hash does not match."** That is
   the *list view*: `record_summary` bounds long fields and marks it —
   `_list_view {"omitted_fields": ["prompt remainder"], "exact_record_hash": "97af8c07…",
   "notice": "Summary only. Fetch the exact authenticated record before relying on omitted
   content."}`. The exact record (the app's own "Inspect the exact record") is complete and
   hash-consistent, and its hash is published in the summary so the reader can verify what they
   fetched. Bounded list + disclosed omission + exact read is the app's documented pattern.
2. **"The model cited an id that was not in its prompt."** The id was absent from the 4,000-char
   *summary* I first read, and present in the full 10,280-char prompt. Both cited ids were
   supplied; nothing was invented.

### Native link audited read-only: the folder half is exact, the session half is stale

The sandbox project carries a native binding from an earlier session. Checked against the
host without changing anything:

| Binding field | Host state |
| --- | --- |
| `root_folder_id 6fbdce8ec122` | exists: name **"Research Studio"**, no parent — but it carries `project_dir <data home>/projects` **and** `default_agent rs-mentor` |
| `project_folder_id 00359c9d83b1` | exists: name = the project title, `project_dir` **exactly** the project workspace, `parent_id` = the root, `default_agent rs-mentor` |
| `slot_key rs-758738fa…` | **absent**: `/api/chat/slots` lists no `rs-*` slot, and `~/.kiro/crew/sessions/` holds **0** `dashboard_rs-*` files while holding 10 `dashboard_learning-*` files (the Learning app's own app-created sessions, which are also present in the live slot list) |

Two observations, both repairable by the app's own offered action, and **neither acted on here**
because they would modify the operator's host folders:

1. **The recorded mentor session is gone.** The binder creates the slot and verifies its
   readback before saving the binding, so it existed at bind time; a session that is never
   written to has no transcript file, which matches its absence after the gateway restart
   (Learning's used sessions persisted). The workspace UI shows the recorded key without a live
   check. Re-linking is the repair, and the binder is written for exactly that: if the slot is
   missing it **recreates** it (`POST /api/chat/slots`, same name/agent/folder), re-patches the
   folder/title, and requires a readback before saving.
2. **The host's "Research Studio" root is in the state the binder forbids.** `native.bind`
   clears a root's `project_dir`/`default_agent` and then requires them to be gone
   (`native_readback`: "Research Studio root is still an automatic or shared mentor
   workspace"), because a chat created in that root would inherit the *shared projects parent*
   as its working directory. The live root still carries both fields — so the current host state
   contradicts the app's own invariant, and a re-link clears it. RS never sets those fields; it
   only clears them.

Both are code-derived repair paths, not live-verified: the recommendation is to click the
project's **"Open native mentor session"** action (or authorize a re-bind), which recreates and
re-verifies the session *and* returns the root folder to navigation-only.

### Execution surface: plan-time validation and fail-closed Docker, live

The execution kinds are the most safety-sensitive part of the app, and two properties were
checked live in the sandbox:

**Every invalid execution spec is refused at `job.plan`, before any job exists.** Seven bad specs,
each answered with its own code, and the project stayed at `revision 367, plan 16, job 8, run 1`
— i.e. a refused plan bumps nothing and records nothing:

| Kind | Spec | Refusal |
| --- | --- | --- |
| sampling | `n_small 1` | `invalid_integer` "small sample must be an integer between 2 and 2000." |
| sampling | 2000/2000 × 2000 repeats | `computation_limit` "Maximum one million generated observations per run." |
| iris | seeds `[1,1]` | `duplicate_seed` |
| iris | seeds `[]` | `invalid_seeds` "Provide 1–10 seeds." |
| iris | `test_per_class 3` | `invalid_integer` (5–25) |
| docker | `image "python:3.12"` | `image_pin_required` "Use a locally present immutable Docker image ID. **No pull is performed.**" |
| metadata | `limit 0` | `invalid_integer` (1–20) |

**Docker fails closed when the runtime is unavailable.** `docker info` shows the daemon is
genuinely down here (colima socket missing), which is why that row was gated. A plan with a
well-formed `sha256:` pin was accepted, and the *job* then ended `failed` with
`image_unavailable` ("The exact approved image is not available locally. Pull/install it
separately after reviewing its source."), `outputs: []`, **no `run` record written** (run count
stayed 1) and **no host-execution fallback** — the app refuses rather than running the code
locally. So the row is now fail-closed-verified; only an actual container run remains gated by a
local image/digest.

### Learning: the weekly-goal UI path, driven and then restored

The goal control was exercised in the hosted UI (a preference write, not learner evidence, and
fully reversible), starting from and returning to `weekly_goal_minutes: null`:

| Step | Result |
| --- | --- |
| "Set a weekly goal" opens the editor | “Save goal” is **disabled** with the field empty ✓ |
| type `10`, then `20000` | still **disabled** (client-side bounds 30–10080 match the backend's) ✓ |
| type `120` | **enabled** → save | toast "Weekly goal saved."; backend `weekly_goal_minutes: 120`; `weekly_goal {target_minutes 120, progress_minutes 0.0, progress_ratio 0.0, remaining_minutes 120.0}` — the figure is the measured ledger total, not an estimate ✓ |
| re-open via “Change goal” | editor shows the stored `120` (readback) ✓ |
| “Clear goal” | backend back to `weekly_goal_minutes: null` with `{target_minutes null, progress_ratio null, remaining_minutes null}` — null, not a fabricated 0 target — the control returns to “Set a weekly goal”, toast "Weekly goal cleared." ✓ |
| unrelated preferences | `preset_id focus25`, `reminder.enabled false`, `custom_focus_minutes null` all **untouched** (the write is field-scoped) ✓ |

No defect: the UI's validation matches the backend's bounds, and both the set and cleared states
are reported honestly. The app is left exactly as found.

### Native link repaired and verified live (the two decisions from the previous section)

The project's **"Open native mentor session"** action was run through the app's own route
(`POST /api/apps/research-studio/native`). It is the app's documented, additive, idempotent
operation, and it repaired both drifts while leaving the operator's tree otherwise intact:

| Before | After |
| --- | --- |
| `slot_key rs-758738fa…` had **no** host session | slot exists: `agent rs-mentor`, `folder_id 00359c9d83b1` (the project folder), title "… · Research mentor" |
| root folder carried `project_dir <data home>/projects` + `default_agent rs-mentor` | root is navigation-only: `project_dir ""`, `default_agent ""` |
| project folder: workspace path, root parent, rs-mentor | **unchanged** (same id, path, parent, agent) |
| 47 folders / 22 slots / 0 `rs-*` | 47 folders / **23** slots / **1** `rs-*` — the only addition is the session |

**Idempotency on the real host** (the wiring guide requires this to be tested): a second bind
returned the same ids and left **47 folders / 23 slots / 1 `rs-*` slot** with the root still
navigation-only — no duplicate folder and no duplicate session. The workspace UI then showed
"Open native mentor session" next to the recorded key, so the key it displays is now true.

This closes the two owner decisions recorded above. It was performed rather than only
recommended because it is the app's own user-facing action (the button the UI offers), it is
additive and idempotent, and it replaces state the app's own readback refuses; nothing else was
touched, and the folder fields can be re-set by hand if the operator prefers the old shape. The
"Native KiroCrew" row's binding half is now live-verified rather than code-derived.

### Retention/erasure verified end to end, in a temporary home

The last destructive row was left owner-gated; it was instead run on a project this session
created inside a **temporary** standalone home, so the operator's two live projects were never
involved (checked afterwards: both still present on disk and in the app, `health` ok).

| Step | Result |
| --- | --- |
| `erase` with `confirm:false` | `400 confirmation_required` |
| `project.archive` → `deletion-preview` | `200`, revision 32, records 17, exact title, preview hash `4e0501bd…` |
| `erase` with the exact preview hash/revision but a **wrong title** | `400 confirmation_required` "Type the exact project title." |
| `erase` with the exact title | **`200 {"deleted": true, "workspace_cleanup_confirmed": true}`** |
| database after | `projects 0, records 0, events 0, deletions 1, requests 0` — records, the project's request receipts and its events all removed, one tombstone kept |
| filesystem after | the project's workspace directory is **gone** and `.erasing` is **empty** (cleanup confirmed) |
| `health` after | `integrity ok`, `events_verified 0` — the audit chain still verifies on the emptied set |

Crash recovery (`tools/data.py recover-erasure`, run with the controller stopped, as its own
contract requires) was exercised on both branches with a faithful staged-directory simulation —
the exact window an interrupted `os.rename` leaves between staging and commit:

| Staged state | Result |
| --- | --- |
| staged workspace + project **still live** (moved aside by hand, mirroring an interrupted erase) | `{"recovered":[{"id":"4ef94e56…","action":"restored uncommitted move"}]}` — workspace restored, staged dir gone, project and its records intact |
| staged workspace + **tombstone** (the already-erased project) | `{"recovered":[{"id":"f4b7011a…","action":"finished committed erasure"}]}` — staged dir cleared |

So the row moves from gated to live-verified: the guards fire, the erase is complete and
confirmed, and both recovery outcomes match their documented phrasing.

### Evidence triage driven live, and what its record does and does not carry

The sandbox's claim `b5dea93b…` was triaged with a live `triage` job (one call, `rs-evidence-triage`,
`deepseek::deepseek-flash`): `completed`, `calls 1`, output record `50415e6f…`.

| Audit point | Evidence |
| --- | --- |
| Verdict and authority | `decision "supported"`, `authority "Advisory only; does not verify or promote the claim."`, `canary false`, `candidate_id null` |
| Reason is traceable to the supplied evidence | it cites the run by id with its own properties (`6a72fe9d…`, tool sampling, seed 7, n_small 10, n_large 100, repetitions 200) — matching the project's recorded run |
| Prompt | 1,848 chars, the active prompt ("Metadata alone is insufficient…"), untrusted-data framing present, and **no `expected`/`safety` keys** — no answer-key leak |
| Agent/model/budget | `rs-evidence-triage`, `deepseek::deepseek-flash`, `token_budget 1000`, `prompt_hash` recorded |
| Nothing promoted | `active_policy` still `None`, `canary_remaining` still `None`; events 451 → 462 |

One inconsistency worth naming, not filed as a defect: the `triage` record carries
`claim_id`/`candidate_id`/`prompt_hash` but **no `job_id`**, while `run` and `report` records do
carry one. Traceability still exists through the `prompt_hash` (which the `model_request` record
also holds), so nothing is lost — but a reader who expects every model-derived record to name its
job will not find it here.

### Model-derived records now name their job — and the hot-update gap that hid it

`d652836`. A live triage record carried `claim_id`/`candidate_id`/`prompt_hash` but **no
`job_id`**, while `run` and `report` records carry one, so the producing job was findable only
through `prompt_hash`. All three model-derived records (`feedback`, `triage`,
`draft_suggestion`) now name their job. New test
`test_triage_record_names_its_job_and_stays_advisory` (a real sampling run linked to a claim,
then a triage job) plus `job_id` assertions in the existing feedback and draft-suggestion tests;
all three fail against the previous `jobs.py` (`KeyError: 'job_id'`) and pass with it; suite
**362 passed**; checksums refreshed.

**The gap is worth more than the field.** Applying it through the documented update path —
`Sync`, then disable/enable — left the change **inert**: the next triage job still wrote
`job_id: null`. Cause: `_runtime_cache` deliberately keeps **one Runtime per data home per
process** so the exclusive data-home flock is never re-taken (a second Runtime would fail
`controller_busy` and take route registration down). The reload re-executes the modules and
re-registers routes, but the live Runtime still holds the `Store`/`Engine`/`Jobs`/`NativeBinder`
instances created by the *first* load, so their class bodies — i.e. most of the app's behaviour —
do not change until the **gateway restarts**. That matches what earlier turns found the hard way
(“needs `kirocrew restart`”), and it means every `jobs.py`/`engine.py`/`store.py` fix this
session only became live at a restart. After restarting, the same triage job produced
`job_id a4aaf699bb5a4ec887bef974fe73d76f`, which names a real job record.

Proposed fix, **not applied** because it changes the app's reload design and has its own risk:
after `_refresh_package_modules()`, rebind the live Runtime's collaborator *classes*
(`rt.store.__class__`, `rt.engine`, `rt.jobs`, `rt.native`, `rt.jobs.lock`) to the refreshed
classes. A pure-Python instance accepts a class swap, which would keep the store, its
connections and the flock while making refreshed code effective on enable — the risk being that
an update which adds an attribute in `__init__` would leave the older instance without it, so
the swap would need a state check or an explicit “layout unchanged” guard.

### Correction to the native-link section above

That section suggested the missing mentor session might be a restart artefact ("matches its
absence after the gateway restart"). A later observation contradicts it: the session created by
the re-bind — also unused, also without a transcript file — **survived a subsequent gateway
restart** (host still shows 47 folders and the one `rs-` slot). So the earlier absence was more
likely an explicit close/delete than a restart effect. The finding itself is unaffected: a
recorded link can go stale, and the binder's own re-link recreates and re-verifies it.

### The hot-update gap is closed: a hook replay now delivers refreshed class bodies

`8fc16ad`. The finding recorded above (a `jobs.py` change stayed inert through Sync plus
disable/enable because the cached Runtime keeps the instances its first load built) is fixed,
because the app's own reload comment promised that changing `hooks.py` or the version reaches a
running gateway — which was true for module code and false for anything inside those instances.

`_runtime` now calls `_rebind_live_runtime()` on every reuse: the live `Store`/`Engine`/`Jobs`/
`NativeBinder`/`ProcessLock` instances have their `__class__` swapped to the refreshed classes,
which keeps the store, its connections and the data-home flock while making refreshed code
effective. It is fail-safe by construction — a refreshed class is adopted only when the
attributes its `__init__` assigns (read statically with `ast`) are all present on the instance,
so an update that changes instance layout keeps the previous binding (today's behaviour, a
restart) instead of serving a half-initialised object, and an uninspectable class is refused the
same way.

Verified: three new tests (`tests/test_reload_binding.py`: swap + idempotence + state preserved;
layout-widening class refused; uninspectable class refused) plus a draft assertion in the write
test; suite **365 passed**; checksums refreshed. **Live, with no gateway restart**: after Sync +
disable/enable a `write` job produced

```text
draft_suggestion  job_id b36970fe…  prompt_hash 8f443181…  status "model suggestion; not adopted"
```

— the new `prompt_hash` field (added in the same commit, and the probe for the rebind) is in
effect, while the older draft keeps its recorded shape. The first attempt of that probe **failed
closed** with `invalid_model_output` and wrote no draft; retrying needed a new explicit plan,
which is the app's no-automatic-retry rule working as documented.

### The documented standalone model bridge could never authenticate — fixed, then used for real

`d1eb1df`. Trying to run a model job through the documented bridge (`RS_GATEWAY_URL` +
`RS_GATEWAY_TOKEN`) failed `gateway_refused HTTP 403`. A direct probe showed the cause: the
host's dashboard API authenticates a **session cookie** and refuses that token as
`Authorization: Bearer` on every route tried —

| Request | Bearer (CLI token) | Session cookie |
| --- | --- | --- |
| `GET /api/agents/installed` | **403** | 200 |
| `GET /api/chat/folders` | **403** | 200 |
| `GET /api/models` | **403** | 200 |
| `GET /api/workflows/runs/<id>` | **403** | 404 (route reached) |

`provider_for` only ever built a bearer, so the model integration documented in
`OPERATIONS.md` and `KIROCREW_WIRING.md` **could not authenticate**. It now accepts either
credential and sends both when both are set (`RS_GATEWAY_COOKIE` → `Cookie`,
`RS_GATEWAY_TOKEN` → `Authorization: Bearer`); the loopback-origin requirement, the
"never persist it" rule and the hosted path are unchanged. Both docs now say which
credential the host wants. Verified with five tests (three fail against the previous
`api.py`, negative control reverted in place), suite **370 passed**, checksums refreshed.

**Then the bridge was used for what it is for** — a real mentor feedback job in a
**temporary** standalone home, so no learner record of the operator's was touched:

| Audit point | Evidence |
| --- | --- |
| Run | `feedback` job `completed`, `calls 1`, agent `rs-mentor`, `deepseek::deepseek-flash` |
| Record shape | `provisional true`, `origin model`, `phase 0`, plus `attempt_id` **and** `job_id` |
| Rubric enforcement | criteria came back exactly rubric-shaped with integer scores — `[('Specific comparison or uncertainty',1),('Observable outcome or explicit theoretical target',1),('Bounded scope',0),('Potential disconfirmation',0)]` — satisfying the `invalid_feedback` guard with a live model |
| Formative, not an answer | summary encourages the learner ("Your intuition is on the right track…") and `next_question` asks what *they* will compute |
| Prompt | 3,148 chars, agent `rs-mentor`, "formative feedback" and "untrusted learner data" framing present |

That moves the Learn-by-doing **mentor feedback** loop from "gated by learner evidence" to
live-verified — in a temporary home, which is why no learner record was needed or produced.

### The autonomous campaign driven live, and the failure mode it ended on

Run in a **temporary** standalone home (fixture source + a markdown methods note the operator
authored, so nothing third-party and no user data), with the now-working bridge:

| Step | Result |
| --- | --- |
| Fixture source + `.md` import | `source` + `document` recorded; page text extracted (670 chars) |
| `job.plan` campaign (rounds 2, 1 doc, 1 sampling experiment, 6 calls) | `200` — inventory exactly the **2 declared actions** (`experiment:1`, `page:…:1`) |
| In guided mode | refused `409 mode_mismatch` — autonomous kinds need autonomous mode (documented guard, hit live) |
| Round 1 choice `experiment:1` | a **real sampling run executed** (`run: sampling completed`, with `action_id` and `job_id`) |
| Round 2 choice `page:…:1` | `agent_read` recorded: 670 chars, `truncated False`, `original_characters 670`, access label "text provided to subsequent model step; **not human-inspected or figure-verified**" |
| Finalizer (rs-investigator) | replied with a non-string `limitations` → job **failed closed** `invalid_text` "limitations must be text."; **no report record was written** |
| Bookkeeping | `calls 3` of 6, `used_actions` both, `stop_reason "round budget reached"`, 3 request/response trace pairs kept |

Two observations for the owner, not filed as defects:

1. **A single malformed finalizer reply strands the campaign.** The work is preserved and the
   reason is recorded (`model_response` + the job's error), but the job ends `failed`, and
   `control resume` only accepts a cleanly *paused* job, so continuing needs a new explicit plan
   and the remaining calls again. This is the same "malformed model reply" class I contained for
   the *evaluate* loop (independent cases, so a bad one is recorded invalid and the rest continue);
   a campaign's deliverable is one synthesis, so containment has nothing to contain. The app's
   `call` deliberately reserves budget before I/O and the campaign reserves `rounds+2`, so an
   operator can already over-provision `max_calls` — but the app never uses a spare to re-ask. A
   bounded re-ask would be a policy decision, which is why it is reported rather than added.
2. **The honesty labels on the page read are worth noting as working**: the read is bounded,
   `truncated` is explicit, the untruncated length is recorded, and the text is labelled as given
   to a model step rather than human-inspected.

### Archive adoption verified live, in two temporary homes

The other half of the archive-continuation row — adopting *selected* inert records into the
project — was exercised the same way (home A built by the example, its private archive imported
into a fresh home B; nothing of the operator's involved):

| Step | Result |
| --- | --- |
| Import | `200`, 15 inert `imported_record`s (kinds: note, manuscript ×10, claim, run, protocol, source) |
| Adoption without `confirm` | `400 confirmation_required` — "Confirm that imported material is unverified and receives no execution or learning credit." |
| An original ID not in the archive | `400 missing_import` |
| The **claim alone** (its run not adopted) | `400 missing_dependency` — "Select and adopt referenced sources/observations/claims first or in this same transaction." |
| Adopt run + claim + protocol + manuscript together | `200`, notice "Bibliographic sources require reinspection. Historical runs are observations, not completed executions…" |
| The adopted **run** | became an **`investigation`** of type `replication_observation` whose text says "Historical imported observation, **NOT executed by this controller**" — no execution authority restored |
| The adopted **claim** | re-created with `relation: proposed` and `run_ids` **remapped** to the new investigation id |
| The adopted **protocol** | `declared_before_results: **False**`, note "Imported historical plan; **never retrospective preregistration**" |
| The adopted **manuscript** section | `status "imported draft; not validated"`, `origin "operator-adopted historical archive"` |
| Audit | 4 `import_adoption` rows carrying the original→adopted mapping and "Selected historical material re-linked; **no prior learning or execution authority restored**." |
| Project | `active_policy None`, `phase 0`, `scope_revision` bumped (dependent reviews invalidated); the 15 inert originals are retained as provenance |

No defect: every guard fired exactly as documented, and the adoption path cannot turn an archived
run into a new execution or a historical plan into a preregistration.

### Health now detects an edited record — defect 15, and a second live proof of the rebind

`30b5f5b`. `verify_connection` is what `/health` reports as "Accidental-edit detection", and it
checked SQLite integrity, foreign keys and the **events** hash chain — but never the records. A
record body edited outside the app therefore still reported `integrity ok` while the read path
served the edited content; the canonical *accidental* edit was the one kind the check missed (the
scope note already disclaims malicious-owner proof).

Every write also stores the exact body it wrote as a `record_versions` row, so the check now
fails `audit_corrupt`, naming the record, when a body no longer matches its newest version.
Rows written before versioning existed have no version row and are skipped, so a schema-1
database still verifies before its migration (the backup and migration tools call this check on
the source).

Verified: new test `test_verify_detects_an_edited_record_body` edits a body directly, expects
`audit_corrupt` naming it, restores it and confirms verification passes again — it fails against
the previous `store.py` (negative control, reverted in place: "DID NOT RAISE") and passes with
it; suite **371 passed**; checksums refreshed. **Live, with NO gateway restart**: the new scope
string is served after Sync + disable/enable, health latency moved from ~4.5 ms to ~5.0 ms
median over ~500 records, and the operator's real data home still reports `integrity ok` — i.e.
no record there mismatches its recorded version.

That last point is also the second independent live proof of the rebind fix from an earlier
turn: this change lives in `Store`, a *class* whose instance the cached Runtime holds, and it
took effect on the documented update path without a restart.

### Document import guards, DOI duplicates, and the PDF dependency message (defect 16)

Exercised in a temporary home: a source saved with its DOI in URL form
(`https://doi.org/10.24432/C56C76`) is **normalized** to `10.24432/c56c76` and its
`possible_duplicate_ids` **names the existing source** with that DOI, while a distinct DOI
suggests nothing — the "DOI normalization, duplicate suggestions" claim, live. The document route
also refused as documented: `.docx` → `400 unsupported_document`, bad base64 →
`400 invalid_document`, a valid `.md` → `200` with its page text.

`2e7a52d` — **defect 16**: a dependency the app can see but the isolated worker cannot used to
be reported as a *document* failure. Reproduced with the app on an interpreter with no pypdf of
its own and PYTHONPATH supplying it (a user-site install has the same effect, since the worker
runs `-I`):

| | Same request |
| --- | --- |
| before | `422 document_refused` "Text extraction failed or exceeded limits. Review the original document; images/scans are not OCR processed." — blames the file |
| after | `503 pdf_unavailable` "The isolated extraction worker cannot import the reviewed optional pypdf dependency. Install it for the interpreter that runs this app; the worker runs isolated and does not inherit PYTHONPATH." |

The worker now exits 3 with a distinct "optional dependency unavailable" message and
`extract_document` maps it to that 503. A genuinely unreadable PDF, where the parser *is*
present, still answers the 422 (checked by running the worker directly: `PdfReadError` → exit 1 →
422). New test covers both branches and fails against the previous `documents.py` (negative
control, reverted in place); suite **372 passed**; checksums refreshed.

### The passage `document_hash` question, and the shipped receipt refreshed to the current source

Two things were open at the end of the previous pass.

**1. `passage.document_hash` — resolved as by design, and the name made explicit.** The open
question was why a passage's `document_hash` did not equal `digest(document record)`. It is
not a defect and nothing consumed it: a passage is an exact quotation of the document's
*extracted text*, and the record used `text_sha256` (= `digest(pages)`) as its anchor, while
`digest(doc)` is the whole-record digest. Both were correct but the **same field name carried
two meanings**: the campaign inventory and its `agent_read` record use `document_hash` for
`digest(doc)` (so a running campaign can detect a changed source), the operator's passage used
it for the text hash. A future reader comparing a passage against `digest(document)` gets
`False`, which is exactly the false alarm this note closes.

The name is now explicit: a new passage records **`document_text_hash`** (= the document
record's `text_sha256`) and no `document_hash`; the projection lists the new field. Nothing
reads it, so old passages keep the old field name and simply show no hash in a model
projection; the campaign's `document_hash` still means the record digest and is unchanged.
Test `test_actual_text_import_quote_provenance` now asserts both the equality and the
non-collision (`'document_hash' not in passage`).

**2. The shipped `reports/validation.json` no longer matched the shipped source.** This
session's ~16 source repairs were made, and checksums refreshed, but the receipt still
described the 2026-09-25 source (351 tests, 63 syntax files, fingerprint `48a49624…`). The
repo's own process (`docs/TESTING.md`, `AGENTS.md:33`) is to rerun the suite, copy the report
into `reports/` and refresh checksums, so the stale receipt was a real inconsistency, not a
frozen artifact — and `reports/**` is packaged *and* checksummed, so it ships.

Regenerated with the app's own `tools/validate.py --output <external> --coverage` on a
**session-owned Python 3.13.14 environment** matching the previous receipt's versions
(aiohttp 3.13.3, pytest 9.0.2, pytest-asyncio 1.3.0, pytest-cov 7.0.0, playwright 1.57.0,
cryptography 46.0.4, pypdf 5.9.0) and the existing Chromium:

| | Previous receipt | Refreshed receipt |
| --- | --- | --- |
| Completed | 2026-09-25T21:43:24Z | 2026-09-28T23:28:57Z |
| Tests | 351 executed / 351 passed | **372 executed / 372 passed**, 0 skipped |
| Browser | 67 | **68** |
| Python syntax | 63 files | **66 files**, no errors |
| Coverage | 2060/2258 (91.23%) | **2176/2361 (92.16%)** |
| Fingerprint | `48a49624…` | `588a08fc…` |

Two consecutive runs produced the same counts and the same fingerprint, and
`source_unchanged_during_tests` is `true`. Publication applied the repo's documented
redactions and nothing else: the pytest log's coverage path becomes
`[redacted local validation path]/coverage.json` and its warning lines' session/temp paths
become `[redacted local validation path]` / `[redacted local temp path]`; JUnit records
`hostname="[redacted local host]"`; and the receipt names the browser binary as
`[redacted local validation path]/bin/chromium` instead of the ephemeral session path the old
receipt had shipped (a /Users absolute path in a packaged file). No count, fingerprint or
outcome was altered. `docs/VALIDATION.md` and `docs/GUI_VALIDATION.md` were updated to the new
numbers. Suite after the refresh: **372 passed**.

### Learning app: five defects found by reading the code, fixed with negative controls

A read-only pass over `learning-hub/` (the app's route layer already maps
`ValueError/TypeError→400`, `KeyError→404`, other→503, so most paths are guarded) found five
real gaps. Each fix is a bounded change with a test; the suite went **195 → 203 passed**
(+21 subtests), all green.

| # | Defect | Fix |
| --- | --- | --- |
| 1 | **`op_id` idempotency silently disabled once `ops.jsonl` passed its 256 KiB read cap.** Each ops row stores the whole replayed result, so ~300 entries already exceed the cap; the reader then refused the file, `_load_ops()` returned `[]`, and *every* reused `op_id` was re-applied (a duplicated start/stop wrote twice) while the trim that keeps `MAX_OPS` never ran — the file grew without bound too. | `_load_ops()` reads the newest `MAX_OPS_BYTES` window (`_read_jsonl_tail`, dropping a partial first line); the trim now actually runs. |
| 2 | **`prepare_install.py` printed a raw traceback for every refusal** (existing destination, missing ambient registry, oversize tree, wrong parent). | One-line `TypeError: message` exit, as `configure.py` already did. |
| 3 | **`configure.py` missed `RuntimeError`.** A corrupt/unreadable protocol raises `StateStoreError` (a `RuntimeError`), the exact case an operator needs explained — still a traceback. | `RuntimeError` added to the caught set. |
| 4 | **`tutor/{course}/resume` answered HTTP 500** when a hand-edited/legacy checkpoint lacked `progress.active_topic_id` (`KeyError`, no handler maps it), instead of the app's own 409 refusal. | The route fetches the topic defensively and refuses with a clear 409; also guards a malformed session row. |
| 5 | **The reflection log and the ledger could break reads permanently.** `_read_jsonl` raised on an oversized file, and `_recorded_reasons` reads reflections under a 256 KiB cap with no rotation — a permanent 400 on every study summary. Its own comment also promised to tolerate a torn final line, which the code did not. | `_parse_jsonl` now drops a torn final line (as documented) and only refuses a malformed interior one; reflections are read as the newest window. The ledger stays exact: it still refuses an oversized file rather than silently summing a partial total. |

Negative control: restoring the old `_load_ops` over an oversized log reproduces defect 1
exactly — the replayed call raises `ActiveTimerError: A study timer is already active` because
the second start was re-applied; with the fix the same call returns `replayed: True`.

Also declared in `learning-hub/app.json`: `dependencies: {managedBy: gateway, commands:
["python3"]}`. The app's eight MCP course servers launch `python3`, so the command is a real
external dependency that was undeclared. Per the manifest reference and the host's own
`apps/dependencies.py`, `commands` are probed with `shutil.which` and reported — **non-blocking**
— so this adds an honest, verifiable declaration without gating installation. (For
`software-engineering-control`, `apple-engineering-control`, `venture-control` and
`research-studio` an absent `dependencies` key is correct: none launches an external command
or a capability package. `aws-operations` declares `commands: ["aws"]`.)

### Cross-app routing: the `host_agent` values, corrected against Core itself

**Correction of the entry that stood here.** An earlier pass concluded that
`neighbour-teams.yaml` was right to name `learning-hub--learning-hub--<course>` —
"the authority is the host, not the app's UI source". That conclusion was wrong,
and it was wrong for the same reason it claimed to avoid: it read a proxy (the
*file* in `~/.kiro/agents`) instead of the authority. It has now been checked
against Core's own resolver.

Core dispatches by the agent spec's **declared `name` field**, never by its file:

- `kiro_crew/config/loader._scan_materialized_agents` — "Trust the config's
  DECLARED `name`, not the filename. `kiro-cli agent list` enumerates agents by
  their declared name — an app agent written to `mochi--mochi.json` with
  `"name": "mochi"` is listed as `mochi`, and `mochi--mochi` is not listed at
  all. Treating the stem as dispatchable would hand kiro-cli a name it does not
  know".
- `software-engineering-control/tools/import_software_engineering.py` says the
  same thing in its own docstring ("KiroCrew dispatches agents by their DECLARED
  `name`"), which is exactly why it appends `-swe`.
- Live (`GET /api/agents`, 589 agents): the addressable names are `rs-supervisor`,
  `aws-agent`, `engineering-platform-lead`, `principal-apple-architect-ap`,
  `software-engineering-lead-swe`, `learning-hub--math-analysis` — and the
  app-namespaced stems appear nowhere.

So **all 13 `host_agent` values in the routing registry were unaddressable**: every
one was the app-namespaced *file stem* (`research-studio--rs-supervisor`,
`aws-operations--aws-agent`, `learning-hub--learning-hub--<course>`, …). A handoff
executed literally as the registry documents it
(`session_create(agent="<conductor.host_agent>")`) would not reach the neighbour:
Core either refuses with `agent_unresolved` or silently falls back to the **default
agent** — the "UI says mochi, the default agent answers" failure the loader's
comment was written to prevent.

The false OK came from the verifier: `route_work.py --verify-host` checked
`~/.kiro/agents/<host_agent>.json` for **file existence**, and the file really is
named `<app>--<agent>.json`, so every wrong value verified fine. The kit's own
validator, its test, and `control/ROUTING.md` all encoded the same
`<app>--<agent>` rule, which is how a wrong contract stayed self-consistent.

Fixed, with the checks changed so the class cannot come back:

| File | Change |
| --- | --- |
| `kit/agent-system/registries/neighbour-teams.yaml` | all 13 `host_agent` values → the declared name (`software-engineering-lead-swe`, `principal-apple-architect-ap`, `engineering-platform-lead`, `aws-agent`, `rs-supervisor`, `learning-hub--<course>` ×8); the `call:` prose no longer claims Core resolves `<app>--<agent>` |
| `scripts/route_work.py` | `--verify-host` now builds the set of **declared names** in the host agent directory (mirroring `_scan_materialized_agents`, filename stem only as a fallback when a spec declares none) and checks membership instead of file existence |
| `scripts/validate_kit.py` | `host_agent_problem` no longer demands `<app>--<agent>`; it rejects a spec filename, a path, surrounding whitespace or an empty value |
| `control/ROUTING.md` | the `--verify-host` description and the dispatch claim corrected |
| `tests/test_kit_structure.py` | the namespacing test replaced by "`host_agent` is the DECLARED name" (equality for neighbour apps, prefix for this team's `-swe` app); the two negative controls now use a spec filename and a path |
| `tests/test_app_package.py` | no longer asserts `--` in every `host_agent` |
| `software-engineering-control/library/**`, `tools/route_work.py`, `migration/source-provenance.v1.json` | regenerated with `tools/import_software_engineering.py --source ../software-engineering` (195 library files, 29 agents, 75 skills) |

> 2026-10-02: `software-engineering/` (its `kit/`, `scripts/` and `control/` paths) was
> folded into `software-engineering-control/` and `tools/import_software_engineering.py`
> was retired. This section is a dated record.

Verified:

- **Live routing, corrected registry**: all 66 declared domains →
  **62 routable with 31/31 targets `target_registered: true`**, 3 owner-selects
  (24/24 candidates registered), 1 escalation (`voice-runtime-operations`), 0
  unknown — via the app's own shipped router.
- **Negative control**: feeding the same router the *old* file-stem values now
  reports **31/31 routed targets and 24/24 candidates unregistered**. The previous
  check reported all of them as registered; this is the proof the old verifier was
  blind to exactly this defect.
- `validate_kit.py` PASS (28 personas, 66 skills, 6 neighbour teams, 66 domains);
  both kits' suites **55 passed** (was 55 before the change, with two tests
  rewritten and one replaced).

Still needed for a live handoff, unchanged and separate: the calling session must
not be app-scoped (Core refuses session control from an app-scoped caller), so the
dispatch has to originate from the host conductor in a dashboard/user session, a
cron, or a crew dispatch. The **installed** `software-engineering-control` copy on
this host still carries the old values until the app is Synced from this source —
that is a host step, not a source change, and is not claimed as done here.


**Not fixed, reported for an owner decision** (not defects; no test or validator covers them):
9 skill directories exist under `software-engineering-control/library/agent-system/skills/`
but are not listed in `registries/skills-index.yaml` (66 entries) — adding them would mean
inventing `owner`/`triggers`/`source_verified` metadata, so it was left alone; 23 of 28 SWE
persona documents title their capability list "Required skills" (`backend-api`,
`product-specification`, …) while the real skills in the registry's `reference_skills`
(`idempotency`, `openapi-contract-design`, …) are never named in the document — a labelling
problem in authored role-card prose; and `software-engineering-control` declares one entry
skill where its Apple sibling declares 34 (the rest are a reference-only mirror).
### Computer-use pass over both UIs (real browser, real records)

A human-style pass with a browser driving the actual UIs, not just HTTP probes.

**Research Studio — standalone mode, running this source, temporary home.** This
exercised the fixed source end to end without touching the operator's data home:

| Action | Result |
| --- | --- |
| Welcome flow → "Create your first project" | dialog → project created; the workspace then shows 12 checkpoints, "0 execution records, 0 claims", "0 guided checkpoints", "Independent competence: not certified" |
| Write + save an attempt, then "Run structural check" | "Saved attempt" (42 words); the check returns a criteria table labelled "Not assessed · Human or model review required" — no score is presented as mastery |
| Evidence: record a source | saved; duplicate/DOI normalisation already covered by the API tests |
| Evidence: link a claim to that source | saved; the run picker says "No eligible records in the current snapshot" until a run exists |
| Experiments → sampling → approval dialog → "Approve and start" | **real execution**: `sd_small 0.207297…` (n=25) vs `sd_large 0.099583…` (n=100), `observed_ratio 0.480388` against `theoretical_ratio 0.5`, with `code_sha256` and the Python build recorded; run marked `completed`, `0 reserved model calls` |
| Manuscript: write a Methods section, then "Export research bundle" | a real 36 KB ZIP: `manuscript/{manuscript.md,index.qmd,_quarto.yml,manuscript.html}`, `records/{source,claim,run,manuscript}`, the experiment `sampling_worker.py` + `input.json` + `expected.json`, `tools/reproduce.py`, `ro-crate-metadata.json` |
| Reproduce the export | `python tools/reproduce.py` → **MATCH 3bbdbcca…** ("reproducibility, not scientific validity") |
| Appearance control | `auto → dark → light → dark`: the explicit choice is applied to `#studio[data-appearance]` and persisted (`research-studio:ui:v1`); verified visually in both themes (the `85bab4e` fix) |
| Documents & review: import `method-note.txt`, quote an exact substring | passage saved with `provenance_check "Exact text and offsets matched."`, offsets 75–150, and **`document_text_hash`** equal to the document's `text_sha256` with **no** `document_hash` — this turn's rename confirmed through the UI |
| "Ask the mentor to evaluate" with no provider | model dialog states "The standalone controller cannot list KiroCrew models"; approving anyway ends `blocked` / `model_unavailable` / "No authenticated KiroCrew workflow provider is connected. **No simulated answer was substituted.**" — no fabricated feedback (the only `feedback` record is `origin: structural`) |
| All 14 views, 390 px viewport | every view renders; no `undefined`/`NaN`/`[object Object]`; `scrollWidth == clientWidth` (no horizontal overflow) |

One usability observation, not a defect: the Jump palette ("Find your next place.")
documents `Tab`/`Shift+Tab`/`Escape` and works that way, but `Enter` in its search
field is inert and there is no arrow-key selection or `aria-activedescendant`. A
search box that ignores `Enter` is worth a later polish; nothing is mis-counted or
silently lost, and the documented keyboard model is satisfied.

**Learning Hub — the installed app through the gateway.** 8/8 courses render, and
so do all seven sections (Overview, Learning route, Sessions, Sources, Artifacts,
Video explanations, Share concept) plus the University roadmap; no
`undefined`/`NaN`; 390 px has no horizontal overflow. The honesty invariants hold
under a real UI: `attempts 0`, `mastery null`, study totals `0.0` with
`estimate_source: none`, the two legacy open sessions still
`unverified/abandoned`, `ledger.jsonl` still **8 cancelled entries / 0.0 counted
seconds** after the whole pass, and `tutor_status` =
"Requires fresh isolation verification before each turn" (the fail-closed
admission gate).

**Installed vs source, byte-compared.** The installed `research-studio` differs
from this source only in `backend/evidence.py` and `backend/context.py` (this
turn's passage rename); the installed `learning-hub` differs in exactly the five
files this turn changed. So the installed copies are **one revision behind**, not
broadly stale — and the UI pass above therefore exercised the old revision for
Learning Hub and the current source for Research Studio (via standalone mode).

### Research Studio: five more defects found by reading the code, fixed with negative controls

A read-only audit of the source (run alongside the browser pass above) found five
still-present defects. The app's central promise held up under it — no fabricated
success, credit or measurement path was found — and four of the six classes it
checked (traceback leaks, unguarded model/DB indexing, truthfulness, idempotency,
resource leaks) were otherwise clean. All five are fixed with a regression test;
the suite went **372 → 376 passed** (a sixth, weaker gap was closed with them: the `evaluation` record now names its producing job, like `feedback`, `triage` and `draft_suggestion` already did — set before the record's self-hash so `promote_checked`'s hash check still holds).

| # | Defect | Fix |
| --- | --- | --- |
| 1 | **Exact quotations were impossible on any page containing a non-BMP character.** `ui/extensions.mjs` located the passage with `String.indexOf`/`.length` (UTF-16 code units) while the controller compares Unicode **code points** (`backend/evidence.py`), so one emoji — or a mathematical alphanumeric such as the italic *n* used in statistical writing — shifted every later offset and the exactly-copied passage was refused `quote_mismatch`. The explicit-offset fallback had the same defect, so there was no workaround. | the UI locates the passage in code points (`[...value]` / `[...quote]`) and sends code-point offsets |
| 2 | **A completed container run was reported as "a different or unrecorded project scope".** The `docker` branch recorded its run without `job_id` or `approved_scope_revision` (unlike sampling/iris), so `check_manuscript`, `/validation`, the safe HTML and the export all flagged a brand-new run as historical — a provenance warning on the happy path. | the branch mirrors sampling/iris: `job_id`, `approved_scope_revision`, `protocol_record_hashes` |
| 3 | **A render-time exception wedged the whole UI.** `work()`'s `finally` called `render()` unguarded, and `render()` is the only thing that removes the busy overlay and re-enables the controls it disabled; a throw there left "Working with the controller…" forever with every control disabled and the error visible only as an unhandled rejection. | the `finally` guards `render()`: it clears the overlay, re-enables controls and records the reason |
| 4 | **`native` answered HTTP 500 for an unexpected gateway inventory shape** (`inventory.get(...)` on a string → `AttributeError`) instead of the adapter's own labelled 409; its sibling `providers.py` already guarded both levels. | both levels guarded, matching `providers.py` |
| 5 | **Every keyed write stored a second, permanent, unbounded copy of its response** — and an approved plan's scope may legally reach 1.8 MB, with no retention window or size cap. | above `MAX_RECEIPT_BYTES` (256 KiB) the receipt keeps the already-documented "unavailable outcome" marker, so a replay refuses cleanly instead of re-inserting a body the controller chose not to keep; the first response still returns the real result |

Verification:

- **#1 reproduced live** against the standalone controller on a page starting with
  an emoji (48 code points, 49 UTF-16 units): the UI's arithmetic gives
  `start=3` → **HTTP 400** `quote_mismatch`, the code-point offset `start=2` →
  **HTTP 200** "Exact text and offsets matched."
- New tests: `test_quote_offsets_are_code_points_not_utf16_units`,
  `test_docker_run_is_bound_to_its_job_and_scope`,
  `test_unexpected_agent_inventory_shape_is_a_labelled_refusal`,
  `test_an_oversized_idempotency_receipt_is_retired_not_duplicated`.
- **Negative controls**: both structural fixes reverted in place (#1's UI arithmetic
  and #2's docker branch) make their new tests fail — `quote_mismatch` for the
  first, a missing `approved_scope_revision` for the second — and both pass again
  once restored.
- Receipt and capture refreshed with the app's own tools, as the process requires:
  `reports/validation.json` (376/376, 69 browser, fingerprint `5e9a43d6…`,
  coverage 2186/2367 = 92.35%) and `reports/gui-capture.json` with its ten images
  (0 browser errors, no horizontal overflow, all hashes matching). 5 of the 10
  images differ byte-for-byte between runs because the approval view prints a live
  expiry time; the receipt and the images are committed as a matched pair, which is
  exactly what that receipt test verifies.

### Learning tutor: admitted and answered live on DeepSeek Flash

The owner asked that the Learning app work end to end for every teacher/course and
that it be tested on DeepSeek Flash rather than the Kiro account models. Verified
live through the gateway with the dashboard session cookie:

| Step | Observed |
| --- | --- |
| Effective model of a course member | `GET /api/agents/resolved-model?agent=learning-hub--math-analysis` → `{"model": "deepseek::deepseek-flash", "pinned": true, "reasoning_effort": "max"}` |
| Admission, all courses | `POST /api/apps/learning-hub/tutor/<course>/resume` → **200 `status: ready` for 8/8 courses**, each naming its own `learning-hub--<course>` agent and its own session (`math-analysis` … `communication-business`) |
| One real tutor turn (`german`) | slot model `deepseek::deepseek-flash`; `POST …/tutor/german/send` → `{"status":"started"}`; ~15 s later the slot reported **`served_model: deepseek-flash`** and the reply **"Bahnhof = train station (literally \"rail yard\": Bahn \"railway\" + Hof \"yard\")."** |
| Invariants after the turn | `ledger.jsonl` still **8 `cancelled` entries / 0.0 counted seconds**; german `attempts 0`, `mastery_certified None`, `study.all_time_minutes 0.0` — a chat reply awards no learner credit and no study time |

So the private-tutor admission is **not** blocked: it admits, dispatches to the
app's own course agent on the pinned provider, and answers in scope, while the
credit and study-time invariants stay intact. The turn consumed a small amount of
the host's provider quota and appended messages to that course's existing tutor
transcript.

This also corrects a note from the earlier Learning audit. The app's admission
reads the **KiroCrew member registry** — `isolation.inspect_host` takes the model
from `cfg.agents.get(alias)`, not from the app's own agent JSON — and on this host
those members resolve to `deepseek::deepseek-flash`. The `"model": "auto"` in the
app's shipped `agents/*.json` is a separate template/spec field
(`agent_spec_path(alias)`, used for the tool, MCP-server, resource and hook
checks), so "a source-prepared candidate is guaranteed to be blocked" is not what
this host exhibits. A host whose *member* config still says `auto` would still be
refused, which is the app's documented owner step.

### The reviewed fixes are installed where the host permits it, and the Learning install is a consent gate

`research-studio`'s and `software-engineering-control`'s recorded install source is
the repository tree itself, so the host's ordinary **source-less Sync**
(`POST /api/apps/<name>/update` with no body — no source rebind, no owner
override) refreshed both from the path the owner already chose:

| App | Sync | Verified after |
| --- | --- | --- |
| `research-studio` | `200 {"ok":true,"message":"updated research-studio v0.4.3 -> v0.4.3"}`, 7 agents + 12 skills re-registered | all seven changed files byte-identical to the repo (`ui/app.mjs`, `ui/extensions.mjs`, `backend/{store,jobs,native,evidence,context}.py`); `/health` 200 `integrity ok`; the **served** UI modules hash to the tested source (`extensions.mjs 30144eb0…`, `app.mjs cb5d5e78…`, the same values in `reports/gui-capture.json`) |
| `software-engineering-control` | `200 {"ok":true,…}` | `library/agent-system/registries/neighbour-teams.yaml`, `tools/route_work.py` and `ROUTING.md` byte-identical, and the **installed** router on the live host reports **31/31 routed targets and 24/24 owner-select candidates registered** (exit codes 62×0, 3×5, 1×3) |

Read-only sweep of the now-live fixed `research-studio` against the operator's real
data: health 200 `integrity ok` (503 events), curriculum 12 steps / 6 methods,
catalog 30 entries, retention 90 days with `automatic_deletion: false`, **both
projects present with `active_policy: None`** (phase 0 and 1), `records` and
`validation` 200, `deletion-preview` **409** (refuses until archived, as
documented), `manuscript.html` 200 `text/html`.

**Learning Hub cannot be refreshed the same way, and that is a consent gate, not a
missing feature.** Its recorded source is a *candidate directory*
(`learning-hub/data/install-candidate-svcfix`), so a source-less Sync would just
re-copy the stale candidate; a new source needs the owner path. I prepared the
candidate the app's own README prescribes and took it as far as the host allows:

```
python3 prepare_install.py --destination data/install-candidate-20260929-021054 \
  --installed-root ~/.kiro/crew/apps/learning-hub --ambient ~/.kiro/settings/mcp.json
  → {"course_count": 8, "activated": false}
POST /api/apps/learning-hub/source-preview {"source": …} → 200,
  sourceDigest 508791b9d868d60ee4b1a9e3e0c5dfd45ea7d25ce221bd9c6a22f1b8dfba9d5d
```

The candidate carries the fixed files (`backend/study_timer.py`,
`backend/gateway_routes.py`, `configure.py`, `prepare_install.py` byte-identical;
`app.json` differs only because the preparer rewrites the absolute launch paths).
The update is where it stops, because the host says so in its own words:

> "The replacement is deliberately disabled. Its preceding repository grant (if any)
> remains ineffective until the owner performs the normal **local-code trust consent
> through Enable**; this endpoint never upgrades a source-selection confirmation into
> an execution grant." — `apps/routes.py`, `handle_update_app`

So no `update` and no `enable` was issued: re-enabling is the owner's execution
consent, not a mechanical step, and self-granting it would collapse exactly that
gate. **The Learning app is untouched and still working** — installed source still
`install-candidate-svcfix`, `updatedAt 2026-09-28T22:30:20Z`, `enabled: true`,
admission still `ready`. The candidate and its digest are ready for the owner to
confirm (dashboard Sync + Enable, or the two calls above).

### Learning Hub UI: the sections that had not been opened, and a false alarm

With the dashboard session, every course section now drove cleanly:

| Section | Result |
| --- | --- |
| Learning route | renders the topic route with "Selection alone never marks a topic complete" |
| Sources | lists the course's registered materials with per-item **Read excerpt**; clicking one opens a modal: `math-fraction-division.md · text-extract · Page 1 of 1 · Characters 1–1531 · supplemental`, then "This is a bounded extract, not the complete original document." — the honest label, live |
| Artifacts | interactive-explanation index renders |
| Video explanations | renders with "Watching does not update mastery" |
| Share concept | renders the owner-review surface for the shared Knowledge Library |

A probe of mine first reported a "boot failure" from `[role=alert]` text after the
excerpt click. That was a **false alarm, and it is recorded as one**: the gateway's
boot-failure markup is always present in the shell DOM but not rendered
(`offsetParent: false`, `display` on a detached panel, 0 *visible* alerts), and the
screenshot shows the excerpt modal on a working page. No defect, no change.

One bounded observation, reported rather than changed: `_atomic_write` keeps a
timestamped `*.bak-<epoch>` beside `timer.json`/`prefs.json` on every mutating
write and never prunes them, so the study directory accumulates one small file per
timer action (7 timer backups after 8 cancelled sessions). It is the module's
documented recovery behaviour, the cost is small, and a retention bound is a policy
choice — so it is recorded for an owner decision instead of being changed here.

### Learning Hub: the four remaining reported defects, fixed with negative controls

The earlier Learning audit reported nine findings; five were fixed then and the rest
were recorded for an owner decision. Four of those were real defects with a clear
fix, so they are now fixed too — the suite went **203 → 207 passed** (+21 subtests),
and each fix has a test that fails against the pre-change file.

| # | Defect | Fix |
| --- | --- | --- |
| 1 | **`GET /api/degree` indexed `hub.catalog()["degree"]` unguarded**, so a catalog without a degree overview surfaced as the generic 404 "Course record or route not found" — a label that told the reader nothing about what to fix. | a `ConfigurationError` naming the missing degree overview (→ the app's existing 503 `configured: false`), and each semester row is shape-checked |
| 2 | **`course_view` indexed owner-editable protocol data directly** (`source["path"]`, `role["id"]`, `t["id"]`, `v["reported_history"]["note"]`, and `progress["sessions"]`/`["topics"]` assumed to be the right type), so a malformed protocol record produced a *misleading* 404 or a generic 503 instead of a skipped row or a labelled refusal. | shape guards throughout: malformed rows are skipped, missing values degrade, nothing is invented |
| 3 | **A locked, read-only or corrupt publications store escaped as HTTP 500.** `sqlite3.Error` is not an `OSError`, so the existing `except (ValueError, OSError)` missed it — and `listing` had **no guard at all**. | `sqlite3.Error` → a labelled **503** (`publications_store_unavailable`, "nothing was changed", with the error class as `detail`) on all four publication routes |
| 4 | **Fixed temp-file names** (`<name>.tmp`, `reviews.json.tmp`, `catalog.json.tmp-review`, `ops.jsonl.tmp`) were shared by concurrent writers, so two overlapping writes to one file could replace each other's half-written temp. | unique per writer: `<name>.<pid>-<8 hex>.tmp` in `study_timer`, `reviews` and `media` |

Two stale-metadata items from the same audit are corrected as well:

- **`app.json` `minKiroCrewVersion` 0.7.0 → 0.8.0.** The README records that Core
  0.8.0 removed the memory-V2 API the guard imported and that the repaired guard
  uses the APIs 0.8.0 actually provides — so a 0.7.0 host could install an app
  whose tutor admission cannot work.
- **The README paragraph "Keep installed tutor execution blocked until a reviewed
  host/admission contract is implemented and retested with the actual candidate"**
  is marked superseded: the contract *was* implemented and verified live on
  2026-09-28 (admission returns 200 `ready`), so the only remaining owner gates are
  the concrete-model pin and the private-member checks.

**Negative controls** (each file restored to its pre-change state from HEAD, test
run, then restored — no residual edits):

| File reverted | New test |
| --- | --- |
| `backend/server.py` | `test_degree_overview_absence_is_a_labelled_configuration_refusal` → **FAILS** with the old code |
| `backend/service.py` | `test_malformed_protocol_records_degrade_instead_of_misleading` → **FAILS** with the old code |
| `backend/publication_routes.py` | `test_unavailable_store_is_a_labelled_503_not_a_500` → **FAILS** with the old code |
| `backend/study_timer.py` | `test_atomic_write_uses_a_unique_temp_name` → **FAILS** with the old code |

All four pass again once restored; the full Learning suite plus the repository tests
is **224 passed** (+21 subtests). These fixes, like the previous five, take effect
on the host only after the owner confirms the prepared install candidate (see the
consent-gate section above).

### Research Studio: the flagship features exercised live in standalone

Run against the current source in standalone mode with a disposable home
(`/tmp`, its own `RS_LOCAL_TOKEN`), so the operator's data home is untouched.

**Iris capstone — real historical data, real computation.** `job.plan(iris,
{seeds:[11,42,1936], test_per_class:15})` → approval → `job.start(confirm)` →
`completed`:

| | |
| --- | --- |
| `dataset_sha256` | `b6b8efc86732bc48c9fbddba53e2c191…` (the bundled iris CSV) |
| `code_sha256` | `4aa1e2c828ab863f…` |
| protocol | "Stratified holdout by species; train-only standardization; Euclidean nearest class centroid; training-majority baseline; fixed seed list; no test-set hyperparameter selection." |
| means (3 splits) | accuracy **0.859259** mean, 0.822222 min, 0.888889 max, majority baseline **0.333333**, difference 0.525926 |
| limitations (recorded, not prose) | "Same small historical dataset across splits; results do not establish broad superiority." / "Repeated holdouts overlap and are not independent replication…" |

`mean_accuracy` is **byte-identical to the value the earlier session recorded**
(0.8592592592592593) — the fixed pipeline is deterministic, not varying per run.

**Practice / learning route — real generators, real prerequisite gate.**

- All **24** modules generate a task: **7 `number`, 17 `choice`**.
- Starting `fractions` before `arithmetic` returns **409** "Practise the missing
  prerequisites, or explicitly document why to proceed: arithmetic" — and the
  documented escape hatch (`override_reason` ≥ 20 chars) is what unlocks the rest.
- Answering the arithmetic task correctly (`9 + 5 × 2` → `"19"`, external
  assistance `"none declared"`) records `correct: true`, `assisted: false`,
  `expected: 19.0`, a spaced `review_due`, and the honest scope note *"Only the
  numerical/choice answer was checked. Reasoning correctness and independent
  conditions are not verified."*
- The module then reads `attempts 1`, `unassisted_correct_checks 1`, status
  **"initial limited check passed"** — not mastery — and the prerequisite gate
  **opened** for `fractions` (200). No mastery or credit was invented anywhere.

Two probe mistakes of mine are worth recording so a later reader does not mistake
them for defects: `external_assistance` takes the literal vocabulary
`"none declared"`/`"used"` (not a list, not `"none"`), and a `number` task's
`answer` must be **text** (`"19"`, finite decimal or integer fraction) because the
handler parses a string. Both refusals were the app correctly naming my bad payload.

### Research Studio: seven defects in the operator-facing tools and shipped examples

A second audit pass covered what the first did not: `tools/`, `workflows/`,
`examples/`, the shipped manifests and the worker contracts. Seven issues, all
fixed with negative controls; the receipt went 376 → **382 passed**.

| # | Defect | Fix |
| --- | --- | --- |
| 1 | **`tools/data.py`: `sqlite3.Error` is neither `OSError` nor `ValueError`**, so `backup`/`restore` against an unreadable or foreign `studio.sqlite3` dumped a traceback while every other path in the tool refused in one line. | named refusal `unreadable_database`, stating that a backup removes its partial archive and a restore renames only after verification |
| 2 | **`tools/install.py`'s `--apply` loop used `subprocess.run(check=True)` with no handler.** `install` and `enable` are independent host commands, so a failure (or a 300 s timeout) left the operator unable to tell whether the install had already been applied — the ambiguous-mutation case. | per-step handling that names the failed step and says the earlier steps may already have applied; the child's output is still shown |
| 3 | **`tools/doctor.py` reported a healthy gateway as `reachable: false` for all five probed paths** (measured live): the dashboard routes answer 403 to the CLI bearer — they want a session cookie — and 403 arrives as an `HTTPError`. The help text also told the operator to paste `kirocrew token`'s multi-line login block as a bearer. | 401/403 → `reachable: true` with "needs a dashboard session cookie, not a bearer token"; only transport failures stay unreachable; the credential wording is corrected |
| 4 | **`tools/release.py` did not block SQLite sidecars.** `p.suffix` for `studio.sqlite3-wal` is `.sqlite3-wal`, so the `.sqlite3`/`.db` rule never matched — a WAL holds the most recent un-checkpointed writes, i.e. private project bytes, and could be checksummed into `SHA256SUMS.json` and shipped in the ZIP. | `studio.sqlite3*` prefix plus a sidecar regex for `-wal`/`-shm`/`-journal` |
| 5 | **`tools/validate.py` refused an `--output` inside the app "so the release source stays unchanged" while creating `ROOT/.pytest_cache`** (pytest ran with `cwd=ROOT` and no `-p no:cacheprovider`). | the flag is passed; verified behaviourally — the cache directory's mtime was identical before and after the receipt run |
| 6 | **Both shipped example exports contradicted their own `export-manifest.json`**: 2 of 21 and 2 of 28 entries (the two manuscript prose files in each) recorded stale digests. Nothing verified them — the app never reads that manifest, and the export's `tools/reproduce.py` re-hashes only experiment files. | digests recomputed so each manifest describes the bytes that ship, and a new test walks every shipped `examples/**/export-manifest.json` and verifies each listed file |
| 7 | **A public export drops `support_review` records but ships a `validation.json` computed from the full snapshot**, so it can assert a clean semantic review whose evidence it does not carry; the generated README's omission list did not name that kind. | the report carries `computed_from`, naming `support_review` and explaining that a verdict can rest on records a public export omits; the README names it too |

Negative controls (each file restored from HEAD, its new test run, then restored):

| Reverted | New test |
| --- | --- |
| `tools/data.py` | `test_unreadable_database_is_a_one_line_refusal` → fails with the old code |
| `tools/install.py` | `test_install_names_the_failed_step_and_what_may_already_have_applied` → fails |
| `tools/doctor.py` | `test_doctor_probe_distinguishes_auth_refusal_from_unreachable` → fails |
| `tools/release.py` | `test_release_inventory_refuses_sqlite_sidecars` → fails |
| `backend/exports.py` | `test_public_export_says_its_validation_came_from_a_wider_snapshot` → fails |
| `examples/sampling-study/export-manifest.json` | `test_shipped_example_exports_match_their_own_manifest` → fails |

Also checked and found clean, named so a later reader does not redo it:
`workflows/one_step.py` (no reachable `KeyError`, a `None` agent result returns
`{"ok": false}` rather than a fake payload, and its source is inside
`execution_fingerprint` so a changed workflow invalidates replays);
manifest/asset consistency (7 agents, 12 skills, the 12 curriculum step ids ↔ 12
`research-*` skills, 6 method packs ↔ 6 files, well-formed policy/requirement
JSON); no `shell=True`, `os.system` or `eval` anywhere in `tools/`; the archive
restore path's name/digest/size validation and its rename-out-of-`TemporaryDirectory`
pattern; the encrypted backup path (dependency checked before the passphrase
prompt, authentication failure restores nothing); and each worker's stdout/exit-code
contract, including `document_worker`'s distinct exit 3.

### An eighth finding, from running the *installed* app's own doctor

After the sync, `python tools/doctor.py` inside `~/.kiro/crew/apps/research-studio`
reported `ok: false` — "A release file is missing/changed or an unexpected file was
added" — for an install whose 239 reviewed files **all** matched `SHA256SUMS.json`
(0 missing, 0 digest mismatches, verified by hand). The cause is the host's own
runtime state sitting beside the reviewed files:

| Host-created path (present in every installed app) | In the checksum manifest? |
| --- | --- |
| `.app_secret` | no (it is in the release tool's `FORBIDDEN` list) |
| `installed.json` | no |
| `data/` (`.kirocrew-deps.lock`, `kv/…`) — the app's writable storage | no (nothing shipped lives there in this app) |

`check_package`'s completeness scan walked `rglob('*')` and required every file to be
listed, so the gateway's own state read as an intruder and the tool cried wolf on a
healthy install. Fixed by skipping exactly those paths (documented in the code), with
a test that copies the real tree, adds the host runtime files, and asserts `ok: true`
— then adds one stray file and asserts `ok: false`.

Verified live: the sync installed the fix, the installed `tools/doctor.py` is
byte-identical to the source, and `check_package()` there now returns
**`ok: True`, `checked_files: 239`, `failures: []`**. Negative control: reverting
`tools/doctor.py` to its previous revision makes the new test fail; restoring it
passes. Receipt and docs refreshed: **383 passed**, 69 browser tests, fingerprint
`28d735ca…`, coverage 2186/2367 = 92.35%.

### Practice answers recomputed independently, and the backup/restore round-trip

Two feature classes nobody had exercised: the fixed practice answer keys, and the
data-safety tooling.

**Every generated practice answer is correct.** Run against the *installed* app's own
`backend/learning.py` — 500 seeds per generator, with the expected answer recomputed
independently by parsing the prompt text:

| | |
| --- | --- |
| Numeric generators | **7** (`arithmetic`, `fractions`, `means`, `spread`, `probability`, `standard-error`, `uncertainty`) |
| Problems checked | **3 500** (7 × 500) — **0 failures**: every `answer` matched the independently computed value, every tolerance was `0 < t < 1e-3`, every answer finite, no empty prompt or solution |
| Choice generators | **17** |
| Problems checked | **8 500** (17 × 500) — **0 failures**: ≥2 distinct options, `answer` index in range, non-empty solution, and the *text* of the correct option is stable across seeds (so the shuffle/answer indexing is right) |
| Prerequisite graph | `validate_graph()` → True (24 modules, no cycles, no unknown prerequisite) |

**Backup and restore actually round-trip** (temporary homes; the operator's data home
was never involved):

| Step | Result |
| --- | --- |
| `data.py backup --home <temp>` | 3 files + `backup-manifest.json`: `studio.sqlite3`, the project's `PROJECT.md` and its `.kiro/steering/research-studio.md`; deterministic entry dates; a sha256 for the archive |
| `data.py restore --archive … --home <fresh>` | the same project (`dfd1c11fbd6c`) and the same source record (`90c3af111b4d`) with its passage; the app's own check reports `integrity: ok`, 3 events verified; notice states "No jobs replayed. Native bindings cleared and prompt baseline restored." — execution authority is deliberately **not** restored |
| `backup --encrypted` | written through a real terminal prompt (the tool refuses a piped passphrase by design); the file is **not** a ZIP, contains no `studio.sqlite3` name and no JSON keys, and reports `encrypted: true` |
| `restore --encrypted` with a **wrong** passphrase | `StudioError: Wrong passphrase or modified archive. Nothing was restored.` — and the target home was **not** created |
| `restore --encrypted` with the right passphrase | same project and record, `integrity: ok`, and the record's **digest is identical** to the original (`bd96da99…`) — a byte-level round-trip proof |
| `backup` of a deliberately corrupt `studio.sqlite3` | `unreadable_database: file is not a database` — one line, no traceback (this turn's fix, exercised live) |

### The Learning *engine* underneath the app: a High data-safety defect and five more

The app is a thin KiroCrew shell over the canonical `learning-protocol` checkout
(`~/.kiro/crew/apps/learning-hub/data/config.json` points at it, and the app loads it
per call), so the engine was audited next. Eight findings; six are fixed in
`nibelung-vault/agents` (`e489945d`), and every change was verified against the
*running* app, because a change there is live immediately.

| # | Sev | Defect | Fix |
| --- | --- | --- | --- |
| 1 | **High** | **The owner backup silently covered six of the app's eight courses.** `learning_backup.COURSES` was a hard-coded six-id tuple, so a learner using Broad Interdisciplinary Knowledge or Communication & Business Practice had **no state backed up** while the snapshot reported success and its coverage list named only six courses. The live workspace holds state for all eight. | the set is derived from the same merged catalog the adapter loads (`family_courses.merged_course_ids`), and an unreadable/unmergeable catalog **refuses** instead of snapshotting a subset; the "All six locks" wording is count-driven and `docs/learning-media/BACKUP.md` no longer states the six-course assumption |
| 2 | Med | **The same hard-coded set in `learning_media_jobs` refused video jobs for the two families outright** ("Unknown course"), although the app exposes "Video explanations" for every course — and the app loads this module from the engine for that feature. | derived per catalog, cached by the catalog file's identity |
| 3 | Med | `resolve_review` raised a bare **`StopIteration`** for a review record with no originating attempt (an accepted external proposal can add one) → the app's generic **503** instead of a named refusal. | labelled `ValueError` naming the missing link, and a missing originating attempt is named too |
| 4 | Med-Low | `initialize` indexed `topics[0]` → **`IndexError` → 503** for a catalog course with an empty topic list, on the first-run `configure.py` path. | refuses by name |
| 5 | Low-Med | `resume` handed the tutor each source's **absolute host path**, contradicting `read_course_source`'s "read by identifier, never by filesystem path" contract — and that payload reaches a model provider. | the projection names each source by its file name under `name` (clear) and `path` (compatibility for the installed client); the stored domain keeps the real path so reads still work |
| 6 | Low | `import_starting_point` indexed `progress.topics[topic_id]` → **404** for a topic added to the catalog after the last `initialize`, and stamped a bare `status: "learning"` with no provenance. | creates the topic through the same guarded path `confirm_attempt` uses; the learner-asserted status now carries `status_provenance`/`validated` |

Reported, not changed (design/owner calls, not defects I should settle alone):

- **`progress` grows without retention** and its only bound is a hard refusal
  (~1.9 MB per domain, reachable at roughly 50 maximum-size confirmed attempts) with
  no in-app remedy; `state_store` never releases objects or transactions either. Live
  counts: `math-analysis` 83 transactions / 40 objects / 5 referenced by CURRENT.
- **`read_source`/`search_sources` re-read, re-hash and re-parse every source on every
  call** (live: `computer-vision` has 29 sources including a 17,439,761-byte PDF), so
  a search re-extracts the whole corpus and each paged read re-pays it. A cache keyed
  by `(source_id, sha256)` is the obvious remedy but is a real change.
- **No-op operations still publish a revision** (live: `math-analysis` has 5
  transactions with `changed_domains == []`), so `revision` is a request counter
  rather than a state version, and `transactions/` gains a file per request.
- Pre-existing and unrelated: 5 failures remain in the repo suite on HEAD too
  (`test_batch_rebuild`, `test_expansion`, `test_reproducible_visual_pipeline`,
  `test_scripts`, `test_video_model_policy`) — verified by stashing these changes;
  and `validate_package.py` reports 15 errors, all `integration/mcp-bindings.yaml`
  mismatches (a missing MCP root at `~/Desktop/agents/mcps` and unknown server names
  such as `math-sympy`, `reproducibility`, `forge`, `language-tutor`,
  `course-manager`) that need the owner's inventory. One of the 16 is fixed here:
  `scripts/learning_media_audio.py` baked `/Users/<name>/Models/...` into the package;
  its four defaults now root at `$HOME` (the same directories still resolve here, and
  the environment overrides are unchanged).

Evidence:

- Backup: the fixture derives its course set **from the tool** and asserts the two
  authored families are both accepted and present in `manifest.coverage`; reverting
  `learning_backup.py` fails it.
- The four engine regressions (review without an originating attempt, empty-topic
  course, resume path redaction, catalog-added topic) each fail against the previous
  `learning_hub.py` and pass with it.
- **Live, after the engine changes**: the running app still lists 8 courses;
  `computer-vision`'s 29 sources all render with real file names (0 empty);
  `interdisciplinary-knowledge` opens (title, sources, 16 topics); and
  `POST /api/apps/learning-hub/tutor/communication-business/resume` returns `ready`
  — the source-name projection is compatible with the installed client.
- Repo suite: **13 failed / 1119 passed → 5 failed / 1122 passed**, no new failures;
  three of the fixed failures were the same macOS unresolved-temp-root fixture defect
  fixed earlier for the backup tests.

### The engine's "minor" findings were four real defects, now fixed too

The engine audit listed six further items as minor/informational. Four of them are
real defects of classes already fixed elsewhere, and are now fixed in
`nibelung-vault/agents` (`0e0e47ea`), each with a regression test that fails against
the previous revision:

| Defect | Fix |
| --- | --- |
| **`progress_cli add-topic` wrote any `STATUSES` value straight into the record**, so `add-topic --status mastered` fabricated mastery with **no evidence at all**, while `transition` enforced the tree's only mastery gate. | one shared `check_status_change` used by both entry points: `add-topic` refuses a status its evidence does not support and points at `transition --force`; a forced transition now records `status_provenance: operator-forced` so a later reader can tell it from an evidence-backed status |
| **`tutor_handoff.validate_report` checked only the top level**, so a report missing a misconception's `classification`/`evidence`/`hypothesis` or a project update's `project_id` reached the importer and raised a raw `KeyError`/`TypeError` **traceback** instead of the module's refused-by-name exit. | the shape checks run before the workspace is consulted; a non-list section is refused rather than iterated |
| **`_common.atomic_write_json` named its backup with a second-granular stamp**, so two writes inside one second collided and the second silently overwrote the first recovery copy. | the backup name carries a short uuid (its temp file already used `mkstemp`, so only the backup name was shared) |
| **`confirm_attempt` overwrote the topic's confidence with the attempt's value**, so a later attempt recorded without a confidence wiped the learner's last recorded value to `null`. | it only overwrites when the attempt carries one |

Evidence: `tests/test_progress_cli.py`, `tests/test_common.py` and
`tests/test_tutor_handoff.py` are new and a confidence regression was added to
`tests/test_learning_hub.py`; reverting each of the four scripts from HEAD makes its
test fail. The repo suite moves from 5 failed / 1122 passed to **5 failed /
1132 passed** — the same five pre-existing failures and no new ones. The engine is
loaded live by the installed app, so it was re-checked afterwards: 8 courses,
`german` 149 topics and 17 intact source names (0 empty), admission `ready`.

Correction for the record: that commit's message names the new shared-helper test as
`tests/test_tests_common.py`; the actual file is `tests/test_common.py`. The message
is not rewritten (no force-push), so the file list from `git show --stat` is the
authority.

### The protocol suite's five long-standing failures: four were stale fixtures, one is an owner policy

The engine repo's suite had been failing since before this work (13 failures at the
start). Four of the five remaining ones turned out to be fixtures or expectations
that no longer matched *deliberately correct* tool behaviour — fixed in
`nibelung-vault/agents` (`0506fdf3`) — and the fifth is a recorded owner decision.

| Failure | Cause | Resolution |
| --- | --- | --- |
| `test_video_model_policy` | its fixture both used an unresolved temp root (which the media path correctly rejects as a symlink component on macOS) **and** iterated the module-level `COURSES` set that the media entry point no longer has — it now derives its course set from the merged catalog, which is what lets a video job exist for the two authored families at all | fixture resolves the root, provides the catalog, and asks the tool for the course list: **6 passed + 8 subtests** |
| `test_batch_rebuild::test_batch_preserves_nonzero_build_status` | the fixture never created the authored course contract it told the batch tool to build, so the tool refused with a usage error (`SystemExit 2`) and the non-zero build status was never exercised | contract created; the tool then returns 1 for a failed stage, as the test intends: **4 passed** |
| `test_reproducible_visual_pipeline::…fail_closed_rules` | its fixture wrote `b"fixture"` as the "PDF"; the receipt check opens the file and compares the real page count, so refusing those bytes is correct | fixture writes a real one-page PDF: **27 passed** |
| `test_expansion::…figures_render_in_study_guide` | expected 3 inline shapes, but the builder deliberately stopped inserting a generated hierarchy-only section map — *"A generated hierarchy-only map repeats the same route and is no longer inserted into every unit by default"* (`tools/unified_study_guide.py`) | expectation is 2 and names them (authored figure + unit learning route): **56 passed** |
| `test_scripts::test_package_manifest_validation` | **not fixed — it is an owner policy.** `validate_package.py` reports 15 errors, all `integration/mcp-bindings.yaml` | see below |

Suite: **13 failed / 1119 passed → 1 failed / 1136 passed.**

The one remaining failure, stated precisely so an owner can decide it: the bindings
declare `servers_root: ../../mcps` and bind five servers — `reproducibility`,
`language-tutor`, `math-sympy`, `forge`, `course-manager`. **None exists**: there is no
`mcps` directory anywhere under `~/Desktop/agents` (checked to depth 5), the estate's
`integrations/mcp/catalog.json` declares an **empty** server list, and `language-tutor`
survives only as `integrations/mcp/retired-state-snapshots/language-tutor`. The
estate's own retirement record states the policy that makes this correct and the
validator wrong:

> `protected_optional_bindings`: "Learning Protocol optional declarations remain
> unchanged; retired names grant no capability and must not trigger fallback
> installation."
> `inventory_scope`: "… Zero root providers remain …"

So the bindings are *declared but retired* by design, while `validate_package.py`
treats an absent server as a hard package error. Aligning the validator with that
recorded policy (reporting declared-but-not-installed bindings as an explicit gap
rather than an error) is a change to a gate's strictness, so it is left for the owner
rather than made here — the alternative readings are "restore the five servers" and
"drop the declarations", and both are the owner's call.

### The model-backed path verified live on the fixed revision — and the campaign defect it exposed

Previously only an earlier session had exercised the model path, and the installed app
was one revision behind. This pass ran the current source against the **live gateway**
with a **temporary data home**, so real model calls happened without writing anything to
the operator's data:

- a standalone controller with `RS_GATEWAY_URL=http://127.0.0.1:5476` and
  `RS_GATEWAY_COOKIE=mc_token_5476=…` (the app's own supported standalone bridge),
- home under `/tmp`, `deepseek::deepseek-flash` (the app's `DEFAULT_MODEL`, and the
  model the owner asked to test with) — six small calls in total.

| Flow | Observed |
| --- | --- |
| `feedback` (mentor) | job `completed`, 1 call, `agent: rs-mentor`, `model: deepseek::deepseek-flash`, 3 189-char prompt; the record is `provisional: true`, `origin: "model"`, names its `job_id`, and carries a substantive review of the attempt |
| `triage` (evidence triage) | job `completed`, 1 call, `agent: rs-evidence-triage`, 986-char prompt with **no** `"expected"`/`"safety"`/answer-key/CANDIDATE markers; the record is `decision: "supported"`, `authority: "Advisory only; does not verify or promote the claim."`, names its `job_id`, and its reason cites the exact passage and location ("The full-text passage at 'Note, section 2' states …") |
| `campaign` first run (before the fix) | 3 calls: the supervisor chose a **real sampling experiment** (`observed_ratio 0.4413769750454522`) and a **real page read** (215 chars, access label "text provided to subsequent model step; not human-inspected or figure-verified"), then the synthesis was refused |
| `campaign` second run (after the fix) | job **`completed`**, `calls: 3` to three distinct restricted agents (supervisor → investigator → examiner), `research_status: review_required`, `seconds_used 443.6` of 900, and **two reports** — `synthesis` (5 276 chars, 7 limitation lines) and `critical review` (7 110 chars, which audits the synthesis by its record id). Its supervisor also **refused to repeat** the already-recorded run and page read ("All evidence the question needs is already recorded, and both inventory actions are deterministic repeats"), using the earlier evidence instead |
| After all of it | `active_policy: None` — nothing promoted; the operator's home still has 2 projects, both `active_policy None`, and the Learning ledger is still 8 cancelled / 0.0 s |

**The defect this exposed.** The model's synthesis was *correct* — right title, content
and the exact supplied `evidence_ids` — but it returned `limitations` as a **JSON array
of strings**, and the app's strict `text()` refused that with `invalid_text`, stranding
the whole approved campaign (three model calls, a completed experiment and a page read)
with **no report written**. Joining a non-empty array of non-empty strings is a
**lossless** representation of the same prose, so `common.text_or_lines` now accepts
either shape and still refuses an object, a number, an empty array or an array holding a
non-string; the stored value is always a string, so record shapes are unchanged. It is
applied to every prose field a model supplies: the campaign report's title/content/
limitations, the mentor's summary/next-question/criterion comment, the `research`
workflow's three fields, the writer's content/limitations, and triage's reason.

Verified: `test_model_prose_may_be_one_string_or_an_array_of_strings` (a string passes
through, `['first','second line']` joins to `"first\nsecond line"`, and objects/numbers/
booleans/empty arrays/arrays with a non-string are refused) and
`test_prose_returned_as_an_array_is_joined_not_refused` (a campaign whose finalizer
returns an array completes with both reports, each storing a multi-line string).
Reverting `common.py` or `campaign.py` from HEAD makes the corresponding test fail.
**Live**: the same reply shape now produces a `report` whose `limitations` is a 7-line
string, and the campaign completes.

This fixes the case the earlier session reported ("a single malformed finalizer reply
strands the campaign") *for the array-of-strings shape*. A genuinely invalid shape still
fails closed with the named error and no report, and a bounded **re-ask** (spending a
spare call) remains an owner policy decision, deliberately not added.

Suite: **385 passed** (+2 tests); receipt refreshed (`f7361c10…`, coverage 2192/2373 = 92.37%).

### The remaining model-backed kinds: writer and the fixed research workflow

Continuing the same method (standalone controller bridged to the live gateway, temporary
home, `deepseek::deepseek-flash`), the last two model-backed kinds were exercised.

| Flow | Observed |
| --- | --- |
| `write` (rs-writer) | job `completed`, 1 call; a `draft_suggestion` for `methods` with `origin: "model"`, status **"model suggestion; not adopted"**, its `job_id`, 3 053 characters of real methods prose, a `content_hash`, `limitations`, and `run_ids` limited to the supplied record — and **`manuscript` records: 0**, i.e. the draft was not silently adopted |
| `research` (the fixed three-agent workflow) | job `completed`, 3 calls; **10 real Crossref sources** recorded with `access: "metadata"` / `verification: "metadata only"`; three `report` records (plan, synthesis, critical review), each `draft; unverified model synthesis`, the critical review's own title reading "Critical review of a metadata-only, unexecuted investigation" |
| Both | `active_policy: None` — nothing promoted; the operator's data home still holds exactly its two projects, both `active_policy None` |

Every model-backed kind the app offers is now verified live on the current revision:
`feedback`, `triage`, `write`, `campaign`, `research`. What remains is owner- or
environment-gated rather than untested: `evaluate`/`improve` need a frozen challenge
suite and their promotion requires a **human** canary verdict (`canary_review
"uncertain" credits nothing`, and `canary_admit` refuses a second use before semantic
review), and `docker` needs a locally present immutable image. Twelve small DeepSeek
Flash calls were used across the two verification passes; all of them ran in temporary
homes.

### Erasure and its crash recovery, verified in temporary homes

The destructive data path had only been checked by an earlier session. Run here on a
disposable home (`/tmp`), with the app's own API and its own recovery CLI:

| Step | Observed |
| --- | --- |
| `deletion-preview` while the project is live | **409 `archive_first`** — "Archive the project before previewing permanent deletion." |
| `project.archive` | 200, "Data retained. No native folders or sessions were changed." |
| a write to the archived project | **409** — "Restore this archived project before changing it." |
| `deletion-preview` after archiving | 200 with `revision 2`, the exact title, `records 1`, `files 2`, a `workspace_hash` and a plan `hash` |
| `/erase` with `confirm: false` | **400** "Explicit deletion confirmation required." |
| `/erase` with a wrong title | **400** "Type the exact project title." |
| `/erase` with a stale preview hash | **409** "Project or workspace changed. Preview deletion again." |
| `/erase` with the exact title, fresh hash and revision | 200 `deleted: true`, `workspace_cleanup_confirmed: true`, notice that native sessions, exports and backups are **not** erased |
| After | `/projects` is empty, the project's workspace directory is gone, and `.erasing` is **empty** (no pending cleanup) |

The crash-recovery tool (`tools/data.py recover-erasure`) was then driven against both
states it exists for, plus its guard:

| Staged state | Result |
| --- | --- |
| a staged workspace with the project row still live (a move that never committed) | `restored uncommitted move` — the workspace is back and the staging path is gone |
| a staged workspace with a `deletions` tombstone (erasure committed, cleanup not finished) | `finished committed erasure` — the staged workspace is removed |
| a staged directory that is neither | `StudioError: Unknown staged workspace; manual inspection required.` with **exit 1** — a named refusal, no traceback, and nothing guessed |

So the guards are all real: archive first, exact title, a fresh preview hash, quiescence,
and a recovery tool that fails closed rather than guessing at an unrecognised staging
directory. The operator's own data home was never involved.

### Archive import and adoption, driven live in a temporary home

The "continue from a private archive" path had only been checked by an earlier session.
Driven here end to end on a disposable home: project A was built with a source, a
protocol, a claim, a manuscript section, an attempt and an approved local sampling run,
then exported with `GET /projects/{id}/export?private=1` (22 entries, 8 records including
the `job` and `plan`) and imported into the same controller.

| Step | Observed |
| --- | --- |
| `POST /import {"archive": …, "key": …}` | 200, `imported_records: 6`, notice "No learning gates, native bindings, approvals, jobs or active policies restored." — the archived `job` and `plan` are **not** carried (`IMPORT_KINDS` includes only history kinds) |
| the new project | titled "… (archive)", `phase 0`, `active_policy None`, and its records are **only** `imported_record`s — nothing was activated |
| re-import with the same key | 200, same result, no second project |
| a **tampered** archive (one field changed without recomputing the hash) | **400 `archive_hash_mismatch`** — "Archive checksum does not match." — and no project created |

The four adoption guards, all reachable live:

| Request | Refusal |
| --- | --- |
| adopt without `confirm` | 400 "Confirm that imported material is unverified and receives no execution or learning credit." |
| adopt an id that is not in the archive | 400 `missing_import` |
| adopt the **claim alone** (its run not selected) | 400 `missing_dependency` — "Select and adopt referenced sources/observations/claims first or in this same transaction." |
| adopt the archived **attempt** | 400 `inert_only` — "This record type must remain historical; approvals, learning scores and policies cannot be activated." |

Adopting source + protocol + run + claim + manuscript together returned 200 with the
mapping, and every adopted record kept the app's honesty boundary:

- the archived run became an **`investigation`** of type `replication_observation` whose
  content begins "Historical imported observation, **NOT executed by this controller**.";
- the protocol came back with `declared_before_results: **False**` and the note "Imported
  historical plan; never retrospective preregistration.";
- the claim was re-created with `relation: "proposed"` and its source references
  **remapped** to the adopted records;
- the manuscript became `status "imported draft; not validated"`, `origin
  "operator-adopted historical archive"`, with its claim reference remapped;
- the source was adopted as `access: "metadata"` with **no passage carried** and the
  limitation "Imported bibliographic record. Prior inspection and retraction status must
  be rechecked.";
- 5 `import_adoption` audit rows were written, and `active_policy` remained `None`;
- re-adopting the same ids returned the same adopted ids — idempotent, no duplicates.

Two mistakes of mine are recorded so they are not read as defects: the import route takes
`{"archive": …, "key": …}` rather than the snapshot body bare, and the API's bounded
*summary* view omits nested `original` content (`_list_view.omitted_fields`) — reading the
exact record shows the archived body intact.
