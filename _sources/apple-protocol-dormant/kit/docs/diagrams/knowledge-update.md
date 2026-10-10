# Knowledge Update

```mermaid
flowchart TD
  Registry[Official source registry] --> Fetch[Allowlisted bounded fetch]
  Fetch --> Meta[Metadata/hash/provenance]
  Meta --> Diff[Semantic change record]
  Diff --> Proposal[Proposal directory/patch]
  Proposal --> Review[Knowledge curator + owner]
  Review --> Tests[Docs/skills/evals revalidation]
  Tests --> Merge[Human-controlled merge]
```
