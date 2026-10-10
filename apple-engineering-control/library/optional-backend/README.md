# Optional backend — OFF for V1
This is a future implementation contract, **not running server code**. No hosting/database/account has been created. No credentials, service keys, auth provider, production RLS policy or cloud bucket are supplied.

Choose a provider/region/budget after real team-sync demand and owner approval. `openapi.yaml` specifies a minimal proposed contract. `schema.sql` defines tables and enables forced row-level security but supplies NO authorization policies: it is deliberately deny-by-default for non-bypass roles. A functioning service must add independently reviewed auth/provider-specific policies, scoped roles, token validation and tests. Owners/superusers/BYPASSRLS credentials must never serve client requests.

Never expose the database directly to unauthenticated clients, use a service role as all users, or substitute a client-provided tenant ID for checked membership. A gateway must verify JWT signature/issuer/audience/expiry and enforce object authorization. All request paths—including photo URL issuance—need isolation tests.

Implementation checklist: owner ADR; identity/session/deletion flow; private media storage; version conflict and idempotency; request/asset limits; tenant access revocation; audit-safe logs; backup restore drill; retention/deletion; budget alerts; operations ownership; privacy policy/labels/consent. See `docs/engineering/05_BACKEND_AND_SYNC.md`.

SQL has not been executed against PostgreSQL here. OpenAPI syntax is validated as YAML, not proven interoperable with a running server. Do not turn this folder into a deployed service by blindly applying the sample.
