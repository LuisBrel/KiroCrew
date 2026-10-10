# Containers

```mermaid
graph LR
  CLI[Python CLI] --> DB[(SQLite)]
  API[FastAPI local API] --> DB
  Dashboard[TypeScript dashboard] --> API
  Engine[Orchestration engine] --> Providers[Provider adapters]
  Engine --> Git[Git/worktree adapter]
  Gateway[MCP gateway] --> Policy[Policy + approvals]
  Gateway --> Tools[Bounded tools]
  Generator[Project generator] --> Repo[Generated project]
  Device[Device lab] --> Xcode[Xcode destinations when available]
```
