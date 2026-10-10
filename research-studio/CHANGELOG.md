# Change log

## 0.5.1 — model picker in improve, write and triage; visible reasons beside disabled controls

### Round 2 fixes (2026-10-08), same version

- The model picker now preselects `auto`, the model every Research Studio agent is configured with (`agents/*.json`), in every planning dialog. The `deepseek::deepseek-flash` pin is gone: a gateway that does not advertise it was preselecting a model it cannot serve. DeepSeek Flash, or any advertised model, can still be chosen. `tests/test_r24_ui_picks.py` keeps the preselection equal to the agents' configured model.
- Crossref is off by default. It is the app's only call to a service outside this machine, and it now needs the operator's opt-in: `RESEARCH_STUDIO_ALLOW_CROSSREF=1` in the controller's environment before start. Without it, Search Crossref metadata is refused with the reason (HTTP 403, no plan, no connection), and a synthesis plan names only the configured provider and makes no Crossref call. With it, each call still needs an approved exact plan. Documented in `policies/authority-contract.json` (`external_network`); tests in `tests/test_crossref_policy.py`.
- Native link writes `<project folder>/.claude/settings.local.json` denying Claude's built-in file, shell and web tools before any native folder or chat session is created. It merges into an existing file and refuses a symlinked or unexpected one. This puts the mentor profile's own "no tools" into the format the Claude backend reads; whether it holds on a live host is still unverified, so the chat warning stays. Tests in `tests/test_native_chat_isolation.py`.
- `tests/test_authority_contract.py` maps each `operator_only` action in the policy file to the Engine command and proves an agent or model actor is refused.
- `DispatchUnknown` and `RemoteStopUnknown` keep one class identity across a hook reload, like `StudioError`. Before, two cancellation tests in `tests/test_hardening.py` failed whenever the host-hook test ran first.
- Validation receipt for 0.5.1 with the browser suite run (`reports/validation.json`); the 0.5.0 receipt moved to `reports/history/0.5.0`. Screenshots recaptured.
- 20 step-by-step how-to guides in `docs/howto/` (linked from `docs/INDEX.md` and START_HERE.md) cover the features that had only a tooltip, including Documents & review, evidence triage, Crossref lookup, campaigns and synthesis, Improve the harness, Docker, backup/archive/erasure and the native link. `tools/capture_ui.py` now also captures the Evidence, Documents & review, Research runs and Improve views (14 screenshots).
- Doc headers and limits brought up to date: OPERATIONS and ARCHITECTURE name 0.5.1; VALIDATION records the 0.5.1 receipt; KNOWN_LIMITATIONS, GUI_GUIDE, KIROCREW_WIRING and HOST_SMOKE_TEST describe the Crossref opt-in and the native-chat deny, and HOST_SMOKE_TEST adds the native-chat negative test. The Search Crossref metadata tip says the lookup is off unless the operator opts in (docs/TUTORIAL.md regenerated).

### 0.5.1 release

- Ask for a candidate (improve), Request an evidence-linked draft (write) and Request evidence triage now open the shared model picker, preselected to `deepseek::deepseek-flash` (round 2 replaced this with `auto`), and the plan sends the model you chose. Before, all three always sent `deepseek::deepseek-flash` with no choice. Request evidence triage now opens a small dialog for its claim before the plan. Written pick RS2 (agents-estate review).
- The model help text and the standalone Auto option now say what the note under the picker says: Auto lets Kiro choose per task; it is not the host default. They said Auto used the configured host default. Written pick RS5.
- Each gated button group shows its reason in one visible line beside it: save your attempt first, Autonomous only, locked checkpoints, Pause/Resume/Cancel for the run's status, Roll back, Review promotion and the tour's Back. The hover titles stay. Written pick N1.
- Tests: `tests/test_r24_ui_picks.py` (source and Node checks) and `tests/test_browser_r24.py` (Chrome journeys); `tests/test_browser_e2e.py` follows the new triage dialog and Auto label. Database schema 2, the backend and the agent profiles are unchanged. Screenshots recaptured.

## 0.5.0 — guided first run, conductor and end-to-end GUI pass

