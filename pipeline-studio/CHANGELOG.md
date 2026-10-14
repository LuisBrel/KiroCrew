# Changelog

## Unreleased - manifest fix: the page is mounted again (2026-10-13)

No code, engine or tool change (`engine/` and `engine.bundle` untouched, still e84f421);
version stays 2.2.0.

- `app.json` `ui` now carries `"entry": "dist/page.mjs"` beside the page that already named
  the same bundle as `ui.pages[0].entryPoint`. KiroCrew's dashboard mounts an app page from
  `manifest.ui.entry` only -- `ui.pages[].entryPoint` is validated (path traversal is
  rejected) but no host surface imports it, and the app's declared route
  (`/pipeline-studio`) is not a dashboard route either. Without `ui.entry` the app host took
  the "agents and skills but no visual interface" branch, so opening Pipeline Studio showed
  a placeholder and the studio page never ran, while the backend and every asset stayed
  healthy. Fixed on the live install and in this source: the served URL
  (`/apps/pipeline-studio/ui/dist/page.mjs`) already answered HTTP 200.
- `SHA256SUMS.txt` re-listed for `app.json` (the manifest is read per dashboard request, so
  the fix needed no gateway restart).

## Unreleased - round-2 audit fixes (2026-10-08)

No tool granted or removed (the `mcpTools` declaration now names the tools the agents
already held) and no engine change: `engine/` and `engine.bundle` are untouched
(still e84f421). Version stays 2.2.0 until the next release.

- Tests: `tests/conftest.py` turns bytecode off for the test process and every child Python
  it starts. The UI tests import `engine/pipeline` in-process, so a run wrote
  `engine/pipeline/__pycache__/*.pyc`, and `test_the_engine_folder_is_exactly_the_bundles_head_tree`
  then failed on files the engine does not ship. New check:
  `test_the_suite_writes_no_bytecode_into_the_engine`.
- Run controls on Windows: the 501 `run_controls_unavailable` body now carries a `detail`
  sentence (what is needed, and that every view still reads). The page's locked state reads
  "Run controls need macOS or Linux: this PC (win32) cannot start, save, edit or retake. Views
  still work." The page's gated-route list gains `POST /assets/create` and `POST /assets/reuse`,
  which the backend has gated since R31 P10; a new test keeps the two lists identical.
  Windows run controls themselves are not possible without engine changes (the engine's
  session runner and process control need `fcntl` and process groups).
- studio-director: rule 6 told it to `work_report status=question`, a worker tool it never
  held; it now asks Luis the gate itself and records the answer in its ledger.
- pipeline-studio-conductor: its prompt said the repository path was required; since 2.2.0
  the bundled engine is the default. Its `fs_write` now carries a deny list (credential
  paths plus `~/.kiro/agents`, `settings` and `steering`); every write still asks first.
- `app.json` `permissions.mcpTools` lists all eight MCP tools the agents hold (it listed two).
- Production tab: the quote note no longer says a paid launch needs "app integration"; it
  names the existing-approval check that admits the launch.
- Engine changelog: `engine/CHANGELOG.md` stops at 2026-09-22 and is left as shipped (it must
  match `engine.bundle`). The engine's R27-R31 work (Video Pipeline Studio 0.3.7/0.3.8 moves,
  storyboard and compare, Phase 5 assets, Phase 7 spend caps, Phase 9 audio, Phase 10
  packaging and publish drafts, Phase 11 analytics, the R31 K parallel DAG and generation
  cache, the R31 Q dashboard retirement) is recorded in this file's 2.0.0-2.2.0 entries and
  in the bundle's own history: `git log main` in a clone of `engine.bundle`.
