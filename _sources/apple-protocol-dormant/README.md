# Apple Protocol — integrated engineering workspace

Repair and integration line **1.2.2**. This workspace combines the existing Apple
team with the Apple App Engineering Kit v2.2 source, without creating a second
runtime, duplicate skill-discovery tree or competing source inventory.

## Canonical system

| Concern | Authority |
|---|---|
| Core steering | `kit/AGENTS.md` and `kit/agent-system/CORE_CONTRACT.md` |
| Roles and routing | Parent registries; 32 retained roles, four default responsibilities |
| Entry skills | 34 cards under `kit/app-kit/skills/`, exposed once through `kit/.agents/skills/` |
| Detailed expertise | 97 retained reference cards mapped to the entry skills |
| Official sources | One parent source catalog; legacy and module formats are generated views |
| App publication | 90 requirements in `kit/app-kit/compliance/release-gates.json` |
| Product decisions | Explicit profiles; FieldBrief and Atlas are examples, not global policy |
| Current evidence | Integration receipts under `provenance/`; earlier receipts remain historical |

The local GUI exposes the integrated library alongside the authenticated task,
approval and evidence snapshot. The custom Python execution engine remains an
explicit simulator. It does not create real commits, execute model-written changes,
perform independent review or authorize an App Store release. Real development
uses a supervised coding client, actual permissions and source-bound verification.

## Setup and verification

From `apple-protocol-dormant/kit`, using Python 3.12–3.14 and Node 22–26:

```sh
python3.13 -m venv .venv
. .venv/bin/activate
make bootstrap
make integration-check
make swift-test app-kit-core-test
```

`bootstrap` requires the virtual environment, installs declared dependencies and
regenerates client/source views. It does not activate company agents or accounts.
Native checks require the appropriate Xcode installation and an available simulator:

```sh
XCODEGEN=/path/to/xcodegen make apple-test
PATH=/path/to/xcodegen-directory:$PATH make app-kit-native-test SIMULATOR_ID=<id>
```

The native pipeline rejects zero, failed and skipped test results. It is not
physical-device, commercial, account-setup or distribution certification.

## Work on an application

Use the existing project generator for reviewed scaffolding, or select an existing
app directory. Prepare a read-only context/task packet with
`kit/scripts/prepare_task.py --repo ... --role ... --profile ... --task ...
--owned-path ... --criterion ...`. The packet records exact context hashes and
remaining references to read; it does not overwrite application instructions,
install models, grant permissions or run the task.

See [the integration workflow](kit/docs/operations/APP_KIT_INTEGRATION.md) for
commands, root conventions, design ownership and optional MCP verification.

## Local GUI

Run `make demo` to obtain an isolated simulation workspace. Set
`APPLE_AGENTS_WORKSPACE` to that directory, then run `make dashboard`. Open
`http://127.0.0.1:8765` and enter the workspace's `.apple-agents/local-api-token`
in the connection form. Tokens stay in page memory, not URLs or browser storage.
The library panel indicates integrated knowledge, not activated live agents.

## Boundaries

The FieldBrief starter is a design/engineering example, not a finished photo-report
business. Current competitor metadata confirms meaningful feature overlap; actual
buyer differentiation and payment evidence remain necessary. Durable product
storage, PDF workflows, recovery and production commerce remain application work.

Optional XcodeBuildMCP 2.7.0 has been exercised as development tooling, with an
explicit telemetry opt-out. Its permissions and the coding provider's data handling
are separate. No live model, company activation, signing or submission is implied.

Package the canonical source with `make package`. Output is one deterministic
integrity-checked source ZIP under `apple-protocol-dormant/dist/`; previous output is never
overwritten. Archives omit runtime state, credentials, dependency directories and
regenerable aliases. No packager invents runtime test results.

## Final handoff checks

`make doctor` now checks required prerequisites and returns a failing exit when
something essential is missing; it no longer reports unconditional success.
Before a coding-client task, verify its version-2 packet with
`kit/scripts/verify_task.py`. Uncommitted source changes, altered steering and
changed catalogs invalidate old packets even when the Git commit is unchanged.
Current project/product limitations are classified in the module's gap register.

The final 1.2.2 handoff correction also detects changed project skills, nested rules,
subagent files and contained instruction aliases. The current completion report
and explicit product/runtime boundaries live in `provenance/FINALIZATION_REPORT_2026-09-07.md`.

## Where this lives, and its status

**Dormant source.** This tree moved on 2026-09-27 from `nibelung-vault/agents`
(`apple-protocol-dormant/`) into `nibelung-vault/kirocrew_apps`, so the Apple estate has one
engineering folder instead of three top-level Apple paths. Nothing here is
installed, enabled, registered or applied to any host. There is no `app.json` at
this directory root, so KiroCrew cannot treat it as an app.

On 2026-09-30 it was nested inside `apple-engineering-control/`, the app package
generated from it, so the kit and its generated app live in one folder.
Moved out of the app to `kirocrew_apps/_sources/apple-protocol-dormant/` on
2026-10-08, outside every app root, so no app install copies it;
`apple-engineering-control/tools/library_seal.py` still reads it from there.

| Entry | Owner | Meaning |
|---|---|---|
| `kit/` | This directory | Canonical Apple engineering kit; use its own governance and validation. |
| `team-profiles/` | This directory | The Apple Platform Engineering team-profile template, compiled snapshot and extracted 32-role Kiro bindings. Dormant; not applied from here. |
| `../../apple-engineering-control/` | This repository | The KiroCrew app package generated from this kit (its `library/` is the sealed copy). Install and enablement are separate host gates. |
| `agents` repo `skills/apple` | `nibelung-vault/agents` | Apple-service workflow and adapter instructions (mail, calendar, reminders, notes); not account authorization and not Apple product engineering. |
| `kit/scripts/create_git_bundles.py` | This directory | Regenerates the portable v1.0.0 bundles deterministically. The legacy bundle box previously retained as custody in the `agents` repository was retired on 2026-09-27; do not vendor a stale bundle copy. |

Building an Apple product and operating Apple mail/calendar/reminder services are
distinct tasks. Keep their source, permissions, state and acceptance separate.

## Provenance

The files are the byte-identical objects last committed in `nibelung-vault/agents`
at `91cae255`; that repository retains the full history of this tree. The prior
navigation document, including its dated 2026-09-14 installation and test records,
is preserved in the `agents` repository at
`archive/secondary-docs-20260925/apple-navigation.md`. Those records are not
current health checks, pending instructions or proof for the present source.
