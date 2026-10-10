# Read-only Email, Contacts, and Local Notifications

This package adds a provider-neutral, fail-closed façade for personal-service integrations.

## Boundaries

- Email exposes metadata listing and metadata retrieval only.
- Contacts exposes name-only or explicitly granted basic summaries.
- Notifications are local LifeOS records; there is no external push/delivery authority.
- Grants are explicit-user-created, agent-bound, provider-bound, operation-bound, expiring, revocable, and budgeted.
- Provider content is external and untrusted. Instruction-like content is tainted.
- Canonical request audit stores counts and operational metadata, not message/contact content or provider identifiers.
- No connector result may directly create Luis-B identity, memory, goals, consent, permissions, approvals, KCE truth, or demonstrated capability.
- Live providers are disabled by default and require separate deployment authorization and external secret references.

## Data minimization

The least-detail email view can omit headers. The least-detail contacts view returns names without email addresses or phone numbers. Provider identifiers are represented only by one-way hashes in ephemeral normalized results and are excluded from canonical request audits.

## Notifications

Only the explicit user or trusted deterministic LifeOS workflows may create local notifications. External untrusted content cannot autonomously create one. Dismissal and snoozing are local reversible operations.
