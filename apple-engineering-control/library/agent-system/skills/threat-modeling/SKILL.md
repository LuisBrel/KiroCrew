---
name: threat-modeling
description: "Use when a feature adds new data, endpoints, permissions or trust boundaries: building a data-flow diagram, applying STRIDE per element, ranking abuse cases, and assigning mitigation and residual-risk owners."
---

> Detailed compatibility reference. Start with `apple-security-review`; this retained card is not separately auto-discovered.

# Threat modeling

## Purpose

Identify assets, actors, boundaries, entry points, abuse cases, assumptions, controls, residual risk, and verification ownership before release.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Define pass/fail evidence and environment prerequisites.
2. Run deterministic checks before broader or credentialed checks.
3. Apply this skill's central rule: Identify assets, actors, boundaries, entry points, abuse cases, assumptions, controls, residual risk, and verification ownership before release.
4. Preserve raw outcomes and classify skipped or unavailable checks precisely.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Draw a data-flow diagram with processes, data stores, external entities and every trust boundary; a flow that crosses a boundary without authentication or validation is a candidate threat.
- Apply STRIDE (spoofing, tampering, repudiation, information disclosure, denial of service, elevation of privilege) to each element and flow, and record which apply.
- List the assets with their sensitivity (credentials, personal data, payment data) and the actors who want them, including a malicious insider and a compromised device.
- Write concrete abuse cases, such as replaying a captured token or changing an ID to edit another user's record, and link each to a control or an accepted risk.
- Rank threats with one consistent scheme (for example likelihood times impact) and give every high-ranked threat a mitigation owner and a due date.
- State assumptions explicitly (TLS everywhere, keys in the Keychain or Secure Enclave) and add a test or check that would catch each assumption failing.
- Revisit the model when the design changes; a threat model older than the architecture it describes is a finding.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Threat modeling** is checked.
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
Responsible persona: `security-privacy-reviewer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
