# Pipeline Studio

The whole video studio in one KiroCrew app (2.2.0). It reads the video-pipeline
repository live — the program ledger, the ComfyUI workflows as node graphs with
their timing parameters, and previews of the rendered outputs — and, since 2.0.0,
it is also the studio that plans, validates, quotes, approves, runs, retakes and
reviews workflows, storyboards, model comparisons and history shorts.

The studio part was moved, not rewritten, from the separate Video Pipeline Studio
app (`video-pipeline-control` 0.3.8), which is retired: its backend now lives in
`backend/studio/`, its operating skill in `skills/pipeline-operations`, and one
backend process (`backend/server.py`, port 9171) serves both. Since 2.2.0 the
engine — the video-pipeline repository: the pipeline code, the ComfyUI workflows
and `tools/studio_control.py` — ships inside this app in `engine/` (see Engine
below); a setting can still point the app at another checkout.

**Run controls are Mac/Linux only.** Saving, starting, recovering and retaking
runs, Storyboard and Compare writes and the history workflow need POSIX process
groups and file locks. `GET /apps/pipeline-studio/api/capabilities` says whether
this host has them; where any is missing those routes answer
`501 {"error": "run_controls_unavailable", "message": "Mac/Linux only", "detail": ...}`
(the detail sentence says what is needed and that every view still reads) after the
signature check, and every read view still works.

**Production runs on a separate macOS machine, set up there at install.** It is not the
Windows PC this package is built and tested on. Everything host-specific (`data/config.json`,
`data/studio-config.json`, the Python interpreter, ComfyUI, Blender and the engine's
registered checkout) is configured on that Mac when the app is installed there; this package
names no host, and `studio-config.example.json` holds placeholders only. On any other machine
the read views work and the run controls answer `run_controls_unavailable` where POSIX support
is missing.

What changed in the security posture, permission by permission and route by
route: [docs/SECURITY-POSTURE.md](docs/SECURITY-POSTURE.md).

**Runs executable code: trust this app alone.** It ships a backend process, which KiroCrew refuses to run for a third-party app until you trust it: add `pipeline-studio` to `agent.apps_trusted` (and to `agent.apps_trusted_local` when installed from a local directory). Do not set `agent.apps_allow_third_party=true`, which admits every third-party app's code (KiroCrew App Kit publishing guide, section 9).

## Configuration — optional

With nothing set, the backend uses the engine bundled with the app,
`<app>/engine` (found from the backend file's own location, so an installed or
copied app uses its own copy). To use another video-pipeline checkout, set one
of these before enabling the app:

- `data/config.json` inside the installed app folder
  (`~/.kiro/crew/apps/pipeline-studio/data/config.json` on a default install),
  holding `{"repo": "~/path/to/video-pipeline"}` (`~` is expanded;
  `PIPELINE_STUDIO_DATA_DIR` moves the folder), or
- `PIPELINE_STUDIO_REPO` in the gateway's environment (on macOS:
  `launchctl setenv PIPELINE_STUDIO_REPO ~/path/to/video-pipeline`).

The config file wins, then the environment variable, then the bundled engine. A
config file that is not valid JSON, or whose `repo` is not a string, is an error
rather than a silent fallback, and so is a setting that names a path that is not
a directory: the backend exits with code 2 and one line naming what to set, so
the app shows as unhealthy instead of serving the wrong checkout. It exits 2 the
same way when nothing is set and `engine/` is missing. The backend reads the
setting when it starts: after changing it, quit KiroCrew fully and reopen it.

The studio's pipeline root is that same folder. Its other settings come from an
optional `data/studio-config.json` (copy `studio-config.example.json`): the
existing Python interpreter with the pipeline's dependencies (`python`), an owned
`session_id`, and, with schema 2, local `runtimes` (ComfyUI on 127.0.0.1, a
Blender executable). Its `pipeline_root` must name the same folder as the
repository setting. `PIPELINE_ROOT`, `STUDIO_PYTHON` and `STUDIO_SESSION_ID` are
the moved studio's development aliases and still override single values; a
`PIPELINE_ROOT` that names a different folder than the repository setting is
refused with 503. The gateway's minimal environment does not preserve arbitrary
parent variables, so the file is the dependable route.

The app's conductor, `pipeline-studio-conductor`, can write `data/config.json`
for you after you approve its exact content.

## Engine

`engine/` is the video-pipeline repository at commit `e84f421` (main, 82 commits),
bundled with the app since 2.2.0.