- Carried list, now with the reason each stays open: native aiohttp port of the moved
  handler (it rewrites the signed-proxy check, verifiable only on a live install); exposing
  max_parallel and the generation cache (needs the engine's studio_control to accept them
  and a Mac to verify a run); an app-scoped MCP tool for the director (needs installing into
  KiroCrew); a consent record/change route (consent stays Luis's act, recorded in the asset
  file); `pipeline-failure-watch.py` (a scheduled watcher, so an install); an asset-list index
  (the used-in scan lives in the engine's `pipeline/asset_registry.py`, so it is an engine change).

## 2.2.0 - 2026-10-07

R32: Pipeline Studio and video-pipeline are one app. The engine (the video-pipeline
repository at e84f421, Apache-2.0) ships inside the app in `engine/`, and the backend
uses it when nothing else is set. No permission changes from 2.1.0.

- The repository setting is optional: `data/config.json` `"repo"` wins, then
  `PIPELINE_STUDIO_REPO`, then the bundled `<app>/engine` (found from the backend file's
  location). A setting that names a missing folder, or an unreadable config file, is still
  an error and never falls back to the bundle. The studio's `pipeline_root` must still
  name the same folder as whichever wins.
- `engine.bundle`: the engine's whole history (82 commits, main plus the r27-r31 delivery
  branches). KiroCrew's install copy drops every `.git` folder, so this file is how the
  history ships.
- `pytest.ini`: the app's own pytest collects `tests/` only, never the engine's suite.
- `SHA256SUMS.txt` lists `engine.bundle` and skips `engine/`; the new
  `tests/test_bundled_engine.py` checks `engine/` against the bundle's head tree file by
  file.
- On the Mac, run controls still need the engine's registered git checkout (the engine
  checks `.git`, `origin` and its canonical root on every helper call): README, Engine.
- `scripts/sync_engine_checkout.py` (stdlib only): the app's updater for that checkout.
  It fast-forwards `main` to `engine.bundle`'s `main` and refuses, changing nothing, a
  dirty tree, another branch, a diverged or ahead main, a missing or foreign origin, or a
  folder that is not the engine's canonical root; never force, reset, stash or push.
  Tested in throwaway repositories (`tests/test_sync_engine_checkout.py`).

R31: the Production studio gains Gates & review, Publish and Analytics tabs, and the
studio API gains the Phase 9-11 routes. Every new route that writes, launches or posts
is GATED (501 on a host without the run-control features) and has a line in
`docs/SECURITY-POSTURE.md`; the new reads are signed. No permission changes from 2.0.0.
**YouTube upload is OFF by default**: it stays refused until `data/config.json` holds
exactly `"youtube_upload_enabled": true`, and then each post still needs its own
confirmation of the exact draft sha256.

- U (Phase 12): run controls are matched by a `data-run-control` attribute, the
  duplicated chrome is gone, History's Refresh is a gated read, the tablists share
  `production/tabs.mjs` (aria-selected, arrow-key roving), one copy of each module.
- T6 (Phase 6): `POST /studio/storyboard/shot-asset` (gated) turns a storyboard shot's
  asset chip on or off; storyboard run controls carry `data-run-control`; stage gates use tabs.mjs.
- A9 (Phase 9): `GET /studio/voice-consent` (signed read) lists each voice asset's consent status.
- Q: `GET /studio/gates`, `POST /studio/gates/decide`, `GET /studio/review-queue`,
  `POST /studio/review-queue/decide`, `GET /studio/review-queue/media` (all gated): the
  engine's gates and the A/V review queue, moved from the retired repo dashboard.
- G: the Production studio's Gates & review tab over Q's five routes (Continue / Modify /
  Reject a gate; play a candidate only when its bytes match the queue entry; decide it with
  the full checklist).
- P10 (Phase 10): `POST /studio/assets/create` and `POST /studio/assets/reuse` (gated; no
  character or voice asset is created here); `POST /studio/packaging/build` (gated; local
  LM Studio writer only, refused until one is bound); `POST /studio/publish/draft`,
  `POST /studio/publish/confirm`, `POST /studio/publish/upload` (gated; upload off by
  default) and `GET /studio/publish/drafts` (signed read); the Production studio's Publish
  tab and the read-only Publishing > Publish drafts view; disclosure-check reports C2PA as
  NOT CHECKED; app.json names the YouTube upload as the third reason for `network`.
- L11 (Phase 11): media answers stream in 1 MiB pieces (a file that changes mid-stream is
  cut short, never completed); `GET /studio/analytics` (signed read) and
  `POST /studio/analytics/normalize` (gated) with the Production studio's Analytics tab;
  the Assets view says when the used-in scan was cut short; analytics-readout names the
  normalized file.
- F: the streaming diagnostic counts queued pieces (it read 5 for a full 4-piece queue);
  version 2.1.0; `SHA256SUMS.txt` regenerated.
