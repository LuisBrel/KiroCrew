# Software Engineering Control

Version 0.3.0 ([CHANGELOG.md](CHANGELOG.md)).

A chat-first KiroCrew app for a **vendor-neutral software engineering team**: a
conductor and eleven specialists, each backed by installed skills, with a
cross-team routing contract and independent review boundaries.

## Status

**Active, and the only copy.** On 2026-10-02 the separate
`software-engineering/` source tree was folded into this folder: this app is
now both the maintained source and the installable package. There is no
importer and no second tree to regenerate from. Nothing in this folder installs,
enables or registers itself; installing is a separate, explicitly authorised
KiroCrew step (see Install).

## Team

| Agent | Does | Skills (mapped as `skill://` resources) | Tools |
|---|---|---|---|
| `software-engineering-lead-swe` | Conductor: explains the app and the three working modes (teach-me, build-with-me, execute-and-report), routes by owner, writes the task graph, assigns one specialist per node, accepts on evidence | software-engineering-control, wayfinder, grilling, handoff, wait-what, wizard, coding-discipline, session-folders | read-only + shell |
| `software-architect-swe` | Module boundaries, interfaces, decisions, disposable prototypes | codebase-design, prototype, grilling, coding-discipline | read, code, write, shell |
| `implementation-engineer-swe` | Builds an accepted change end to end, test-first | implement, tdd, diagnosing-bugs, prototype, coding-discipline | read, code, write, shell |
| `test-engineer-swe` | Writes and hardens tests at public interfaces | tdd, diagnosing-bugs, coding-discipline | read, code, write, shell |
| `refactoring-engineer-swe` | Behaviour-preserving structural change under passing tests | codebase-design, tdd, coding-discipline | read, code, write, shell |
| `debugging-engineer-swe` | Reproduces and root-causes defects and regressions | diagnosing-bugs, tdd, coding-discipline | read, code, write, shell |
| `code-reviewer-swe` | Independent review and verification (never the author) | code-review, codebase-design, tdd, security-review, coding-discipline | read-only + shell |
| `security-reviewer-swe` | Threat-focused review; skill and MCP supply-chain review | security-review, skill-inspector | read, code, write, shell |
| `ui-engineer-swe` | Web UI against a token, state, accessibility and evidence contract | ui-designer, tdd, diagnosing-bugs, coding-discipline | read, code, write, shell |
| `database-specialist-swe` | Read-only, guard-checked PostgreSQL analysis | database, diagnosing-bugs, coding-discipline | read-only + shell |
| `documentation-engineer-swe` | Version-matched API answers; agent-facing docs and skills | documentation, writing-for-agents, coding-discipline | read, write, shell |
| `repo-maintainer-swe` | Repository health, merge conflicts, recoverable disk hygiene | repo-audit, repo-hygiene, resolving-merge-conflicts, coding-discipline | read, write, shell |

- **Approval:** read-only tools (`fs_read`, `grep`, `glob`, `code`, `thinking`)
  are auto-approved; every `fs_write` and `execute_bash` call waits for the user.
  No agent has network or AWS tools, and `includeMcpJson` is off. The conductor
  alone has two MCP tools, `@kirocrew-dashboard/chat_folder_tree` (auto-approved,
  read-only) and `@kirocrew-dashboard/chat_folder_create` (approval-gated), for the
  session folders below.
- **Skills:** each `skill://` resource points at the namespaced link KiroCrew
  creates when it registers this app's skills
  (`~/.kiro/crew/skills/software-engineering-control/<skill>/`). On a host whose
  data home is moved with `KIROCREW_HOME`, those links live under that home
  instead and the resources do not resolve until the paths are adjusted.
- The 28 role cards behind these specialists stay in
  `library/agent-system/personas/`; they are reference, not shipped agents.
  Full record: `data/roster.v1.json`.

## Session folders

`setup/session-folders.json` (schema 1, the shared contract) declares a
**Software Engineering** folder with a `Conductor` subfolder that opens this
app's own conductor, `software-engineering-lead-swe`, and one subfolder per
specialist, named after it and opening it by default.

After installing, open the conductor and ask: `Set up the session folders for this app.` It follows the
shared `session-folders` skill (`setup/session-folders/`, identical in every app): it reads the tree with
`chat_folder_tree`, runs `session_folders.py plan`, and makes only the planned `chat_folder_create` calls,
each after your approval. It creates missing folders only and never moves, renames or deletes one; KiroCrew
allows 10 creates per 5 minutes, so the 13 folders take two passes. A `kirocrew-conductor` session can run
the same skill. Default agents are not set by the tool: set them in each folder's settings, or leave them.
Check the declaration offline with `python3 setup/session-folders/session_folders.py check --app software-engineering-control`.

