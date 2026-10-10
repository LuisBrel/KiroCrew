# Known limitations and unfinished acceptance — 0.5.1 source candidate

This is a bounded, single-operator research application. A GUI release does not close the broader product/assurance gaps previously documented.

## Deployment and assurance still pending

The original 0.4.0 source build lacked host acceptance. A later native check opened installed 0.4.0, saved a synthetic attempt, ran its structural check and retained a Sessions link across reload. Authentication/middleware behavior was exercised only for those bounded actions. On 2026-09-24, the supported same-source Sync installed and enabled 0.4.1; its UI rendered after a normal reload, and the synthetic attempt and native mentor link persisted. The installed manifest and UI module hashes matched the reviewed source. Full ChatPanel behavior, declared-role model dispatch and live cancellation remain unaccepted. The pinned source review and test doubles alone were not deployment evidence for 0.4.1.

On 2026-09-24, an installed 0.4.0 guided mentor call with `auto` reached a native workflow but failed after the host Kiro ACP backend did not return an agent result; no feedback was recorded. The exact run identifier remains in private acceptance evidence. Version 0.4.1 lets the operator select an existing configured model before a new exact approval, but source tests do not establish that a different provider works. Do not retry the failed run blindly or label its terminal state scientific review.

Chromium tests and screenshots used a declared real-HTTP bridge because normal loopback navigation was blocked by managed-browser policy. Normal browser navigation/CSP, session-token storage durability, native browser integration, different assistive technologies, arbitrary host palettes, and macOS/Windows execution were not established.

No live model research-quality study, long-run reliability/scale benchmark, independent security/penetration audit, current dependency-advisory scan, live Docker experiment or Quarto/venue-specific rendering was performed. Numerical fixed-worker executions and local HTML manuscript rendering were actually tested. Check reports/validation.json for the exact current environment/results.

A Core workflow service that fails initialization can return an explicit pre-dispatch 503. The adapter now recognizes only Core's two documented readiness codes as a definite blocked launch; a different 5xx or lost response still leaves execution uncertain. This source correction does not resolve an earlier interrupted job or repair Core's workflow inventory. Inspect the authoritative native run before resolving or retrying that job.

## Product scope that remains intentionally narrow

- Twelve checkpoints, 24 prerequisite modules and six method packs are a developed starting framework, not a complete domain-by-domain doctorate or validated educational intervention. Review scheduling is heuristic, exercise families are limited, and task novelty/reviewer independence require external judgment.
- Structural feedback and defined numerical/choice answer checks do not semantically grade research reasoning. Model feedback is provisional; assistance declarations are not a proctoring system.
- Campaigns read an approved document inventory and execute fixed sampling/Iris actions. They do not dynamically acquire arbitrary tools/datasets, run unrestricted generated code or claim universal autonomous discovery.
- Full-text rights/acquisition are operator responsibilities. Text extraction does not interpret scientific figures/tables, OCR image-only pages, establish source truth or prove a quotation supports a claim. PDF parsing is a bounded subprocess, not a hardened sandbox against a compromised parser.
- Improvement edits only the evidence-triage prompt. Public/challenge mechanics do not establish live performance gains, private-test independence, generalization or weight training.
- Project exports require privacy/rights review; there is no automatic submission, peer review, acceptance or publication.
- Local erasure does not erase native KiroCrew conversations, provider logs, earlier exports, backups or filesystem snapshots. Backups are plaintext unless the optional encrypted path is explicitly chosen; working DB/temp plaintext still exists.
- Some whole-project export/evaluation/portfolio paths scan retained history. Pagination does not prove large-scale performance. Imported history does not restore approvals, execution or learning authority.

## GUI-specific boundaries

Unsubmitted drafts exist only in the current mounted tab. Explicitly save or download them before reload/disable/unmount. File chooser state is not restored across rerenders. Successful project erasure clears related recovery buffers in the current mounted tab; other tabs and earlier draft downloads remain separate. The draft JSON is a recovery aid, not a project/authority import format. No research draft is placed in localStorage; appearance/focus preference persistence depends on the browser permitting it.

Named record pickers show the current bounded snapshot. Older records need exact-history inspection; they are not silently pulled from unknown projects. A safe reading preview is not a complete Markdown/LaTeX renderer or publication output.

Installed 0.4.1 rendered its UI in the user's host and opened the new configured-model form with a 4,000-token default and 16,000-token per-call maximum. That form was closed without dispatch; it is not evidence of a successful model-backed review. A stable mount protects against ordinary hook-identity rerenders, not browser crashes or host component replacement. Supplemental chat is not automatically connected to assessment records.

An observed bare greeting in the existing root `rs-mentor` chat caused Claude ACP to use built-in file/shell tools and copy the controller SQLite into workspace scratch. The source candidate removes the all-project root working directory and automatic mentor default on supported relink, and replaces the mentor's synthetic-project assumptions with guide-only greeting instructions. These are defense-in-depth changes, not a privacy fence. Empty profile `tools`/`allowedTools` withhold MCP tools but do not deny Claude built-ins; do not use native mentor chat for private project content until Core provides an enforced per-agent built-in-tool deny with negative live tests. Since the 0.5.1 round-2 fixes, native link also writes `.claude/settings.local.json` in the project folder, denying Claude's built-in file, shell and web tools (`backend/native.py`) before any native folder or session is created. No live host has confirmed that deny, so this rule stands until the native-chat negative test in HOST_SMOKE_TEST.md passes. Native root correction and project linking are separate writes; failure can leave a resumable partial root ID, or a fail-closed uncertain-create marker if the blank-root response was lost. The installed root and old agent profile remain unchanged until a supported Sync and owner-reviewed native relink. Preserve its ID/history; do not delete or hand-edit native stores.

R13 (2026-10-02) additions. A disabled control cannot take focus, so its hover `title` is out of reach of keyboard and touch users; since 0.5.1 each gated group also states the reason in one visible line beside it. Making those controls `aria-disabled` and focusable still needs its own change and tests. Where browser storage is denied (for example an opaque test origin), tour progress lasts only for the tab, so the first-run banner returns on the next load. The `research-studio-conductor` chat agent has the same backend limitation as the mentor above: its empty `tools` and deny-all rule do not deny Claude ACP built-ins, so do not paste private project content into it until Core enforces a per-agent built-in deny. Its skill resource paths copy the layout of other installed apps and are not yet confirmed on a host. The installer's top-level `Research Studio` folder interacts with the native link: `backend/native.py` refuses to create a root while an unbound top-level folder of that name exists (see the R13 report).

## Deliberate restrictions that should not be “fixed” away

No automatic spending, software installation, credential acquisition, publication, evaluation-answer rewriting, self-approval, inferred full-text permission, human-subject approval, unconfined experiment fallback or default-agent fallback. Models may propose changes; the controller and operator retain authority.

Use a disposable, non-sensitive guided project until HOST_SMOKE_TEST.md is completed. Passing tests are evidence for measured cases, not a zero-bug guarantee or completion percentage.
