# Connect Research Studio to KiroCrew

This is a wiring contract and operator procedure, not authorization to modify an installation. Read `../AGENTS.md`, `SECURITY.md` and `KNOWN_LIMITATIONS.md` first.

## Compatibility baseline

Public upstream source reviewed: `kirodotdev/KiroCrew` commit `65b08d3f963cb5b81b5ea7c06047e4dca763c602`. The host App SDK API reference was rechecked at that pin for this GUI release. The manifest's `minKiroCrewVersion: 0.8.0` is only a declared floor. Inspect the actual installed code/version and test it; a version string does not prove parser, middleware, workflow or import-map compatibility.

Host source reference: https://github.com/kirodotdev/KiroCrew/blob/65b08d3f963cb5b81b5ea7c06047e4dca763c602/docs/app-kit/api-reference.md

## Prerequisites and read-only discovery

Use the Python environment associated with the intended gateway, Python >=3.12, and the correct `kirocrew` executable. Identify the gateway port and `KIROCREW_HOME`; do not assume the common port 5476 belongs to the intended instance. Check for an existing install and independent Research Studio data home before installing anything. Do not run as root/administrator or modify the host environment indiscriminately.

From the extracted application:

```sh
python3 tools/doctor.py --json
python3 tools/install.py
```

Doctor checks package content and local availability. It does not install dependencies, authenticate a real gateway, validate cloud-model entitlements or prove Docker is usable. The second command prints the proposed host install/enable commands and makes no changes.

## Upgrade and installation

For an existing controller: inspect and resolve any uncertain remote execution; stop/disable the old Research Studio controller; stop other writers; make and verify a private backup using `tools/data.py`; preserve the old source/archive and record the exact home. Do not overwrite a running source tree. Versions 0.3.0 through 0.5.1 use schema 2. A 0.2.0 schema-1 installation needs the special rollback precautions in OPERATIONS.md and START_HERE.md.

After explicit approval for a new installation:

```sh
python3 tools/install.py --apply --trust-in-process-hooks
```

For a reviewed replacement, add `--allow-existing` only after backup. The installer resolves the host CLI from PATH and runs:

```text
kirocrew app install <absolute-path-to-this-folder>
kirocrew app enable research-studio
```

It does not change the host's security policy. The trust flag acknowledges the boundary; a host refusal must still be honored. If the installed host requires a restart for hook loading, coordinate it with the operator's other running work and use that host's supported procedure. Never restart the gateway or reconfigure all agents as an unexplained repair.

## Frontend contract

`app.json` declares `ui.entry: index.mjs`, relative to `ui/`, and page `/apps/research-studio`. KiroCrew normally serves the modules at `/apps/research-studio/ui/` and imports the default React component from `index.mjs`.

`index.mjs` imports `react` and `@kirocrew/app-sdk` from the host's import map. Hooks used are `useAppApi`, `useNavigate`, `useTheme`, `useAppInfo`; the embedded component is `ChatPanel`. Do not npm-install a non-existent standalone gateway client or ship another React instance. There is no build step: all five `.mjs` files, CSS and icon are deployable source.

The adapter mounts `mountStudio` once, stores changing hook values in refs, propagates the host's `active` flag for polling, and sets `data-host-theme`. Own modal dialogs do not contain ChatPanel because host popovers can use external portals. ChatPanel is a modeless supplemental conversation; its messages are not automatically learner attempts or grades.

The SDK owns request identity. JSON calls use the app API prefix. Binary ZIP/HTML exports use a narrowly allowlisted same-origin route and credentials, with redirects refused. Test this in the actual host session: no frontend check is a replacement for backend authorization.

## Backend and authentication contract

`backend.hooks:register_routes(ctx)` builds `AppRoute` records for the shared route table in `backend/api.py`. Startup initializes the controller; shutdown closes its jobs. Do not add an unrelated backend entry-point server or a second process that owns the same database unless the architecture is intentionally redesigned.

`actor(request)` accepts a positively identified dashboard user (`request['app'] == ''`) or the standalone middleware's authenticated operator marker. Agent/app tokens cannot approve or mutate the studio. If middleware representation differs on the installed host, document the incompatibility and adapt only after verifying the true identity contract; do not set the marker yourself to bypass it.

