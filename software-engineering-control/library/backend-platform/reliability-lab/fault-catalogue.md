# Fault Catalogue

Inject database/Redis failure, partial outage, duplicate requests, delayed jobs, expired tokens, clock skew, rate limits, timeout, interrupted upload, failed migration, rollback failure, notification failure, and schema mismatch.

## Operating contract

- Define a measurable success condition and a bounded failure condition.
- Preserve request identifiers across service boundaries without accepting caller-supplied log control characters.
- Retry only operations proven safe or protected by a server-side idempotency key.
- Validate authentication first, then resource authorization, then mutation preconditions.
- Apply size, rate, time, and concurrency limits before expensive work.
- Keep migrations reversible or pair an irreversible transformation with a tested backup-and-restore procedure.
- Never expose tokens, password material, attachment bytes, or personal data in logs or metrics labels.

## Verification

Run unit and contract tests, then the applicable deterministic fault profile. For database changes, test clean install, forward migration, interrupted migration, rollback/restore, and old/new client compatibility. Retain exact commands and reports.
