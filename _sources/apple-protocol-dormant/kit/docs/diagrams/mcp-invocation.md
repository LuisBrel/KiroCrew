# Mcp Invocation

```mermaid
sequenceDiagram
  participant A as Agent session
  participant G as Gateway
  participant P as Policy
  participant T as Tool
  A->>G: typed invocation
  G->>G: schema + session + trust
  G->>P: permission/resource/approval/rate
  P-->>G: resolved decision
  G->>G: canonicalize + sanitize
  G->>T: bounded call with timeout
  T-->>G: structured result
  G->>G: output bound + redact + audit
  G-->>A: safe result
```
