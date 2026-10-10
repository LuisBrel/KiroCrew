# Expected Findings

- Identify the primary correctness or safety violation: A callback strongly captures its owning service.
- Explain the affected user or system outcome.
- Propose a bounded repair: Use an ownership-aware capture and cancel the callback during teardown.
- Name a regression test and evidence required before approval.