- Releases the R13, R14 and R15 work listed in full below. Database schema 2, owner approval, the no-tool agent profiles and the pre-dispatch uncertainty rule are unchanged. Source and fixture-browser tests are not live host or model acceptance.
- R13: a first-run banner offers a six-step guided tour that can be skipped, paused and resumed; keyboard- and pointer-accessible tooltips; the tour, field help, tooltips and docs/TUTORIAL.md share one text source; a new `research-studio-conductor` agent (no tools) and `setup/session-folders.json`; and a first-run journey from the install preview to an exported research output, tested offline in `tests/test_first_run_journey.py`.
- R14: six backend fixes from the final pass, listed under R14.
- R15: 23 new Chrome tests on the real standalone page (`tests/test_browser_e2e.py`) and 9 GUI fixes: disabled controls say why, each action has one name, choice lists read as words, tooltips follow the pointer, the Unsaved drafts button has its tooltip, and the narrow-screen menu resets after Escape.
- Every place that carries the version now says 0.5.0, and the new `tests/test_app_version.py` checks each one, and the head of this change log, against `app.json`. Screenshots recaptured.

### R15 (2026-10-02): end-to-end GUI pass

- Every disabled control now says why and what to do: save your attempt first (structural, mentor and external review), switch Working mode to Autonomous research (campaign and synthesis planners), the run's actual status (Pause, Resume, Cancel), no active candidate (Roll back), an ineligible evaluation (Review promotion), and "You are on the first step" (tour Back). The generic "needs the preceding record" text is only a fallback now.
- One action, one name: Data & recovery says "Export research bundle" (was "Export research ZIP"), Activity says "Import a private archive" (was "Import archive JSON"), and the Autonomous hero says "Plan a synthesis workflow" (was "Plan a bounded research run"), matching their tooltips and the tutorial.
- Choice lists read as words: source access, note type, drafting section, screening stage, canary verdict and the history record type no longer show identifiers such as `provided_material` or `next_action`. Stored values are unchanged.
- Tooltips: moving the pointer straight from one tipped button to its neighbour now shows the neighbour's tip (the delayed hide cancelled the pending show); the "Unsaved drafts" button carries its tooltip as soon as it appears while typing.
- Escape on the narrow-screen menu now also renames the toggle back to "Open navigation" and restores its menu icon.
- New `tests/test_browser_e2e.py`: 22 Chrome journeys on the real standalone page (real server, CSP and localStorage), covering every button, tour step, tooltip and first-project journey; every non-loopback request is aborted and the count asserted to be 0. Screenshots recaptured.

### R14 (2026-10-02): backend fixes