In host mode, `provider_for` derives a loopback origin from the bound socket and delegates only ephemeral Authorization/Cookie/session headers. It never forwards an internal secret or persists credentials. Background execution may stop when delegated credentials expire. That is not a reason to harvest a global token or enable a default-agent fallback.

## Agent/model contract

Eight declared names: `research-studio-conductor`, `rs-supervisor`, `rs-mentor`, `rs-methodologist`, `rs-investigator`, `rs-examiner`, `rs-writer`, `rs-evidence-triage`. The conductor is a chat agent for the `Research Studio/Conductor` folder (`setup/session-folders.json`); the controller never dispatches it. Like the roles it declares no tools and the deny-all rule. It lists every app skill (`app.json` `skills`: the twelve research skills plus `setup/session-folders`) as `skill://~/.kiro/crew/skills/research-studio/<skill>/SKILL.md` resources. Each role lists, the same way, the research skills its prompt's method guidance comes from; `rs-mentor`, which guides every checkpoint, lists all twelve. `tools/doctor.py` allows the full list for the conductor alone, and for a role only research skills, in manifest order. It has no folder tools, so the sidebar team in `setup/session-folders.json` is created by a `kirocrew-conductor` session running the vendored `setup/session-folders` skill (send `Set up session folders for research-studio.`); the skill only adds folders and cannot set their default agents. That path copies the layout other installed apps use; confirm it on the host. KiroCrew materializes files with the `research-studio--` prefix, but dispatch uses the declared name. Inventory checks require one app-owned match and no MCP servers. The profiles declare empty `tools` and `allowedTools`, which withhold app MCP tools but do **not** deny built-in shell/file tools on the observed Claude ACP member backend. The hand-written `permissions.rules` field is not projected as a built-in-tool deny. The controller executes its own bounded actions; ordinary native chat is supplemental and is not an approval or private-store boundary.

The live adapter reads `/api/agents/installed`, submits the shipped `workflows/one_step.py` to `/api/workflows/run`, polls `/api/workflows/runs/<id>`, and requests/observes cancellation. Finished status alone is not success: a valid nonempty structured payload is required. Model default is `auto`, resolved by the host. No model or entitlement is included in the ZIP.

Lost launch or unconfirmed stop remains uncertain. Inspect the actual native run before using Resolve. Never automatically replay an ambiguous POST. Core's exact HTTP 503 readiness codes `workflow_initialization_failed` and `workflows_unavailable` are returned before dispatch; the adapter treats only those responses as a definite blocked launch. Other 5xx responses and lost replies remain uncertain. This source behavior requires a supported app update before it applies to an installed copy. In 0.4.1, guided mentor feedback opens a configured-model/token form before the exact approval plan. `auto` remains the default, but the owner can request an already available model when the host's default is unavailable; an explicit choice does not grant provider access or establish a successful model turn.

## Native folders and sessions

The explicit “native link” control posts to this application's `/native` endpoint. `NativeBinder` uses the existing host folder/slot APIs. It creates a Research Studio root without a working directory or automatic mentor default (or adopts the one the session-folders setup made, only when it is the single top-level `Research Studio` folder, has no `project_dir`, and holds only folders `setup/session-folders.json` declares; otherwise it refuses with `native_root_uncertain`), then an exact-workspace project folder and `rs-<project-id>` session with declared `rs-mentor`. The new slot is filed in that project folder at birth, and the adapter verifies the response and a later slot readback. On a later link it reuses the saved root ID, clears the former all-project root working directory and `rs-mentor` default through the supported folder update, then reads that change back. An unrelated owner-selected root default causes a refusal, not an overwrite. Existing root ID and chat history are preserved. This source behavior requires a supported app Sync and native readback; it has not modified the installed folder yet.

