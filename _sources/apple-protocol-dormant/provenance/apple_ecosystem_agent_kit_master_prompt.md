# MASTER PROMPT — Build a Downloadable Apple Ecosystem Multi-Agent Engineering Kit

You are operating in **artifact-production mode**. Your task is to create a complete, real, downloadable ZIP archive containing a professional engineering knowledge-and-agent kit for building frontend and backend systems across the Apple ecosystem.

Do **not** stop at a plan, a proposed folder tree, a summary, or a few sample files. Create the directories and files, validate them, archive them, test the archive, and return a working download link in this same response.

---

## 1. Mission

Create:

`apple-ecosystem-agent-engineering-kit.zip`

The ZIP must contain a repository named:

`Apple-Ecosystem-Agent-Engineering-Kit/`

This repository will be attached to AI coding agents and used as persistent project guidance, reusable skills, specialist personas, MCP/tooling policy, technical documentation, templates, validation scripts, and a resumable multi-agent delivery system for professional Apple-platform product development.

The kit must cover:

- iOS
- iPadOS
- macOS
- watchOS
- tvOS
- visionOS
- Shared Apple-platform code and services
- Swift and Swift concurrency
- SwiftUI-first frontend development
- UIKit and AppKit interoperability
- Apple-quality UI, interaction, motion, accessibility, localization, and platform behavior
- Backend/API development suitable for Apple apps
- Apple service integrations
- Architecture, testing, debugging, performance, privacy, security, CI/CD, distribution, and operations
- Multi-agent planning, task delegation, implementation, review, integration, checkpointing, and resumption

The result must be useful as a real engineering kit, not an inspirational document.

---

## 2. Execution Rules

1. **Build the artifact now.** Use available filesystem, shell, Python, file-generation, and archive tools.
2. **Do not ask the user follow-up questions.** Use the defaults in this prompt and place editable values in `CUSTOMIZE.yaml`.
3. **Do not promise later work or background work.**
4. **Do not claim completion unless the ZIP exists and the download link resolves.**
5. **Do not claim that software can be perfect or bug-free.** Translate that goal into enforceable prevention, validation, review, testing, and release gates.
6. **Do not fabricate tool support, package names, framework versions, MCP servers, URLs, build results, or test results.**
7. Use the **latest stable, non-beta** tools and guidance available on the day you run this prompt. Put beta guidance in a clearly isolated optional section only when it adds value.
8. Prefer official and primary sources. Record source title, canonical URL, access date, version/status, and which files depend on the source.
9. Do not copy entire proprietary documentation sets. Write original, concise operational guidance, examples, checklists, and source indexes.
10. Do not include credentials, API keys, signing certificates, private keys, provisioning profiles, user data, `.env` secrets, caches, build products, virtual environments, or binary dependencies.
11. No empty placeholders. A `CUSTOMIZE:` placeholder is allowed only when it is intentionally user-specific and is indexed in `CUSTOMIZE_ME.md`.
12. When a local toolchain is unavailable, state exactly what was statically validated and what was not compiled. Never invent a successful build.
13. Keep the final chat response brief after creation: link, contents summary, validation summary, and known limitations.

---

## 3. Default Configuration

Create `CUSTOMIZE.yaml` with these defaults and explanations:

```yaml
kit:
  name: Apple Ecosystem Agent Engineering Kit
  version: 1.0.0
  organization_name: CUSTOMIZE
  bundle_id_prefix: com.example
  default_app_name: ExampleApp

platform_policy:
  release_channel: stable_only
  deployment_target_policy: latest_stable_and_previous_major
  swiftui_first: true
  allow_uikit_appkit_interop: true
  shared_code_strategy: swift_packages
  beta_content_enabled: false

backend:
  reference_language: Swift
  reference_framework_policy: select_current_stable_maintained_framework_and_record_ADR
  database: PostgreSQL
  cache_and_ephemeral_state: Redis_optional
  api_style: OpenAPI_contract_first_REST
  local_runtime: Docker_Compose_optional
  architecture_must_remain_framework_neutral: true

quality:
  no_new_compiler_warnings: true
  acceptance_criteria_traceability_required: true
  critical_paths_require_tests: true
  accessibility_required: true
  localization_ready_required: true
  privacy_and_security_review_required: true
  performance_budget_required: true
  release_build_validation_required: true

agents:
  max_parallel_agents: 4
  max_delivery_cycles: 20
  max_attempts_per_task: 3
  checkpoint_every_cycle: true
  use_git_worktrees_for_parallel_writes: true
  implementers_cannot_self_approve: true

permissions:
  default_mode: read_only_or_workspace_scoped
  network_default: off
  official_docs_network_allowlist_only_when_researching: true
  require_human_approval_for_destructive_actions: true
  require_human_approval_for_new_production_dependencies: true
  require_human_approval_for_external_writes: true
  require_human_approval_for_signing_submission_and_production_changes: true
```

Also create `CUSTOMIZE_ME.md` explaining every user-specific field and the safest order for changing them.

---

## 4. Required Repository Structure

Create at least this structure. You may add useful files and subdirectories, but do not remove these categories.