- **Licence.** The engine is licensed under the Apache License 2.0
  (`engine/LICENSE`); it ships no NOTICE file. It also carries the resvg 0.48.1
  binary under the MIT licence (`engine/tools/native/LICENSE.resvg-0.48.1-MIT.txt`)
  and records model licences in `engine/configs/models/licences.json`. Pipeline
  Studio's own code (everything outside `engine/`) stays under the MIT licence in
  `LICENSE`.
- **History.** KiroCrew's install copy drops every `.git` folder (and `.venv`,
  `__pycache__`, `node_modules`), so an installed `engine/` has the files but no
  history. The history ships as `engine.bundle` (`git bundle list-heads
  engine.bundle` shows `HEAD`, `main` and the r27-r31 delivery branches).
  `SHA256SUMS.txt` lists the bundle and skips `engine/`;
  `tests/test_bundled_engine.py` checks `engine/` against the bundle's head tree
  file by file.
- **What survives an update.** A KiroCrew update replaces the whole app folder,
  `engine/` included, and keeps only `data/`. Nothing the studio needs to keep may
  live in `engine/`: both config files are in `data/`, and the engine writes runs
  only into its own session checkouts.
- **Runs on the Mac.** Every engine helper call checks that its folder is a
  registered git checkout: its own `.git`, `origin` on the engine's GitHub
  repository, and the canonical root named in `engine/configs/repository-identity.json`.
  Writes also need the session's owned checkout under that canonical root. The
  installed `engine/` is none of these, so run controls use the engine's
  registered checkout, and the app keeps it current for you: after installing or
  updating the app, run

  ```
  python3 ~/.kiro/crew/apps/pipeline-studio/scripts/sync_engine_checkout.py
  ```

  It fast-forwards that checkout's `main` to `engine.bundle`'s `main` (`e84f421`)
  and prints one `OK:` line, or changes nothing and prints one `REFUSED:` line with
  the reason (uncommitted or untracked files, another branch, a main that has
  diverged or is ahead, a missing or foreign `origin`, a folder that is not the
  engine's canonical root). It never forces, resets, stashes, pushes or touches
  `origin`; you never edit the checkout by hand. KiroCrew 0.8 runs no app hook
  after an update, so this is one command, not automatic. Then create the session
  checkout with the engine's `tools/session_workspace.py start`, and point both
  `data/config.json` `repo` and `data/studio-config.json` `pipeline_root` at that
  session checkout. Keep the
  Python 3.11 virtual environment beside the checkout (its `.venv/` is
  git-ignored there), never inside the app folder, and name its interpreter in
  `data/studio-config.json` `python`. With no setting, the read views (ledger,
  workflows, previews) use the bundled `engine/` and helper-backed routes answer
  the engine's own refusal.
- **Its own tests.** `pytest.ini` keeps the app's pytest to `tests/`; the engine's
  suite runs from inside `engine/`.

## Tabs

- Overview, Workflows and Outputs: the read-only views from 1.x (program ledger,
  ComfyUI node graphs with timing figures, Mica source work and runtime canaries).
- Assets (2.0.0, The library): the checkout's `configs/assets` library, read only,
  with each asset's kind, consent and licence status, its "agents may reuse" flag
  and the recipes and runs that use it.
- The studio tabs moved from Video Pipeline Studio: the node editor with run
  status and verified outputs, Storyboard, Compare and History & biography.
  Their buttons read `/api/capabilities` first and stay off where run controls
  are unavailable.

## Conductor and session folders

`agents/pipeline-studio-conductor.json` explains the page, answers questions
from the repository files the page reads, writes `data/config.json` after a
yes, and runs the `session-folders` skill to add the app's sidebar folders
(`setup/session-folders.json`). Every file write, shell command and folder
create asks first; it never writes to the video-pipeline repository itself.
`skills/pipeline-operations` carries the studio's agent operating instructions.

## Backend

- `GET /health` (unauthenticated, no data: the gateway's probe is unsigned).
  Unchanged from 1.2.1: `{"ok": true, "app": "pipeline-studio", "ts": <time>}`.
- `GET /api/status`, `/api/workflows` (`?id=<workflow>` for one graph),
  `/api/source-work`, `/api/canaries`, `/api/file?path=<repo-relative path>`,
  and (2.0.0) `/api/capabilities`.
- Every `/api/` request must carry the gateway's `X-KiroCrew-Proxy` signature
  (verified in `backend/proxy_auth.py`, a self-contained copy of the gateway's
  contract). Only on a manual dev start without `KIROCREW_PROXY_SECRET` are
  loopback callers served by these read-only routes.
- `/api/studio/...` is the moved studio API (`backend/studio_bridge.py` mounts
  `backend/studio/`). It keeps its own stricter check: no secret answers 503
  (no loopback fallback), an unsigned or wrongly signed request answers 401,
  and a signed POST is accepted once.
- `/api/file` serves png, svg, jpg, jpeg, mp4, webm, wav and mp3 files that
  resolve inside the repository; a link leading out of it is refused. Every file
  is sent `X-Content-Type-Options: nosniff`, and an SVG also a sandboxing
  `Content-Security-Policy`, so an SVG opened in its own tab cannot run script.
- `/api/source-work` and `/api/canaries` also return `root`, the repository
  folder they read; each source-work item lists `files`, up to 12 previewable files.
- A missing or unreadable ledger answers 503 with a JSON `error`, not a crash.
  `NaN` and `Infinity` in a repository JSON file read as `null`, so an answer is
  always valid JSON.
- Frames, frame rate, duration and sampler steps come only from the workflow's
  own inputs (`length`/`num_frames`/`frames`/`frame_count`, `fps`/`frame_rate`, `steps` on
  sampler and scheduler nodes); a figure the workflow does not state is `null`.
  A node input links to another node only as `["<id>", n]` or `"<id>.<output>"`
  with no whitespace, where the output is an index or an upper-case type and the
  value is not a file name, so prose such as `"1. Wide shot"` and `"1.png"` are
  not links. A workflow file reached through a link leading out of the
  repository is refused, as `/api/file` refuses one.

Offline check: `python -m pytest pipeline-studio/tests -q` (needs `aiohttp`; the
page checks also need `node`, and skip without it). Tests that need POSIX process
groups skip on Windows. Package checksums: `python pipeline-studio/scripts/checksums.py --check`
(`--write` refreshes `SHA256SUMS.txt` after a deliberate change).

## Studio (moved from Video Pipeline Studio 0.3.8)

The sections below are Video Pipeline Studio's own documentation, moved with its
code. Studio paths are relative to `/apps/pipeline-studio/api` (the backend
receives `/api/...`); in 0.3.8 the same paths sat under
`/apps/video-pipeline-control/api`.

### Current production policy

Owner direction 2026-09-09: use image/video models for visual production.
SVG, vector, textured-strip and authored 2D character routes are retired from
active catalog and execution. Historical outputs remain inspectable. See
`docs/MODEL_FIRST_PRODUCTION_POLICY.md` in the pipeline checkout.
Earlier performance/layer demonstrations below are historical only.

### Working scope

- Browse compiled recipes and briefs, select nodes, edit supported scalar
  parameters and narration prompts, and choose validated speech profiles.
- Validate changes before saving an isolated draft. Canonical configuration is
  never rewritten by the app.
- Launch supported local editorial, retained-media and stylized-VFX
  recipes through the registered session runner.
- With schema-2 runtime configuration, launch workflows that use the exact
  configured Blender executable or the exact 127.0.0.1 ComfyUI endpoint and
  input root. The app never starts either runtime.
- View receipt-verified completed nodes and outputs. Node percentage is a
  count, not an estimate of rendering work or an ETA.
- Preview verified image/audio/video outputs through the signed SDK API.
  Inline previews are capped at 8 MiB; verified video downloads use authenticated chunks up to 256 MiB, with cancellation and full-file hash checks.
- Request bounded local-model narration, voice-profile and supported native Wan positive-prompt proposals, or paste edit JSON. Explicit validation and saving remain separate; see `docs/STUDIO_LOCAL_ASSISTANT.md` in the pipeline checkout.
- From a matching completed run and one saved speech-node draft, use
  **Retake voice (reuse video)** to regenerate only the selected local stock
  voice and its supported downstream narrated editor. The retained visual nodes
  are receipt-verified and copied into a detached new run; the source row and
  source bytes remain unchanged.
- For one saved edit to a completed, catalog-pinned Wan motion node, use
  **Retake shot (reuse upstream)**. It regenerates that shot and supported
  downstream narrated editors, preserving the reference, driver, voice and
  unrelated nodes. Other generated or VFX descendants are not admitted by this
  action; visual quality remains subject to review.

Cloud image/video launch requires exact current approval files and a backend-held credential. The UI does not create approval or store a key. Voice options report support explicitly: macOS and Qwen CustomVoice are selectable with runtime checks; unsupported speech profiles are disabled and rejected before saving. Local model requirements remain workflow-bound. ComfyUI admission proves
only that the exact configured endpoint answered with the expected service shape;
workflow nodes/models are checked during execution. Blender admission proves only
that the exact configured executable is present. Neither check is a render,
creative-quality or production acceptance. Local assistant source integration requires an already-loaded exact LM Studio instance; two live local Nemotron proposals passed connection/validation, but concise rewrite quality remains unaccepted. Automatic research and general provider discovery are not connected. Structured drawing, timing and asset
specifications are read-only in this editor.

### Rebuild a completed edit

Select a matching completed run, the final v2 narrated editor node, and save one
edit to its frame controls. **Rebuild edit (reuse media)** rebuilds that editor
and supported editor descendants. Verified upstream video and voice are imported;
this action does not dispatch those providers or enable new cloud generation.
The Braille retained-edit recipe exposes start-frame and frame-count controls.
Long phrases use the editor's caption segmentation after measured speech is
available; draft text validation alone does not establish timing or reading rate.

### Configuration boundary

Use the non-secret app-owned `data/studio-config.json` format shown in
`studio-config.example.json`. Environment overrides are for development. The
Python path must point to an existing interpreter with pipeline dependencies.
Schema 1 retains the local-only behavior. Schema 2 may add a runtimes object
with comfyui (host, port, input_root) and/or blender (executable). ComfyUI host
is restricted to 127.0.0.1; runtime paths must be canonical, absolute and
explicitly configured.

The Gateway supplies KIROCREW_PROXY_SECRET; do not copy, read or package that
secret. Every studio endpoint requires its body- and target-bound signature.
Only the non-sensitive health endpoint is unsigned.

### Storyboard and compare routes (0.3.8)

Release 0.3.8 added the Storyboard and Compare tabs (CONTRACT R29-v1.2). Every
route first passes the signed-proxy check: a missing or invalid signature answers
`401 {error:"invalid proxy signature"}` and no secret answers 503. On a host
without run controls, a write or launch route then answers
`501 {error:"run_controls_unavailable"}`. Validation runs next, so a bad request
answers `400 {error:"invalid_request", detail}` before any helper runs. Request
bodies take exactly the keys listed; `?` marks an optional key.

| Route | Body or query | Helper action (mode) | 200 answer |
|---|---|---|---|
| `GET /studio/storyboard` | no query: list; `?project=<id>` (`^[a-z0-9][a-z0-9-]{0,63}$`): read | `storyboard-list` / `storyboard-read` (direct; payload `{}` / `{project}`) | `{projects:[...]}` / `{storyboard}` |
| `POST /studio/storyboard/create` | `{project, title ≤200, source}`; source is `{kind:"empty"}`, `{kind:"recipe", recipe_id}`, `{kind:"decomposition", path}` or `{kind:"decompose", beats ≤20000}` | `storyboard-create` (runner) | `{storyboard}` |
| `POST /studio/storyboard/edit` | `{project, base_revision ≥0, ops: 1–200 objects, each with a string op}` | `storyboard-edit` (runner) | `{storyboard}` |
| `POST /studio/storyboard/plan` | `{project, stage, scope: ≤500 item ids}`; stage is frames, motion, in_between, voice_scratch, voice_final or music | `storyboard-plan` (direct) | `{plan_sha256, stage, scope, runs, nodes, chunks, seconds, basis, cost, approvals_required, skipped}` |
| `POST /studio/storyboard/generate` | `{project, base_revision, plan_sha256, approvals?: {<item id>: {path, sha256}}}` | `storyboard-generate` (runner), then a batch | `{batch_id, status:"submitted", queued}` |
| `POST /studio/storyboard/retake` | `{project, base_revision, item, approvals?: {<item id>: {path, sha256}}}` | `storyboard-retake` (runner), then a batch | `{batch_id, status:"submitted", queued}` |
| `POST /studio/storyboard/shot-asset` (R31) | `{project, base_revision, shot, asset, use}`; use is `reference` (chip on), `prompt` (chip off: text only) or `none` (remove the chip); the asset must be in `configs/assets` | `storyboard-shot-asset` (runner) | `{storyboard}` |
| `GET /studio/compare` | no query: list; `?compare=<32 hex>`: read | `compare-list` / `compare-read` (direct; payload `{}` / `{compare_id}`) | `{compares:[...]}` / `{compare}` |
| `POST /studio/compare/plan` | `{job (t2i, edit, i2v or t2v), prompt ≤4000, negative_prompt? ≤4000, seed 0..2^31-1, reference: null or {run_id, path, sha256}, model_ids: 1–8 unique, target?: {project, item}}` | `compare-plan` (runner) | `{compare_id, plan_sha256, entries}`; an entry's `draft_id` (null when not runnable) is quotable with `POST /studio/video-quote {draft_id}` |
| `POST /studio/compare/start` | `{compare_id, plan_sha256, approvals?: {<model id>: {path, sha256}}}` | `compare-start` (runner), then a batch | `{batch_id, status:"submitted", queued}` |
| `POST /studio/compare/use` | `{compare_id, model_id}` | `compare-use` (runner) | `{chosen, storyboard?}` |
| `POST /studio/model-settings` (existing) | `{model_id, job, from_model?, spec_id?, overrides?, cloud_parameters?}`; `spec_id` is the node's current catalog workflow id | `model-settings` (direct) | unchanged |

Every approval reference is exactly `{path, sha256}`: `path` is under
`workspace/private/image-approvals/` or `workspace/private/video-approvals/`
and ends in `.json`, and `sha256` is 64 lowercase hex characters. There is no
approve-all key; each cloud call needs its own approval.

Batches (generate, retake, compare-start). The helper answers exactly
`{batch_id, drafts:[{draft_id, approvals:null or {openrouter_image|openrouter_video: {path, sha256}}}], queued}`,
with every draft already saved; anything else answers
`502 {error:"studio helper returned a malformed batch"}`. The server then runs
the launch preflight for each draft in order and stops at the first refusal
(409, nothing spawned). It spawns one detached `batch-run` under the session
runner, which runs the drafts one at a time. The OpenRouter key is in that
process's environment only when an admitted draft carries cloud authority, and
never in its arguments.

Errors from the storyboard and compare helpers keep their own shape:
`{error, detail?, revision?, missing?}` with status 400, 404 or 409. Any other
status answers 409, except the scene decomposer's
`502 {error:"decomposer_failed", detail}`, which reaches the UI as 502.
Common refusals: `409 revision_mismatch` (with the current revision),
`409 plan_changed`, `409 gate_unmet` (with `missing`, or a locked item or
stage), `409 nothing_to_retake`, `409 retake_refused`, `400 compile_failed`.

Helper time bound: 60 s for every helper call, except a `storyboard-create`
with source kind `decompose`, which gets 300 s for the local LLM.

Known limit: a cloud storyboard item (hosted motion or in-between from the
board) answers `400 compile_failed` until the board can supply a public HTTPS
copy of each frame. Compare and the node editor are unaffected.

Since 0.3.8 `GET /studio/local-videos` and `POST /studio/local-video` reach
their helper actions (`media-list`, `media-bind`); before, both answered 500
"unsupported studio helper action".

### Asset library route (2.0.0)

`GET /studio/assets` (signed, no query, not gated) answers the engine's read-only
`asset-list` helper action, called directly with payload `{}`:
`{assets:[{id, kind, name, agents_may_reuse, files, guidelines, consent, licence, used_in}], invalid:[{file, error, detail}], counts, production_approved:false}`.
A query answers `400 {error:"invalid_request", detail:"assets takes no query"}`.
The page's Assets view (The library) renders this answer.

### Asset write route (2.1.0, R31 Phase 10)

Both routes are signed, one-shot and gated, and run their engine helper through the session
runner:

- `POST /studio/assets/create` `{asset: <asset object>}` → `asset-create`: writes one new
  `configs/assets/<id>.json`, validated by the engine's `asset_registry` after each file's bytes and
  sha256 are checked. Character and voice assets are refused (`409 {error:"consent_is_luis_act"}`):
  they are created as files with their consent record, by Luis.
- `POST /studio/assets/reuse` `{asset, agents_may_reuse}` → `asset-reuse`: sets the reuse flag; a
  character or voice asset needs valid consent (`409 {error:"consent_required"}` otherwise).

### Publish routes (2.1.0, R31 Phase 10)

- `POST /studio/packaging/build` (signed, one-shot, gated) `{run_id, platform, brief: {topic, summary},
  timeline: null | {path, sha256}}` → `packaging-build`: writes the run's
  `workspace/publish/<run>/<platform>/packaging.json` (3 titles, 3 thumbnails with their overlay text,
  chapters, the SEO pack) with the local LM Studio writer; `409 {error:"no_local_writer"}` while
  none is bound (always on this PC), and a cloud writer is refused. The helper is bounded at 300 s.
- `POST /studio/publish/draft` (signed, one-shot, gated) `{run_id, platform, title, thumbnail, video,
  thumbnail_file, captions, facts, editorial, template, voice, rights, completion}` → `publish-draft`:
  writes `workspace/publish/drafts/<draft_id>.json` (the video, the chosen title and thumbnail from
  the run's packaging, description, tags, hashtags, chapters, AI disclosure with `C2PA: NOT CHECKED
  (no signer)`, the rights ledger pointer and the YouTube quota estimate). It posts nothing.
- `GET /studio/publish/drafts` (signed, not gated; no query or one `draft_id`) → `publish-draft-list`:
  the drafts, or one draft with the sha256 of its exact bytes, plus `upload_enabled`.
- `POST /studio/publish/confirm` `{draft_id, draft_sha256}` and `POST /studio/publish/upload`
  `{draft_id, draft_sha256, confirmation}` (signed, one-shot, gated) → `publish-upload` through the
  engine's `pipeline/publishing/youtube.py`. Both answer `403 {error:"publish_off"}` unless the app's
  `data/config.json` holds exactly `"youtube_upload_enabled": true`; turning it on is Luis's call. A
  confirmation is minted for the exact sha256 the page showed and is spent by one post (5 minutes).
  The upload helper is bounded at 1800 s.

In the app they are the Production studio's **Publish** tab (`ui/dist/production/publish.mjs`, R31
P10 fix round 1): Build packaging, Create draft, the drafts list and one draft's full card (title,
thumbnail, description, tags, chapters, AI disclosure with the C2PA line, the rights ledger's open
rows, the quota verdict, privacy and the full sha256). Post opens a confirmation that repeats the
draft's title, privacy and sha256; its yes calls confirm then upload, and another post needs a new
yes. While `upload_enabled` is not exactly true, Confirm this draft and Post are disabled with
"YouTube upload is off (Luis turns it on in data/config.json)". All four controls are run controls.

### Voice-consent route (2.1.0, R31 Phase 9)

`GET /studio/voice-consent` (signed, no query, not gated) answers the engine's read-only
`voice-consent-status` helper action, called directly with payload `{}`:
`{gate:"G8 Likeness or voice clone", accepted_bases, voices:[{id, name, agents_may_reuse, consent, licence, audio_files, voice_clone_ready}], invalid:[{file, error, detail}], counts, records_consent:false, how_to_record}`.
A query answers `400 {error:"invalid_request", detail:"voice-consent takes no query"}`. No route
records or changes consent: Luis records it in the voice asset's `configs/assets/<id>.json`, and
the engine refuses voice-clone synthesis without it.

### Analytics routes (2.1.0, R31 Phase 11)

Post-release analytics come only from an export Luis provides: no route reaches YouTube or the
network. He places a YouTube Studio CSV export in the configured checkout's
`workspace/analytics/exports/`.

- `GET /studio/analytics` (signed, no query, not gated) answers the engine's read-only
  `analytics-list` helper action, called directly with payload `{}`:
  `{exports:[{file, bytes, normalized, normalized_file}], normalized_dir, production_approved:false}`.
  A query answers `400 {error:"invalid_request", detail:"analytics takes no query"}`.
- `POST /studio/analytics/normalize` `{export}` (signed, one-shot, gated) runs `analytics-normalize`
  through the session runner. It writes `workspace/analytics/normalized/<name>.json`, keeping each
  number as exported (`raw`) beside its parsed `value` and listing absent readout metrics in
  `missing_metrics`. The same export again answers `status:"unchanged"`; a different file already
  at that name answers `409 conflict`. The analytics-readout skill reads that file with `fs_read`.

The Production studio's Analytics tab (`ui/dist/production/analytics.mjs`) lists the exports and
normalizes one with its Normalize button, a run control (Mac/Linux only, like every gated write).

### Optical Shaders & Physical Optics (2.2.0)

Physical optical emulation (bi-harmonic gate weave, stepped shutter flicker on twos, red halation, 35mm grain):

- `GET /studio/optical-shaders` (signed, no query, not gated) answers the engine's read-only
  `optical-shaders-list` helper action, called directly with payload `{}`: `{presets: {...}}`.
- `POST /studio/optical-shaders/apply` `{video, preset, output?, fps?}` (signed, one-shot) runs `optical-shaders-apply`
  to post-process video through the optical shader pipeline.

### Neural Acting & Multiplane Layers (2.2.0)

- `GET /studio/voice-profiles` (signed, no query, not gated) answers the engine's read-only
  `voice-profiles-list` helper action, called directly with payload `{}`: `{profiles: {...}}`.
- `GET /studio/multiplane-tiers` (signed, no query, not gated) answers the engine's read-only
  `multiplane-tiers-list` helper action, called directly with payload `{}`: `{tiers: [...]}`.
- `GET /studio/visemes-catalog` (signed, no query, not gated) answers the engine's read-only
  `visemes-catalog` helper action, called directly with payload `{}`: `{visemes: {...}}`.
- `GET /studio/episode-manifest-template` (signed, no query, not gated) answers the engine's read-only
  `episode-manifest-template` helper action, called directly with payload `{}`: `{template: {...}}`.

### Gates and the A/V review queue (2.1.0, R31)

These replace the video-pipeline repo's FastAPI dashboard (`/api/gate/*`,
`/api/review-queue/*`), which is retired. The engine owns the state: a gated run
opens a gate as a `review_requested` event in its session's review ledger
(`<output root>/sessions/<session>_reviews.json`) and polls that file; A/V
candidates sit under `<output root>/review-queue/`. Every route is signed and gated
(the ledger append needs `fcntl`), and each calls one engine helper directly:

- `GET /studio/gates` (no query) → `gate-list`: `{gates:[{waiting, phase, session_id, request_id, artifacts, …}], errors, truncated}`, waiting gates first.
- `POST /studio/gates/decide` `{session_id, request_id, action: continue|modify|reject, text?}` → `gate-decide`. A stale or resolved request answers `409 {error:"gate_refused"}`; Final Delivery Review approval needs a configured reviewer credential (`409 {error:"reviewer_unconfigured"}` otherwise).
- `GET /studio/review-queue` (no query, or one `entry_id`) → `review-queue-list`: validated candidates with no filesystem paths and a `media_route`.
- `POST /studio/review-queue/decide` `{entry_id, decision, reason, review_modes, visual_observations, audio_gates, retake_scope}` → `review-queue-decide`: candidate-only, never production acceptance.
- `GET /studio/review-queue/media?entry_id=…`: the candidate's exact bytes, re-hashed before they are sent.

A decision is recorded as the `pipeline-studio` approver.

In the app they are the Production studio's **Gates & review** tab
(`ui/dist/production/gates_review.mjs`, R31 G): Continue, Modify (instructions
required) or Reject each waiting gate, and for each sealed candidate play its
bytes (kept only when their length and SHA-256 match the queue entry), tick the
required checklist and approve, request a retake or reject. Every control that
calls one of these routes is a run control, so on a PC without run controls it
reads "· Mac/Linux only" and the reads are refused before they are sent.

### Data and evidence

Drafts: workspace/runs/studio-control/drafts/<id>.
App runs: workspace/runs/studio-control/runs/<id>, with a job record, runner log
and immutable workflow receipts under workflow/.
Earlier creative runs: workspace/runs/<id>.

The helper verifies repository identity, session ownership, receipt bindings and
output hashes. Retake preflight binds the completed source header/result,
saved draft workflow/record and exact dependency-retake seal before launch. Voice retakes reject hosted speech and any non-editor regeneration. Visual
retakes admit only the selected pinned Wan node plus supported local editors. Submitted state remains unconfirmed until receipt-bound
snapshot readback reports the detached retake origin. Failed, interrupted and
unknown states remain visible. A completed
candidate is not human visual/audio acceptance or permission to publish.

### Hosted video cost proposal

For the exact OpenRouter text-to-video route, the node inspector exposes the
requested model ID, prompt, duration, resolution and aspect ratio. Validate and
save the draft, then select Get cost proposal. The signed `/studio/video-quote`
endpoint reconstructs and verifies that draft before reading the fixed public
OpenRouter video-model catalog. It does not probe local runtimes, read a provider
credential, submit generation, persist an approval or enable launch.

The proposal shows the exact request, estimated total and expiry. Editing a node
clears its saved draft and displayed estimate. The inspector also shows six static
OpenRouter video-model suggestions verified against the public catalog on
2026-09-12: Veo 3.1 Fast/Lite, Wan 3.0, Seedance 2.0/Fast, and Runway Gen-4.5.
They update the same requested-model field as the custom text override. They are
not availability, compatibility, runtime, quality, or production qualification;
the fresh quote remains the exact settings check. Catalog support is not evidence
of animation quality. The manifest declares `network: true` for this explicit
catalog read; that broad declaration is not an enforced domain sandbox.

### First-frame continuity references

Hosted video nodes accept an optional local PNG/JPEG selection and public
HTTPS URL for those exact image bytes. The browser derives SHA-256 and byte count
without uploading the file. Adding the reference switches a saved draft to
image-to-video; removing it restores text-to-video. Validate, save, and request
a new cost proposal after any change. Metadata validation/pricing does not fetch
the image; the approved provider execution checks its bytes before submission.
The URL must already serve the image without credentials.

Retained-video replacement goes through the existing validated draft and retake
path: Browse project videos, select an existing `workspace/assets` video,
validate, save and Replace local shot. File selection verifies byte binding; full
decode occurs during execution. No upload or external file import is added.

### Per-shot effects mixing

For the exact narrated-sound V3 final editor, the Inspector exposes a bounded effects level for each shot. Validate and save a draft that changes only the final editor, select a matching completed sound-workflow run, then rebuild the edit. Picture clips, voices and effects stems remain upstream inputs; only the mix and delivery regenerate. Values are -36 through 0 dB; structured source-audio policies remain read-only.

## Page (ui/dist) - the shipped files, no build

The files in `ui/dist` are the page KiroCrew loads, and since 1.2.0 they are
also its only source: plain ES modules, written by hand the way Research Studio
and Learning Hub ship theirs. There is no build and no rebuild path: the app has
no `package.json`, no lock file and no bundler config, so nothing can regenerate
`ui/dist`.

- `page.mjs`: the KiroCrew adapter named by `app.json`. The only module with bare
  imports (`react`, `@kirocrew/app-sdk`, from the host import map). It links
  `pipeline-studio.css`, mounts the page once and passes `useAppApi()` and
  `useTheme()` through.
- `studio.mjs`: the page, framework-free DOM. It builds every element with DOM
  calls and `textContent`, never from HTML.
- `model.mjs`: pure logic (routes, graph layout, states, formatting); `node` can
  load it directly.
- `pipeline-studio.css`: scoped `.ps-*` styles using Research Studio's tokens.
  Auto follows KiroCrew's light or dark theme; Light and Dark are fixed.

Every request goes to `/apps/pipeline-studio/api/...`, the prefix `permissions.api`
grants; the host SDK refuses any other path before sending it. Keep each `.mjs`
valid as served (`node --check`), UTF-8 without BOM.

To change the page, edit the module in `ui/dist` directly, then run the offline
check above, bump `version` in `app.json` and add the `CHANGELOG.md` entry. Do
not add a `package.json`, a bundler or a `ui/src` tree: `tests/test_ui_entry.py`
fails if one appears.

The 1.1 React source (`ui/src/App.tsx`) and its Vite build (`ui/vite.config.ts`,
`ui/tsconfig.json`, `ui/package.json`, `ui/package-lock.json`) were deleted on
2026-10-04: running that build overwrote `ui/dist/page.mjs` with the 1.1 page,
which shows "Backend unreachable" because it asks for paths the host SDK refuses.

## Provenance — recovered, not rebuilt

This package was **recovered on 2026-09-30 from the installed app directory**
(`~/.kiro/crew/apps/pipeline-studio`, v1.0.0). Its recorded install source was
`/private/tmp/pipeline-studio-src`, a temporary directory that no longer exists,
so the installed copy was the only surviving copy of this app's source. It is
published here before the runtime app was retired.

Nothing was rebuilt or edited during the recovery: `app.json`,
`backend/server.py`, `ui/src/App.tsx` and the built `ui/dist/page.mjs` were
byte-identical to the installed copy. On 2026-10-01 `backend/server.py` changed
once on purpose: its hardcoded repository default was replaced by the required
configuration above, and `tests/` was added. On 2026-10-02 (1.1.0) the backend
gained the signature fix, path checks, error answers and timing figures above,
the config file became the primary setting, and the conductor was added. On
2026-10-04 (1.2.0) the page was rewritten as hand-authored modules in `ui/dist`
(the recovered `page.mjs` build was replaced) and a bug sweep fixed the page and
the backend; see `CHANGELOG.md`. Later that day the 1.1 React source and its
Vite build files were deleted (see "Page (ui/dist)" above). On 2026-10-06
(2.0.0) Video Pipeline Studio 0.3.8's backend, skill and config example were
moved in (`backend/studio/`, `skills/pipeline-operations`,
`studio-config.example.json`), with its backend tests (`tests/test_studio_*.py`).

Deliberately **not** included, because they are host state rather than source:
`.app_secret` (a gateway-generated per-app secret), `installed.json` (the host's
install record) and `data/` (runtime logs, `config.json` and `studio-config.json`).
Video Pipeline Studio's optional failure-watch cron script was not moved: it was
never registered by that package and the run path does not use it.

## Ownership

Not claimed by the video-pipeline repository: its `kiro_apps/README.md` records
that the separate `pipeline-studio` app and the `apps_to_add` repository are not
owned by that package and are not copied there, and `apps_to_add` no longer
exists on this machine. With the temporary install source gone, this app had no
other versioned home — which is why it landed in the app workspace repository.

## Known non-conformances

- Normalised on 2026-10-13: `ui.entry` now also names `dist/page.mjs`, the bundle
  `ui.pages[0].entryPoint` always pointed at. The App Kit mount reads `ui.entry`
  alone, so the page had been falling through to the app host's "no visual
  interface" placeholder while the backend stayed healthy.
