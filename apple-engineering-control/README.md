# Apple Engineering Control

Version 0.2.2 ([CHANGELOG.md](CHANGELOG.md)).

A chat-first KiroCrew app: the **Apple Engineering Conductor** plus 32 Apple
specialists (iOS, iPadOS, macOS, watchOS, visionOS, SwiftUI, design system, backend,
persistence, build and test, security, release) built from the Apple Protocol. There
is no dashboard; the team lives in native chat folders.

## How it is organised

| Path | What it is |
|---|---|
| `agents/apple-engineering-control-conductor.json` | The app's own conductor: explains the app, adapts to Teach me, Build with me or Execute and report, plans, dispatches, verifies and reports. It never edits a repository. |
| `agents/*-ap.json` | 32 specialists. Each has a role-scoped tool set, its entry skills and reference cards as `skill://` resources, and the Apple Protocol core contract inline. |
| `skills/apple-engineering-control/` | The router skill: folder layout, dispatch rules, route map (which agent owns which work), platform and owner-only boundaries. |
| `setup/session-folders.json` | The team's sidebar folders: `Apple Engineering`, `Apple Engineering/Conductor` and one folder per specialist. `setup/session-folders/` is the shared installer skill. |
| `library/` | The Apple Protocol snapshot (KIT_ROOT): 34 entry skills, 102 reference cards, 16 workflows, 90 release requirements, scripts and templates. Sealed by checksum. Entry-skill folders are `library/skills/apple-<skill id>`: KiroCrew also links each skill flat at `~/.kiro/crew/skills/<folder>`, and the prefix keeps that link from replacing another app's. The skill id itself (front matter `name`) is the protocol's own. |
| `../_sources/apple-protocol-dormant/` | The only editable Apple Protocol source, kept outside the app root so installs never copy it. Build-time input; nothing reads it at runtime. |
| `tools/` | `apple_team.py` (generates agents, roster, folders, app.json), `library_seal.py` (checksums, provenance, source mirror), `import_apple_protocol.py` (full re-import, needs git). |
| `tests/verify_package.py` | The package check. |

## Tools and safety

- Implementers get `read`, `grep`, `glob`, `write`, `shell`, `code`. Operators
  (incident-commander, knowledge-curator, mcp-security-engineer, release-coordinator,
  task-graph-planner) get `read`, `grep`, `glob`, `write`, `shell`, no `code`. Authors
  get no shell; reviewers and the final verifier get no write tool; the UX researcher
  only reads. All specialists can `work_brief` and `work_report` to the Conductor.
- Read-only tools run without asking. Every write and shell call goes through
  KiroCrew's approval gate.
- Every agent's shell denies signing, archive and export, notarization, App Store
  Connect and TestFlight upload, physical-device install and Keychain access. Luis
  runs those on the Mac after his explicit yes. Credentials live only in the macOS
  Keychain.
- Apple builds, simulators and devices need a Mac with Xcode. On any other host they
  are reported NOT RUN and handed back as Mac steps.

## Change and verify

```sh
# from this package's folder in your kirocrew_apps checkout
python3 tools/apple_team.py --write        # after changing tools/apple_team.py
python3 tools/library_seal.py              # check checksums, provenance and source mirror
python3 tests/verify_package.py
```

Edit Apple Protocol content in `../_sources/apple-protocol-dormant/kit` and mirror it into
`library/` byte for byte, then `python3 tools/library_seal.py --reseal --reason "..."`.
On a machine with git, commit the dormant tree and re-import instead:
`python3 tools/import_apple_protocol.py --source "$PWD/../_sources/apple-protocol-dormant"`.

## Install

```sh
kirocrew app install "$PWD"
kirocrew app enable apple-engineering-control
```

**Trust this app alone.** It ships no backend, hooks or setup script, but enabling it still needs `apple-engineering-control` in `agent.apps_trusted` (and in `agent.apps_trusted_local` when installed from a local directory; see `docs/INSTALL_AND_ACCEPTANCE.md`). Do not set `agent.apps_allow_third_party=true`, which admits every third-party app's code (KiroCrew App Kit publishing guide, section 9).

KiroCrew copies the whole folder it is given; the dormant source lives in `../_sources/apple-protocol-dormant/`, so
it does not reach the data home.

Then fully quit and reopen KiroCrew so the 33 agents and their skills register. Open
a chat in `Apple Engineering/Conductor`; if the folders are missing, ask it to set up
session folders for `apple-engineering-control`. `docs/INSTALL_AND_ACCEPTANCE.md` is
the acceptance checklist.

The `skill://` resources assume the default data home (`~/.kiro/crew`). With a moved
`KIROCREW_HOME`, the agents' skill resources must be repointed.
