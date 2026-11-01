# kirocrew_apps

Source for ten installable KiroCrew apps. Each app is self-contained in its own
folder: its agents, skills, SOPs, UI, backend and setup files ship inside it.
KiroCrew Core owns agents, sessions, models, Tasks, Artifacts, Knowledge,
approvals and audit receipts; no app here holds shadow authority. A source
commit, a green test or a prepared candidate is not an installed, enabled or
accepted app.

## Apps

Versions and counts are read from each `<app>/app.json` (2026-10-23). "Skills"
counts every entry the manifest lists, including `setup/session-folders`.

| App | Version | What it is |
|---|---|---|
| [venture-control](venture-control/README.md) (Venture) | 0.9.0 | One installable Venture package with Control, Research, Finance, engineering and business departments: 57 agents (its conductor and 56 roles), 19 skills, 20 SOPs. Research and Finance are internal modules under `modules/`, not separate apps. Last read back installed: v0.7.1 (2026-09-24). |
| [aws-operations](aws-operations/README.md) | 0.4.0 | Security-first AWS operator (`aws-agent`) and its conductor, the `aws-cli` skill, 2 SOPs, and a read-only posture, exposure, credential-age, guardrail and audit dashboard for the account and Regions set in its settings (no built-in account). Not proof of account security. Windows/macOS/Linux. |
| [learning-hub](learning-hub/README.md) (Learning) | 0.20.1 | Handbook-backed degree position, full six-semester module and assessment catalogue, live-refreshed scheduled-versus-drift scenarios, serialized timer-confirmed time-plus-credit learning rate with required hours and minutes, a compact German A1-to-B2 planning and recorded-pace metric, phone/tablet-ready responsive navigation and organized dashboards, and course workspaces for 9 courses: 11 agents (its conductor, a study coach and nine course tutors); skills `course-tutor`, `learning-protocol`, `study-pack` and `course-factory`; the bundled Learning Protocol under `learning-protocol/`. macOS/Linux/Windows. |
| [apple-engineering-control](apple-engineering-control/README.md) | 0.2.2 | Chat-first Apple engineering team: its conductor and 32 skill-backed specialists, 36 skills (34 under `library/skills/`), 16 SOPs, owner-only signing and release. Generated from the dormant Apple Protocol kit in `_sources/` (below). |
| [research-studio](research-studio/README.md) | 0.5.1 | Local research apprenticeship and bounded research harness: its conductor and 7 research roles, 13 skills. Model-backed review and other live workflows remain unverified. macOS/Linux/Windows. |
| [personal-crew](personal-crew/README.md) | 0.9.1 | Personal-assistant skills (`apple`, `briefing`, `date-planner`, `trip-planner`, `household-finance`, `opportunity-alerts`, `google-workspace`, `personal-crew`, `personal-protocol`, `voice-brief`) behind one conductor and bounded app-owned workers. Travel includes clickable places, deep cultural guides and a readable pocket edition that preserves booking details, alternatives and cultural notes while keeping repeated source chips out of print. Private household finance and energy oversight includes local PDF/image OCR, review-before-import, bills, consumption, tariff/meter facts, expenses, debts, instalments and budgets, one stable owner-only HTML dashboard and a local-only analyst. The briefing engine has a reproducible app-owned Python dependency profile. Also transition-only alerts, session archiving, third-party `i-have-adhd`, vendor-managed `ego-browser` with the Pepe Energy read-only site pack, shared SOPs and the approved zero-model opportunity watcher. macOS only. |
| [software-engineering-control](software-engineering-control/README.md) | 0.9.13 | Vendor-neutral engineering team: its lead (the app's conductor), eleven specialists, 21 skills written in the app's own words, routing and work-ledger integration, and generated Kiro CLI hard-deny rules for shell and file writes. |
| [agentic-voice-crew-bridge](agentic-voice-crew-bridge/README.md) | 0.3.8 | The Wanda voice chip and page: per-chat voice and bounded loops behind KiroCrew's own approval and auto-nudge authorities, with its conductor. macOS/Linux. |
| [pipeline-studio](pipeline-studio/README.md) | 2.2.0 | The whole video studio in one app: the video-pipeline repository read live (program ledger, ComfyUI workflows as node graphs, rendered previews) plus the studio that plans, quotes, approves, runs, retakes and reviews. 18 agents (its conductor and 17 studio roles), 33 skills, network on; the engine is bundled and the repository path is optional. Run controls need Mac/Linux; elsewhere they answer 501 and every view still reads. |
| [local-models](local-models/README.md) | 0.2.4 | The private Qwen-family lifecycle used through KiroCrew's normal Claude Code ACP transport: supervisor, six advertised routes including Qwen3.6 oQ4e MTP, verified per-route load/unload state, serialized lifecycle, route-level heavy-model eviction, idle TTL, loopback OpenAI-compatible proxy, diagnostics and bounded logs. Its conductor explains state but owns no KiroCrew session, approval or provider authority. macOS only. |

Every app ships `<app-id>-conductor`, except software-engineering-control, whose
conductor is `software-engineering-lead-swe`. On install each app adds its own
Sessions folder tree from `setup/session-folders.json`
([schema](docs/schemas/session-folders.schema.json),
[skill](docs/kirocrew-app-kit/session-folders/SKILL.md)).

## Rules that span apps

- Every skill an app uses ships inside that app ([AGENTS.md](AGENTS.md)). Shared
  libraries (Agent Core, sloplib, source verification) live once, in
  `personal-crew/lib/`; other apps point at it.
- Third-party skills live in `<app>/github-public-skills/<skill>/`, never under
  `skills/`, with the upstream licence and an `UPSTREAM.md`; vendor-managed
  skills live in `<app>/vendor-skills/<skill>/`. See
  [`docs/github-public-skills.md`](docs/github-public-skills.md). Upstream pins
  are in `tools/upstream-sources.yaml`; `python3 tools/upstream_skill_check.py check`
  compares them with upstream (network).
- Teach me / Build with me / Execute and report: the shared mode contract is
  [`docs/shared-team-working-modes.md`](docs/shared-team-working-modes.md),
  projected per app by `tools/prepare_team_modes.py`
  ([rollout](docs/TEAM_MODE_ROLLOUT.md)).
- Heavy datasets, checkpoints, raw traces, telemetry, videos, caches and
  generated reports belong in an explicitly initialized runtime directory
  outside every source checkout; being ignored by Git is not enough.
- Treat unavailable host telemetry as `unknown`; never fall back to fixture data.

## Venture

The owner selected ONE installable `venture-control` package (display name
Venture), with Research and Finance as internal modules. The split
Research/Finance packages are retired; do not rerun the converter, install split
packages or recreate retired repository archives. See
[the migration and acceptance contract](docs/SINGLE_VENTURE_MIGRATION.md),
[`KIROCREW_VENTURE_SUITE.md`](KIROCREW_VENTURE_SUITE.md) and
[`CUTOVER_ACCEPTANCE.md`](CUTOVER_ACCEPTANCE.md).

One Venture dashboard with internal tabs is the presentation target (Overview &
agents, Research, Finance, Tasks & Artifacts, Workspace setup, in
`venture-control/ui/src/App.tsx`); live UI/API acceptance remains pending.
The Research role covers user-selected subjects (literature review, methods,
design comparison, replication, experiments), not only AI; it saves through
native Artifacts and Knowledge, and local exports are proposals, not saved
artifacts. The [Venture Research component](venture-control/modules/research/research_improvement/README.md)
documents its storage, execution and evidence safeguards.

The manifest declares 57 agent files (its conductor and 56 roles) and 20 SOPs,
not 57 operational or admitted agents. Its grants, as the source files hold them:

- `research-opportunity-lead`, `ux-researcher` and `apple-market-researcher` hold `web_fetch`
  and `web_search` in `tools` only, never in `allowedTools`; KiroCrew's own permission system
  decides each call. No other Venture agent holds a web tool.
- `venture-control-conductor` holds `@kirocrew-dashboard/session_create` and
  `@kirocrew-dashboard/session_send` in `tools` only, never in `allowedTools`; its prompt waits
  for the owner's explicit yes before every start.
- The 10 Venture Apple builder copies (`apple-backend-engineer`, `apple-frontend-engineer`,
  `apple-qa-release-engineer`, `apple-design-system-engineer`, `ios-engineer`, `ipados-engineer`,
  `macos-engineer`, `watchos-engineer`, `visionos-engineer`, `widget-app-intents-engineer`) had
  `execute_bash` removed: writer tier, with `fs_write` in `tools` only.
- R20 added four `permissions.api` entries: KiroCrew Core's `/api/sel/events` and
  `/api/agents/installed` (the page only reads them, with GET), and Venture's own
  `/api/apps/venture-control/permission-probe` (GET) and `/api/apps/venture-control/web-switch`
  (GET and POST). `network`, `spawn`, `cron` and `storage` stay `false`; `mcpTools` and `events`
  stay empty.

## Software engineering

[`software-engineering-control/`](software-engineering-control/README.md) is
maintained source and installable app in one tree; the separate
`software-engineering/` source tree was folded into it on 2026-10-02, so there is
no importer. Its 21 skills are written in the app's own words and include
`brel-skill`, `coding-lessons`, `database`, `documentation`, `repo-audit`,
`repo-hygiene`, `security-review` and `ui-designer`; it no longer vendors the
retired `github-public-skills/` packages. Every agent also links the host's
work-ledger `work_brief` and `work_report` tools, and carries generated shell and
file-write deny rules that Kiro CLI enforces before approval.
It also carries 28 role cards and 75 reference skill cards under `library/`. Cross-team work is routed by domain:
`software-engineering-control/tools/route_work.py` resolves the owning conductor
and, with `--verify-host`, checks that conductor's registered host agent exists
before emitting a handoff. A routing entry grants no capability and transfers no
approval; KiroCrew Core remains the only dispatcher. See
[`ROUTING.md`](software-engineering-control/library/agent-system/ROUTING.md).

## Dormant Apple engineering source

[`_sources/apple-protocol-dormant/`](_sources/apple-protocol-dormant/README.md)
is the Apple Protocol engineering kit (32 roles, entry skills, specialist
references, release gates, reference product), moved here on 2026-09-27, nested
inside apple-engineering-control on 2026-09-30 and moved out of every app root
on 2026-10-08, so no app install copies it. `apple-engineering-control/library/`
is its sealed copy. It is dormant source, not an app: no
`app.json` at its root, nothing installed, enabled, registered or applied.

## Briefings

Briefings is not an app. The read-only `briefings` reader was uninstalled with
Keep app data on 2026-09-24; the briefing engine lives in `personal-crew`, and
the dashboard-owned schedules and the native `daily-brief` Artifact remain the
supported workflow ([record](docs/archive/BRIEFINGS_RETIREMENT_20260924.md)).

## Open acceptance gates

| Work | Required evidence still missing |
|---|---|
| General Research live capability | Actual permitted source/Knowledge retrieval, subject review, useful learner checks and native output readback |
| Main Venture entry | Reviewed real folder/default-agent migration, preserved history and actual coordinator readback |
| Coordinator delivery | Native admitted tools/executor identities, bounded implementation runs, cancellation, tests and independent review |
| Single dashboard | Locked build of the implemented tabs, matching compiled output and live UI/API checks |
| Three modes | Build/install the five app candidates; verify Teach me / Build with me / Execute and report without extra grants |
| Learning | Reviewed material, approved source hashes, private model/memory admission, live tutoring; new-family video support still absent (as last recorded) |
| AWS | Approved read-only identity/account/Region/resource inventory, authenticated findings and separately approved remediation |
| Business | Real permissioned discovery, delivery cost and buyer/pricing response; the internal offer remains unvalidated |
| Native experiment connection | Bind managed execution and publication to native Tasks and actual owner Artifact/Knowledge ports; verify denial, cancellation, versions and retries |
| Large/untrusted jobs | Kernel-enforced resource isolation, protected evaluator, in-worker GPU/MLX metrics, cross-study dependencies/pins and partial-operation recovery |
| Pretrained models | Approved model/tokenizer/licence, permissioned data, hardware/cost budget and independent retained-capability evaluations |
| Agent/RSI improvement | Prospective fixed-model changes, equal-budget controls, held-out families and independent meta-improvement; no self-editing approval/evaluator rules |
| Full acceptance | Complete current app/model checks and actual private-scope operation, not only selected tests |

## Where things are

- [docs/INDEX.md](docs/INDEX.md): index of the repository documents, live and archived.
- [tools/README.md](tools/README.md): repository-level tools and how to run the root tests.
- [docs/LOCAL_TEST_RUNS.md](docs/LOCAL_TEST_RUNS.md): how to run the app suites locally.
- [docs/kirocrew-app-kit/](docs/kirocrew-app-kit/README.md), [docs/kirocrew-specs/](docs/kirocrew-specs/CORE_LINKS.md), [docs/kirocrew-rfcs/](docs/kirocrew-rfcs/CORE_LINKS.md): vendored KiroCrew Core platform contracts, left as Core wrote them; local deviations are in each folder's `LOCAL_NOTES.md` where one exists.
- [docs/research/EXPERIMENT_LAYERS.md](docs/research/EXPERIMENT_LAYERS.md): model versus agent research.
- [learning-hub/docs/FAMILY_ADMISSION.md](learning-hub/docs/FAMILY_ADMISSION.md): private tutor/source gates.
- [venture-control/maintenance/verify_coordination_source.py](venture-control/maintenance/verify_coordination_source.py): native coordination source check.
- [tools/repository_retirement/README.md](tools/repository_retirement/README.md) and [retirement status](docs/consolidation/retirement/STATUS.md): the finished 2026-09-20 repository retirement and AI-Venture's recovery recipe.
- [docs/archive/](docs/archive/README.md): dated records, including this README's [earlier dated sections](docs/archive/README_HISTORY.md).

The host supplies React and `@kirocrew/app-sdk`. `ui.entry` is relative to `ui/`,
so `dist/index.mjs` remains correct. Build source and generated UI together. Do
not change identities, private exports, broad permissions, schedules or Actions
merely to make a blocked check green. Negative findings and failed attempts
remain evidence.
