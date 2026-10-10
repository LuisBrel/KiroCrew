# MCP gateway threat model

## Assets and boundaries

The gateway protects workspace files, control-plane state, local session credentials, approvals, and tool output. Agent prompts, tickets, code comments, web pages, emails, generated files, and tool descriptions remain untrusted data unless a repository policy explicitly elevates a narrow action.

## Abuse cases and controls

| Abuse | Primary controls | Failure behavior |
|---|---|---|
| Path or symlink escape | canonicalization, realpath containment, owned-path checks | deny and audit |
| Tool-name spoofing | trusted registry, exact name uniqueness | reject registration |
| Command injection | no shell tool; argument-array adapters only | unavailable by design |
| SSRF | HTTPS/domain allowlist/private-address block | deny and audit |
| Approval replay | scoped, expiring, single-use records | deny and audit |
| Session theft | random token, hash-only storage, expiry/revocation | reject session |
| Secret/log leakage | structured redaction, newline normalization, output cap | redact or fail |
| Cross-agent access | per-agent policy and owned paths | deny and audit |
| Resource exhaustion | rate, timeout, byte and list limits | cancel/fail |

Residual risk includes host compromise and malicious code in an already-authorized test executable. Keep execution adapters isolated and approval-gated.
