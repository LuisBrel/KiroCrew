# Security posture: Pipeline Studio 1.2.1 → 2.0.0

1.2.1 was read-only: six GET routes, no network, no writes, no run control.
2.0.0 adds the studio moved from Video Pipeline Studio 0.3.8, which can write
drafts and start runs in the configured video-pipeline checkout — on Mac/Linux
only, and only through gateway-signed requests. This page lists exactly what
changed.

2.1.0 (R31) changes no permission. Its new routes are in the tables below: the
storyboard shot-asset, gates, review-queue, assets create/reuse, packaging build,
publish draft/confirm/upload and analytics normalize routes are gated; the
voice-consent, publish drafts and analytics reads are signed. The YouTube upload is
off by default.

2.2.0 (R32) changes no permission and no route. What changes is where the code the
backend runs comes from: the engine (`tools/studio_control.py`,
`tools/session_workspace.py`, `tools/history_workflow.py` and the pipeline package)
now ships inside the app in `engine/` and is the default repository when
`data/config.json` and `PIPELINE_STUDIO_REPO` are both unset. It is started exactly as
before (the configured Python, the same minimal environment with bytecode writes off,
the same signature and run-control gates), and the engine still refuses every helper
call outside its registered git checkout. Its integrity is covered by `engine.bundle`
in `SHA256SUMS.txt` plus a file-by-file check of `engine/` against the bundle's head
tree; an explicit setting that names a missing folder is an error, never a fallback
to the bundle. `scripts/sync_engine_checkout.py` is a local command the operator runs,
not a route: it only fast-forwards the engine's registered checkout from
`engine.bundle` after refusing a dirty tree, another branch, a diverged main or a
foreign origin, and it never pushes or touches origin.

## Permissions (app.json)

| Permission | 1.2.1 | 2.0.0 | Why |
|---|---|---|---|
| `api` | `/apps/pipeline-studio/api`, `/apps/pipeline-studio/api/*` | unchanged | The studio routes sit under the same prefix (`/api/studio/...`). |
| `storage` | `true` | `true` | Unchanged: `data/config.json`, and now the optional `data/studio-config.json`. |
| `network` | `false` | `true` | Copied from Video Pipeline Studio: the explicit cost quote reads OpenRouter's public video-model catalog, the local assistant talks to an already-loaded LM Studio on 127.0.0.1:1234, and an approved cloud run reaches its provider. Third reason (R31): the publish upload route reaches the YouTube Data API, off by default. A declaration, not a domain sandbox. |
| `spawn` | not declared | `false` | Copied from Video Pipeline Studio: the gateway spawns nothing for the app. The backend itself starts the pipeline's own helpers (`tools/studio_control.py`, `tools/session_workspace.py`, `tools/history_workflow.py`) with the configured Python, as Video Pipeline Studio did. |
| `mcpTools` | `chat_folder_tree`, `chat_folder_create` | unchanged | The conductor's folder tools; nothing added. |
| `platform` | not declared (any OS) | not declared (any OS) | Video Pipeline Studio's `os: [macos, linux]` was not copied: the app installs anywhere, and the run controls answer 501 where the host lacks their POSIX features. |

## Authentication

- `GET /health` is the only unsigned route, unchanged from 1.2.1: it answers
  `{"ok": true, "app": "pipeline-studio", "ts": <time>}` and nothing else (GET and
  HEAD). Video Pipeline Studio's own `/health` is not mounted, and
  `/api/studio/health` is a signed 404.
- The 1.2.1 read-only routes and `GET /apps/pipeline-studio/api/capabilities` keep
  1.2.1's check (`backend/proxy_auth.py`): a valid `X-KiroCrew-Proxy` signature over
  the method, raw target and body hash, at most 60 s old; only on a manual dev start
  with no `KIROCREW_PROXY_SECRET` are loopback callers served.
- Every `/apps/pipeline-studio/api/studio/...` route keeps Video Pipeline Studio's
  stricter check, moved unchanged (`backend/studio/server.py`): no secret answers
  503 (no loopback fallback), the signature must be exactly `<digits>:<64 hex>`,
  and a signed POST is accepted once (replay cache, 60 s).
