# Local notes: where this App Kit text disagrees with the apps in this repo

Local addendum only. Every other file in this folder is vendored KiroCrew Core text and stays exactly as Core wrote it (decision D-L1, `tests/test_cross_app.py`); read it together with this page. Paths below are relative to the repository root. Checked against the nine `<app>/app.json` files and their agent JSONs on 2026-10-08.

## Manifest fields (manifest-reference.md)

| Vendored text | What the apps do | What to do |
|---|---|---|
| `backend` table lists `entryPoint`, `port`, `healthCheck`, `routes`, `type`, `hooks` only | `venture-control/app.json` `backend.gatewayClient: "app-token-v1"`; its backend imports Core's `kiro_crew.apps.gateway_client` and fails closed without it (`venture-control/backend/server.py`) | Treat `gatewayClient` as a Core opt-in this doc does not cover. `tools/verify_single_venture.py` requires it |
| `contributes` documents `commands` only | `agentic-voice-crew-bridge/app.json` `contributes.sessionControls[]` with `id`, `entryPoint`, `label`, `icon`, `statusPath`; `tests/test_cross_app.py` checks its `entryPoint` exists | Undocumented here; copy the shape from that app |
| App Icon section names `iconPath` only | `learning-hub/app.json` `iconPathDark: "ui/icon-dark.svg"` | The field is real: see [publishing-guide.md](publishing-guide.md) section 4 and [app-kit-platform.md](../kirocrew-specs/app-kit-platform.md) (`_ART_MANIFEST_FIELDS`) |
| `backend.port` typed `string`, `"auto"` or a port number | `pipeline-studio/app.json` `backend.port: 9171` (JSON integer); the other backends use `"auto"` | Not confirmed against Core whether an integer is accepted; the string type in the table is not what pipeline-studio ships |
| `permissions.mcpTools`: "Allowed MCP tool names", example `["cron_add", "cron_list"]` | Refs of the form `@<server>/<tool>`, e.g. `@kirocrew-dashboard/chat_folder_tree` (6 apps), `@kirocrew-core/<tool>` and `@kirocrew-work/<tool>` (`apple-engineering-control/app.json`); bare built-ins `execute_bash`, `fs_read` (`aws-operations/app.json`, `personal-crew/app.json`) | In this repo `mcpTools` is a disclosure of the tools the app's agents mount (`apple-engineering-control/tests/verify_package.py`, `learning-hub/tests/test_conductor_agent.py`), not a grant |
| "an empty `mcpTools` list is treated as unrestricted" | `venture-control/app.json` `mcpTools: []` while its conductor holds `@kirocrew-dashboard/session_create` and `session_send`; `research-studio/app.json` has no `mcpTools` | Read `[]` in venture-control as "the app backend gets no tools" (`venture-control/tests/test_r18_conductor_dispatch.py`), not as unrestricted |
| Agent tool refs not described | Agents use per-tool refs `@kirocrew-dashboard/<tool>`; learning-hub agents use `@learning-hub:<server>` for the app's own `mcpServers` (`learning-hub/agents/learning-hub-study-coach.json`) | Server naming `<app>:<server>` is in [app-kit-platform.md](../kirocrew-specs/app-kit-platform.md) section 1; never grant the whole `@kirocrew-dashboard` (enforced by `tests/test_cross_app.py`) |
| Keys not in this doc | `learning-hub/app.json` `curriculumRevision`; `venture-control/app.json` `workspaceRevision`; `agentic-voice-crew-bridge/app.json` `permissions.events` `slots:own` | Core keeps unknown fields (Forward Compatibility section). `slots:own` is in app-kit-platform.md |
| `platform.os` default `["macos", "linux"]`, no value list | `research-studio/app.json` `platform.os` includes `"windows"` | Valid: publishing-guide.md section 7 lists `macos`, `linux`, `windows` |

Documented and used as described: `jobFamilies`, `useCases`, `highlights`, `configuration` (string arrays), `platform`, `dependencies` (`managedBy`, `commands`), `mcpServers`, `ui.sidebar`, `ui.pages[].iconUrl`, `backend.hooks`, `contributes.commands`.

## Examples and getting-started.md