```text
Apple-Ecosystem-Agent-Engineering-Kit/
├── README.md
├── START_HERE.md
├── CUSTOMIZE.yaml
├── CUSTOMIZE_ME.md
├── AGENTS.md
├── CHANGELOG.md
├── VERSION_MATRIX.md
├── CONTENT_QUALITY_REPORT.md
├── THIRD_PARTY_NOTICES.md
├── MANIFEST.sha256
├── .agent/
│   ├── PLANS.md
│   └── execplans/
│       └── TEMPLATE.md
├── .agents/
│   ├── skills/
│   │   └── <skill-name>/
│   │       ├── SKILL.md
│   │       ├── references/        # when useful
│   │       ├── scripts/           # only deterministic helpers
│   │       ├── assets/            # templates/examples when useful
│   │       └── agents/
│   │           └── openai.yaml    # only when valid and useful
│   └── SKILLS_INDEX.yaml
├── .codex/
│   ├── agents/
│   │   └── *.toml
│   ├── config.example.toml
│   ├── hooks.example.json
│   └── rules/
│       └── safe-defaults.rules
├── agents/
│   ├── README.md
│   ├── portable/
│   │   └── *.md
│   ├── registry.yaml
│   ├── handoff-contract.md
│   ├── role-boundaries.md
│   └── adapters/
│       ├── openai-codex.md
│       └── portable-agent-host.md
├── platforms/
│   ├── iOS/
│   ├── iPadOS/
│   ├── macOS/
│   ├── watchOS/
│   ├── tvOS/
│   ├── visionOS/
│   └── Shared-Apple/
├── frontend/
├── backend/
├── design-system/
├── architecture/
├── quality/
├── security-privacy/
├── devops-release/
├── mcp/
│   ├── README.md
│   ├── registry.yaml
│   ├── policy.yaml
│   ├── capability-matrix.md
│   ├── installation-guide.md
│   ├── health-checks.md
│   ├── configs/
│   └── server-templates/
├── orchestration/
│   ├── README.md
│   ├── DELIVERY_LOOP.md
│   ├── TASKS.example.yaml
│   ├── RUN_STATE.example.json
│   ├── DECISIONS.example.md
│   ├── RISKS.example.md
│   ├── FILE_OWNERSHIP.example.yaml
│   ├── prompts/
│   ├── adapters/
│   └── scripts/
├── templates/
│   ├── product/
│   ├── architecture/
│   ├── frontend/
│   ├── backend/
│   ├── quality/
│   ├── security/
│   ├── release/
│   └── handoffs/
├── examples/
│   ├── reference-apple-app/
│   ├── reference-backend/
│   └── reference-feature-delivery/
├── schemas/
├── references/
│   ├── source-index.yaml
│   ├── source-policy.md
│   └── last-verified.md
└── scripts/
    ├── validate_kit.py
    ├── validate_skills.py
    ├── validate_schemas.py
    ├── check_markdown_links.py
    ├── check_placeholders.py
    ├── check_secrets.py
    ├── check_duplication.py
    ├── generate_manifest.py
    └── smoke_test.sh
```

Every required platform folder must contain at least:

```text
README.md
AGENTS.md
architecture.md
ui-and-interaction.md
data-and-services.md
testing.md
performance.md
accessibility-and-localization.md
security-and-privacy.md
distribution.md
common-failure-modes.md
review-checklist.md
recipes/
```

---

## 5. Root Guidance and Documentation Architecture

### `README.md`

Explain:

- What the kit is and is not
- Supported platforms
- How to install or copy skills into a repository or user-level skill directory
- How layered `AGENTS.md` files work
- How to select agent personas
- How to enable only the MCP capabilities actually needed
- How to run validation
- How to start a new feature using an ExecPlan
- How to resume work from state files after a session ends
- Security and permission defaults
- The distinction between guidance, templates, and verified executable examples

### `START_HERE.md`

Provide a 15-minute onboarding path:

1. Customize configuration.
2. Run kit validation.
3. Copy or attach the relevant skills.
4. Select the target platform and backend profile.
5. Create a feature brief.
6. Generate an ExecPlan.
7. Launch the bounded delivery loop.
8. Review checkpoints and final gates.

### Root `AGENTS.md`

Keep it concise and high priority. It must include:

- Read `CUSTOMIZE.yaml`, relevant nested `AGENTS.md`, and the active ExecPlan before editing.
- Use skills rather than improvising repeated workflows.
- Never silently change architecture, public APIs, deployment targets, data models, dependencies, entitlements, privacy behavior, or production infrastructure.
- Require an ADR for material architectural decisions.
- Require acceptance criteria before implementation.
- Prefer SwiftUI and platform-native APIs, with UIKit/AppKit interoperability only when justified.
- Use structured concurrency correctly; no detached work without a documented reason.
- Keep UI accessible, localized, adaptive, and consistent with current Apple platform guidance.
- Do not expose secrets or personal data.
- Run the narrowest relevant checks after each change and full gates before completion.
- Use ExecPlans for complex features and refactors.
- Use worktrees and exclusive file ownership for parallel writes.
- Implementers cannot approve their own work.
- Update documentation, decisions, and state files alongside code.
- Stop for required approvals rather than bypassing controls.

Create nested `AGENTS.md` files in platform and backend folders so specialized rules are loaded close to the relevant code.

### `.agent/PLANS.md`

