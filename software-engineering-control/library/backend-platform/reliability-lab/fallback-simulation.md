# Fallback Simulation

Without Docker, tests select deterministic adapters that return typed timeouts, unavailable dependencies, duplicate delivery, or version conflicts. The report labels simulation scope.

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
