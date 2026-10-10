---
name: app-intents
description: "Use when adding or changing App Intents, AppEntity or AppEnum types, App Shortcuts phrases, Siri or Spotlight actions, widget configuration intents, or intent parameter resolution."
---

> Detailed compatibility reference. Start with `swiftui-frontend`; this retained card is not separately auto-discovered.

# App Intents

## Purpose

Define stable phrases, entities, parameter resolution, authentication boundaries, predictable results, and backward-compatible intent identifiers.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Identify platform-native behavior and all input methods.
2. Implement semantic state and accessibility before visual refinement.
3. Apply this skill's central rule: Define stable phrases, entities, parameter resolution, authentication boundaries, predictable results, and backward-compatible intent identifiers.
4. Exercise previews or tests across appearance, content size, locale, and motion settings.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Treat each `AppIntent` type name and `AppEntity` identifier as persisted: users' saved shortcuts reference them, so a rename needs a compatibility path and a test proving an old shortcut still resolves.
- Check every `@Parameter` has a default or a `requestValueDialog`, and that `EntityQuery.entities(for:)` handles stale or deleted identifiers by returning fewer results rather than crashing.
- Verify `AppShortcutsProvider` phrases include the application name token, are localized in the strings catalog, and actually trigger when spoken to Siri and when run from the Shortcuts app.
- Set `authenticationPolicy` (for example `.requiresAuthentication`) on intents that change data or reveal private content, and confirm they refuse to run on a locked device.
- Use `openAppWhenRun` or `ForegroundContinuableIntent` only where the action needs UI; background intents must finish quickly and return a `ProvidesDialog` or `ReturnsValue` result.
- Confirm `perform()` throws user-readable errors and is idempotent, because the system may run it again after a timeout or retry.
- Unit-test `perform()` with injected dependencies, then check discovery in Spotlight and Shortcuts after a clean install, since intent metadata is extracted at build time.

## Apple guidance

- [App Intents framework reference](https://developer.apple.com/documentation/appintents)
- [HIG App Shortcuts guidance](https://developer.apple.com/design/human-interface-guidelines/app-shortcuts)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **App Intents** is checked.
- Accessibility, privacy, security, localization, performance, and compatibility impacts are either evidenced or explicitly marked not applicable with rationale.
- Tests claimed as passing have an actual command outcome; unavailable toolchains use `NOT_RUN_ENVIRONMENT_UNAVAILABLE`.
- A reviewer who did not implement the change can reproduce the main conclusion from the handoff.

## Stop conditions

Follow the **Stop conditions** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Output

Follow the **Output** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## References

- `references/checklist.md` — deep review and test checklist for this skill.
- `agent-system/registries/source-catalog.json` — official-source provenance and verification dates (the full protocol source also keeps `docs/sources/source-index.yaml`).
- `agent-system/registries/skills-index.yaml` — owner, triggers, dependencies, and evaluation cases.

Last verified: 2026-07-30  
Verification status: current against indexed stable sources; platform compilation still depends on the declared host toolchain.  
Responsible persona: `widget-app-intents-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
