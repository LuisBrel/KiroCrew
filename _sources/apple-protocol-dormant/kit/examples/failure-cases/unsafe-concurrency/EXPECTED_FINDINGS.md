# Expected Findings

- Identify the primary correctness or safety violation: Mutable shared state crosses tasks without isolation.
- Explain the affected user or system outcome.
- Propose a bounded repair: Isolate mutable state in an actor and expose Sendable values.
- Name a regression test and evidence required before approval.
