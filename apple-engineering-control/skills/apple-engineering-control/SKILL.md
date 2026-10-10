---
name: apple-engineering-control
description: Route Apple (iOS, iPadOS, macOS, watchOS, visionOS, SwiftUI, Swift) product and repository work through the Apple Engineering team - which -ap agent owns which item, how the Conductor dispatches and accepts it, and the owner-only signing and release boundary.
---

# Apple Engineering Control

Use this skill for any Apple engineering goal handled by this app's team: planning,
implementation, review, triage or a release decision. The Conductor loads it before
it plans; every Apple agent loads it first.

## Layout

| Folder | Agent | Use |
|---|---|---|
| `Apple Engineering/Conductor` | `apple-engineering-control-conductor` | The app's own conductor: explains the app, adapts to the working mode, plans, dispatches, verifies and reports. Start every multi-step Apple goal here. |
| `Apple Engineering/<agent>` | that `-ap` agent | A direct chat with one specialist, and where the Conductor files that agent's worker sessions. |

A core `kirocrew-conductor` can run the same dispatch steps when the app conductor is
not available. Missing folders are created by the `session-folders` skill, run from
the Conductor; it only creates, never moves, renames or deletes.

## Working modes

Use one per task: **Teach me** (explain, give Luis one small task, review his own
attempt), **Build with me** (split the steps between Luis and the team, scaffold only
the team's), or **Execute and report** (the team does it and reports evidence). Ask
when it is unclear. A mode never changes what is permitted.

KIT_ROOT is this app's Apple Protocol library: `~/.kiro/crew/apps/apple-engineering-control/library`
on a default install (`$KIROCREW_HOME/apps/apple-engineering-control/library` when the
data home is moved). Every kit path a skill or workflow names resolves against
KIT_ROOT, never against the skills folder. Workflows (SOPs) are `KIT_ROOT/workflows/01..16`.

## Intake

1. Name the exact repository, branch or worktree, product profile, outcome and
   owned paths. Read the repository's root and nearest nested `AGENTS.md`.
2. Stop if project identity, ownership, source revision or authority is unclear.
   Ask Luis; do not guess.
3. Pick the smallest team that covers the goal. The default team is
   `principal-apple-architect-ap`, `ios-engineer-ap`, `interaction-designer-ap`
   and `final-verification-agent-ap`. Add a specialist only for a named gap; never
   mass-dispatch the roster. At most four Apple agents run at once.

## Dispatch (for the Conductor)

- File yourself in `Apple Engineering/Conductor`. Use `Apple Engineering` as the goal
  folder, so each worker session lands in `Apple Engineering/<agent>`.
- `session_create` with `agent` set to the `-ap` name from the route map below, never
  left unset. Bind the item before you seed it.
- The seed names: repository and worktree, owned paths, the acceptance condition, the
  entry skills and workflow to load, and the platform (Mac or not).
- Acceptance kinds the evaluator supports: `file` (for example the item's handoff
  report under the repository's `.local/`), `pr_checks` (a pull request with CI), and
  `human_approval` (anything only Luis can confirm: Mac-only checks, owner steps).
  A build or test that cannot run on this host is never a `file` pass: make it a
  `human_approval` item with the exact Mac command.
- Review is independent: the implementer never reviews its own change. Route the
  final review to `final-verification-agent-ap`, and specialist reviews to the
  reviewer roles below.

## Route map

| Work | Agent |
|---|---|
| Product scope, buyers, pricing, store positioning | `product-manager-ap` |
| User research, journeys, edge cases | `ux-researcher-ap` |
| Requirements, acceptance criteria, state models | `specification-agent-ap` |
| Flows, navigation, interaction design | `interaction-designer-ap` |
| Copy, localization, form wording | `content-designer-ap` |
| Accessibility plan and audit criteria | `accessibility-specialist-ap` |
| Analytics events, privacy data map | `analytics-specialist-ap` |
| Delivery plan, ADRs, engineering loop | `technical-product-manager-ap` |
| Task graph, file ownership, item breakdown | `task-graph-planner-ap` |
| Architecture, module boundaries, packages | `principal-apple-architect-ap` |
| iPhone app: SwiftUI, camera, StoreKit, PDF reports | `ios-engineer-ap` |
| iPad multitasking, drag and drop | `ipados-engineer-ap` |
| Mac app, menus, windows, Mac distribution | `macos-engineer-ap` |
| watchOS app | `watchos-engineer-ap` |
| Widgets and App Intents | `widget-app-intents-engineer-ap` |
| visionOS adaptation | `visionos-engineer-ap` |
| Design system, tokens, Liquid Glass | `apple-design-system-engineer-ap` |
| Backend API contract | `backend-api-engineer-ap` |
| Persistence, migrations, backup and restore | `database-migration-engineer-ap` |
| Repository bootstrap, integration, accounts and sync | `integration-engineer-ap` |
| Project generation, configuration, dependencies | `project-generator-maintainer-ap` |
| Builds, tests, CI, XcodeBuildMCP | `build-test-engineer-ap` |
| Performance and energy | `performance-reliability-engineer-ap` |
| Evaluating agent output, optional AI features | `evaluation-engineer-ap` |
| Apple source freshness reviews | `knowledge-curator-ap` |
| Release candidate preparation | `release-coordinator-ap` |
| Incidents, support, recovery | `incident-commander-ap` |
| Review: Swift concurrency | `swift-concurrency-reviewer-ap` |
| Review: UI and accessibility | `ui-accessibility-reviewer-ap` |
| Review: security, privacy, supply chain | `security-privacy-reviewer-ap` |
| Review: MCP and agent tool configuration | `mcp-security-engineer-ap` |
| Final independent verification | `final-verification-agent-ap` |

Tool sets follow the role: implementers write, run shell and use `code`; authors write
documents but have no shell; reviewers run checks but have no write tool; the UX
researcher only reads. Every write and shell call goes through KiroCrew's approval gate.

## Platform

Xcode, simctl, swift and codesign exist only on a Mac. On any other host, every Apple
build, simulator, UI or device check is NOT RUN with its reason, and comes back as a
Mac step with the exact command. Never present a simulated or skipped check as passed.

## Owner-only actions

Signing, archive and export, notarization, App Store Connect or TestFlight upload,
physical-device install, and any Keychain read or change are blocked in every agent's
shell. An agent prepares the exact command, states what it does and whether it can be
undone, and stops; Luis runs it on the Mac after his explicit yes. Credentials live
only in the macOS Keychain and never appear in a file, log, prompt or handoff.
Dependencies, installs, destructive operations, pushes, network fetches, spending and
account actions also need his explicit, action-specific yes.

## Evidence and attention

Every item ends with a handoff: objective, repository, revision, owned files, changes,
commands with exit codes, checks run and NOT RUN with reasons, risks, blockers and the
next action (`KIT_ROOT/templates/TASK_HANDOFF.md`). Bring Luis in only when:

- an approval or owner-only action is needed;
- an item is blocked, failed, stalled or repeating the same failure;
- a decision is his to make;
- evidence or ownership is not enough to continue safely.

Do not infer a clean repository, a passing test, a tool effect, a model or an approval
from missing data.

## Release boundary

The 90 release requirements in `KIT_ROOT/compliance/release-gates.json` stay unpassed
until each has current, product-specific evidence. Templates, static checks, simulator
runs, screenshots and an app installation authorize no signing, notarization,
TestFlight, App Store submission, deployment, spending or production change.
