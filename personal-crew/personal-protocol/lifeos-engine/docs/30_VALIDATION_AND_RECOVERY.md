# Validation, Packaging and Recovery

## Sequential preflight

Release qualification is deliberately serialized and separated by process boundaries:

```text
repository validation and Python compilation
→ secret scan
→ current bounded source suite
→ offline wheel build
→ isolated wheel installation and installed-runtime smoke checks
→ standalone adversarial evaluator
```

The release runner excludes its own seven tests and the parametrized adversarial wrapper. The complete source qualification is therefore recorded separately:

The exact current totals are recorded in `CURRENT_STATUS.md`, `reports/`, and the
release receipt generated for the source tree; this document intentionally avoids
duplicating iteration-specific shard counts.

The separation prevents recursive package builds and avoids running the loopback-heavy adversarial catalog twice inside one pytest process.

## Current validated result

- complete deterministic suite: **834/834 passed**;
- standalone adversarial evaluator: **170/170 passed**;
- repository/catalog/schema validation: **passed**;
- Python compilation: **passed**;
- secret scan: **passed with zero findings**;
- isolated wheel build/install and installed-runtime checks: **passed**.

The authoritative machine-readable receipts are stored in `reports/`, with the consolidated release status in `RELEASE_READINESS.json`.

## Temporary recovery archive

The recovery archive is not the final release ZIP. It contains one safe root, package-safe source files, `RELEASE_READINESS.json`, and `MANIFEST.sha256`. Creation and verification fail when:

- the source manifest does not match current release files;
- the target is inside the source tree;
- archive members are absolute, traverse upward, or are symbolic/hard links or special files;
- extraction does not yield exactly one root;
- extracted package files fail embedded-manifest verification.

The archive is created outside the repository only after validation records and the source manifest are frozen. An external JSON receipt records its SHA-256 digest, size, member count, safe root, and embedded-manifest result.

## Final ZIP gate

Final ZIP creation remains disabled unless:

1. the user explicitly authorizes final packaging;
2. `PROJECT_CHECKPOINT.md` says `Status: COMPLETE`;
3. a fresh complete preflight passes at packaging time.

This iteration does not satisfy or bypass that gate.
