# Known limitations

- The default executable uses a bounded in-memory store and minimal sequential HTTP/1.1 adapter for deterministic local development. The optional Vapor/PostgreSQL adapter profile was not downloaded or exercised in the offline build environment.
- Docker integration requires Docker and was not available in the build environment.
- Development bearer tokens are opaque in-memory values. Production deployment requires the reviewed session persistence, key rotation, TLS termination, and secret-management profile.
- Attachment and comment operations are present in the OpenAPI contract and architecture boundary; the portable route adapter focuses on auth, projects, tasks, and search. Production adapters must implement and contract-test the remaining operations before deployment.
