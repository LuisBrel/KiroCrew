# Software Engineering Control

Version 0.9.13 ([CHANGELOG.md](CHANGELOG.md)).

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
| `software-engineering-lead-swe` | Conductor: explains the app and the three working modes (teach-me, build-with-me, execute-and-report), routes by owner, writes the task graph, assigns one specialist per node, accepts on evidence | software-engineering-control, grilling, handoff, wait-what, wizard, brel-skill, coding-lessons, session-folders | read-only + shell |
| `software-architect-swe` | Module boundaries, interfaces, decisions, disposable prototypes | implement, grilling, codebase-design, brel-skill, coding-lessons | read, code, write, shell |
| `implementation-engineer-swe` | Builds an accepted change end to end, test-first | implement, tdd, brel-skill, coding-lessons | read, code, write, shell |
| `test-engineer-swe` | Writes and hardens tests at public interfaces | tdd, brel-skill, coding-lessons | read, code, write, shell |
| `refactoring-engineer-swe` | Behaviour-preserving structural change under passing tests | tdd, brel-skill, coding-lessons | read, code, write, shell |
| `debugging-engineer-swe` | Reproduces and root-causes defects and regressions | diagnosing-bugs, tdd, brel-skill, coding-lessons | read, code, write, shell |
| `code-reviewer-swe` | Independent review and verification (never the author) | code-review, brel-skill, coding-lessons | read-only + shell |
| `security-reviewer-swe` | Threat-focused review; skill and MCP supply-chain review | security-review, brel-skill, coding-lessons | read, code, write, shell |
| `ui-engineer-swe` | Web UI against a token, state, accessibility and evidence contract | ui-designer, brel-skill, coding-lessons | read, code, write, shell |
| `database-specialist-swe` | Read-only, guard-checked PostgreSQL analysis | database, brel-skill, coding-lessons | read-only + shell |
| `documentation-engineer-swe` | Version-matched API answers; agent-facing docs and skills | documentation, writing-for-agents, brel-skill, coding-lessons | read, write, shell |
| `repo-maintainer-swe` | Repository health, merge conflicts, recoverable disk hygiene | repo-audit, repo-hygiene, resolving-merge-conflicts, brel-skill, coding-lessons | read, write, shell |

