# Safe customization order

1. **Identity:** change `system.organization_name`, repository slug, and Apple
   bundle prefix. These values affect generated docs, bundle identifiers,
   package metadata, and example configuration; they do not grant credentials.
2. **Product:** change `apple.product_name` and platform policy. Regenerate a
   sample project and review entitlements before touching signing settings.
3. **Budgets and concurrency:** reduce limits first, validate a mock run, then
   raise them deliberately. Maximum iterations and retries are external safety
   stops, not performance tuning hints.
4. **Security:** keep deny defaults. Any weakening must be reviewed through the
   overlay effective-policy diff and a scoped approval.
5. **Backend:** local mock mode stays credential-free. Add real connection
   strings only through an external secret store; never commit `.env` values.
6. **Quality:** a disabled gate requires an expiring waiver and compensating
   evidence. Do not set compiler-warning tolerance above zero for release jobs.

## Field effects

- `system.*`: package manifests, generated headers, release reports.
- `apple.*`: project generator, Atlas project configuration, Apple guidance.
- `backend.*`: compose profiles, OpenAPI and migration documentation.
- `agents.*`: run policy, scheduler, budgets, checkpoint cadence.
- `security.*`: MCP policy, approval requirements, API defaults, scanners.
- `quality.*`: product-readiness and release-check aggregation.

Run `python scripts/validate_repository.py` after every change.
