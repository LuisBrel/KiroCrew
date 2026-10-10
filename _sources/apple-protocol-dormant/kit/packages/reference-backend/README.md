# Atlas reference backend

The executable starts a bounded local HTTP server on `127.0.0.1:8080` with health/readiness, development registration/login/refresh, account deletion, authenticated projects, tasks, search, opaque bearer sessions, request IDs, structured errors, payload limits, rate limiting, cursor pagination, object authorization, and idempotent project creation. The service core and route tests run without cloud credentials or external packages.

The production architecture remains contract-first and framework-replaceable. `Package.vapor.swift.example` pins stable Vapor 4.121.4 as the reviewed framework profile; the default package avoids registry access so it compiles in credential-free/offline environments. PostgreSQL 18.4 and optional Redis 8.4.5 local infrastructure are pinned in Compose. The portable in-memory adapter is not a production database substitute.

```bash
swift test
swift run reference-backend
curl http://127.0.0.1:8080/healthz
```