## Layout

| Path | Contents |
|---|---|
| `app.json` | manifest: 12 agents, 23 skills, no network/spawn/cron/storage permission; `mcpTools` declares the conductor's two folder tools |
| `agents/` | the 12 agent definitions (hand-maintained; pinned by `tests/test_app_package.py`) |
| `skills/` | skills maintained here: `software-engineering-control`, `coding-discipline`, `database`, `documentation`, `grilling`, `handoff`, `implement`, `repo-audit`, `repo-hygiene`, `resolving-merge-conflicts`, `security-review`, `ui-designer`, `wait-what`, `wizard` (the six mattpocock-derived ones keep upstream's MIT notice in their `NOTICE.md`) |
| `github-public-skills/` | third-party skills, locally maintained derivatives with their upstream `LICENSE` and an `UPSTREAM.md` listing every local change (see below) |
| `setup/session-folders.json` | the team's session-folder tree |
| `setup/session-folders/` | the shared folder skill and its offline planner (vendored; do not edit, `tests/test_session_folders.py` at the repo root pins it) |
| `data/` | `roster.v1.json` (the team) and `library-index.v1.json` (counts) |
| `library/agent-system/` | `CORE_CONTRACT.md`, `CONTROL.md`, `ROUTING.md`, `control-agent.json`, 28 role cards, 75 reference skill cards, policies, prompts, registries |
| `library/agent-system/registries/` | `personas.yaml`, `teams.yaml`, `neighbour-teams.yaml` (one owner per domain), `skills-index.yaml`, `source-catalog.json`, `app-kit-integration.json` |
| `library/product-ux/`, `library/backend-platform/`, `library/quality-security-release/` | product-neutral domain coverage |
| `library/organization-overlay/`, `library/schemas/`, `library/docs/` | neutral organisation policy, shared schemas, the source index the skill cards cite |
| `tools/` | `route_work.py` (router), `validate_kit.py`, `check_agent_system_drift.py`, `build_source_index.py` |
| `tests/` | app, library, routing, drift, declared-skill and helper tests |
| `migration/source-provenance.v1.json` | history: the last import from the retired source tree (2026-10-01) |

Third-party skills (8): `skill-inspector` (NVIDIA/SkillSpector, Apache-2.0,
pinned `64c6299`) and seven engineering-practice skills from mattpocock/skills
(MIT; locally maintained derivatives hand-ported to `v1.3.1`, commit `24fe0ef`,
on 2026-10-08): `code-review`, `codebase-design`, `diagnosing-bugs`,
`prototype`, `tdd`, `wayfinder`, `writing-for-agents`. Their pins live in the
kirocrew_apps repository's upstream registry (`tools/upstream-sources.yaml` at
the repository root). The earlier pin `3cca18b` was the merge of upstream PR
#1025, not tag `v1.2.3` (`6acc160e`) as it was labelled.
`tdd` in this app is canonical for the app. The host's personal copy at `~/.kiro/skills/tdd` is independent and is left untouched; the two are not reconciled (decided 2026-10-08).

Absorbed on 2026-10-08 and now maintained here under `skills/`: `grilling`,
`handoff`, `implement`, `wait-what`, `wizard` and `resolving-merge-conflicts`
(upstream deleted it in `v1.3.0`), each with upstream's MIT notice in
`NOTICE.md`. `coding-discipline` replaces the vendored `karpathy-guidelines`,
whose upstream publishes no LICENSE file: it is a clean-room rewrite in this
app's own words (`skills/coding-discipline/PROVENANCE.md`). The project
glossary these skills read is `GLOSSARY.md` (a legacy `CONTEXT.md` is read as
the glossary and proposed for renaming).

## One owner per domain

This is the **general** engineering team. Apple, venture, AWS, research and
learning already own their lanes, so this app does not re-implement them. The
conductor's first decision is *which team owns this*.

| Lane | Owner | Conductor |
|---|---|---|
| general engineering | **software-engineering** (this app) | `software-engineering-lead-swe` |
| Apple platform, Xcode, App Store/TestFlight, StoreKit, Apple signing and design language | apple-engineering-control | `apple-engineering-control-conductor` |
| market validation, opportunity scoring, venture finance/research, growth, reporting, client delivery | venture-control | `venture-control-conductor` |
| AWS account, IAM, infrastructure, cost | aws-operations | `aws-operations-conductor` (routes AWS execution to `aws-agent`) |
| persistent scientific research | research-studio | `research-studio-conductor` |
| course tutoring and curriculum | learning-hub | `learning-hub-conductor` (hands to one of 8 course agents) |
| voice runtime operations | agentic-voice-crew-bridge | `agentic-voice-crew-bridge-conductor` |

