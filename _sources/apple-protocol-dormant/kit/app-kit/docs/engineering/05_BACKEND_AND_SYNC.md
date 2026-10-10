# Backend and sync decision
## V1: no hosted application backend
A backend is not required merely because the product is commercial. Local SwiftData/file assets, StoreKit and user-directed exports fulfill the proposed core. There is no app account or customer-data API endpoint in V1. This avoids server operations, account deletion workflows, multi-tenant isolation risks and model-inference bills until there is a demonstrated need. It does not eliminate security work, support, policy or backup requirements.

## Choose one V2 path using an ADR
**Private Apple sync:** evaluate CloudKit for a user's own devices (A29). Test account unavailable, quotas, production schema promotion, change propagation, deletion/conflict handling and exported backups. Do not promise instantaneous perfect sync or free unlimited capacity.

**Team service:** if employers need shared projects/roles, implement a separately approved backend. The provided OpenAPI and PostgreSQL migration are design/reference scaffolds, not a deployed product. Owner chooses provider, EU/other region, data-processing terms, cost cap, retention and credentials. A Mac Studio under the owner's desk is not assumed to be reliable hosting.

## Backend responsibilities
Validate auth issuer/audience/signature/expiry against trusted keys server-side; decoding a JWT is not authentication. Enforce tenant membership on every record and object. Role-based permissions belong server-side. Use unguessable resource IDs but never confuse IDs with authorization. Separate end-user role, service role and administrative access; never ship service credentials in the app.

Create short-lived, owner-scoped upload URLs after MIME/size validation; scan/normalize uploads as appropriate; use private object storage. Apply per-user/tenant rate and storage limits. Logs contain request IDs and safe error categories, not customer names, addresses, report text, tokens or photos. Authentication, retry and deletion errors must be actionable.

## Sync contract
Use cursor-based change feeds and explicit versions. Mutating requests include an idempotency key and expected version; a stale client receives a conflict, not a silent overwrite. Retain bounded tombstones so offline clients learn deletions. Prefer conflict copies plus user review over attempting to merge photo arrays invisibly. Stable client-generated UUIDs enable offline creation, but server authority controls access and quotas.

## Operations and economics
Set monthly budget alerts and hard controls, backups with recovery drills, key rotation, incident response, database migration/rollback policy and monitoring. Measure per-active-user storage/egress/support before promising included cloud storage. A website for privacy/support does not need access to users' report data.

## Feature activation gate
A backend cannot be enabled by changing one flag in a release. It requires a signed owner decision, implemented deletion/export, account/login review, updated privacy labels/policy/consent, SDK audit, data-transfer assessment, security tests and ongoing funding. See `.agents/skills/backend-api/SKILL.md` and `.agents/skills/auth-and-sync/SKILL.md`.