- The backend decodes its own files as UTF-8, so it imports and serves method packs on a Windows Python that is not in UTF-8 mode; the Iris record stores the exact code bytes its hash covers.
- A link retry after a lost root-folder reply adopts the root it can identify (another project's saved root, or the single clean `Research Studio` root) instead of refusing forever; it still never repeats the POST and still refuses anything else.
- Every manuscript section's latest revision stays in the bounded dashboard snapshot, so an older section no longer shows as unsaved while exports still carry it.
- Adopting an archived note or report longer than 18,000 characters truncates it with a notice instead of failing the whole adoption.
- Erasing a project whose folder another program holds open answers 409 `workspace_in_use` (rolled back) instead of a generic 500.
- A `job.start` command is launched on the same normalised action the engine executed.

### R13 (2026-10-02): first-run tour, tooltips, tutorial, conductor and fixes

- First-run banner offering a six-step guided tour that is skippable, resumable after Close or navigation, persisted where storage allows, and reopened from How it works.
- Keyboard- and pointer-accessible tooltips on non-obvious controls. Tour, How it works, field help and tooltip text come from one source (`TUTORIAL` in `ui/presentation.mjs`); docs/TUTORIAL.md is generated from it and checked by tests.
- docs/TUTORIAL.md: a first research project end to end. START_HERE.md opens with the new-user path; the installer prints the next steps.
- New `research-studio-conductor` chat agent (no tools, app skills as resources) and `setup/session-folders.json`; `setup/session-folders` is registered as a skill.
- Each controller role now maps the research skills its method guidance comes from as `skill://` resources (`rs-mentor`: all twelve); KiroCrew loads skills only from `resources`, so before this no role received a skill.
- Create native project link adopts the `Research Studio` team folder made by the session-folders setup, only when it is the one top-level folder of that name, has no project binding, and holds only declared subfolders; anything else is still refused with `native_root_uncertain`.
- Fixes: Windows text import failed on any character outside cp1252; a second controller on Windows raised PermissionError instead of the busy refusal; a render failure left a stale, re-enabled UI; a slow poll could overwrite a newer snapshot or a project switch; the runs poll re-rendered every 1.8 s; the boot connection error disappeared on the next render; damaged job records broke Research runs; old errors appeared in unrelated dialogs; focus returned to stale controls; the model list stole focus mid-typing; plan-only submits said "Saved"; sampling values were hidden from screen readers; the working-mode label was overridden; checkbox and record-picker validation messages; "Inspect runs" bypassed navigation; the location field now says it is needed with a passage.
- Symlink tests skip on hosts that cannot create symlinks; the PDF test skips when the isolated worker cannot import pypdf. Screenshots recaptured.

## 0.4.3 — guided operator flow and honest host model selection

- Center dialogs within the viewport and add an on-demand six-step research guide with controller/chat boundaries and contextual field help.
- Read the host's declared `/api/models` roster for supported model-run forms. Keep exact provider-qualified model IDs, a single Auto choice, and explicit loading, empty, error and stale-choice states; do not plan when a chosen model is no longer advertised.
- Preserve native approval, backend limits, schema 2 and the pre-dispatch uncertainty rule. Source tests and fixture screenshots are not live host/model acceptance.

## 0.4.2 — distinguish workflow readiness from uncertain dispatch

- Treat only Core's explicit pre-dispatch workflow-readiness 503 codes as a blocked launch. Unknown 5xx responses and lost replies still require native-run inspection before another attempt.
- Keep database schema 2, the existing role/tool restrictions, and owner approval unchanged. This source release needs the normal supported update and live retest; it does not resolve an earlier interrupted run.

## 0.4.1 — explicit guided mentor model choice

- The guided mentor-feedback button now opens a model/budget form before creating an exact native approval plan. `auto` remains the default; an operator can request an already configured model and 1,000–16,000 tokens per call. This adds no provider, tool, permission or automatic retry.
- A live 0.4.0 `auto` run reached the native workflow but failed after the Kiro ACP backend did not return an agent result. The UI correctly preserved it as failed. Version 0.4.1 source tests verify that selecting a model creates the requested plan without dispatching a call; they do not prove the selected provider works on the target host.
- Database schema and existing research/learning authority remain unchanged. Existing data requires the normal backup and supported update/readback before live retest.

## 0.4.0 — GUI and consolidated handoff

- Refined actual GUI with Pearl/Fieldwork light/dark/automatic appearance, grouped rail, record-based overview, responsive container layouts, focused teaching, clear states and original SVG glyphs.
- Added jump navigation, focus mode, semantic record pickers, safe writing preview, private draft recovery and explicit brief editing.
- Hardened per-context draft retention, manuscript-section switching, modal keyboard focus, busy duplicate submission prevention and stable native React mounting, stylesheet readiness/error reporting and clearing current-tab buffers after explicit project erasure.
- Preserved existing backend/approval/learner rules and schema 2. Updated runtime version/static module declarations only. No live-host or educational-completeness claim.
- Added AGENTS.md, AI_HANDOFF.md, HANDOFF.json, exact wiring/API/file maps, host acceptance template, current GUI guide, design system and actual capture tool/gallery.
- Added GUI and packaging/handoff regressions. Current measured counts are in reports/validation.json, not this change log.

## 0.3.0 — correctness, apprenticeship, evidence and recovery

Repair audited resume admission and same-text stale-attempt defects. Add pre-entry cancellation settlement, safe shared locks, non-migrating source backups and schema 2 migration with historical authority reset.

Add 24 prerequisite modules and formative practice, cross-project observation rollup,6 developed method packs, refreshed12 skills/7 profiles, immutable document versions/exact quotations, human support/screening review and amendment invalidation.

Add an approved-action investigation campaign and real pinned-Iris execution/capstone/export/HTML manuscript. Strengthen prompt comparisons with prospective independent suites, repeated paired runs, suite consumption and human semantic trial review.

Add authenticated encrypted backup, archive adoption, archive/restore, erasure/recovery/retention preview, bounded history and focused old learner records. Expand controller/API/browser/regression tests and deterministic packaging. Actual counts and verification boundaries are recorded in reports/validation.json.

## 0.2.0 — historical

Initial persistent local harness, twelve introductory gates, fixed sampling example and public-fixture-only prompt comparison. Two additional audit regressions were subsequently reproduced. Do not infer0.3 guarantees or independent evaluation requirements from the earlier release.
