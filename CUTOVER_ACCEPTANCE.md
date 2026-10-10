# Venture Suite Cutover Acceptance Packet

## Purpose and boundary

This packet is the single handoff from the self-contained Venture Suite source
packages to a separately authorized KiroCrew Core cutover. It is a checklist,
not an installer, a runtime switch, or approval to alter KiroCrew, schedules,
providers, credentials, or external services.

> **Superseded topology (2026-09-21, PR #52).** This packet originally described a
> three-package Venture Suite. The owner then selected ONE installable package —
> `venture-control` (display name **Venture**) — with Research and Finance as
> internal modules; the split packages were retired and their top-level folders
> removed (2026-09-27). See `docs/SINGLE_VENTURE_MIGRATION.md` and
> `KIROCREW_VENTURE_SUITE.md`. The cutover checklist below still governs an
> authorized Core session; only the package topology changed.

The one app source package is Venture Control (display name **Venture**):

| Package | Static package scope | Runtime state |
| --- | --- | --- |
| `venture-control` | v0.9.0 source: 57 declared agents (`venture-control-conductor` plus 56 specialists: 54 app-local and 2 module roles, `research-opportunity-lead` and `finance-lead`), 19 skills, 20 SOPs, company/governance/template records, UI and a Gateway-proxied Python backend | v0.7.1 last read back installed and enabled (2026-09-24); live specialist acceptance remains partial |

All 57 agent definitions have `model: "auto"` and `includeMcpJson: false`, and
`company/suite-display-index.v2.json` records all 57 as `toolBindingState: "unbound"`
(checked 2026-10-08). Their declared `tools` fall in the R13-V-D4 tiers: R20
(2026-10-04, W5 and W7) left 54 agents as below, and the three department leads
added on 2026-10-08 (`operations-admin-lead`, `people-contractors-lead`,
`data-metrics-lead`) are writer tier (`fs_write` in `tools` only; the other
tiers were not recounted): 7 read-only (`fs_read`, `grep`, `glob`, `thinking`),
3 research (read-only plus `web_fetch` and `web_search`, in `tools` only), 27
writer (adds `fs_write`; the 10 Venture Apple copies also keep `code`; W7 added
`bookkeeping-lead`), 11 reviewer (adds `code`, `execute_bash`), 8 builder
(adds `code`, `fs_write`, `execute_bash`) and the conductor (adds `execute_bash`,
plus the approval-gated `session_create` and `session_send` refs). The 10 Apple
copies dropped `execute_bash`. Declared tools are requests, not bindings. Model
intent, requested capabilities, legacy rooms, schedules, and workflows are
retained as non-binding migration references. `app.json` declares no outbound
network, MCP tools, cron or spawn, and the package stores no credentials. It does
ship a backend: `backend/server.py`, a Gateway-proxied Python process that returns
only Core's own-app agent projection and rejects every request except `/health`
that the Gateway did not sign, plus the `suite_routes.py` record and workspace
routes.

v0.7.2 record (superseded by the paragraph above): 50 declared agents, 17 skills
and 12 SOPs; 10 read-only, 10 writer, 11 reviewer, 18 builder and the conductor;
`allowedTools` pre-approved only reads (plus `code` on the 29 reviewer and builder
roles), so every write and command asked.

## Preconditions for an authorized Core session

Do not start a cutover until each item has a fresh, recorded result:

1. An owner selects an exact KiroCrew Core checkout, revision, installed build,
   and target Gateway. The source revision and installed build must be shown
   separately; an installed sidebar entry is not sufficient.
2. Core must supply the reviewed app-scoped projection contract the Venture app
   depends on (`backend.gatewayClient: "app-token-v1"` plus
   `/api/app-projections/agents`) and the native dashboard handler contracts the
   package reads. The former `kirocrew-core-overlay/` patch packet was retired on
   2026-09-28: it added `/api/crew/*` Team Board routes that the Venture app no
   longer uses and now explicitly forbids. This workspace must not be used to
   alter Core directly; Core changes belong in `nibelung-vault/KiroCrew`.
3. The `video-pipeline-control` app is retired (folded into `pipeline-studio`
   2.0.0). If the target host still holds its installed-app record, remove it
   only through KiroCrew's supported uninstall lifecycle and record the result.
   Never hand-edit an installed-app record or cache.
4. The Gateway's third-party app execution policy is explicitly accepted for
   the target. A manifest permission declaration does not prove enforcement.
5. Save a baseline of the app list, app manifests, visible owned slots,
   effective provider/model advertisement, effective capabilities, workspace
   scope, approval state, and event-readback support. Unknown or rejected must
   remain recorded as such.

## Acceptance matrix

Each row needs source/time/revision, the raw supported readback or receipt,
and an explicit pass/fail/no-go decision. A static package build is evidence
only for the first row.

| Gate | Required positive evidence | Automatic no-go |
| --- | --- | --- |
| Package integrity | `./verify-venture-suite.sh` passes from this workspace; exact app versions and bundle ID recorded | Missing resource, changed generated capture, or manifest/package version mismatch |
| Registration | Each local package is installed through the supported Core lifecycle; returned installed manifest matches the reviewed source manifest | Registration only is reported as UI/runtime acceptance |
| Hosted UI | Each declared page opens in the target host, host SDK imports resolve, and unavailable telemetry visibly stays `unknown` | Fixture values, browser-local authority, or a missing page/host import |
| Team and timeline | The supported Team Board contract returns only app-owned/visible slots; event ledger is bounded, chronological, redacted, and read-only | Foreign-slot exposure, event mutation, or inference of an outbound action from a queued/running item |
| Role and capability | Supported readback distinguishes requested, effective, rejected, and unknown model, skill, tool, MCP, workspace, and approval values | `model: auto`, a catalog label, or a policy record treated as an effective binding |
| Model execution | Exact advertised provider-qualified model ID, exact selected ID, and one bounded completed turn receipt are recorded | A similarly named model is substituted; no accepted completion receipt |
| No-tool safety | A bounded no-tool/no-external-effect canary completes with a Core receipt and no unapproved effect | Any network, MCP, filesystem, spawn, schedule, credential, or external effect occurs or cannot be observed |
| Approval boundary | Approval cards are projections; a host-owned approval action and durable receipt are observed separately | App UI writes an approval or treats a card state as authority |
| Domain records | Research remains source/citation/freshness/receipt aware and Finance remains unknown-by-default until reviewed facts are admitted | Invented research evidence, financial facts, commitments, or approval receipts |
| Zero-consumer cutover | With no access to any retired legacy system in the controlled test, the accepted apps and Core show no runtime/config/job/log dependency | Any retired-legacy path, process, configuration, job, or runtime dependency remains |

## Evidence record template

Record one immutable, redacted evidence item per gate. Do not put credentials,
raw private prompts, customer data, or unredacted tokens in this workspace.

```text
Gate:
Decision: pass | fail | no-go
Observed at (with timezone):
Core checkout and revision:
Installed build identity:
Venture package and version:
Supported surface / command:
Requested value:
Advertised value:
Selected value:
Effective value:
Receipt / redacted evidence location:
External effects observed: none | describe
Reviewer and founder decision:
```

## Legacy retirement record

The legacy company systems were retired on 2026-09-08. That removal does not
prove registration, enablement, or live acceptance of the Venture Suite; every
gate above remains required. Nothing in this repository references the retired
systems or depends on them at runtime. The Venture app's Core requirement is the
app-scoped projection contract; see `docs/SINGLE_VENTURE_MIGRATION.md` for the
source-versus-installed boundary.
