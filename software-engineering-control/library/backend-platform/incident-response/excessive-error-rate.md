# Excessive Error Rate Runbook

## Detection signals

Five-minute server error rate exceeds the service objective or one endpoint spikes. Correlate structured error codes, request IDs, latency, saturation, dependency health, queue age, and recent deployment/migration events before changing state.

## Immediate safety actions

1. Assign an incident commander and scribe; timestamp decisions.
2. Freeze unrelated deploys and schema changes.
3. Protect data integrity and credential confidentiality before availability optimization.
4. Disable the narrowest affected feature flag or traffic path; do not erase evidence.

## Triage queries or commands

```text
GET /health
GET /ready
filter logs by request_id, stable error code, deployment version, and bounded time window
compare current OpenAPI/schema version with the last known good release
```

Use approved read-only tooling. Never paste tokens, personal data, or full payloads into tickets or chat.

## Containment

Reduce traffic, isolate the failing dependency or credential, pause consumers, revoke sessions, or switch to the documented degraded adapter as appropriate. Record scope, owner, expected effect, expiry, and rollback for every control.

## Recovery

Restore the last known compatible application/configuration, rotate affected credentials, replay only idempotent work, and reconcile durable state from authoritative records. Migrations require lock status, schema version, backup timestamp, and data-integrity checks.

## Validation

Confirm health and readiness, success/error/latency objectives, authentication/authorization, representative read and idempotent write paths, queue drain, compatibility, and absence of new data-integrity violations for the defined observation window.

## Communication template

> Incident `excessive-error-rate` — status: [investigating/contained/recovering/resolved]. User impact: [bounded description]. Data/security impact: [known/unknown/none]. Mitigation: [action]. Next decision point: [time/condition]. Owner: [role].

## Rollback criteria

Rollback or disable the change when the measurable health target is not restored, integrity cannot be proven, compatibility breaks, or containment increases security/privacy risk.

## Data-integrity checks

Verify constraints, row counts and checksums for affected ranges, idempotency records, session ownership, migration version, backup readability, and event/queue reconciliation. Do not treat a green health endpoint as integrity evidence.

## Post-incident actions

Publish a blameless timeline, root cause, contributing controls, user/data impact, durable fixes, tests/evals, runbook changes, owners, and due dates. Rotate temporary approvals and remove emergency access.