- **Approval:** read-only tools (`fs_read`, `grep`, `glob`, `code`, `thinking`)
  are listed for auto-approval, but the host may require approval instead. An `fs_write` or `execute_bash`
  call follows the session's approval mode. A specialist a
  conductor opens with `session_create` is a `chat-N` session that inherits the conductor's session mode when it
  is created (in memory only; Trust set later does not reach it). The hands-off posture is therefore the
  conductor's own mode, Trust or a global auto-approve grant the owner turned on, the same as for the host's
  `kirocrew-worker`; the experts add their deny block on top. Opened by hand, a specialist asks as its mode says.
  No agent has network or AWS tools, and `includeMcpJson` is off. The conductor
  alone has two folder MCP tools, `@kirocrew-dashboard/chat_folder_tree` (auto-approved,
  read-only) and `@kirocrew-dashboard/chat_folder_create` (approval-gated), for the
  session folders below. Since 0.9.0 every agent also mounts the worker half of
  KiroCrew's work ledger, `@kirocrew-work/work_brief` and `@kirocrew-work/work_report`
  (both auto-approved, as in the host's own `kirocrew-worker`). A conductor that
  dispatches a specialist binds it to a ledger item and reads its reports as data;
  when nothing dispatched the agent, `work_brief` answers `not_bound` and the agent
  finishes with its completion claim as before. The conductor verbs
  (`work_ledger_*`) are not granted. A host may still strip an auto-approval it
  governs: the call then asks for approval instead.
- **Hard denies (0.9.0, widened in 0.9.1, command-anchored in 0.9.2, enforced in 0.9.3, case-insensitive with more download tools in 0.9.4, no false blocks on source, templates or host skill scripts in 0.9.5):** every agent ships the
  same deny list twice (`agents/*.json`, pinned identical by `tests/test_agent_permissions.py`): in
  `toolsSettings` (`execute_bash.deniedCommands` regexes, `fs_write.deniedPaths` globs), which kiro-cli itself
  enforces in every `chat-N` session, and in `permissions` `deny` rules, which KiroCrew's KAS backend reads and
  kiro-cli ignores. kiro-cli refuses a denied call before it asks for approval, so Trust does not reach it.
  Shell: `git push`,
  `git remote add|set-url`, `git reset --hard`, `git clean`, `git branch -D`, anything with `--force`, recursive
  deletes (`rm -r`, `rmdir /s`, `Remove-Item -Recurse`, `shutil.rmtree`), `aws`, `sam`, `cdk deploy|destroy`,
  `terraform apply|destroy`, `kubectl apply|delete`, `helm install|upgrade`, `gh pr create|merge`,
  `npm|yarn|pnpm|cargo publish`, `twine upload`, `docker push`, `curl`, `curl.exe`, `wget`, `Invoke-WebRequest`,
  `Invoke-RestMethod`, `irm`, `iwr`, `Start-Process`, `ssh`/`scp`, `mwinit`, `ada`, and (0.9.4) the download
  LOLBins `certutil`/`bitsadmin`, the string-eval `iex`/`Invoke-Expression`, `python -m awscli`, the .NET download
  types (`Net.WebClient`, `System.Net.Http`, `Net.Sockets.TcpClient`), and the link makers `mklink`/`New-Item
  -ItemType Junction|SymbolicLink|HardLink`. A shell command that NAMES a protected dir (`.aws\`, `.ssh\`,
  `.midway\`, `.kiro\steering`, `.kiro\skills`, either slash) is denied when it also writes, moves or deletes
  (`Set-Content`, `Copy-Item`, `Remove-Item`, `cp`, `del`, a `>` redirect, `[IO.File]::WriteAllText`, `open(..., 'w')`,
  `shutil.` and the like, 0.9.5); running or reading a host skill's script there runs. `.kiro\crew\skills`, where
  this app's own skills live, is never matched. File writes: `.aws`, `.ssh`, `.midway`, `.env`, `.env.*` (except
  the `.env.example`, `.env.sample` and `.env.template` templates), `*.env`, the credential stores `credentials`,
  `credentials.json`, `credentials.csv` and `.git-credentials` (a source file such as `startup_credentials.py` is
  writable), `*.pem`, `*.pfx`, `*.p12`, SSH keys, and `.kiro/steering` and `.kiro/skills`, inside or outside the
  session's folder (0.9.5: each glob also ships as `/**/` and `~/**/`, because kiro-cli matches a `**/` glob only
  under the session's folder). **Every deny is
  case-insensitive** (`AWS`, `SAM deploy`, `.AWS\config` all match), built from ASCII character classes rather
  than a `(?i)` flag — a global `(?i)` makes kiro-cli's Rust regex Unicode-case-fold this set and compile a ~100x
  slower matcher (measured ~100s per shell call live). A deny is a hard block, not a prompt, and it
  matches the command text: it is a guardrail, not a sandbox (a script, a shell write primitive, or obfuscation
  with backticks/concatenation/env vars can still do what a denied command does).
  A shell deny fires only when the word is a command: at the start, after `;` `&&` `||` `|` `(` or a new line,
  behind a wrapper (`sudo`, `time`, `powershell -Command`, `cmd /c`, `bash -c`), or as a path (`...\curl.exe`,
  `/usr/bin/curl`). `git commit -m "confirm fix"` or `rg "curl docs"` is not a command and runs. `agents/*.json`
  are generated by `internal/tools/gen_deny_rules.py` (not shipped).
  **No allow rule, no `sessionApproval` and no `autoApprove` ships.** A `session_create(agent=<x>-swe)` child is a
  `chat-N` session on kiro-cli and inherits its creator conductor's session Trust at creation; KiroCrew's KAS backend, which drops a
  `shell` or file-write `allow`, applies only to member DM threads. Trust still runs the host's own security
  floor, but that floor does not cover publishing, deploys, remotes or downloads, so these denies carry the
  "risky steps stay blocked" half. The block is written to an installed agent once: a later edit does not reach an
  install that already has one, so run the playbook's canary after each install. An install updated from 0.9.2 or
  earlier gains `toolsSettings` on the update (the key is not on disk yet). A kiro-cli older than 2.23 rejects
  an agent file with a `permissions` block: update it first.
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
| `app.json` | manifest: 12 agents, 21 skills, no network/spawn/cron/storage permission; `mcpTools` declares the conductor's two folder tools and every agent's two work-ledger tools |
| `agents/` | the 12 agent definitions (hand-maintained; pinned by `tests/test_app_package.py`) |
| `skills/` | skills maintained here: `software-engineering-control`, `brel-skill`, `code-review`, `codebase-design`, `coding-lessons`, `database`, `diagnosing-bugs`, `documentation`, `grilling`, `handoff`, `implement`, `repo-audit`, `repo-hygiene`, `resolving-merge-conflicts`, `security-review`, `tdd`, `ui-designer`, `wait-what`, `wizard`, `writing-for-agents`, all in this app's own words (a rewritten one keeps a `PROVENANCE.md`) |
| `setup/routing.json` | each specialist's routing words; `tools/host_setup.py` applies them |
| `setup/session-folders.json` | the team's session-folder tree |
| `setup/session-folders/` | the shared folder skill and its offline planner (vendored; do not edit, `tests/test_session_folders.py` at the repo root pins it) |
| `data/` | `roster.v1.json` (the team) and `library-index.v1.json` (counts) |
| `library/agent-system/` | `CORE_CONTRACT.md`, `CONTROL.md`, `ROUTING.md`, `control-agent.json`, 28 role cards, 75 reference skill cards, policies, prompts, registries |
| `library/agent-system/registries/` | `personas.yaml`, `teams.yaml`, `neighbour-teams.yaml` (one owner per domain), `skills-index.yaml`, `source-catalog.json`, `app-kit-integration.json` |
| `library/product-ux/`, `library/backend-platform/`, `library/quality-security-release/` | product-neutral domain coverage |
| `library/organization-overlay/`, `library/schemas/`, `library/docs/` | neutral organisation policy, shared schemas, the source index the skill cards cite |
| `tools/` | `route_work.py` (router), `validate_kit.py`, `check_agent_system_drift.py`, `build_source_index.py`, `host_setup.py` (crews and routing words), `export_app.py` (export and zip without `internal/`) |
| `tests/` | app, library, routing, drift, declared-skill and helper tests |
| `migration/source-provenance.v1.json` | history: the last import from the retired source tree (2026-10-01) |

No third-party skills (2026-10-21): `prototype`, `wayfinder` and `skill-inspector` were
rewritten in this app's own words and merged into `implement` (`references/prototype.md`),
this app's own skill (`references/planning.md`) and `security-review`
(`references/skill-review.md`). `writing-for-agents` was rewritten as a skill of its own.
Nothing here is refreshed from an upstream any more.
Shipped again (0.8.0, 2026-10-22): `tdd`, `code-review`, `codebase-design` and `diagnosing-bugs`, each in
this app's own words (a `PROVENANCE.md` travels with it) and mapped to the roles that use them: `tdd` to
the test, implementation, refactoring and debugging engineers, `code-review` to the code reviewer,
`codebase-design` to the architect, `diagnosing-bugs` to the debugging engineer. This supersedes the
2026-10-21 host delegation: a host with its own versions can still name them in its skill index, and
its rules tighten these skills without replacing them.

`grilling`, `handoff`, `implement`, `wait-what`, `wizard` and
`resolving-merge-conflicts` were derived from mattpocock/skills until 2026-10-21, when
they were rewritten in this app's own words; each `PROVENANCE.md` records it. `brel-skill`
(2026-10-21) replaces `coding-discipline`, which replaced the vendored
`karpathy-guidelines`: it is written in the owner's own words and names no host
(`skills/brel-skill/PROVENANCE.md`). The project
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

Expected result of enable: `Agents registered: 12, Skills registered: 21`.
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

## Host-only knowledge and export

The app ships general knowledge only: `brel-skill` (coding rules) and
`coding-lessons` (general lessons from real work). A host may keep its own skills, rules,
lessons, project notes and leak words in an `internal/` folder beside `app.json`.
Nothing in `agents/` or `skills/` points at it, so the app works without it.

- `python tools/export_app.py <out-dir>` copies the app without `internal/` and
  fails if the copy still names a host detail.
- `python tools/export_app.py --check` scans the shippable tree in place.
- A host lists its own words in `internal/leak-terms.txt`, one regex per line.

## After install: let a host conductor run the team

1. Enable the app, then run `python tools/host_setup.py` once. It makes every agent a
   routable crew; run it again after an update (it changes nothing the second time).
2. Talk to any `kirocrew-conductor`. It routes coding work to the right specialist,
   files the sessions under the project's folder, opens and closes them, and keeps
   project notes. The steps are in `skills/software-engineering-control/SKILL.md`,
   section "Running the team from a host conductor".

## Copy the app to another machine

1. Here: `python tools/export_app.py --zip <path>.zip`. The zip holds one folder named
   after the app, without `internal/`, and is written only when the host-detail scan
   is clean.
2. There: unzip, run `kirocrew app install <unzipped folder>`, enable the app, then
   run `python tools/host_setup.py` from the installed app folder.
