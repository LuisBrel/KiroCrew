---
name: performance-testing
description: "Use when measuring launch time, scrolling hitches, memory, or CPU with XCTest metrics, Instruments, or MetricKit, setting budgets and baselines, and deciding whether a change is a regression."
---

> Detailed compatibility reference. Start with `performance-energy`; this retained card is not separately auto-discovered.

# Performance testing

## Purpose

Define workloads and budgets, warmup and variance policy, collect repeated measurements, detect regressions, and preserve raw evidence and environment metadata.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Define pass/fail evidence and environment prerequisites.
2. Run deterministic checks before broader or credentialed checks.
3. Apply this skill's central rule: Define workloads and budgets, warmup and variance policy, collect repeated measurements, detect regressions, and preserve raw evidence and environment metadata.
4. Preserve raw outcomes and classify skipped or unavailable checks precisely.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Write `measure(metrics:)` tests with `XCTApplicationLaunchMetric`, `XCTClockMetric`, `XCTMemoryMetric`, `XCTCPUMetric` or `XCTOSSignpostMetric` over a fixed dataset and device.
- Set baselines and a maximum standard deviation in the test plan; run the Release configuration on a physical device, never Debug in the Simulator.
- Discard warmup iterations and run enough iterations to report median and spread; one run is not evidence.
- Explain a regression with Instruments (Time Profiler, Allocations, Leaks, Hitches, App Launch) and keep the `.trace` file.
- Mark key spans with `OSSignposter` / `os_signpost` so tests and field data measure the same intervals.
- Compare with field data from MetricKit (`MXMetricPayload`, `MXDiagnosticPayload`) or the Xcode Organizer for launch, hangs and memory.
- Store device model, OS, build, thermal state and power mode with every result; a result without that metadata cannot be compared.

## Apple guidance

- [XCTest framework reference](https://developer.apple.com/documentation/xctest)
- [MetricKit framework reference](https://developer.apple.com/documentation/metrickit)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Performance testing** is checked.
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
Responsible persona: `performance-reliability-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
