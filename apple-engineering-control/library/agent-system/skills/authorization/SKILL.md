---
name: authorization
description: "Use when adding or reviewing permission checks, roles, tenant isolation, object-level access, admin endpoints, or any API that acts on user-owned resources."
---

> Detailed compatibility reference. Start with `auth-and-sync`; this retained card is not separately auto-discovered.

# Authorization

## Purpose

Enforce object and action permission server-side at every entry point, deny by default, test tenant boundaries, and avoid client-supplied authority.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Begin from contract, authorization, and data integrity boundaries.
2. Implement bounded inputs, transactions, idempotency, timeouts, and observability as applicable.
3. Apply this skill's central rule: Enforce object and action permission server-side at every entry point, deny by default, test tenant boundaries, and avoid client-supplied authority.
4. Test success, denial, retry, duplication, and dependency failure behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Enforce authorization on the server for every route and object lookup, scoping queries by the authenticated principal and tenant (WHERE owner_id = caller) rather than by an ID the client supplies.
- Deny by default: a new endpoint without an explicit policy must return 403, and a test proves it.
- Test broken object level authorization (OWASP API1, IDOR) by requesting another user's and another tenant's object IDs; any 200 or leaked field is a failure.
- Test broken function level authorization (OWASP API5): a normal user calling admin or bulk endpoints, and HTTP method swaps such as GET to PUT or DELETE on the same path.
- Derive roles and tenant from verified token claims or a server-side session; ignore client fields such as isAdmin, role or tenantId in request bodies, and test mass assignment of them.
- Keep 403 and 404 behavior consistent so responses do not reveal object existence across tenants, and log denied decisions with principal, action, resource and trace ID.

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Authorization** is checked.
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