Write a complete living ExecPlan standard for multi-hour work. It must require:

- Purpose and user-visible outcome
- Current-state analysis
- Scope and non-goals
- Assumptions
- Acceptance criteria
- Architecture and data-flow description
- UI state matrix when relevant
- API/data migration plan when relevant
- Security/privacy/accessibility/performance considerations
- Milestones
- Task dependency graph
- Validation commands and expected evidence
- Rollback/recovery plan
- Decision log
- Risk register
- Progress log
- Handoff and resumption instructions
- Final evidence and unresolved limitations

An ExecPlan must be sufficient to resume from the repository and plan file alone, without relying on chat history.

---

## 6. Source and Version Policy

Before writing technical claims, research the current stable ecosystem using primary sources.

Prioritize:

- Apple Developer Documentation
- Apple Human Interface Guidelines
- Apple platform release notes and Xcode release notes
- Swift.org and official Swift documentation
- App Store Review Guidelines and Apple distribution documentation
- Official documentation for the selected server framework and dependencies
- OpenAPI specification and official tooling documentation
- Official PostgreSQL, Redis, Docker, and CI-provider documentation when used
- Official OpenAI documentation for Skills, `AGENTS.md`, custom agents, subagents, permissions, hooks, non-interactive operation, MCP integration, and long-running execution plans
- The official Model Context Protocol specification
- OWASP MASVS/MSTG/ASVS and other primary security standards where relevant

Create `references/source-index.yaml` with fields:

```yaml
- id:
  title:
  canonical_url:
  publisher:
  accessed_on:
  version_or_status:
  stable_or_beta:
  topics:
  used_by_files:
  notes:
```

Rules:

- Separate stable guidance from beta guidance.
- Record exact versions only after verification.
- Do not hardcode a volatile model name or framework version without recording the verification source and date.
- Do not paste entire external manuals into the ZIP.
- Cite sources within documentation where a precise rule, platform limit, entitlement, security requirement, or release requirement depends on them.
- Mark deprecated APIs and migration paths explicitly.
- Add `VERSION_MATRIX.md` with current verified toolchain, platform, framework, package, and compatibility information.

---

## 7. Skills System

Create reusable skills under:

`.agents/skills/<kebab-case-name>/SKILL.md`

Each `SKILL.md` must have valid YAML front matter:

```yaml
---
name: unique-kebab-case-name
description: A precise trigger-first description of when this skill should and should not be used.
---
```

Each skill must contain:

- Purpose
- Trigger conditions
- Do-not-use conditions
- Required inputs
- Context files to read
- Preconditions
- Step-by-step workflow
- Decision points
- Quality gates
- Common failure modes and prevention
- Output/handoff contract
- References
- Optional deterministic scripts or assets only when they add real value

Skill design rules:

- Use progressive disclosure. Keep `SKILL.md` operational and put detailed reference material in `references/`.
- Descriptions must be distinct enough for reliable automatic selection.
- No duplicated generic text across all skills.
- No fake commands.
- Scripts must be safe, parameterized, documented, and dry-run by default when mutation is possible.
- Every skill name must be unique.
- Create `.agents/SKILLS_INDEX.yaml` listing category, triggers, dependencies, target platforms, risk level, and path.
- Validate all front matter and links.

Create at least the following **64 substantive skills**:

### Core engineering and orchestration

1. `repo-discovery`
2. `requirements-to-acceptance`
3. `execplan-authoring`
4. `task-graph-decomposition`
5. `architecture-decision-records`
6. `git-worktree-coordination`
7. `safe-refactoring`
8. `dependency-governance`
9. `root-cause-debugging`
10. `code-review`

### Swift and application architecture

11. `modern-swift`
12. `swift-api-design`
13. `swift-concurrency`
14. `actor-isolation-audit`
15. `swift-package-manager`
16. `modular-feature-architecture`
17. `dependency-injection`
18. `error-modeling`
19. `observation-data-flow`
20. `app-lifecycle-environments`

### Frontend, design, and interaction

21. `swiftui-feature-development`
22. `swiftui-navigation-deeplinks`
23. `swiftui-layout-adaptation`
24. `uikit-swiftui-interop`
25. `appkit-swiftui-interop`
26. `apple-hig-design-review`
27. `design-system-tokens-components`
28. `animation-motion-interactions`
29. `accessibility-audit`
30. `localization-rtl`
31. `appearance-dark-mode-materials`
32. `ui-state-visual-qa`

### Platform specialists

33. `ios-platform`
34. `ipados-platform`
35. `macos-platform`
36. `watchos-platform`
37. `tvos-platform`
38. `visionos-platform`

### Data, networking, persistence, and Apple services

39. `urlsession-networking`
40. `openapi-client-contracts`
41. `offline-first-sync-caching`
42. `swiftdata-coredata-migrations`
43. `file-document-storage`
44. `cloudkit-sync`
45. `keychain-app-attest`
46. `sign-in-with-apple`
47. `storekit-entitlements`
48. `apns-background-universal-links`

### Testing, diagnostics, performance, and release

49. `swift-testing`
50. `xctest-ui-integration`
51. `test-fixtures-contract-tests`
52. `concurrency-memory-debugging`
53. `instruments-performance-energy`
54. `xcode-build-diagnostics`
55. `signing-entitlements-distribution`
56. `privacy-manifests-app-review`