The Conductor column is what `library/agent-system/registries/neighbour-teams.yaml`
routes to: each neighbour app's own conductor, as declared in that app's `app.json`.

Rules: no re-implementation of a neighbour-owned procedure; no ownership by role
name; no shadow authority (a routing entry is a record, not a permission);
unresolved ownership is a stop condition. A routed item is `routed-pending` until
the owner returns real evidence. Routing is executable:

```sh
python3 tools/route_work.py --domain backend-api --domain apple-store-release
python3 tools/route_work.py --domain apple-store-release --verify-host   # target registered?
```

This app never dispatches the handoff: KiroCrew Core is the only dispatcher, and
Core refuses session control from an app-scoped caller.

## Install

```sh
# from the root of your kirocrew_apps checkout
kirocrew app install "$PWD/software-engineering-control"
kirocrew app enable  software-engineering-control
```

Third-party app execution is denied by default. Trust **this app alone** by adding
it to `agent.apps_trusted` (and `agent.apps_trusted_local` when installed from a
local directory). Do **not** set `agent.apps_allow_third_party=true` — that admits
every third-party app's code.

Expected result of enable: `Agents registered: 12, Skills registered: 23`.
Upgrading from 0.1.0 drops the 27 persona agents the new manifest no longer
declares (`software-architect-swe` keeps its name with a new definition); the
gateway prunes their materialized configs at its next start. Any of those 27
names still shown by `kirocrew agent list` afterwards is a leftover registry
entry: remove it before relying on the roster.

**Verify it.** On 2026-09-28 this app was installed, enabled and trusted, reported
its agents registered, and still had **zero** `-swe` agents in `/api/agents` until
one `kirocrew agent create` per agent:

```sh
# confirm — must list the 12 -swe agents, otherwise they are NOT live
kirocrew agent list | grep -- '-swe'

# register one agent definition per declared agent (idempotent: an existing name is refused)
for n in $(python3 -c "import json,glob;print(' '.join(sorted(json.load(open(p))['name'] for p in glob.glob('agents/*.json'))))"); do
  kirocrew agent create --name "$n" --kiro-agent "$n"
done
```

A session folder whose `default_agent` names an unregistered agent silently falls
back to the default agent, so the enable message alone is not acceptance.

## Why agents are named `<role>-swe`

KiroCrew dispatches agents by their **declared `name`**, and several roles here
share a role name with `venture-control` or `apple-engineering-control`. The
`-swe` suffix mirrors `apple-engineering-control`'s `-ap` convention, so the three
teams occupy separate namespaces (`tests/test_app_package.py` checks it).

## Validate

From this folder (needs `pyyaml` and `pytest`):

```sh
python3 tools/validate_kit.py                 # personas, skills, routing registry
python3 tools/check_agent_system_drift.py     # library skill cards vs the Apple kit
python3 tools/build_source_index.py --check   # source index is current
python3 -m pytest tests skills/ui-designer/tests -q
```

## Derivation (2026-09-28)

The library was derived from `../_sources/apple-protocol-dormant/kit`,
not copied wholesale. Kept: the persona template and contract structure,
policies, prompts, adapters, `product-ux`, `backend-platform`,
`quality-security-release`, schemas and the product-neutral skill bodies.
Generalised: the nine Apple roles became five general roles
(`software-architect`, `application-engineer`, `design-system-engineer`,
`concurrency-reviewer`, `platform-integration-engineer`), Apple capabilities were
renamed (`swiftui-frontend` → `frontend-implementation`, `swift-architecture` →
`software-architecture`, `appstore-release` → `release-engineering`, …), and the
organisation overlay, device matrix, example profiles, platform enums and source
catalogue were neutralised. Not carried over: the observability dashboard, the
persona avatar set, the Node/npm toolchain, the vendor app-kit and runtime
packages, and 25 vendor-only skills. `library/agent-system/skills` stays a
reviewed subset of the Apple kit (`tools/check_agent_system_drift.py`).

## Boundaries

- Approval and execution belong to KiroCrew Core and the owner. An implementer
  never approves its own work; a reviewer is never the author.
- Routing is a record, not a permission: it transfers no approval and creates no
  second runtime.
- No credentials, model weights, runtime state, raw provider responses or
  generated build output in this folder.
