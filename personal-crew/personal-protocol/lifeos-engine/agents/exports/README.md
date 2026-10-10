# Governed agent exports

This directory contains bounded artifacts produced through approved Protocol
services. It is not a general agent workspace.

```text
agents/exports/
├── buzz/scholarly/   reviewed Buzz-compatible digests awaiting publication
└── research-papers/  explicitly approved paper PDFs with metadata and notes
```

Research agents cannot write here. They may only return bounded structured
records through the Protocol research gateway. Archive and publication writers
run as separate governed services after the required user approvals.
