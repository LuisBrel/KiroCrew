# Approval Sequence

```mermaid
sequenceDiagram
  participant A as Agent
  participant E as Engine
  participant H as Human approver
  participant T as Tool
  A->>E: request sensitive action + scope
  E->>E: policy requires approval
  E->>H: single-use, expiring request
  H-->>E: approve/reject with identity
  E->>E: validate scope + expiry + unused
  E->>T: invoke bounded action
  E->>E: consume approval + audit result
```
