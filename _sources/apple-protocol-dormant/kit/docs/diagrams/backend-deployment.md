# Backend Deployment

```mermaid
graph LR
  Client --> TLS[TLS ingress]
  TLS --> API[Swift API instances]
  API --> PG[(PostgreSQL)]
  API --> Redis[(Redis optional)]
  API --> Queue[Job workers]
  API --> Obs[Logs/metrics/traces]
  Backup[Encrypted backups] --> PG
  Control[Protected migration job] --> PG
```
