# Packaging Flow

```mermaid
flowchart TD
  Repo[Validated source repository] --> Map[Package membership map]
  Map --> Stage[Clean staging roots]
  Stage --> Meta[Manifest/checksums/notices/limitations]
  Meta --> Zip[Deterministic component ZIP]
  Zip --> Extract[Safe clean extraction]
  Extract --> Validate[Package validators/checksums]
  Validate --> Complete[Complete delivery ZIP]
  Complete --> Final[Re-extract and validate]
```
