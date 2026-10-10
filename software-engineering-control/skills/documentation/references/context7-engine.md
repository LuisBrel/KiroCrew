# Context7 MCP behind documentation

Context7 is an MCP server; one host registered it on 2026-07-31. Availability
is per host: probe for it before use and fall back to Rung 2 when it is absent.

Engine status:
- Server: `context7`
- Transport: stdio `npx -y @upstash/context7-mcp@<exact version>`. Register it
  only with an exact version recorded on the host: the unpinned package is
  fetched fresh on every launch. No version was verified from this checkout.
- Tools: `resolve-library-id` (libraryName + query → `/org/project` ID),
  `query-docs` (libraryId + single-concept query → docs + snippets)

## Adapter rung ladder

- **Rung 1 — Context7 MCP.** Resolve the library ID first
  (`resolve-library-id`), then query docs (`query-docs`). Max 3 calls per
  question; scope each query to ONE concept. Version pinning via
  `/org/project/version` when the user gives a version.
- **Rung 2 — Fetch official docs.** If Context7 lacks the library, fetch
  official docs pages directly; cite the exact page + retrieval date.
- **Rung 3 — Static/local.** Version-matched guidance from locally installed
  package docs/type files only.
- **Rung 4 — Manual.** Produce the numbered doc-retrieval script for the user.

## Failure modes

- **Context7 unavailable.** If the MCP is not in the session, do NOT retry 3x
  on a dead server — fall back to Rung 2 (official docs fetch).
- **3-call cap.** resolve/query each capped at 3; over-calling degrades
  results — pick the best ID, don't exhaust the budget.
- **Version mismatch.** If no version is requested, note the docs' version in
  every citation; never imply coverage for unstated versions.