- No Pipeline Studio change from S, K or I1 (engine and setup only).

Carried (not in 2.1.0): a native aiohttp port of the moved handler; an asset-list index;
an app-scoped MCP tool for the director (studio agents keep `fs_read` only); a consent
record/change route (consent is recorded in the asset file); exposing max_parallel and
the generation cache (run controls answer 501 on this build's test host);
`pipeline-failure-watch.py`.

## 2.0.0 - 2026-10-06

Pipeline Studio becomes the one video-studio app. Video Pipeline Studio
(`video-pipeline-control` 0.3.8) is retired as a separate app and its studio is
moved in, code unchanged. The engine stays in the video-pipeline repository.
Security posture changes: see `docs/SECURITY-POSTURE.md`.

### Backend

- `backend/studio/server.py` and `backend/studio/history_server.py` are Video Pipeline
  Studio's backend, moved. Changed on the move only: the app name and version, the
  config file's folder (`data/studio-config.json`), and the pipeline root, which is
  Pipeline Studio's own repository setting unless a `PIPELINE_ROOT` alias names the
  same folder (a different folder is refused).
- `backend/studio_bridge.py` mounts that API in the one backend process (port 9171)
  at `/api/studio/...`, running each request on a worker thread as Video Pipeline
  Studio's threaded server did. Its signed-proxy check, one-shot POSTs, quotes,
  approvals, launch preflights, retakes, Storyboard, Compare, model picker and
  history routes are the moved code's own.
- New `GET /api/capabilities`: whether this host has the POSIX features the run
  controls use (`os.killpg`, `os.setsid`, `signal.SIGKILL`, `os.O_NOFOLLOW`, `fcntl`).
  Where any is missing, every studio route that writes, starts or needs one answers
  `501 run_controls_unavailable` after the signature check. The backend imports and
  starts on any OS.
- `/health`, the 1.2.1 read-only routes and their signature check are unchanged.
- New `GET /api/studio/assets` (signed, read only, not gated): the engine's
  `asset-list` helper, listing `configs/assets` for the new Assets view.

### Package

- `app.json`: version 2.0.0; `permissions.network` `true` and `permissions.spawn`
  `false` (copied from Video Pipeline Studio); configuration lines adapted to the new
  route base and config names; no platform restriction. The studio agents and skills
  (R30 T) and `skills/pipeline-operations` are listed; `setup/session-folders.json`
  adds their sidebar folders.
- Moved with the code: `skills/pipeline-operations`, `studio-config.example.json`,
  and Video Pipeline Studio's backend tests as `tests/test_studio_*.py` (same
  assertions; plumbing, paths and the route base changed). `tests/test_studio_app.py`
  covers the mount, the capability gate and an unsigned walk over every route.
- `SHA256SUMS.txt` and `scripts/checksums.py` (`--write` / `--check`).
- `docs/SECURITY-POSTURE.md`, linked from the README.

## 1.2.1 - 2026-10-05