Folder updates and project-link creation are separate host writes, not one atomic transaction. The controller records a partial root ID before subsequent changes so a later link can resume without inventing another root; a failed later step may leave the root cleared while the project link remains incomplete. A blank-root POST with a lost response is marked `root_create_pending` before dispatch: retries never issue another POST. A later link clears the marker only by adopting a root it can identify: the root another project already saved, or the single clean `Research Studio` root described above (which is what a lost POST leaves). Anything else keeps the `native_root_uncertain` refusal; inspect the native folder list, and do not delete a candidate root or clear the marker by hand. The gateway adapter allows only the exact folder-update route and declared methods. Source tests verify these behaviors with fixtures, not the live host.

This is additive, not a rewrite of the Sessions sidebar. Existing Learning/Apple/etc. folders are untouched. Host ownership is authoritative; operator-delegated requests may create user-owned folders. Do not claim app ownership from a name. Ambiguous workspace folders, moved folders, mismatched role names, and unexpected session IDs are refusals—not opportunities to rename someone else's records.

A native conversation is optional; standalone project records still work without it. The root folder is for navigation, not a private-data chat. A previously open root chat may retain its old working directory until that session ends; relinking a folder is not proof an already-running agent lost access. The project folder and prompt reduce accidental cross-project context, but do not isolate files: on the observed Claude ACP backend, built-in shell/file tools are still effective. Since the 0.5.1 round-2 fixes, `backend/native.py` writes `<project folder>/.claude/settings.local.json` with `permissions.deny` for those built-ins before the first folder or session write; KiroCrew 0.8.0.8 itself only maps MCP `disabledTools` into that file. Whether the deny holds is unverified until the live negative test passes. Until Core enforces and negatively tests a per-agent built-in-tool deny, use native mentor chat only for public or synthetic orientation, not private project records. Use the controller's supported project UI for private records, model reviews and approvals. Repeated link requests must be tested for duplication on the real host. Editing a project title in Studio does not automatically rename native folders; relinking refreshes the stored session title, not arbitrary folder names.

## Paths and environment

| Context | Source of the path/setting |
|---|---|
| Host app code | `<KIROCREW_HOME>/apps/research-studio` after host-managed copying |
| Host Studio data | `RESEARCH_STUDIO_HOME`, otherwise `<KIROCREW_HOME>/research-studio-data` |
| Default KiroCrew home | `~/.kiro/crew` when no override is present |
| Project workspace | `<Studio data home>/projects/<project-id>` |
| Standalone data | Explicit `backend.server --home`; default is documented by `--help` |
| Standalone bearer | Ephemeral printed URL, or deliberate process-only `RS_LOCAL_TOKEN` |
| Optional standalone host bridge | `RS_GATEWAY_URL` (explicit loopback origin) plus a credential: `RS_GATEWAY_COOKIE` (dashboard session cookie — what the host's dashboard API actually accepts) or `RS_GATEWAY_TOKEN` as a bearer, in the process environment |

Do not put secrets into HANDOFF.json, app.json, the example environment file, screenshots or the release. A local server URL's token grants access to local research records.

## Failure triage without weakening controls

| Symptom | Inspect first |
|---|---|
| App page/bundle is absent | Host app enabled state, actual installed `app.json`, files copied under `ui/`, relative module responses |
| React hook / missing export error | Host import map and SDK exports; duplicate React; pinned interface differences |
| Blank page after an interaction | Browser console, scoped CSS load, component errors, HTTP status; preserve any draft export before reload |
| 401 / 403 / `human_required` | Actual dashboard authentication and middleware identity; never forge a user marker |
| Agent preflight fails | Declared name, namespaced filename, unique inventory and absence of ambient MCP grants |
| Workflow finishes without result | Native run record, exact result envelope, schema errors and configured model access |
| A run is interrupted/uncertain | Native workflow/container execution state; no blind retry or acknowledgment |
| Native folder conflict | Stored workspace paths/IDs and actual ownership; resolve explicitly without moving other folders |
| Optional PDF/Docker/Quarto unavailable | Reviewed compatible runtime installation and its own acceptance tests; no unsafe fallback |

Complete HOST_SMOKE_TEST.md and the uncompleted HOST_ACCEPTANCE_TEMPLATE.json. Installation success is not a full-host acceptance record.