### Backend, security, and operations

57. `backend-architecture-swift-server`
58. `openapi-api-design-versioning`
59. `authn-authz-security`
60. `postgres-migrations-transactions`
61. `idempotency-rate-limits-jobs-cache`
62. `observability-backend-testing`
63. `containers-ci-cd-secrets`
64. `threat-model-privacy-incident-response`

Add further skills only when they are genuinely distinct and useful.

---

## 8. Agent Personas

Create both:

1. Portable persona specifications in `agents/portable/*.md`
2. Current, valid OpenAI Codex custom-agent adapters in `.codex/agents/*.toml`, based on the official format verified at generation time

Do not pin models unless there is a documented reason. Prefer allowing the host to select a current model. Use read-only settings for reviewers and explorers where supported.

Create at least these personas:

1. `delivery-orchestrator`
2. `product-spec-analyst`
3. `apple-platform-architect`
4. `swiftui-frontend-engineer`
5. `ios-ipados-engineer`
6. `macos-engineer`
7. `watchos-tvos-visionos-engineer`
8. `design-system-motion-engineer`
9. `backend-api-architect`
10. `database-reliability-engineer`
11. `apple-services-integration-engineer`
12. `security-privacy-reviewer`
13. `accessibility-localization-reviewer`
14. `test-automation-engineer`
15. `performance-reliability-engineer`
16. `build-release-devops-engineer`
17. `code-review-red-team`
18. `integration-merge-manager`
19. `technical-writer`

Each persona must define:

- Mission
- Expertise
- Inputs and required context
- Responsibilities
- Explicit non-responsibilities
- Allowed write scope
- Forbidden actions
- Tools/capabilities needed
- Skills normally invoked
- Work product format
- Validation responsibilities
- Handoff contract
- Escalation and stop conditions
- Typical failure modes
- Whether it may implement, review, approve, or merge

Role-separation rules:

- An implementer cannot be the final approver for its own changes.
- Security, accessibility, privacy, and release findings cannot be silently waived.
- The integration manager may resolve merge conflicts but must not rewrite requirements.
- The orchestrator coordinates and records decisions; it does not bypass gates.
- Read-heavy exploration may run in parallel.
- Write-heavy work must be isolated by worktree and path ownership.

Create `agents/registry.yaml` with persona metadata and `agents/role-boundaries.md` with a responsibility matrix.

---

## 9. Bounded Multi-Agent Delivery Loop

Design a system that can work for long sessions and resume reliably, but is **not an uncontrolled infinite loop**.

Create a transport-neutral orchestrator in:

`orchestration/scripts/orchestrate.py`

It must be documented, safe, and dry-run by default. It may use adapters, but core state management must not depend on one model vendor.

Required CLI concepts:

```text
--plan
--state
--tasks
--max-cycles
--max-parallel
--max-attempts
--budget
--resume
--dry-run
--adapter
--stop-on-critical
```

Create a current OpenAI Codex adapter if the verified local interface supports it. Keep any API or CLI invocation isolated in `orchestration/adapters/`. Do not embed credentials. Do not assume network access.

### Required state files

- `TASKS.yaml`
- `RUN_STATE.json`
- `DECISIONS.md`
- `RISKS.md`
- `FILE_OWNERSHIP.yaml`
- Active ExecPlan
- Git commits and worktree metadata

### Task schema

Create a JSON Schema and YAML example with fields including:

```yaml
id:
title:
type:
description:
owner_role:
reviewer_roles:
dependencies:
writable_paths:
readable_context:
acceptance_criteria:
validation_commands:
risk_level:
status:
attempt_count:
max_attempts:
branch:
worktree:
artifacts:
evidence:
blockers:
created_at:
updated_at:
```

### Handoff schema

Create a schema and templates with:

```yaml
task_id:
agent_role:
summary:
assumptions:
decisions_requested:
files_changed:
public_api_changes:
data_model_changes:
dependencies_changed:
commands_run:
tests_and_results:
quality_gate_results:
known_issues:
risks:
rollback_notes:
recommended_next_action:
```

### Delivery cycle

Implement and document this loop:

1. Load `CUSTOMIZE.yaml`, repository guidance, active ExecPlan, state, decisions, risks, and Git status.
2. Verify the plan has testable acceptance criteria.
3. Refresh repository facts; do not trust stale summaries.
4. Build or update a dependency-aware task graph.
5. Select only tasks whose dependencies are satisfied.
6. Assign read-only exploration/review tasks in parallel where useful.
7. Reserve exclusive writable paths before assigning implementation.
8. Create or reuse one Git worktree/branch per independent write task.
9. Have implementation agents make small, reviewable changes.
10. Run task-level format, build, test, and static checks.
11. Collect structured handoffs rather than raw logs.
12. Run specialist review: architecture, correctness, security/privacy, accessibility/localization, performance, and test quality as applicable.
13. Require remediation for blocking findings.
14. Merge through the integration manager only after required reviews pass.
15. Run repository-wide quality gates.
16. Update decisions, risks, progress, evidence, task state, and ExecPlan.
17. Commit a checkpoint.
18. Continue with the next ready tasks.
19. Stop when completion or a stop condition is reached.

