---
name: background-tasks
description: "Use when adding BGTaskScheduler app refresh or processing tasks, background URLSession transfers, expiration handlers, or checkpointing work that iOS may suspend or never run."
---

> Detailed compatibility reference. Start with `swiftui-frontend`; this retained card is not separately auto-discovered.

# Background tasks

## Purpose

Register permitted task identifiers, schedule conservatively, honor expiration and cancellation, checkpoint work, and avoid assuming execution guarantees.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Identify platform-native behavior and all input methods.
2. Implement semantic state and accessibility before visual refinement.
3. Apply this skill's central rule: Register permitted task identifiers, schedule conservatively, honor expiration and cancellation, checkpoint work, and avoid assuming execution guarantees.
4. Exercise previews or tests across appearance, content size, locale, and motion settings.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Every identifier passed to `BGTaskScheduler.shared.register(forTaskWithIdentifier:using:launchHandler:)` is listed in `BGTaskSchedulerPermittedIdentifiers`, and registration finishes before app launch completes.
- The Background Modes capability matches the request type (fetch for `BGAppRefreshTaskRequest`, processing for `BGProcessingTaskRequest`); a mismatch makes `submit(_:)` throw `.notPermitted` or `.unavailable`.
- Each launch handler sets `task.expirationHandler` to cancel in-flight work and calls `setTaskCompleted(success:)` on every path, including thrown errors.
- Work is checkpointed in small committed units so termination after expiration resumes instead of restarting; `earliestBeginDate` is a floor, never a schedule.
- `requiresNetworkConnectivity` and `requiresExternalPower` match what the work really needs.
- In the debugger, trigger with `e -l objc -- (void)[[BGTaskScheduler sharedScheduler] _simulateLaunchForTaskWithIdentifier:@"ID"]` and `_simulateExpirationForTaskWithIdentifier:`; also test with Low Power Mode on and Background App Refresh off.
- Long transfers use `URLSessionConfiguration.background(withIdentifier:)` and implement `application(_:handleEventsForBackgroundURLSession:completionHandler:)`.

## Apple guidance

- [BackgroundTasks framework reference](https://developer.apple.com/documentation/backgroundtasks)
- [BGTaskScheduler class reference](https://developer.apple.com/documentation/backgroundtasks/bgtaskscheduler)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Background tasks** is checked.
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
Responsible persona: `ios-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
