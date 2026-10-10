# Golden App Data Flow

```mermaid
flowchart LR
  Input[User intent] --> Main[MainActor state]
  Main --> Repo[Repository protocol]
  Repo --> Optimistic[Optimistic domain update]
  Repo --> Queue[Durable mutation queue]
  Queue --> API[Idempotent API]
  API --> Canonical[Canonical version]
  Canonical --> Main
  API --> Conflict[Conflict model]
  Conflict --> Resolve[Explicit resolution]
```
