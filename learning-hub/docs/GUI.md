# Learning Hub GUI

**The GUI is zero-build ES modules: `ui/index.mjs` is a thin React adapter for the
KiroCrew host, and everything else is a framework-free DOM app in `ui/app/`. There is no
`package.json`, bundler or `dist/`; the files in `ui/` are what the host loads.**

Built in R13 (items A2, B4, C2; checked end to end by D1). It replaced the old React/TSX
UI, which was deleted with a backup (C2: 65 files).

## How it loads

- `app.json` `ui.entry` is `index.mjs` (relative to `ui/`). The host import map supplies
  `react` and `@kirocrew/app-sdk` to `index.mjs` only; `ui/app/**` has no bare imports.
- `index.mjs` injects `app/lh.css`, then calls `mountLearningHub(el, {api, host: true})`
  from `app/main.mjs`, passing `useAppApi()` as the transport (`get(path)`,
  `post(path, body)`, both with `{redirect: 'error'}`) and following `useTheme()`.
- Outside the host (tests, the D1 journey) the same `mountLearningHub` is called with
  any transport of that shape.
- Nothing under `ui/app/` may be named `data`, `output` or `preview`:
  `prepare_install.py` drops those names from the install candidate.

## Screens

Tabs: Home, Degree, Modules, Study, Tutor, Practice, Progress, Library, Content studio. Side links:
Notes, Sources, Owner tools. Guided Study is an inline card in Tutor chat, not a
separate tab or surface. The registry is `app/views/index.mjs` (F9: each view module
exports `mount(el, ctx) -> dispose`, `ctx = {api, store, navigate, render, dialog,
toast}`; a missing module shows a plain "not built yet" card).

- **Home**: degree position, next step, course progress line, weak spots (B1's
  weak-areas record).
- **Degree**: completed and remaining credits, elapsed calendar, recorded focus time,
  required study time at 25–30 workload hours per CP, observed and required credit rates,
  the linear forecast, passed/enrolled/pending modules, streak and the daily minimum.
- **Modules**: all six handbook semester groups, with 50 unique modules and their CP,
  workload, assessment type, prerequisites, source pages and current transcript status.
  Fixed-core modules and semester-5/6 catalogue options are labelled separately; eight
  shared options are counted once, and recognised equivalents add no duplicate credit.
- **Study**: one section of the published guide at a time, with focus box, hints and
  answers inline, glossary popover, diagram zoom, section tick, Listen (browser voice).
- **Tutor**: one conversation. Tutor chat renders tutor rows through the server renderer (math as MathML, tables,
  highlighted code); artifacts made during a turn attach to its reply; drafts and
  the delivery lock survive view and course switches. Guided Study is a five-phase
  saved Study Loop rendered inline below the transcript while the composer stays
  available. It has a progress rail, matching warm-up, the real Study Guide in
  a side panel, one-question-at-a-time tutor dialogue, a linked quiz and a summary
  built from recorded evidence. Warm Up shows correct/wrong feedback and must be
  checked before Reading; its answer key stays server-side. Phase controls submit
  events; they do not write phase state directly.
- **Clear starts and recovery**: Home exposes Guided Study and Mock Exam directly.
  Its Guided Study action opens the inline loop inside Tutor. Guided Study
  labels selection as setup before phase one. The progress rail stays beside the
  guide on wide panes and stacks with container-width queries in embedded panes.
  Mock exams autosave drafts and reopen from Practice after a reload.
- **Practice**: quiz and flashcard popups (native `<dialog>`) for a section, a unit or
  the whole course, built from the guide or written by the tutor. Six formats use
  native radios/checkboxes/text areas, Learning Hub's grouped custom listbox for
  selection and matching, and keyboard Move up/down controls; extended formats
  submit to the server for grading. Installed Practice reads the published learner
  view, not the authoring contract omitted from the install candidate.
- **Progress**: time studied, one server-side target model (weekly, 30-day, plan per
  topic), the focus timer.
- **Library and Course Radio**: videos, podcasts, images, documents and imported files,
  grouped by course, unit or section. Add content uploads through KiroCrew's authenticated
  file route and stores a verified app-owned copy. Audio and video play in-app; documents
  open or download. Podcast episodes are generated on demand, with speed, download and
  transcript-to-audio seeking.
- **Content studio**: one row per content backend with its state pill, detail and a
  copyable fix. A ready maker's one action opens the Write dialog: choose the part of
  the course, write a short brief, pick the model that writes the script, then read the
  script and **Approve & generate** or **Ask for a change**. Output is a "candidate"
  until reviewed. "Explain it differently" offers 7 styles.
- **Notes**, **Sources**: own notes per section and course; search and read course
  sources in 12,000-character chunks. Both render through the same server renderer.
- **Owner tools**: Share concept and review of generated material.

URL state is the hash `#/<course>/<unit>/<section>/<view>`; views stay mounted when you
switch. Themes: light, dark, auto, with `--lh-*` tokens in `app/lh.css`; WAI-ARIA tabs
with arrow keys; skip link; reduced-motion and forced-colors rules.

