# State diagram

```mermaid
stateDiagram-v2
  [*] --> Loading
  Loading --> Populated
  Loading --> Empty
  Loading --> Error
  Populated --> Offline
```