- `PUT /api/studio/...` answers 405 without reading anything (Video Pipeline
  Studio's behaviour); other methods are refused by aiohttp with 405.
- `tests/test_studio_app.py` walks every registered route and asserts an unsigned
  request is refused (401), except `/health` (200, the body above) and PUT (405).

## Run controls: the 501 gate

`GET /apps/pipeline-studio/api/capabilities` probes the real features the run path
uses — `os.killpg`, `os.setsid`, `signal.SIGKILL`, `os.O_NOFOLLOW` and an importable
`fcntl` — never the OS name, and answers
`{"run_controls": bool, "platform": sys.platform, "reason": null | "Mac/Linux only", "missing": [...]}`.
When any is missing, the routes marked "gated" below answer
`501 {"error": "run_controls_unavailable", "message": "Mac/Linux only", "detail": ...}`
(the detail sentence says what is needed and that every view still reads) after the
signature check passed (an unsigned request still gets 401, a missing secret 503),
and before any helper or process starts. On Windows every one is missing, so a
Windows host can browse and read but cannot write or run.

## New routes

Every route below is signed as described above. "Gated" means it also answers 501
where run controls are unavailable.

The gate and A/V review-queue routes (R31) replace the video-pipeline repo's FastAPI
dashboard, which is retired: the engine owns the state (each run session's review
ledger and the review-queue folder) and these routes read it and decide. A decision
is recorded as the `pipeline-studio` approver; the caller is whoever the gateway
signed for.

Non-GET (all new):

| Route | Gate | What it can do |
|---|---|---|
| `POST /apps/pipeline-studio/api/studio/validate` | signed, one-shot | Validates an edit through the pipeline helper; writes nothing. |
| `POST /apps/pipeline-studio/api/studio/local-video` | signed, one-shot | Binds an existing project video by reading and hashing it; writes nothing. |
| `POST /apps/pipeline-studio/api/studio/model-settings` | signed, one-shot | Returns model-picker settings; writes nothing. |
| `POST /apps/pipeline-studio/api/studio/video-quote` | signed, one-shot | Quotes one saved draft from OpenRouter's public catalog; never launches, reads no credential. |
| `POST /apps/pipeline-studio/api/studio/cloud-check` | signed, one-shot | Checks a draft's approval references; creates none. |
| `POST /apps/pipeline-studio/api/studio/storyboard/plan` | signed, one-shot | Plans a storyboard stage and its cost; writes nothing. |
| `POST /apps/pipeline-studio/api/studio/ai-propose` | signed, one-shot, gated | Asks an already-loaded local LM Studio model for a proposal, through the owned session runner. |
| `POST /apps/pipeline-studio/api/studio/save` | signed, one-shot, gated | Saves an isolated draft through the owned session runner. |
| `POST /apps/pipeline-studio/api/studio/start` | signed, one-shot, gated | Runs the server's launch preflight, then starts one detached run; a cloud draft needs its exact approval references. |
| `POST /apps/pipeline-studio/api/studio/recover` | signed, one-shot, gated | Recover-check preflight, then a detached recovery run. |
| `POST /apps/pipeline-studio/api/studio/retake` | signed, one-shot, gated | Retake-check preflight, then a detached retake run. |
| `POST /apps/pipeline-studio/api/studio/storyboard/create` | signed, one-shot, gated | Creates a storyboard through the session runner. |
| `POST /apps/pipeline-studio/api/studio/storyboard/edit` | signed, one-shot, gated | Edits a storyboard through the session runner. |
| `POST /apps/pipeline-studio/api/studio/storyboard/shot-asset` | signed, one-shot, gated | Adds, switches (reference on/off) or removes one asset chip on a shot through the session runner; the asset must be in `configs/assets`, and nothing is generated. |
| `POST /apps/pipeline-studio/api/studio/storyboard/generate` | signed, one-shot, gated | Saves the batch's drafts, preflights each, starts one batch runner; one approval per paid call. |
| `POST /apps/pipeline-studio/api/studio/storyboard/retake` | signed, one-shot, gated | As generate, for one item. |
| `POST /apps/pipeline-studio/api/studio/compare/plan` | signed, one-shot, gated | Saves a model comparison plan through the session runner. |
| `POST /apps/pipeline-studio/api/studio/compare/start` | signed, one-shot, gated | As generate, for a comparison. |
| `POST /apps/pipeline-studio/api/studio/compare/use` | signed, one-shot, gated | Records the chosen model through the session runner. |
| `POST /apps/pipeline-studio/api/studio/history/plan` | signed, one-shot, gated | History workflow plan through the engine's history helper. |
| `POST /apps/pipeline-studio/api/studio/history/check` | signed, one-shot, gated | Checks a history operation and returns its launch binding. |
| `POST /apps/pipeline-studio/api/studio/history/save` | signed, one-shot, gated | Saves a history draft through the session runner. |
| `POST /apps/pipeline-studio/api/studio/history/start` | signed, one-shot, gated | Re-checks the binding, records the submission, starts one detached history run. |
| `POST /apps/pipeline-studio/api/studio/gates/decide` | signed, one-shot, gated | Continues, modifies or rejects one session's open gate by appending to its review ledger (the engine's `gate-decide`); Final Delivery Review needs a configured reviewer credential. |
| `POST /apps/pipeline-studio/api/studio/review-queue/decide` | signed, one-shot, gated | Records a candidate-only A/V review decision (the engine's `review-queue-decide`); never production acceptance. |
| `POST /apps/pipeline-studio/api/studio/assets/create` | signed, one-shot, gated | Writes one new `configs/assets/<id>.json` through the session runner (the engine's `asset-create`, validated by `asset_registry`); character and voice assets are refused: they are created as files with consent by Luis. |
| `POST /apps/pipeline-studio/api/studio/assets/reuse` | signed, one-shot, gated | Sets one asset's `agents_may_reuse` flag through the session runner (`asset-reuse`); a character or voice asset needs valid consent. |
| `POST /apps/pipeline-studio/api/studio/packaging/build` | signed, one-shot, gated | Builds one run's packaging for one platform through the session runner (the engine's `packaging-build`) with the local LM Studio writer bound in `configs/publishing/packaging-writer.json`; refused while no local writer is bound, and a cloud writer is refused (DL4). |
| `POST /apps/pipeline-studio/api/studio/publish/draft` | signed, one-shot, gated | Writes one publish draft file and the run's rights ledger through the session runner (`publish-draft`); posts nothing. |
| `POST /apps/pipeline-studio/api/studio/publish/confirm` | signed, one-shot, gated, off by default | Mints one confirmation for the exact draft sha256 the page showed, valid for one post within 5 minutes; refused while YouTube upload is off. |
| `POST /apps/pipeline-studio/api/studio/publish/upload` | signed, one-shot, gated, off by default | Posts one confirmed draft to YouTube through the engine's `publish-upload` (`pipeline/publishing/youtube.py`); off unless `youtube_upload_enabled` is exactly true in the app's `data/config.json`, and each post spends its own confirmation. |
| `POST /apps/pipeline-studio/api/studio/analytics/normalize` | signed, one-shot, gated | Normalizes one YouTube Studio CSV export Luis placed in `workspace/analytics/exports` to `workspace/analytics/normalized/<name>.json` through the session runner (`analytics-normalize`); a different existing file is never replaced; no network. |

GET (new; read only):

| Route | Gate |
|---|---|
| `GET /apps/pipeline-studio/api/capabilities` | 1.2.1 signature check |
| `GET /apps/pipeline-studio/api/studio/snapshot`, `ai-models`, `model-options`, `local-videos`, `storyboard`, `compare` | signed |
| `GET /apps/pipeline-studio/api/studio/media`, `media-data`, `export-chunk` | signed; bound to a run receipt's path and sha256 |
| `GET /apps/pipeline-studio/api/studio/history/catalog`, `history/run` | signed, gated (the history helper imports `fcntl`) |
| `GET /apps/pipeline-studio/api/studio/assets` | signed; read only, no query: lists `configs/assets` through the engine's `asset-list` helper |
| `GET /apps/pipeline-studio/api/studio/voice-consent` | signed; read only, no query: lists the voice assets' consent status through the engine's `voice-consent-status` helper; no route records or changes consent |
| `GET /apps/pipeline-studio/api/studio/analytics` | signed; read only, no query: lists the exports Luis placed in `workspace/analytics/exports` (`analytics-list`); no network |
| `GET /apps/pipeline-studio/api/studio/gates` | signed, gated; no query: every session's latest gate, read from the review ledgers (`gate-list`) |
| `GET /apps/pipeline-studio/api/studio/review-queue` | signed, gated; no query or one `entry_id`: the validated A/V candidates (`review-queue-list`), no filesystem paths |
| `GET /apps/pipeline-studio/api/studio/review-queue/media` | signed, gated; one `entry_id`: the exact candidate bytes, re-hashed against the queue entry |
| `GET /apps/pipeline-studio/api/studio/publish/drafts` | signed; read only, no query or one `draft_id`: the publish drafts (`publish-draft-list`), one with the sha256 of its exact bytes, and whether upload is on |

## What still cannot happen

- No unsigned request reaches any route but `/health`, and no studio route serves a
  loopback caller without the gateway's secret.
- No route writes or starts anything on a host without the probed POSIX features.
- The UI never stores a provider key and no route returns one; `OPENROUTER_API_KEY`
  stays in the backend's environment and reaches a run's environment only when an
  admitted draft carries cloud authority, never its arguments.
- No route creates an approval, and there is no approve-all key: each paid call
  needs its own exact `{path, sha256}` approval reference.
- The app never starts ComfyUI, LM Studio or Blender, never loads a model, and never
  rewrites the pipeline's canonical configuration: drafts and runs go only under the
  checkout's `workspace/runs/studio-control/` (publish drafts under `workspace/publish/`),
  through its owned session runner. The one exception (R31) is the gated asset route: it
  adds one non-character, non-voice `configs/assets/<id>.json` or flips one asset's
  `agents_may_reuse`, validated by the engine's `asset_registry`.
- Nothing is posted to YouTube unless `youtube_upload_enabled` is exactly `true` in the
  app's `data/config.json` and the post carries a fresh confirmation of the exact draft
  sha256 (one post each, 5 minutes). Absent, the setting is off; on a host without run
  controls the upload route answers 501. C2PA is reported NOT CHECKED: no signer ships.
- The 1.2.1 read-only routes still never write to the repository.
- `/api/file` and the studio media routes serve only files inside the checkout or
  bound to a verified run receipt.