## Responsive layout

`lh.css` is a container-query layout, so it follows the width the KiroCrew gateway
actually gives the app rather than assuming the whole browser window belongs to it.

- Up to 1080 px, the persistent course rail is replaced by a fixed off-canvas drawer.
  It contains all nine tabs and all three side views in a compact two-column mode grid,
  closes from its own button, Escape or the scrim, and marks the closed tree inert.
- The phone top bar is one row: navigation, search, appearance and focus. The course
  title and sticky tab strip begin immediately below it; the duplicate brand block is
  visible only inside the open drawer.
- Peer sections use responsive grids rather than one unbounded stack. Home becomes a
  two-column bento at tablet width, compact metric groups use two columns on a phone,
  and saved sets, Library items, Practice/Studio/Owner sections widen into grids when
  their pane has room. Long tables keep their own horizontal scroll wrapper.
- Native dialogs become bottom sheets capped at `92dvh`; actions stay reachable at the
  sheet foot. Tutor settings and other popovers measure the available space, place above
  or below their trigger, and scroll internally. Coarse-pointer controls reach a 44 px
  minimum and all form fields use the 16 px iOS focus floor.

## Routes the GUI calls

All paths are built in `app/api.mjs` (ids validated and encoded there).

- `API_BASE = /apps/learning-hub/api`: the permission-scoped App Kit API, proxied and
  signed to `backend/server.py` (`X-KiroCrew-Proxy` HMAC, `KIROCREW_PROXY_SECRET`).
  Course records, study, and the F7 routes: `GET /courses/<id>/outline`,
  `GET /courses/<id>/study/<section>`, `POST /render`, `GET /courses/<id>/weak-areas`,
  `GET /tutor/proposals`, `POST /tutor/proposals/<pid>/{accept,dismiss}`,
  `GET|POST /courses/<id>/practice`, `POST /practice/cards/<cid>/review`,
  `POST /practice/assessments/grade`, `GET|POST /study-loop/<course>`,
  `POST /study-loop/<course>/<loop>/event`,
  `GET|POST /courses/<id>/library-resources`,
  `GET /courses/<id>/library-resources/<resource>/file`,
  `POST /courses/<id>/library-resources/<resource>/delete`,
  `GET /content/backends`, `POST /courses/<id>/content/jobs`, `GET /content/jobs/<jid>`,
  `GET /content/jobs/<jid>/files/<role>`, `POST /content/jobs/<jid>/review`,
  `GET /courses/<id>/content`.
- `GATEWAY_BASE = /api/apps/learning-hub`: KiroCrew gateway hooks for tutor
  resume/send and publication (`backend/gateway_routes.py`).
- `/api/chat/slots/<slot>?limit=200`: the host's own transcript read.

## Settings and stored keys

The GUI has no config file. Its fixed settings and the browser keys it writes:

- `mountLearningHub(..., {timeoutMs})`: every request times out into a retry card;
  default `30000` ms.
- Tutor polling (`app/chat.mjs`): `POLL_ACTIVE_MS = 1500` while a turn runs,
  `POLL_IDLE_MS = 5000` when idle (stops when the view is hidden and quiet),
  `TRANSCRIPT_LIMIT = 200`, `MAX_WAIT_MS = 180000` before "the tutor has not answered".
- `POST /render` batches stay under the server's 128 KiB body cap (90,000 characters
  per request); text over 200,000 characters is flagged, never cut silently.
- Browser storage: `learning-hub:ui:v1` (theme), `learning-hub:notes:v1…` (notes),
  `learning-hub:study-done:v1:<course>` (section ticks),
  `learning-hub:tutor-draft:v1:<course>` (tutor drafts),
  `learning-hub:tutor-offers:v1:<course>` (what happened to each tutor offer) and,
  in `sessionStorage`, `learning-hub:pack-fired:v1:<conversation>` (a session pack
  already offered). Nothing else is stored, and
  notes never reach the course record or a tutor.
- Tests only: `LH_UI_SHOTS=<dir>` keeps the browser tests' screenshots.

Weak spots and proposals come from the backend engine, configured in
`<app data>/tutor/config.json` (written with these defaults on first use):
`weights` (`miss_rate` 0.25, `assisted_share` 0.10, `stage_gap` 0.15, `open_items` 0.15,
`overdue` 0.10, `staleness` 0.10, `low_confidence` 0.05, `card_lapse_rate` 0.10),
`min_scored_attempts` 2 (fewer is "insufficient evidence"), `recent_attempts` 10,
`unconfirmed_weight` 0.5, `staleness_days` 14, `open_items_cap` 3, `label_weak` 0.4,
`label_watch` 0.25, `max_proposals` 3, `assisted_threshold` 0.5,
`stage_up_max_miss` 0.34, `repeat_miss_count` 2. The weights and thresholds are B1's
choice and are untested against real attempt volumes.

## Tests (from `learning-hub/`)

