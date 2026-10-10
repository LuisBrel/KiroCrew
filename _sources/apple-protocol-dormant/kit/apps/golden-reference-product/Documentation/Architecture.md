# Atlas Architecture

```mermaid
graph TD
  App[Platform app targets] --> UI[AppleProductUI]
  App --> Feature[Atlas feature state]
  Feature --> Core[AppleProductCore]
  Core --> API[Reference backend / OpenAPI]
  Core --> Queue[Offline mutation actor]
  Core --> Secure[Keychain token adapter]
  Widget[Widget + App Intents] --> Shared[App Group snapshot]
```

## Boundary model

Views send typed intents to a `@MainActor` application model. The model invokes protocol-based repositories. The repository maps domain values to transport DTOs, applies idempotency keys to writes, and queues retryable mutations. Persistence and transport types do not leak into views. Conflict responses include both versions and require an explicit local, server, or field-level resolution.

## Authentication sequence

```mermaid
sequenceDiagram
  participant U as User
  participant A as Atlas
  participant K as Keychain
  participant B as Backend
  U->>A: Submit credentials
  A->>B: POST /v1/auth/login
  B-->>A: Access + refresh token
  A->>K: Store refresh token
  A-->>U: Authenticated workspace
```

## Offline synchronization

```mermaid
sequenceDiagram
  participant V as View
  participant M as App model
  participant Q as Offline queue
  participant B as Backend
  V->>M: Mutate task
  M->>M: Apply optimistic state
  M->>Q: Enqueue idempotent operation
  Q->>B: Replay when reachable
  alt Accepted
    B-->>Q: Canonical entity/version
    Q->>Q: Remove operation
  else Version conflict
    B-->>Q: Local/server versions
    Q->>M: Require explicit resolution
  end
```

## Upload sequence

```mermaid
sequenceDiagram
  participant V as View
  participant U as Upload service
  participant B as Backend
  V->>U: Start validated file
  U->>B: Stream chunks + idempotency key
  B-->>U: Progress/receipt
  U-->>V: Async progress
  V-->>U: Cancel
  U-->>B: Cancel request
```
