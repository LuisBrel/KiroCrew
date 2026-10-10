# Security, privacy and scientific integrity

## Trust model

This app is for one trusted operator. KiroCrew Python hooks run inside the gateway with its filesystem, network and memory privileges. App permissions govern host SDK access, not arbitrary Python imports. Co-resident JavaScript in the dashboard is not isolated by the App SDK. Trust the reviewed release before enabling it; do not call it sandboxed merely because it has a manifest.

The declared native agents have empty MCP tool lists, but the observed Claude ACP member backend still exposes built-in shell/file tools. An installed `rs-mentor` greeting actually accessed the controller SQLite outside the requested project. The source mentor prompt and root-folder working-directory correction discourage this behavior and remove automatic all-project routing, but neither is an access-control boundary. Until Core enforces per-agent built-in-tool denial and a negative live test confirms it, keep native mentor chat to public/synthetic guidance; use the controller UI for private project records and approvals. Do not hand-edit the native folder store to simulate this source correction.

Shipped rs-* agents have no tool/auto-approve grants, no ambient MCP imports and a defensive deny rule. The controller supplies specific bounded context and retains approval authority. These templates cannot guarantee that a different host backend, inherited context, altered profile or malicious installed plugin is harmless. Verify parser compatibility, inventory and authorization on the actual host.

## Authentication and execution

Standalone HTTP binds to 127.0.0.1, requires a private bearer token on API routes, checks Host/Origin and requires a write marker. The token is shown only in the private launch URL; do not share logs containing it. Do not expose the service publicly or treat it as multi-tenant. Hosted mode relies on authenticated owner identity, not a user-supplied actor field. Delegated credentials remain in memory, not project records.

Gateway requests use an explicit loopback origin with no redirect/proxy credential forwarding. Model absence and bad responses produce failure, not default-agent fallback. Exact approved plans bind source/specification. Start AND resume apply the same transactional unresolved-work checks. An unknown launch is not automatically retried. Human resolution is an attestation after inspecting remote work, not a fabricated stop signal.

Fixed sampling/Iris workers execute reviewed code in isolated Python processes with bounded input/output. They are not an arbitrary-code sandbox. Custom code is admitted only to the explicit Docker adapter with a reviewed image, resource limits, no host mounts/network and positive cleanup checks; Docker was not available for live testing here. Container privilege/isolation also depends on the host daemon. No unconstrained local-shell fallback exists.

## Untrusted documents

Only authorized local text, Markdown and PDF text are accepted. The user records rights and provenance; the app cannot determine legal permission from a label. Parsing has input/page/text/time limits and a separate subprocess; Linux resource ceilings provide additional bounds. A subprocess is NOT full containment of a compromised parser. For hostile PDFs use an independently reviewed parser sandbox; the bundled path should be used only with trusted-origin documents. Image-only, encrypted and invalid PDFs refuse. No OCR or embedded link execution occurs.

Every extracted page is untrusted data, never an instruction. Exact quote offsets establish where text came from, not whether it is true. Model-generated plans can select only existing approved action IDs. Web/source text cannot authorize policy edits, tool installation or external actions. Human support and screening records bind inputs and scope so later changes make them stale.

## Learning and improvement authority

Agents cannot submit a human attempt or advance a checkpoint. Structural checks are not reasoning grades. Help is recorded when requested; saved drafts are keyed to project/module/document context. External help and reviewer identity are self-declared, not proctored. The skill portfolio does not claim global intelligence or certification.

The improver cannot modify application code, policies or evaluators. Only the evidence-triage prompt can change. Prospective challenge cases remain outside prompt-proposal evidence and expected answers are omitted from model evaluation tasks. Public cases alone cannot authorize promotion. One candidate consumes the independent suite; fresh cases are required for another candidate. This reduces reuse, but an operator/model-provider may still have seen the material; “independent” is a documented assertion requiring scrutiny. Human semantic review controls trial-use credit. No valid-JSON answer is counted as scientifically correct merely because it parses.

## Storage, backups and erasure

SQLite and the workspace are plaintext. POSIX owner permissions are applied; Windows ACLs need target verification. Use appropriate full-disk protection. AES-256GCM backup encryption uses cryptography with a random salt/nonce and fixed Scrypt settings, authenticates headers and contents, and refuses wrong/tampered input without plaintext fallback. Passphrases are prompted and not stored. The format is bounded to128 MiB plaintext ZIP; temporary plaintext files and the original database still need protection. This is not a claim of independent cryptographic audit.

Backup requires a stopped controller, refuses symlinks and reads the source schema without migration. Workspace copies are not a machine-wide snapshot; stop external editors. Restore requires a new directory, validates the archive and clears execution/prompt/current-gate authority while preserving history. Application source upgrades and backup restore are different procedures; keep a genuine pre-upgrade backup for rollback.

Per-project erasure removes local records, versions, events, associated response receipts and workspace through an explicit preview-confirm flow. It is not secure deletion from SSD snapshots, provider logs, exported ZIPs, backups, linked external datasets or native KiroCrew sessions. Unknown legacy receipts block erasure until explicitly retired. Retired keys remain non-replayable. Archiving and retention preview never delete by themselves.

## Known verification limits

Managed Chromium prevented normal localhost navigation; bridge tests do not establish production CSP, token storage or native React/import-map behavior. A separate installed KiroCrew 0.4.0 smoke check exercised a synthetic project, structural feedback and Sessions link; its first native `auto` mentor workflow failed without an agent result. This source suite does not establish a successful model call, document ingestion, cancellation or scientific-quality review. Docker and Quarto were not exercised. Model-quality tests use fixtures; educational effectiveness and specialist scientific validity remain unmeasured. Dependency pins record tested versions, not latest security status. Reassess advisories and licenses before deployment. Checksums detect altered contents, not publisher authenticity.

Report suspected security issues privately with a minimal sanitized reproduction. Do not include credentials, private documents, full database backups or learner records in a public issue.
