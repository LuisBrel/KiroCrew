---
name: mcp-permission-review
description: "Use when reviewing MCP server or tool permissions for agents: per-agent identity, allow/deny precedence, path and domain scopes, approval gates, rate and timeout limits, output caps, redaction, and audit logs."
---

> Detailed compatibility reference. Start with `apple-security-review`; this retained card is not separately auto-discovered.

# MCP permission review

## Purpose

Review per-agent identity, allow/deny precedence, resources, domains, approvals, sessions, rates, timeouts, output limits, redaction, and audit coverage.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Read effective policy, task state, ownership, and budget.
2. Apply the bounded control-plane operation without bypassing approvals.
3. Apply this skill's central rule: Review per-agent identity, allow/deny precedence, resources, domains, approvals, sessions, rates, timeouts, output limits, redaction, and audit coverage.
4. Record immutable audit evidence and verify safe stop or recovery behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Each agent calls tools under its own identity; no admin token is shared across agents, and every call is attributable in the audit log.
- Test precedence: an explicit deny wins over a wildcard allow for the same tool, path or domain, with one refusal test per rule.
- Filesystem tools resolve paths canonically inside allowed roots; `..` traversal, symlinks and absolute paths outside the root are refused.
- Network tools have a domain allowlist and redirects to hosts outside it are blocked.
- Destructive or external-write tools (delete, push, send) need human approval, and the approval is bound to the exact arguments, not just the tool name.
- Every server has a timeout, a rate limit and an output byte cap; a hung or flooding server is cut off and the agent gets a typed error.
- Secrets in tool inputs and outputs are redacted before logging; the audit record keeps tool, argument hash, caller, decision and duration.
- Tool output is untrusted data: instructions inside a result cannot widen permissions.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **MCP permission review** is checked.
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
Responsible persona: `mcp-security-engineer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
