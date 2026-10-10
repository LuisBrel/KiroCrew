# Contributing

Use a focused branch, add or update tests with behavioral changes, and attach
exact command outcomes to the pull request. New dependencies require a written
need, license and maintenance review, source pin, and approval. Changes to
security defaults, state transitions, schemas, package membership, or release
gates require an ADR or an update to an existing ADR.

Before review:

```bash
make lint
make typecheck
make test
make node-test
make swift-test
make validate
```

Platform-dependent checks may be marked not run only when the report identifies
the missing tool or credential. Do not weaken a gate merely to make CI green.