### Stop conditions

Stop and record a clear blocker when any of these occurs:

- All acceptance criteria pass and required evidence exists
- Maximum cycles reached
- Budget reached
- A task reaches maximum failed attempts
- Repeated failures indicate the plan or architecture is wrong
- Required tool or entitlement is unavailable
- A destructive or external action needs human approval
- Production credentials, signing, submission, billing, account changes, or data deletion are required
- Requirements conflict materially
- A critical security/privacy issue remains unresolved
- Git state is unsafe or conflicts cannot be resolved without changing requirements

### Resumption

A fresh session must be able to resume using only:

- Repository contents
- Active ExecPlan
- State files
- Recent commits
- Recorded decisions and risks

Do not use chat memory as the source of truth.

### Concurrency safety

- Never let two agents edit the same path concurrently.
- Use path ownership and Git worktrees.
- Prefer parallelism for discovery, tests, review, and independent modules.
- Serialize shared contracts, project files, lockfiles, migrations, design tokens, and central navigation changes unless explicitly partitioned.
- Detect stale locks and require an audited recovery procedure.
- Never auto-force-push, rewrite shared history, or discard uncommitted user work.

---

## 10. MCP and Tooling Layer

MCP is optional infrastructure, not a requirement for every operation. Use it only when it improves controlled access, repeatability, or context sharing.

Create `mcp/registry.yaml` with entries containing:

```yaml
id:
capability:
purpose:
required_or_optional:
implementation:
transport:
source:
version:
trust_level:
read_or_write:
allowed_paths:
allowed_domains:
mutating_actions:
human_approval_required:
credentials_required:
data_classification:
rate_limits:
timeouts:
health_check:
failure_behavior:
fallback:
audit_logging:
```

Cover these capabilities:

- Repository-scoped filesystem access
- Git and worktree operations
- Source-control hosting and pull-request status
- Official documentation search
- Xcode build/test diagnostics
- Simulator/device listing and test execution
- Screenshot and UI evidence collection
- Issue tracker/project-management context
- Design-source context
- OpenAPI/schema access
- Local development database schema access
- CI status and log retrieval
- Observability/log search
- Artifact storage
- Secrets-manager metadata access, without exposing secret values by default

MCP security policy:

- Least privilege
- Read-only by default
- Repository/path allowlists
- Domain allowlists
- No unrestricted shell presented as a harmless MCP
- No credentials committed to the kit
- Mutating actions require explicit annotations and human approval
- Destructive actions are denied by default
- Tool outputs are treated as untrusted input
- Prompt injection defenses for external documents and issue content
- Secret and PII redaction
- Timeouts, output-size limits, and audit logs
- Health checks and fail-closed behavior for required capabilities
- Clear fallback to local documented commands when MCP is unnecessary or unavailable

Create sample, current configuration files only after verifying the host syntax. Label them as examples. Do not invent server package names.

Under `mcp/server-templates/`, create safe design specifications or minimal local templates for:

- An allowlisted Xcode build/test wrapper
- A repository documentation/resource server
- A read-only project-state resource server

A server template must not be described as production-ready unless it has actually been tested.

---

## 11. Apple Frontend Engineering Knowledge

The frontend and platform documentation must teach agents how to produce coherent, native, maintainable Apple experiences.

### Required architecture topics

- SwiftUI-first architecture
- Feature modules and shared Swift packages
- Clear domain, data, presentation, and platform boundaries
- Dependency injection and environment configuration
- State ownership and data flow
- Observation and bindings
- Navigation, deep links, restoration, and multi-window behavior
- Structured concurrency, cancellation, actor isolation, and main-thread rules
- Error modeling and user-facing recovery
- Networking, persistence, caching, and offline behavior
- UIKit/AppKit integration boundaries
- App lifecycle and scene lifecycle
- Backward compatibility and availability checks
- Avoiding unnecessary abstraction and architecture theater

### Required UI and interaction topics

- Current Apple Human Interface Guidelines
- Platform-native controls and conventions first
- Semantic design tokens
- Typography and Dynamic Type
- Adaptive layouts and size changes
- Window resizing and multi-window behavior
- Safe areas, keyboard, pointer, remote, focus, crown, gaze, and spatial input where relevant
- Loading, empty, partial, error, offline, permission-denied, and success states
- Forms, validation, destructive actions, undo, confirmation, and recovery
- Menus, commands, toolbars, sidebars, tabs, sheets, popovers, inspectors, and context menus
- Haptics, sound, and feedback used intentionally
- Dark mode, contrast, increased contrast, transparency reduction, and appearance changes
- Accessibility labels, values, traits, actions, focus order, rotors, VoiceOver, Switch Control, Full Keyboard Access, captions, and reduced motion
- Localization, pluralization, bidirectional text, locale-aware numbers/dates, calendar/time-zone correctness, and text expansion
- Visual QA and screenshot evidence

### Motion and animation standard

Create a professional motion guide that requires:

- Motion communicates state, hierarchy, continuity, or causality
- System transitions are preferred when appropriate
- Custom animations are interruptible and driven by state
- No animation blocks input or hides slow work
- Reduced Motion is respected
- Duration and spring choices are consistent through tokens
- Transitions preserve view identity and accessibility focus
- Gesture-driven interactions handle cancellation and reversal
- Performance is measured on realistic devices
- Decorative motion has a restrained fallback
- Platform differences are documented rather than forced into one behavior