| Vendored text | What the apps do | What to do |
|---|---|---|
| README.md: "a fuller one with skills and a backend"; `examples/full-app/README.md`: `cd full-app/ui && npm install && npm run build` | `examples/full-app/app.json` has no `backend`; `examples/full-app/ui/` holds only `src/App.tsx` (no `package.json`, no `dist/index.mjs`) | The full-app example does not build or install as written. Copy a real app's `ui/package.json` + `ui/build.mjs` (esbuild), e.g. `aws-operations/ui/` |
| getting-started.md tree shows `ui/vite.config.ts` | Built UIs use `ui/build.mjs` + esbuild (`agentic-voice-crew-bridge`, `aws-operations`, `venture-control`); `learning-hub`, `personal-crew`, `research-studio` ship a hand-written `ui/index.mjs` with no build; `pipeline-studio` ships only `ui/dist/` | Any of these loads; there is no vite in this repo |
| getting-started.md: `"mcpTools": ["cron_add", "cron_list"]` and "The App SDK checks declared permissions before each request" | `@kirocrew-dashboard/<tool>` refs (see above); manifest-reference.md says the block is advisory and only `permissions.api` is confined, by the gateway's app-token scope | Trust manifest-reference.md over getting-started.md here |
| getting-started.md and `examples/full-app/agents/ticket-analyst.json`: `"tools": ["@kirocrew-core"]` | No app agent grants a whole core server; apple-engineering-control grants `@kirocrew-core/<tool>` one by one | Grant per-tool refs |

## api-reference.md and migration-guide.md

| Vendored text | What the apps do | What to do |
|---|---|---|
| api-reference.md: "Python app backends verify this with `kirocrew-client`" (`from kirocrew_client import verify_proxy_request`) | No app imports `kirocrew_client`. Backends ship their own verifier: `backend/proxy_auth.py` in agentic-voice-crew-bridge, aws-operations, pipeline-studio, venture-control; `verify_signature` in `learning-hub/backend/server.py` | Same header and HMAC message as documented; no `pip install kirocrew-client` is needed |
| migration-guide.md "When to use which": app backend managed by KiroCrew uses `kirocrew_client` for outbound calls; api-reference.md: the client reads `~/.kiro/crew/apps/{name}/.app_secret` | venture-control's backend calls Core's `kiro_crew.apps.gateway_client` with the `gatewayClient` opt-in and never reads a token or app secret itself | Follow venture-control for an app backend that must call the gateway |
| api-reference.md REST table lists `/api/apps/{name}` and fixed sub-paths only | `backend.hooks.routes` handlers answer under `/api/apps/<name>/<path>` (`research-studio/backend/server.py`, `learning-hub/tests/test_gateway_routes.py`); `permissions.api` lists that prefix in four apps | The hook-route prefix is real but undocumented here |
| api-reference.md "WebSocket event types" list | `agentic-voice-crew-bridge/app.json` `permissions.events` also uses `tool_result`, `approval_resolved`, `chat_status`, `voice_complete`, `voice_error`, `session_summary` | Not confirmed against Core; the list is not exhaustive for this app |
| migration-guide.md: "endpoints that have existed since KiroCrew 1.0" | Every app declares `minKiroCrewVersion` 0.6.0 to 0.8.0 | Read the version as Core's own numbering; the apps target pre-1.0 gateways |

## publishing-guide.md

| Vendored text | What the apps do | What to do |
|---|---|---|
| Section 4 icon "Square, **512x512**, **opaque**"; section 14 "Icon committed, square, 256x256 or larger" | Only `learning-hub/app.json` declares `iconPath`; its `ui/icon.svg` and `ui/icon-dark.svg` have a 512 viewBox and no background fill (transparent). The other eight apps declare no store icon | The guide disagrees with itself (512 vs 256). Before a store listing: add an opaque background to learning-hub's icons and an `iconPath` to the others |
| Section 14 "At least one screenshot and one hero image committed" | No app declares `screenshots` or `heroImage*` | Needed only for an official store listing |
| Section 14 "UI bundle built and committed (`ui/dist/index.mjs`)" | `ui.entry` is `index.mjs` in learning-hub, personal-crew, research-studio; pipeline-studio has no `ui.entry` and uses `ui.pages[].entryPoint` `dist/page.mjs` | Fine: `ui.entry` is relative to `ui/`; the checklist path is an example |
| Section 9: third-party executable code runs only with `agent.apps_allow_third_party` set to `true`; "say so in your README" | Seven apps have a backend or hooks; none says so in its README. `research-studio/app.json` `configuration` mentions approving trusted hooks; `software-engineering-control/README.md` names per-app trust `agent.apps_trusted` / `agent.apps_trusted_local` | Per-app trust is in [app-kit-platform.md](../kirocrew-specs/app-kit-platform.md) ("Execution consent is repository-bound"); prefer it over the global switch |
| Section 6 `dependencies.optionalCommands` | Not in manifest-reference.md; no app uses it | No action |

## Changes needed elsewhere

`docs/kirocrew-app-kit/session-folders/session_folders.py` module docstring says only `kirocrew-conductor` creates the folders, while `SKILL.md` beside it says the app's own conductor runs it first. The file must stay byte-identical with the nine `<app>/setup/session-folders/session_folders.py` copies (`tests/test_session_folders.py`), so it is not edited here.
