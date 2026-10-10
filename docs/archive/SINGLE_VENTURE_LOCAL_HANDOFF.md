# Single Venture package — published implementation and local handoff

> Archived 2026-10-08 (moved from `docs/` to `docs/archive/`): a dated record, not current
> instructions. Current state: [`../../README.md`](../../README.md); archive index: [`README.md`](README.md).

## Local status — 2026-09-24

Supported native lifecycle readback now shows `venture-control` v0.7.1 enabled,
with local source origin and gateway resources/lifecycle. The installed and
reviewed-source `ui/dist/index.mjs` both have SHA-256
`9fd43d638aa926c17f777e0e91412c42fb0d71b09079e800c4765f042f18c2cd`.
The live gateway on port 5476 is Core v0.8.0 from the **source checkout**;
the Electron shell runs from a packaging worktree, and
`/Applications/KiroCrew.app` is absent. This is not packaged-Core deployment
acceptance.

After the supported update, the integrated UI and all 14 native Venture
folders remained visible, including the corrected Control/Research/Finance
defaults. One new Frontend specialist chat selected `frontend-engineer`,
completed a harmless model turn and survived normal refresh/reconnect. A
fictional Finance forecast was saved as a native Artifact and read back after
reconnect with the same version and calculations. These are bounded live
receipts, not coordinator-to-reviewer acceptance. The Research specialist
reported that the requested Knowledge-read tool was not callable in its chat;
no source retrieval or provenance was claimed. The v0.7.1 projection still
reports **unavailable**, not an empty team, inside the macOS app sandbox.
Core PR #85 is open for the narrow sandbox peer-proof repair and has not been
merged or loaded. Full Venture workflow, Tasks, AWS cross-app routing,
cancellation, mobile and independent review acceptance remain pending.

## Verified 2026-09-22 state

The 2026-09-22 target was one installed package: app ID `venture-control`,
displayed as **Venture**, then version `0.7.0`. Research and Finance are
internal modules; do not Sync or reinstall `venture-research` or
`venture-finance`.

### Source and installed package

- The release evidence for Apps PR #54 used source commit
  `92ae20c28fdbe10cd76a583100b86bd6b7eece67`. It fixes a real live failure where
  the built dashboard relied on a missing global `React`; the build now imports
  the JSX runtime explicitly. That historical source identity is not a claim
  about the current source checkout or packaged gateway revision.
- Supported native Sync read back Venture as enabled at `0.7.0`. The installed
  bundle and source bundle had the same SHA-256 after Sync, and the live dashboard
  rendered after a normal dashboard reload/reconnect.
- The old Research and Finance registrations were retired on 2026-09-22 through
  the supported native **keep-data** lifecycle, after a read-only impact review.
  The review found no unique user data, native database references, Sessions
  anchors, jobs, backends, or dependency from the integrated package.
  The operation removed their registrations and app-owned payloads, retained the
  shipped `data/seed.json` files, and did not edit native stores, folder ownership,
  private records, Venture Control, or the running gateway. Their deliberately
  retained global skill residuals are outside the uninstall's ownership and require
  a separate owner-approved review before removal. Do not Sync or reinstall the
  retired split packages.

### App-scoped agent projection source

The retired dashboard calls to broad host-team discovery and approval/event
endpoints are replaced in merged v0.7.1 source by a Venture-owned,
Gateway-proxied projection backend. Its browser UI receives only the
Core-materialized identities belonging to `venture-control`; it does not receive
an app secret or token, and it renders loading, successful empty, and unavailable
states distinctly. Materialization is not runtime execution, model, tool,
approval, Task, Artifact, Knowledge, or privacy evidence.

The Venture v0.7.1 source requires a compatible Core release with the reviewed
`app-token-v1` backend client. On an older packaged Core, its backend must return
the explicit unavailable state; do not add a URL, port, token, or secret to app
configuration as a workaround. Apps PR #59 merged this adapter as
`c8e2a1461c79109d14ce7f49c551faf22da50ec2`. The supported local update
and matching UI-bundle readback are recorded in the current status above;
projection execution still needs the separate Core sandbox repair.

