# Venture/Research milestone record — 2026-09-20

First end-to-end venture research run executed against the installed KiroCrew
system. Status: executed within a bounded scope; the installation-level items
below remain owner-gated. No new app, dashboard, scheduler, global tool grant or
credential change was made.

## What ran (native identities retained)

- Coordinator -> research specialist -> separate reviewer, as one native KiroCrew
  workflow run `wf_000004`:
  - coordinator = `chief-of-staff` (session `wf-pool:wf_000004:0`);
  - research specialist = `research-opportunity-lead` (session `wf-pool:wf_000004:1`);
  - separate reviewer = `chief-of-staff`, a separate call/session that did not
    author the draft.
  - Result: coordination brief, a 547-word draft with 17 sources, and a reviewer
    verdict `needs-revision` with 14 concrete corrections; zero agent errors.
- Model route: the workspace default route; the account-default route refused with
  a monthly usage limit during the first probe (`wf_000001`), so the working route
  is pinned per step.
- Dispatch checks: `wf_000002`/`wf_000003` (identity), `wf_000006`/`wf_000007`
  (role-spec resolution), `wf_000005` (cancelled after demonstrating the
  tool-surface gap), `wf_000008` (cancelled; the reviewer attempted filesystem
  verification), `wf_000009`/`wf_000010`/`wf_000011` (re-reviews; final verdict
  `ready-for-owner-review`).
- Subagent probes: `79f84c66` (spawn path works), `5861830f` (reported the session
  tool surface: base tools only).

## Native output (Artifact)

- Artifact `venture-research-retrieval-spaced-practice` (kind markdown):
  - v1 = specialist draft (byte-identical to the specialist's own saved file);
  - v2 = reviewer corrections applied;
  - v3 = bibliography verified against Crossref (journals, volumes, pages, DOIs);
  - v4 = final fixes (attribution, trade-off restatement, DOI correction);
  - v5 = single remaining blocker fixed; reviewer verdict `ready-for-owner-review`
    (`wf_000011`).
- Word-count convention recorded in the artifact cover note; each version was read
  back content-identical (one trailing newline normalized by the store).

## Knowledge publication — reported separately

- `knowledge.auto_add_documents` is **false** in the running configuration: the
  native ingestion route refuses agent adds (`auto_add_documents_disabled`).
  Nothing was stored, and no duplicate exists (artifact auto-ingest is also off).
- Owner action (minimum scope): enable that Knowledge setting, or upload the
  reviewed summary through the dashboard Knowledge panel.
- Agent-level tool access: not available in this installation — sessions expose
  only the base toolset (evidence: session-MCP dispatch lines, broker claims
  reporting zero connections, and a subagent's own tool report). With no stored
  document, native service retrieval has nothing to retrieve; reported as
  blocked, not as passed.

## Role context — verified

- Role names and sessions dispatch correctly. With the role spec present in the
  session workspace and the run carrying that workspace as its working directory,
  the dispatch resolves the spec (the "no spec" line disappears from the session
  log). Without a carrying directory, resolution finds nothing and the session
  loads the control plane only.
- Role system instructions are not injected into workflow agent steps of global
  runs (raw step prompts by design); tool delivery to workflow sessions is the
  installation gap above. No credentials or private memory were exported; retained
  evidence is dispatch metadata only.

## Installed packages vs source

- Installed: `venture-control` v0.1.0, `venture-research` v0.1.0, `venture-finance`
  v0.1.0 (disabled; declare zero agents).
- Source (this repository): control v0.6.0 (47 declared agents), research v0.5.0
  (1), finance v0.5.0 (1).
- The outdated installed packages were **not** enabled, and no duplicate role
  registrations were created. Updating through the supported update endpoint and
  enabling are owner-approved lifecycle steps; they remain pending.

## Not done / unchanged

No app enablement, no global setting changes, no credential changes, no new
scheduler or daemon, no archive restoration, no unrelated cleanup. Tests:
`verify-venture-suite.sh` (source-package check), run for this change.