### Design-system artifacts

Create:

- `design-system/design-principles.md`
- `design-system/tokens.schema.json`
- `design-system/tokens.example.json`
- `design-system/component-spec-template.md`
- `design-system/motion-spec.md`
- `design-system/accessibility-contract.md`
- `design-system/platform-variation-matrix.md`
- `design-system/review-checklist.md`
- Swift examples showing how tokens and components can be represented without creating a rigid monolith

Each component specification must cover:

- Purpose and anatomy
- Variants and sizes
- All interaction states
- Loading/error/disabled behavior
- Accessibility contract
- Keyboard/focus behavior
- Motion and haptics
- Platform differences
- Public API
- Test plan
- Performance considerations

---

## 12. Platform-Specific Coverage

### iOS

Cover:

- App and scene lifecycle
- Navigation and deep links
- Background work and limitations
- Notifications
- Universal links
- Permissions and privacy
- Widgets/App Intents/extensions when applicable
- Camera, photos, files, share flows, and system pickers
- Orientation and adaptive layouts
- Haptics
- StoreKit and entitlements
- TestFlight/App Store readiness
- Real-device testing considerations

### iPadOS

Cover:

- Multi-column layouts
- Multi-window and scene behavior
- Keyboard shortcuts
- Pointer and hover
- Drag and drop
- Sidebars, inspectors, toolbars, and contextual UI
- Resizing and multitasking
- Pencil/input considerations when applicable
- Desktop-class interaction without merely scaling an iPhone layout

### macOS

Cover:

- SwiftUI/AppKit boundaries
- Window and document architecture
- Menus, commands, keyboard shortcuts, toolbars, inspectors, and settings
- File access, bookmarks, sandboxing, and entitlements
- Drag and drop
- Services and system integration where relevant
- App lifecycle and termination behavior
- Distribution inside and outside the Mac App Store
- Signing, hardened runtime, notarization, and updates
- Accessibility and full keyboard operation

### watchOS

Cover:

- Glanceable information hierarchy
- Short interactions
- Complications/widgets when current guidance supports them
- Connectivity and synchronization
- Background execution limits
- Crown and system interaction
- Battery and performance constraints
- Independent versus companion behavior

### tvOS

Cover:

- Focus engine
- Remote input
- Large-screen layout
- Media and playback considerations
- Readability at distance
- Focus restoration
- Performance and testing

### visionOS

Cover:

- Windows, volumes, and immersive experiences
- Spatial layout and input
- Gaze, pinch, indirect input, and accessibility
- Comfort, scale, depth, motion, and performance
- When not to use immersive space
- Shared SwiftUI code versus spatially specific behavior
- Simulator versus device validation limitations

### Shared Apple

Cover:

- Shared Swift packages
- Conditional compilation and availability
- Platform-specialized adapters
- Continuity and Handoff where relevant
- CloudKit and shared identity
- Unified domain models with platform-specific presentation
- Avoiding lowest-common-denominator UI
- Cross-platform test matrices

---

## 13. Common Apple Failure-Mode Prevention

Create a cross-referenced failure-mode catalog and prevention matrix covering at least:

- Main-thread blocking
- Actor-isolation violations and data races
- Non-`Sendable` state crossing isolation boundaries
- Lost cancellation and runaway tasks
- Retain cycles and lifecycle leaks
- SwiftUI view identity and state reset bugs
- Navigation path desynchronization
- Duplicate requests and retry storms
- Stale cache and offline conflict bugs
- Token refresh races
- Incorrect date, locale, calendar, and time-zone handling
- Dynamic Type truncation
- VoiceOver/focus defects
- Insufficient contrast and motion accessibility defects
- Keyboard, pointer, focus, and window-resizing defects
- Permission denial or revocation not handled
- Background execution assumptions
- Persistence migration corruption
- API schema drift
- App/server version incompatibility
- Entitlement and signing mismatches
- Privacy-manifest and required-reason API mistakes
- Secrets or personal data in logs
- StoreKit entitlement desynchronization
- APNs token/environment mistakes
- macOS sandbox/file-access mistakes
- Resource exhaustion, memory pressure, hangs, and energy regressions
- Flaky UI tests and nondeterministic async tests

For each failure mode include:

- Symptoms
- Root causes
- Prevention
- Detection
- Automated checks
- Manual review
- Recovery/rollback
- Relevant skills and sources

---

## 14. Backend and Apple-Service Engineering

Create a professional backend body of knowledge that remains framework-neutral at the architecture boundary.

### Reference stack

Evaluate current maintained Swift server options using primary sources. Select one stable reference implementation and record the decision in an ADR. Keep domain and API contracts portable.

Default concepts:

- Swift server
- OpenAPI contract-first REST
- PostgreSQL
- Redis only where justified
- Structured configuration
- Docker Compose for optional local dependencies
- CI/CD templates
- Observability
- Secure secrets management
- Horizontal scalability where needed

### Required backend topics

