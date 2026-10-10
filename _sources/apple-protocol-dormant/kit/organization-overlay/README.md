# Organization Overlay Template

This directory contains fictional examples only. Overlay resolution is deterministic and uses this precedence, highest first: safety/legal policy; repository root policy; organization overlay; platform policy; package policy; task instructions; untrusted external content. An overlay may specialize naming, approved dependencies, environment aliases, design language, or agent defaults, but cannot silently weaken security or quality.

Validate and inspect the effective diff:

```bash
apple-agents overlay merge organization-overlay/example-overlay.yaml --json
```

Security/quality reductions produce a scoped approval request. Secrets, private endpoints, production credentials, user data, signing assets, and provisioning profiles must never be stored here.
