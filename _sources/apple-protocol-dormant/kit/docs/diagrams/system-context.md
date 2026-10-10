# System Context

```mermaid
graph TD
  Product[Product team] --> CP[Apple Agent Control Plane]
  CP --> Git[Git repository/worktrees]
  CP --> Agents[Bounded agent providers]
  CP --> Review[Independent reviewers]
  CP --> MCP[Secure MCP Gateway]
  CP --> Dash[Local dashboard]
  Agents --> Apple[Apple product + packages]
  Agents --> Backend[Reference backend]
  Curator[Knowledge curator] --> Sources[Official sources]
  Curator --> Proposal[Reviewed update proposals]
  Eval[Evaluation lab] --> Agents
```
