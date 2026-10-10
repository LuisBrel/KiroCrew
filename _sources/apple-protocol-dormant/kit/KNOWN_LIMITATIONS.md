# Current boundaries and limitations

Current integrated verification is recorded in the integration receipts under `../provenance/`. The repair-only receipt remains historical.
The older Linux-only receipts describe the original v1.0.0 build, not this repair.

- The Python control plane is simulation-only. Direct live provider execution is
  disabled. Coding-client configuration parsing/execution has not been validated
  by launching a live model during this repair.
- Fixture evaluations validate the evaluator plumbing, not agent competence.
- Native reference checks are unsigned local builds and simulator tests, not
  physical-device accessibility, energy, production service or distribution proof.
- The reference intent validates input without persisting a task. Widget counts
  are labeled reference fixtures, not synchronized application data.
- The local journal is append-oriented, not immutable against its filesystem owner.
  Portable path checks are not a hostile-process OS sandbox.
- PostgreSQL/Redis Docker integration, signing, notarization, TestFlight, App Store
  submission and external company-layer activation were not performed.
- Official-source review dates are not renewed by hashing offline fixtures.
  Overdue critical sources block source-dependent adoption/release decisions.
- The development JSON-RPC harness is not advertised as a complete MCP server;
  the optional official SDK transport needs separate installation and verification.
- App kit v2.2 source is integrated; live-model activation and customer-app release remain separate gates.
