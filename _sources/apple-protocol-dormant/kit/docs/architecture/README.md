# Architecture Overview

The system is local-first and policy-first. A typed Python control plane stores authoritative run state in transactional SQLite, schedules only dependency-ready and ownership-safe tasks, invokes bounded providers, and requires independent review. A local API/dashboard exposes observable state; a strict TypeScript MCP gateway mediates tools. Generators, source maintenance, evaluations, device quality, Swift packages, Atlas, and the backend are separately executable subsystems connected by schemas and manifests.

See `docs/diagrams/` and `docs/adr/` for enforceable decisions and flows.