```bash
node --check ui/index.mjs                                   # and each ui/app/**/*.mjs
python -m pytest tests/ui/test_ui_shell.py -q -p no:cacheprovider        # A2 shell
python -m pytest tests/ui/test_ui_reader_chat.py tests/test_render_bridge.py -q -p no:cacheprovider   # B4
python -m pytest tests/ui/test_ui_practice.py -q -p no:cacheprovider     # C2
python -m pytest tests/ui/test_e2e_journey.py -q -p no:cacheprovider     # D1 journey
```

The first three drive the real modules over `file://` in Chromium with an in-page
fixture API (`tests/ui/harness/`). The journey drives them over loopback HTTP against a
real `server.py` child process on a temp root (B2's fake content backends, a scripted
tutor), through open course, study, tutor, quiz, weak spots and content studio. Every
browser test asserts 0 console errors and 0 non-local requests; Chromium is skipped with
a reason when none can be launched.

`tests/ui/test_mobile_responsive.py` opens every view at 390 and 810 px, checks 320, 402,
430, 810 and 1080 px for horizontal overflow, exercises the drawer's complete mode list,
and measures the course dialog, quiz sheet and Tutor-settings popover against the viewport.

## Known issues

Fixed by D1 (2026-10-02), each with a regression test:

- Home weak spots went stale within a page (Home stays mounted while hidden). Home now
  re-reads them each time it is shown again and keeps what it shows if that read fails
  (`app/views/home.mjs`; `test_ui_practice.py::test_home_re_reads_weak_spots_each_time_it_is_shown_again`).
- Practice could miss a brand-new proposal on the first visit: the proposal list was
  fetched in parallel with the weak-areas read that creates it. The list is now read
  after it (`app/views/practice.mjs`;
  `test_ui_practice.py::test_first_practice_visit_lists_the_proposals_weak_areas_just_made`).
- Concurrent backend requests could 404: `backend/service.py` `load_hub` pops
  `state_store`/`tutor_handoff` and re-runs the adapter on every request, and two at once
  raised `KeyError`. A module-level lock now serialises that step
  (`tests/test_load_hub_race.py`).

Fixed by R14-Y (2026-10-02), each with a regression test that fails on the old code:

- **Windows 503s on weak areas.** Every weak-areas read rewrote
  `data/tutor/weak-areas.json`, and on Windows an `os.replace` over a file another
  thread has open raises `PermissionError`, which `server.py` answers 503
  (`race_http.py`: 15 of 75). A read that changes nothing now writes nothing, and
  every read and replace of the store's whole-file JSON (`config.json`,
  `weak-areas.json`, practice sets) and the proposal appends run under one lock,
  `practice.STORE_LOCK` (`backend/practice.py`, `backend/tutor_engine.py`;
  `tests/test_tutor_store_concurrency.py`). The same lock stops two practice-set saves
  at once from dropping a set. It covers one process, which is how the app runs.
- **Order-dependent tests.** A synthetic protocol's `scripts/` left on `sys.path` made a
  later real `load_hub` import the synthetic `state_store` (3 errors in a full run).
  `load_hub` now moves the configured `scripts/` to the front every time
  (`test_engine_sibling_reload.py::test_load_hub_prefers_the_configured_protocol_over_an_earlier_one`),
  and `tests/conftest.py` restores `sys.path` and the protocol modules after each test.
  `tests/test_isolation.py` puts `backend/` on `sys.path` itself, so it runs alone.

The tutor's **Open in full chat** action carries its app-owned session into KiroCrew's
native chat, whose composer supplies attachments and dictation. Focus mode hides the
course tree, header and tabs while keeping the active view mounted. The notes formatting
toolbar and reopen-a-session-by-ID field remain intentional gaps. The model picker is no
longer a gap: the tutor bar and the studio's Write dialog share the host's list.

## NOT CHECKED

- The live KiroCrew host: import-map names, `useAppApi().get(path, opts)` accepting
  `{redirect: 'error'}`, `useTheme().mode` values, whether the dashboard uses the URL
  hash, and the host CSP for `adoptedStyleSheets` (a `<style>` fallback exists, not
  exercised).
- The host slot read and the gateway tutor routes: exercised through a harness fixture
  (B4, C2) and the journey's scripted tutor (D1), never against the real gateway.
- That an app agent receives the `@kirocrew-dashboard` folder tools, and that the
  per-tool `@learning-hub:conductor/<tool>` form in `allowedTools` is honoured.
- Real media: no audio, video or subtitles were played (no ffmpeg or `say` here); a
  `<track>` against the real `text/vtt` reply is not loaded in any test.
- Narration-job playback for Listen (Listen uses the browser voice), and real speech
  output and voices on the Mac.
- German and Python guides were rebuilt from their authored contracts and published with
  `COVERAGE OK`; the live API now reports all nine course outlines as `ready` with
  `source: published`.
- The clipboard in headless Chromium (Copy buttons may report either result).
- Physical iPhone or iPad Safari. Responsive behavior is covered in Chromium at the
  target CSS widths, including the live gateway host; screen readers and non-Chromium
  engines remain separate acceptance work.