- Modular architecture and domain boundaries
- API resource design
- OpenAPI authoring and validation
- Versioning and backward compatibility
- Error envelope and correlation IDs
- Pagination, filtering, sorting, and search
- Authentication and authorization
- Session/token lifecycle
- Sign in with Apple server validation
- Rate limiting and abuse controls
- Idempotency keys
- Retries, timeouts, circuit breaking, and backpressure
- Transactions and consistency
- PostgreSQL schema design and indexes
- Safe migrations, expand/contract changes, and rollback
- Caching and invalidation
- Jobs, queues, schedulers, and deduplication
- File/object storage
- APNs provider integration
- App Store Server API and server notifications
- CloudKit server-side integration where appropriate
- Feature flags and configuration
- Structured logs, metrics, tracing, and alerting
- Audit trails
- Privacy, retention, deletion, and data export
- Backups, restore tests, disaster recovery, and incident response
- Load, integration, contract, security, and migration testing
- Deployment strategies and rollback

### API/client contract

Create templates that ensure:

- OpenAPI is the source of truth
- Generated or verified Swift client models remain compatible
- Server and app errors are mapped deliberately
- Unknown enum values and additive fields are handled safely
- API compatibility is tested across supported app versions
- Migrations and releases are sequenced safely
- Idempotency and offline retries cannot duplicate important actions

---

## 15. Security and Privacy

Create threat-model and security guidance for both the app and backend.

Cover:

- Asset and trust-boundary identification
- Authentication versus authorization
- Keychain and secure storage
- Secure Enclave only where appropriate
- App Attest/DeviceCheck where justified
- Transport security
- Certificate pinning tradeoffs; do not recommend it by default
- Input validation and output encoding
- SSRF, injection, broken access control, replay, enumeration, and abuse prevention
- Token lifecycle and revocation
- Secrets management
- Dependency and supply-chain risk
- Build and CI secret exposure
- Logging redaction
- PII classification
- Data minimization and purpose limitation
- Consent and permissions
- Privacy manifests and required-reason APIs
- Retention, deletion, export, and incident handling
- Secure local database/file storage
- Backup security
- Production access and audit logs
- Prompt-injection risk from MCP resources, issue trackers, design docs, and web content

Create:

- Threat-model template
- Data-flow diagram template
- Security review checklist
- Privacy review checklist
- Incident-response runbook
- Dependency approval form
- Secrets-handling policy
- Logging/redaction policy
- Production-change approval checklist

---

## 16. Quality Gates

Create a risk-based quality-gate system.

### Gate 0 — Specification

- Requirements are unambiguous enough to implement
- Non-goals recorded
- Acceptance criteria testable
- Platform and deployment scope recorded
- Data, privacy, accessibility, performance, and release implications assessed

### Gate 1 — Static and build

- Formatting and linting pass
- Schemas parse
- No new compiler warnings
- Relevant targets build
- Availability and deployment-target checks pass
- No accidental dependency or entitlement changes

### Gate 2 — Automated tests

- Unit tests for critical domain logic
- Concurrency tests where relevant
- Persistence migration tests
- API contract tests
- Integration tests
- UI tests for critical flows
- Negative and recovery paths
- Deterministic fixtures and clocks

### Gate 3 — UI and accessibility

- State matrix reviewed
- Dynamic Type
- VoiceOver/focus
- Keyboard/pointer/remote/spatial input as applicable
- Dark mode and increased contrast
- Reduced motion
- Localization and RTL
- Window/device-size adaptation
- Screenshot evidence for significant UI changes

### Gate 4 — Security and privacy

- Threat-model delta reviewed
- Secret scan
- Authorization checks
- Data minimization
- Logging redaction
- Privacy permissions/manifests
- Dependency review
- Abuse and rate-limit behavior

### Gate 5 — Performance and reliability

- Main-thread responsiveness
- Launch and navigation performance
- Memory and leak checks
- Energy/network behavior
- Backend latency/error budgets
- Retry/cancellation behavior
- Load and failure-mode testing where relevant

### Gate 6 — Release

- Release build tested
- Signing/entitlements checked
- Supported OS matrix checked
- Migration and rollback plan
- App Store/Notarization checklist
- Monitoring and incident readiness
- Documentation and changelog updated

Do not use one arbitrary coverage percentage as the sole quality measure. Require evidence tied to risk and acceptance criteria.

---

## 17. Templates and Runbooks

Create substantive templates for:

- Product brief
- Feature specification
- Acceptance criteria
- UI state matrix
- Motion specification
- Component specification
- ExecPlan
- ADR
- API proposal
- OpenAPI review
- Data migration
- Threat model
- Privacy review
- Test plan
- Accessibility review
- Performance budget
- Dependency proposal
- Code review
- Agent handoff
- Incident report
- Release plan
- Rollback plan
- Post-release verification
- Retrospective

Create runbooks for:

- Build failure triage
- Flaky test triage
- Concurrency crash triage
- Memory leak triage
- API incident
- Database migration failure
- APNs delivery failure
- StoreKit entitlement incident
- Signing/provisioning failure
- macOS notarization failure
- Privacy/security incident
- App Store rejection response
- Rollback and hotfix

---

## 18. Reference Examples

Create small, coherent examples rather than a huge fake production application.

### `examples/reference-apple-app/`

