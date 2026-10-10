# Personal Services Primary Integration and Release Scope

## Purpose

This package binds read-only email metadata, read-only contacts and local notifications to the primary LifeOS runtime without giving external content identity, memory, action or connector authority. It also replaces an obsolete raw-skill-count release gate with a capability-based release-scope audit.

## Governed runtime path

```text
explicit user grant
    ↓
real caller-agent identity
    ↓
provider/account/operation/detail/budget checks
    ↓
read-only provider or deterministic fixture
    ↓
tainted ephemeral result
    ↓
redacted non-content audit
```

Grant creation distinguishes the calling agent from the agent receiving the grant. The Permission Controller administers grants; a specialist cannot impersonate another agent.

## Browser boundary

The Control Center exposes provider status, grants, redacted activity and local notification controls. It does not expose email/contact content-query routes, mutations, arbitrary provider URLs or connector execution. Command-mode protections remain encrypted-state, same-origin, CSRF, short-lived reauthentication, one-time confirmation, idempotency and audit receipts.

## Live activation

Live Gmail metadata and Google People read-only transports are disabled in source. Activation requires authenticated encrypted state, an explicit deployment networking switch, exact reviewed scopes and an externally resolved credential reference. Credentials and provider content are not written to canonical state.

## Release scope

Every registered skill has one disposition: implemented, merged alias, post-1.0 optional or retired. Aliases and safe deferrals do not become artificial production blockers; unavailable operations remain fail-closed. External human review and the real-user encrypted pilot remain separate release gates.
