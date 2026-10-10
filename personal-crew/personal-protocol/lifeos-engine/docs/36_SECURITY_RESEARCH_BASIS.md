# Security Research Basis for Agent and Research Boundaries

## Scope

This record explains the external security guidance used to refine the LifeOS
research-ingress, model-output, tool, and agent-governance boundaries during the
0.6.0.dev1 iteration. It is a design rationale, not a substitute for deployment
review or a guarantee that future vulnerabilities cannot exist.

## Primary guidance reviewed

### OWASP SSRF Prevention Cheat Sheet

Source: <https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html>

Relevant design consequences:

- destinations use a strict allow-list rather than arbitrary user URLs;
- IP literals and special/local DNS suffixes are rejected;
- every resolved address must satisfy a public/global policy;
- the validated numeric destination is pinned for the connection so a second
  resolver cannot silently select a different address;
- redirects are disabled rather than recursively revalidated;
- the transport has no ambient proxy, cookie, or authentication behavior.

### OWASP Prompt Injection Prevention Cheat Sheet

Source: <https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html>

Relevant design consequences:

- external research and model text is labelled untrusted/tainted;
- instruction-like external text cannot grant permissions or invoke tools;
- model output is required to satisfy a narrow structured contract;
- research cannot directly become Luis-B evidence, identity, consent, or KCE
  publication;
- consequential actions remain behind deterministic policy and explicit user
  approval.

### Model Context Protocol — Security Best Practices

Source: <https://modelcontextprotocol.io/specification/latest/basic/security_best_practices>

Relevant design consequences:

- provider activation and user/agent grants are separate controls;
- scopes are bound to a grantee, provider, domain and budget;
- grants can expire or be revoked;
- unavailable capabilities fail closed rather than being simulated;
- browser commands cannot invoke arbitrary tools or connectors.

### Model Context Protocol — Tools

Source: <https://modelcontextprotocol.io/specification/latest/server/tools>

Relevant design consequences:

- tool inputs and outputs have explicit schemas and metadata;
- tool descriptions do not themselves confer authorization;
- tool results are treated as data and retain provenance;
- agent action ceilings and the LifeOS dispatcher remain authoritative.

### Python `ssl` documentation

Source: <https://docs.python.org/3/library/ssl.html>

Relevant design consequences:

- the HTTPS backend uses the platform trust store through a default client
  context;
- certificate verification and hostname checking remain enabled;
- SNI and hostname validation use the canonical original hostname even though
  the socket connects to a prevalidated numeric address;
- TLS 1.2 is the configured minimum on runtimes that expose `TLSVersion`.

### OWASP AI Agent Security Cheat Sheet and Agentic Top 10

Sources:

- <https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html>
- <https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/>

Relevant design consequences:

- Luis-B memory mutation is separated from ordinary specialist reasoning;
- external text cannot widen authority;
- secrets are deployment-owned and not selected by agents;
- action proposals, approvals, and execution are distinct states;
- A6 high-impact final decisions are never autonomous;
- audit records omit raw sensitive prompts while preserving bounded evidence of
  what policy path ran.

## LifeOS control mapping

| Threat | LifeOS controls |
|---|---|
| SSRF / DNS rebinding | HTTPS-only canonical URLs; domain grants; all-answer public-IP validation; address pinning; no redirect; bounded parser |
| Indirect prompt injection | taint; source provenance; instruction-like-content flags; no authority from content; strict structured outputs |
| Tool misuse / excessive agency | dispatcher grants; action ceilings; explicit command allow-list; staged A4/A5; A6 denial |
| Memory poisoning | evidence lineage; epistemic types; confirmation; contradiction handling; transitive deletion |
| Credential exposure | deployment-owned environment references; redacted audit; no URL credentials; no browser connector route |
| Data over-retention | temporary/ephemeral modes; sealed exclusion; raw research non-persistence; memory-only cache |
| Provider failure or drift | disabled defaults; budgets; retries; circuit breaker; explicit fallback; contract validation |

## Validation evidence

The corresponding deterministic and adversarial cases are in:

- `tests/test_https_research_backend.py`;
- `tests/test_research_gateway.py`;
- `tests/test_research_gateway_hardening.py`;
- `tests/test_research_search.py`;
- `tests/test_model_provider_runtime.py`;
- `tests/test_adversarial_cases.py`;
- `runtime/evaluation.py`.

The validated boundary remains intentionally narrower than a general browser:
no JavaScript, forms, cookies, authentication, redirects, remote-file
execution, or live search provider is enabled.
