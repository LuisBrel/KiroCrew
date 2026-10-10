# Control Plane Sequence

```mermaid
sequenceDiagram
  participant U as User
  participant C as CLI
  participant E as Engine
  participant D as SQLite
  participant P as Provider
  U->>C: plan FEATURE.md
  C->>E: validated product input
  E->>P: propose structured task graph
  P-->>E: candidate graph
  E->>E: schema, DAG, ownership, policy checks
  E->>D: transaction + audit event
  E-->>C: Markdown + JSON/YAML plan
```
