# Expected Findings

- Identify the primary correctness or safety violation: The task omits expiration and completion handling.
- Explain the affected user or system outcome.
- Propose a bounded repair: Register expiration, cancel work, and end exactly once on every path.
- Name a regression test and evidence required before approval.
