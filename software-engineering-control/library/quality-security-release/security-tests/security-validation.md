# Security Validation

Exercise traversal, symlink escape, command injection, SSRF, schema abuse, tool spoofing, untrusted metadata, secret/log leakage, replay, expiry, rates, timeouts, output bounds, and cross-agent access.

## Required evidence

- Scope, environment, toolchain, configuration, fixture version, command, exit status, and artifact location.
- Traceability to acceptance criteria and policy controls.
- Exact failures and skipped/not-run reasons; no inferred pass.
- Independent reviewer identity for critical findings.
- Owner, remediation, deadline, and re-test evidence for unresolved risk.

## Stop conditions

Stop and escalate on a credible secret exposure, unauthorized external write, destructive action without approval, integrity uncertainty, repeated failure beyond policy, budget exhaustion, or inability to preserve evidence.
