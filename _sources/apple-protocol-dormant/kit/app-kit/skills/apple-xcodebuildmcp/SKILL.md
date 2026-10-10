---
name: xcodebuildmcp
description: Configure optional pinned XcodeBuildMCP tools for Mac-side build/test/simulator feedback safely.
---

# Xcodebuildmcp

## When to use
Configure optional pinned XcodeBuildMCP tools for Mac-side build/test/simulator feedback safely.

## Required context
Follow KIT_ROOT/REPO_ROOT definitions in AGENTS.md. Read core steering, current status, the task and its applicable gate/source IDs. Do not read unrelated credentials or all skills at once.

## Procedure
1. Check the owner Mac, compatible released Xcode, actual client and current pinned-tool documentation. Read the integration decision and tool policy before installation or invocation.
2. Keep XcodeBuildMCP outside app runtime dependencies. Use reviewed version 2.7.0 as the checked baseline, not floating @latest. Verify downloaded artifact/checksum or approved package lock; obtain install approval.
3. Configure root-bound execution, `schemaVersion: 1`, `sentryDisabled: true`, and a minimal workflow set. Select actual project/workspace, scheme and simulator via discovery. Do not assume README minimums satisfy current Apple uploads.
4. Verify client tools/list, session defaults, version and one synthetic simulator build/launch/test. Use installed schema/help for exact tool arguments. Expand UI/debug workflows only for a scoped task; enable a device workflow only after the owner's explicit yes for that task, recorded in the handoff.
5. XcodeBuildMCP requests macro-validation skipping: inspect macro/plugin dependencies and record risk. Require an independent native build without unreviewed bypass flags before release. Do not disable protections merely to quiet a failure.
6. Keep private logs/screenshots local, and distinguish tool telemetry from the coding provider's model context and from app analytics. On failure fall back to approved xcodebuild/simctl; do not erase all simulators.

## Deliverables and stop conditions
Pinned tool record, reviewed local client config, tool-discovery receipt and synthetic feedback-loop evidence. Mac runtime behavior is untested until that receipt exists.

## Verification
Run the appropriate checks with exact command/revision/exit evidence. Record blocked platform work as NOT RUN. Do not authorize publication, account actions or purchases from a skill.

## Workflow
Use `workflows/04_SIMULATOR_FEEDBACK.md` from KIT_ROOT.

<!-- GENERATED COVERAGE: DO NOT EDIT -->
## Linked requirements and official update links

This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).

| Gate | Requirement | Basis |
|---|---|---|
| G060 | Native adapters and UI compile on supported Xcode | project_policy |
| G084 | Independent native build without unreviewed macro/plugin bypass flags | project_policy |

### Source links to recheck

- [A02 — Upcoming submission requirements](https://developer.apple.com/news/upcoming-requirements/)
- [A03 — Xcode SDK and system requirements](https://developer.apple.com/xcode/system-requirements)
- [A38 — Apple native coding agents and MCP](https://developer.apple.com/videos/play/tech-talks/111428/)
- [T02 — XcodeBuildMCP repository / pinned README](https://github.com/getsentry/XcodeBuildMCP/blob/v2.7.0/README.md)
- [T03 — XcodeBuildMCP latest release endpoint](https://api.github.com/repos/getsentry/XcodeBuildMCP/releases/latest)
- [T04 — XcodeBuildMCP configuration](https://www.xcodebuildmcp.com/docs/configuration)
- [T05 — XcodeBuildMCP privacy and telemetry](https://www.xcodebuildmcp.com/docs/privacy)
- [T06 — XcodeBuildMCP client configurations](https://www.xcodebuildmcp.com/docs/clients)
- [T07 — XcodeBuildMCP workflow tool groups](https://www.xcodebuildmcp.com/docs/workflows)
- [T08 — XcodeBuildMCP CLI](https://www.xcodebuildmcp.com/docs/cli)
- [T09 — XcodeBuildMCP agent skills](https://www.xcodebuildmcp.com/docs/skills)
- [T10 — XcodeBuildMCP Xcode IDE bridge](https://www.xcodebuildmcp.com/docs/xcode-ide)

Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.
<!-- END GENERATED COVERAGE -->