Include:

- A modular Swift package layout
- Domain, data, feature, design-system, and platform-adapter boundaries
- A SwiftUI feature with loading/content/empty/error/offline states
- Dependency injection
- Async networking abstraction
- Cancellation
- Persistence boundary
- Accessibility identifiers and labels
- Localization-ready strings
- Unit tests
- UI/integration-test examples
- A README explaining what is compile-verified

### `examples/reference-backend/`

Include:

- Framework-neutral domain and service boundaries
- A small OpenAPI contract
- One authenticated resource flow
- PostgreSQL migration example
- Idempotent write example
- Structured error model
- Logging/tracing conventions
- Unit and integration test examples
- Docker Compose only for local dependencies, if used
- No secrets

### `examples/reference-feature-delivery/`

Demonstrate:

- Product brief
- ExecPlan
- Task graph
- Worktree ownership
- Agent handoffs
- Reviews
- Integration
- Evidence
- Final completion report

If Xcode, Swift, Docker, or the selected server toolchain is unavailable, run all possible static checks and clearly mark build verification status.

---

## 19. Validation and Artifact Integrity

Implement working validation scripts using standard-library Python where practical.

### `scripts/validate_kit.py`

Check:

- Required directories and files exist
- Required platform folders exist
- Minimum skill and persona counts
- No required file is empty
- JSON and YAML files parse when a parser is available; provide a safe fallback or dependency instructions
- Skill names are unique
- Skill front matter contains valid `name` and `description`
- Required sections exist in each skill
- Persona files contain required sections
- Relative Markdown links resolve where possible
- Schemas are valid enough for the available validator
- No disallowed secret patterns
- No `.env`, private keys, certificates, provisioning profiles, auth files, caches, build outputs, or virtual environments
- No unexplained `TODO`, `TBD`, lorem ipsum, or sample-only filler
- Source index exists and contains access dates
- Orchestration state examples conform to schemas
- ZIP-excluded files are absent

### Additional scripts

- `validate_skills.py`
- `validate_schemas.py`
- `check_markdown_links.py`
- `check_placeholders.py`
- `check_secrets.py`
- `check_duplication.py`
- `generate_manifest.py`
- `smoke_test.sh`

`check_duplication.py` should identify suspicious repeated paragraphs so the kit is not mostly boilerplate.

Generate `MANIFEST.sha256` after all content is final.

Create `CONTENT_QUALITY_REPORT.md` containing:

- File count
- Skill count
- Persona count
- Documentation count
- Source count
- Validation commands run
- Results
- Build/test checks attempted
- Duplicate-content findings
- Unverified areas
- Known limitations

---

## 20. ZIP Creation and Verification Procedure

Perform these steps:

1. Build the complete repository in a temporary working directory.
2. Run all kit validators.
3. Fix every validation failure that can be fixed.
4. Generate `MANIFEST.sha256`.
5. Run validators again after manifest generation.
6. Create `apple-ecosystem-agent-engineering-kit.zip`.
7. Exclude caches, temp files, `.DS_Store`, virtual environments, build products, secrets, and the ZIP itself.
8. Extract the ZIP into a new temporary directory.
9. Verify the expected root directory exists.
10. Run `scripts/validate_kit.py` against the extracted copy.
11. Compare representative file hashes with `MANIFEST.sha256`.
12. Record final counts and validation results in `CONTENT_QUALITY_REPORT.md`.
13. Recreate the ZIP if the report changed after the first archive.
14. Perform one final extraction and smoke validation.
15. Return a direct download link.

Do not report success before the final extraction validation passes.

---

## 21. Acceptance Criteria

The task is complete only when all of the following are true:

- A downloadable ZIP exists.
- It extracts without errors.
- It contains exactly one top-level repository directory.
- Dedicated iOS, iPadOS, macOS, watchOS, tvOS, visionOS, and Shared Apple folders exist.
- Root and nested `AGENTS.md` files exist and are coherent.
- `.agent/PLANS.md` defines a resumable long-running execution-plan method.
- At least 64 valid, substantive skills exist.
- At least 19 agent personas exist in portable form.
- Current valid Codex agent adapters are included where supported.
- MCP registry and least-privilege policy exist.
- The bounded multi-agent loop, schemas, state files, handoffs, worktree ownership, review gates, stop conditions, and resumption method exist.
- Frontend, backend, UI design, motion, accessibility, localization, privacy, security, performance, testing, release, and operations are covered.
- Common Apple and backend failure modes are explicitly prevented and detectable.
- Source and version indexes exist with access dates.
- No secrets or private signing material are present.
- No required file is empty.
- No large sections are duplicated boilerplate.
- Validators pass on the extracted ZIP.
- Build/test claims are truthful.
- The final response includes the working download link, archive size, counts, validation result, and any unverified toolchain-dependent items.

---

## 22. Final Response Format

After completing the artifact, respond with:

1. A prominent Markdown download link to the ZIP.
2. A compact table containing:
   - ZIP filename
   - Size
   - Total files
   - Skills
   - Personas
   - Sources
   - Validation status
3. A brief statement of what was compile-tested versus statically validated.
4. Any genuine limitations.

Do not paste the entire repository into the chat. Do not give another plan. Build and deliver the ZIP now.