- Licensed under MIT (Luis's pick, 2026-10-05): `app.json` declares `"license": "MIT"` like the
  other MIT apps here, and `LICENSE` carries the MIT text with the holder line
  "Pipeline Studio contributors". `tests/test_license.py` pins both and the page's version.
- Removed the 1.1 React source and its Vite build (`ui/src/App.tsx`,
  `ui/vite.config.ts`, `ui/tsconfig.json`, `ui/package.json`, `ui/package-lock.json`);
  nothing read them. `ui/dist` is the only page source, and a test fails if a build
  file comes back.

## 1.2.0 - 2026-10-04

The page is rebuilt in the Research Studio visual language, and a bug sweep fixed the
page and the backend. Still read-only: no run control, no writes to the repository.

### Page

- New layout: a sidebar (Overview, Workflows, Outputs), a top bar with Refresh and How it
  works, and cards, badges and serif figures from Research Studio's tokens. Light and dark
  follow KiroCrew (Auto), or choose Light or Dark from the sidebar.
- A short first-run guide (three steps). "Got it" dismisses it; "How it works" reopens it.
- Each section shows one of three states that look different: loading (skeleton and a
  status message), empty (dashed card saying what is missing), unavailable (red banner
  with the backend's own error, what to check, and Try again).
- Workflows: a filterable list, timing figures with tooltips (a dash when the workflow
  does not state one), the graph drawn as SVG with connections, node colours by role and
  dashed lines for loops. Select a node (click, or Tab and Enter) to read its inputs.
- Outputs: image thumbnails, and video, audio and image previews in a dialog, with
  "Open in a new tab".
- Keyboard and screen reader: real buttons and links, landmarks, labelled controls, a
  skip button, visible focus, focus moved to each view's title, announcements for loads.
- `ui/dist` is now the hand-authored source (plain ES modules, no build): `page.mjs`
  (adapter), `studio.mjs` (page), `model.mjs` (logic), `pipeline-studio.css`.
  `ui/src/App.tsx` and the Vite config are the 1.1 source, left as they were and no
  longer built; they do not produce this page.

### Fixed - page

- Every request used `/api/...`, which the host SDK refuses before sending because
  `permissions.api` grants `/apps/pipeline-studio/api` only. All requests now use that
  prefix.
- A workflow graph with a cycle froze the tab: the layout never finished. It is now
  bounded and draws the loop as a dashed line.
- Selecting a workflow the backend could not read crashed the whole page. It now shows
  the backend's error for that workflow.
- A slow answer for an earlier selection replaced the workflow chosen after it.
- A failed read of workflows, source work or canaries looked like an empty list.
- A ledger with no `production_ready` field showed "NO"; it now says "Not stated".

### Fixed - backend

- `/api/canaries` did not list top-level wav, mp3, jpg, jpeg or svg files although
  `/api/file` serves them.
- In a canary folder, a preview sorted after twelve other files was cut off; the list is
  now filtered to previewable files before the cap.
- Prose such as `"1. Wide shot"` in a node input was read as a link to node 1. A link
  reference now has no whitespace.
- A workflow holding `NaN` or `Infinity` made `/api/workflows` answer invalid JSON, which
  blanked the whole list. Those values now read as null.
- A workflow file whose name `?id=` refuses (for example a space in it) was listed but
  could never open; it is now listed with that error.
- `/api/file` now sends `X-Content-Type-Options: nosniff`, and SVG files a sandboxing
  `Content-Security-Policy`, so an SVG opened in a new tab cannot run script.
- From the 1.2.0 review: a ledger list that is `null` or not a list, a lone surrogate
  in a workflow or file name, a number that overflows (`1e400`), a deeply nested
  workflow, and a malformed optional completion file no longer answer 500 or hide
  the ledger. A file-name input such as `"1.png"` is no longer read as a link to
  node 1 (a `"<id>.<output>"` link names an index or an upper-case type). A folder
  named `x.json` is not listed as a workflow. A workflow reached through a link
  that leads out of the repository is refused, like `/api/file`. A NUL byte in a
  preview path answers 400. Status notes are read with a bounded read.

### Fixed - page, from the 1.2.0 review

- A late answer for a workflow that a Refresh removed no longer redraws it.
- Keyboard focus stays put after Refresh and after Try again (it fell to the page).
- A long prompt in the node panel wraps instead of overflowing the card.
- Tooltip triggers are real buttons (badges and chips were focusable plain text),
  tooltips stay while the pointer moves onto them, and top-bar tooltips open
  downwards.
- The Fit to width toggle keeps one label; `aria-pressed` carries the state.
- A click in the preview dialog's own padding no longer closes it.
- Source-work folders such as `shot 1` and `shot_1` no longer share an element id.
- Button styles (size, weight, colour) were overridden by the base button rule.
- A file name that cannot be put in a URL shows as plain text instead of throwing.
- A very large graph no longer overflows the call stack while laid out.
- Narrow containers: the outputs grid, status badges and focus outlines fit.

### Added - backend

- `/api/source-work` and `/api/canaries` return `root`, the repository folder they read,
  and each source-work item returns `files`, every previewable file (images, video,
  audio). Existing fields are unchanged.

### Unchanged

- The `X-KiroCrew-Proxy` signature check (`backend/proxy_auth.py`, byte-identical) and the
  repository-escape refusal of `/api/file`.

## 1.1.0 - 2026-10-02

Signature fix, path checks, JSON error answers, timing figures, `data/config.json` as
the primary setting, and the conductor agent. See the README provenance section.