The required Core app-token client is merged on Core `main` at
`0905c6150b77bf8f7282bab7d3bb3bbfba2338db` (PR #74). That source merge is not
packaged-runtime evidence. The current source-checkout gateway supplied the
client for the observed local update, but a later packaged Core replacement
must be qualified and verified separately.

Research and Finance remain app-owned integrated modules and can appear only
when Core materializes them. `aws-agent` remains owned by `aws-operations`; the
Venture projection deliberately renders AWS & Deployment as cross-app binding
unavailable until a separately reviewed, owner-approved Core capability exists.
It neither duplicates the agent nor makes an AWS call.

### Native Sessions result

The native workspace page was used with exact existing Venture, Control, Research
and Finance anchors. The applied plan created the remaining 10 folders, reported
preserved history and permissions, and returned a native readback of 33 total
folders. A fresh replay preview returned zero changes.

The rendered tree has the one Venture root and 13 descendants: Control; Product &
Design; Web & AWS Engineering with Frontend, Backend & Data, Security & Privacy,
Quality & Reliability and AWS & Deployment; Business & Clients with Growth &
Content; Research; Finance; and Library. Existing labels `Venture Control`,
`Venture Research`, and `Venture Finance` are preserved anchors, not duplicates.

The original root remains inherited. A 2026-09-22 native Folder Settings
readback found that anchored Control inherited the root's empty default; its
folder default was explicitly set to admitted `chief-of-staff`, and a new
chat in Control selected that agent. The separate supported Folder Settings
action set the previously blank anchored
Research and Finance defaults to `research-opportunity-lead` and `finance-lead`;
the live Sessions sidebar read both values back. New folders read back the desired
specialists, including the existing `aws-agent`. Folder selection remains
navigation only and grants no tools, AWS access, private data access or execution
authority.

### Evidence and remaining acceptance

New source checks for PR #54: `npm ci --ignore-scripts && npm run check` passed;
focused Venture tests passed `116` with `64` known aiohttp `NotAppKey` warnings;
`python3 tools/verify_single_venture.py --require-build --core-root
/Users/luisbrel/kirocrew-build` passed. Earlier release verification and the
separate Learning tests remain historical evidence, not a substitute for this
turn's GUI result.

At the 2026-09-22 packaged-runtime check, the installed 0.7.0 bundle was the
live-install readback, not proof that merged v0.7.1 was installed. The
authenticated packaged 0.7.0 Control view reported `HOST EVIDENCE UNAVAILABLE`
with no visible teams; its
Research, Finance, and Tasks & Artifacts views each showed
`Unavailable: api.raw is not a function`. These are reproduced compatibility
failures, not completed workflows. Folder defaults prove
native routing configuration but not completed specialist execution, a tool grant,
Artifact, Knowledge, task-lane, mobile, or independent-review workflow. Keep the
two approved Research Knowledge read references exactly as listed below; automatic
ingestion and agent publication remain disabled.

### Historical conversion material

The former pinned-baseline converter instructions and point-in-time 2026-09-21
status were retained in Git history as historical provenance. They are not a
current execution procedure: do not recreate the old conversion worktree, rerun
the converter, reinstall split packages, or reset current main to its old
baseline. Fetch current refs and record source, installed and running identities
separately before any future change.

## Boundaries and final report

Use supported owner gates, with exact phone-reachable confirmations when required.
No internal-secret borrowing, owner impersonation, broad grants, Actions activation,
AWS calls, paid compute, payments, customer contact, automatic ingestion, resumed
crons, unrelated cleanup, archive recreation or unattended retry loops.

The only Research MCP read refs approved for this test are:
- `@kirocrew-core/local_knowledge_search`
- `@kirocrew-core/knowledge_list_sources`

Keep `knowledge.auto_add_documents=false`, artifact auto-ingestion off, and agent
publication denied. Preserve Apple/Learning private state and all native histories.
A source folder or test pass is not proof of those capabilities.

Return short bullets: source/release PR and commit, canonical local commit, running
Core identity, installed single-package version, old registration disposition,
actual Sessions tree/defaults, real native run/Artifact/Knowledge identifiers, exact
build/test/review outcomes, and remaining owner actions. Mark each phase separately:
kit publication, source conversion, release build/merge, installation, live acceptance.
Only remove this task's branches after verifying their work is merged and no local
work depends on them; leave every unrelated branch/worktree alone.
