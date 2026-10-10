# Add backend, accounts, synchronization or AI only deliberately


**Load:** `backend-api`, `auth-and-sync`, `optional-ai`, `apple-security-review`, `privacy-compliance` as triggered.

V1 deliberately has none of these services. “No backend required” is an architectural decision, not a missing implementation to fill silently. The optional backend directory contains contracts/specifications, not a deployed or production-audited service.

1. Require a product ADR stating customer value, new recurring costs, threat model, ownership, retention, regions and rollback. Owner approves spending and providers before any provisioning.
2. Implement authentication and server-side object-level authorization; do not trust client IDs. Test cross-tenant isolation, revoked sessions, replay, rate limits, input limits, abuse and idempotency. Keep secrets in a reviewed secret store, never app bundles or agent transcripts.
3. Define schema migrations, backup recovery objectives, observed restore tests, environments and least-privilege deployment credentials. App Store server notification delivery requires verified payloads, retries, deduplication and reconciliation; a webhook URL alone is not commerce correctness.
4. For sync, specify deterministic conflict resolution, deletion/tombstone propagation, retries, duplicates, offline edits and account changes. Test divergent copies and failures. Never silently replace the user's local data with an empty remote account.
5. For account creation, design in-app deletion and review login requirements. Map G073/G074/G075. Sign in with Apple is conditional on the actual login design and applicable exceptions; do not apply a blanket requirement incorrectly.
6. For third-party AI, disclose exactly what is sent and obtain applicable permission before personal-data transfer. Add evaluations, hallucination/provenance controls, cost caps and local failure behavior. Generated text must not silently become certified findings. Map G076 and provider/model-license sources after current research.
7. Update privacy policy, App Privacy, SDK inventory, permissions, purchase description and support processes. Activate subscriptions or social/children requirements only when relevant but do not forget them when features change.
8. Deploy only with scoped owner permission; smoke-test production safely with synthetic data and rollback plan. Infrastructure-as-code and CI examples are not proof of security or service availability.

**Stop:** unapproved cost, missing data-deletion path, untested tenant isolation, unknown model license or false offline/privacy claim. Sources A01/A09/A13/A27/A29/A35 plus provider-specific primary docs selected at implementation.
