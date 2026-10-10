# Research Studio 0.5.1 — implementation handoff

## 1. What you have

One coherent application folder containing executable backend and UI, original curriculum, agent/skill definitions, fixed experiments and teaching dataset, maintenance tools, tests, research-reference catalog, current documentation and validation evidence. No model, credentials, virtual environment, user database, Docker image, font files or third-party hosted service is bundled.

The product combines two objectives: preserving a reproducible research record and helping the person learn to perform the research themselves. These remain separate data models. The default guided mode requires attempts, feedback, revision and explicit advancement. The autonomous/campaign paths perform only approved bounded work and do not award learning credit.

**0.4.0 was the GUI and handoff release.** Version 0.4.1 added explicit configured-model and per-call token choice before guided mentor feedback. Version 0.4.2 classifies only Core's exact pre-dispatch workflow-readiness 503 codes as definite refusals; a lost reply or other 5xx remains uncertain. Version 0.4.3 centers dialogs, uses host-advertised model choices for supported planning forms, and adds an operator-facing guided path. Version 0.5.0 adds a six-step guided first-run tour, tooltips, docs/TUTORIAL.md, the no-tool `research-studio-conductor` agent and `setup/session-folders.json`. None grants provider access, tools or permission; 0.5.0 is a source candidate, not an installed release. It inherits the substantive 0.3.0 harness and schema 2. It does not claim to finish the original beginner-to-doctoral curriculum, general autonomous science, specialist integrations or live model evaluation. Start from the current feature matrix, not an earlier promotional summary. Version 0.5.1 adds the shared model picker to improve, write and triage, makes the Auto help text agree with the note under the picker, and shows one visible reason line beside each gated button group. Its round-2 fixes (2026-10-08) preselect `auto`, the agents' configured model, instead of a hardcoded DeepSeek id; turn Crossref off unless the operator sets `RESEARCH_STUDIO_ALLOW_CROSSREF=1` (see `policies/authority-contract.json`, `external_network`); and write a Claude built-in tool deny into each linked project folder before a native chat can start there. That deny is not yet verified on a live host.

## 2. What changed

The new design is a restrained pearl/ink/green workspace, with host-aware tokens and explicit light/dark/automatic appearance. There are grouped navigation, a real-record overview, clearer learning hierarchy, jump search, focus mode, safe writing preview, semantic record selectors, contextual empty/error/loading states, and visible run-approval summaries.

Unsubmitted text is separated by project, scope revision, view, task, module/page and manuscript section. It is preserved within the current mounted tab and can be explicitly exported or discarded; it is not stored in localStorage or secretly committed. An edited question does not attach stale drafts to the new question. Closing the tab/unmounting loses drafts, and file inputs need reselection after rerender. Only appearance/focus preferences use browser storage.

Keyboard modal focus, focus restoration, responsive container layouts, small-screen project controls, reduced motion, and large-history record selection have received regression tests. Three GUI regressions found during development—Tab escape, cross-section draft metadata and document-file control identity—were fixed and covered.

The React adapter mounts the imperative UI once per component lifetime, keeps changing host callbacks in refs, and skips hidden-panel polling. Native ChatPanel is modeless and has a local error boundary. Its live behavior still needs target-host validation.

## 3. Architecture in one view

```text
KiroCrew AppHost (host React + App SDK)
    → ui/index.mjs
    → ui/app.mjs + extensions.mjs + presentation.mjs + studio.css
    → authenticated /api/apps/research-studio/*
    → backend/hooks.py → Runtime in backend/api.py
    → Engine / Store / Jobs
        ├─ attempts, assistance, feedback and learner gates
        ├─ source documents, passages, claims and reviewed protocols
        ├─ approved experiment or investigation jobs
        ├─ manuscript revisions and exports
        └─ bounded prompt comparison / trial / rollback

Standalone: backend.server → ui/index.html → standalone.mjs → same UI/API
Live model adapter: providers.GatewayProvider → existing host workflow APIs
Native project adapter: native.NativeBinder → existing host folder/slot APIs
Persistent data: separate data home → studio.sqlite3 + projects/<project-id>/
```

Read `docs/API_REFERENCE.md` for the routes. The authoritative write schemas and guards are in `backend/engine.py`, `planning.py`, `admission.py`, `jobs.py`, `learning.py` and `evidence.py`, not the prose documentation or frontend.

## 4. Begin a KiroCrew connection task

1. Read `AGENTS.md`, `HANDOFF.json`, security/known limitations and wiring guide.
2. Establish the user's actual OS, installation type, KiroCrew version/commit, gateway port, data-home overrides and whether an existing Research Studio install/data home exists. Use authorized read-only tools. Do not guess from the compatibility pin.
3. Run doctor and installation preview from the correct Python environment. Record failed requirements without auto-installing or widening privileges.
4. Explain the exact install/enable commands, source location, in-process trust, and data location. An existing installation requires backup and explicit replacement approval.
5. After authorization, install using the included tool. Inspect host logs for missing hooks/agents, but redact credentials from any report.
6. Follow `docs/HOST_SMOKE_TEST.md` using a disposable, non-sensitive project. No live model test should be inferred from a successful shell exit.
7. Preserve a receipt naming the observed host version, verified paths, denied/unavailable capabilities, actual test outputs, and what was not run. `docs/HOST_ACCEPTANCE_TEMPLATE.json` is intentionally uncompleted.

If the environment has no authorized host connection, stop at package verification and provide the remaining exact operator steps. Never describe fixture results as real installation evidence.

## 5. Extension strategy

Choose one concrete missing capability at a time. The thirty-project catalog is a dated design review, not an installed dependency registry. Before adding code, verify the project's current license, interface, security posture and necessity. Preserve single responsibility: adaptation into the controller is preferable to multiple autonomous systems each owning approvals, persistence and loops.

A richer research track needs coherent lessons, independently reviewed examples, task-specific rubrics, unfamiliar transfer tasks and real learner evidence. The existing scheduling is heuristic, and structural checks are not semantic grades. Do not fill that gap with invented scores.

Self-improvement expansion needs an immutable evaluation contract, unseen/independently reviewed task data, repeated comparisons, bounded execution and human approval. Public toy results and valid JSON are not evidence of scientific quality. No model-weight training exists in this application.

## 6. Definition of the next successful handoff

A target-host receipt demonstrates: app loads normally through the host import map; trusted hooks answer only an authenticated operator; the guided attempt/review/advance path works; native linking is additive and idempotent; the correct restricted role runs; fixed computation is reproducible; cancellation/recovery are honestly represented; private data survive an upgrade and backup/restore; manuscript export works. Optional services remain disabled or unverified until their own checks pass.

Deliver the receipt and an updated package only after reviewing actual test outcomes. A pass is evidence for the measured scenario, not a zero-bug, security, publication or educational-effectiveness certificate.

Open as of 2026-10-08 (round 2): this receipt has not been produced, because the app has not been installed into KiroCrew (the owner asked that nothing be installed yet). It must include the native-chat negative test: in the linked project's mentor chat on the Claude backend, ask for a file read and a shell command and confirm both are refused by the deny in `.claude/settings.local.json`. Until that passes, native chat is not file-isolated. The source suite, including the browser tests, passes locally: see `reports/validation.json`.
