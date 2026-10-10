# GUI guide — 0.5.1 source candidate

## Navigation and workspace

The left rail groups the application into Your workspace, The investigation and Studio. The project picker switches persistent projects; New project and Edit project are explicit actions. Jump to (magnifier or **Alt+/**) searches views and project names without changing records. No search result is a tool-execution shortcut.

Workspace shows real snapshot counts, recent events and the next guided checkpoint. Its 0–12 ring measures recorded checkpoint completion only, not competence. Counts such as source records do not imply all sources were inspected. Learn by doing remains the default opening view.

On narrow host panels the layout responds to the container width, not just the browser viewport. Navigation becomes a scrollable view rail; the menu button reveals project controls and groups. The working mode and controller states remain visible. Focus mode hides secondary navigation/guide panels without changing mode, data or approvals; its exit control remains available.

## Appearance and accessibility behavior

Appearance toggles light/dark. Help includes Follow system (standalone) or Follow KiroCrew (native) to restore automatic appearance. Only appearance and focus preferences and guided-tour progress (a status and a step number, no research text) are stored in localStorage; storage denial has a safe fallback. Host colors are consumed as theme tokens; their real-host contrast still needs checking.

Controls have visible focus outlines. Modals are centered within the current viewport, get a labelled title, keyboard Tab containment, Escape dismissal and focus restoration. Busy operations temporarily disable mutable controls and announce activity. Reduced-motion preferences remove non-essential transition/animation. The app does not claim a WCAG conformance audit or screen-reader/platform certification.

## The guided path

On first run a banner above the view offers **Take the guided tour** or **Skip tour**. It is an invitation, not an auto-opened dialog, so it never takes focus or blocks the page. **Close** or Escape in the tour keeps your place: the banner then reads "Guided tour paused at step N of 6" with **Resume the tour**, and How it works offers **Resume the tour at step N of 6** beside **Start guided walkthrough**. Each step says where its controls are and can open that view. **Skip tour** or **End the tour** hides the banner; finishing marks the tour done. Progress is kept in browser storage where it is allowed, otherwise for this tab only. Focus mode hides the banner.

Non-obvious controls have tooltips. Hover one or reach it with Tab to see what it does; Escape hides the tip without closing the dialog under it, and the pointer can move onto the tip. Screen readers get the same text as the control's description. Tour steps, How it works, field help and tooltips all come from `TUTORIAL` in `ui/presentation.mjs`, and docs/TUTORIAL.md is generated from it (`python tools/tutorial_doc.py --write`), so the app and the document cannot drift. A disabled control keeps its prerequisite title, and each gated group also shows that reason in one visible line beside it, so keyboard and touch users can read it.

**Start guided walkthrough** in How it works opens one of six steps at a time, with Back, Next and a link to the relevant workspace. It can be reopened at any time; it never saves records, starts a run or awards learning credit. Navigation preserves this tab's existing drafts. Finishing or dismissing the walkthrough returns keyboard focus to its original help control. With no project, its action opens the normal project form for your review.

Project setup and model-budget fields include expandable **Help:** descriptions that work with keyboard, pointer and touch. The help is associated with its input for assistive technology. Output-token limits apply per model call; they are not input-context limits or quality scores.

Open **How it works** for the on-demand six-step operator path: create a project, frame the question, review evidence and methods, save attempts or plan a bounded run, inspect results and limitations, then revise/export the manuscript. The help distinguishes supplemental chat from controller-saved research records. Read the task and expected deliverable; use a small next action, explanation or worked example as needed. Help is recorded before display. Save your own attempt, obtain structural or provisional mentor feedback, revise, then explicitly acknowledge and advance. In the host, the mentor and bounded model-run forms read the live `/api/models` roster; they offer only currently advertised IDs, including an explicit Auto choice. Loading, empty and error states cannot silently plan a run. A previously chosen ID that disappears remains visibly unavailable until you pick another. The mentor form also asks for a 1,000–16,000-token ceiling, then shows the exact plan for separate approval. `auto` may select a host backend that is unavailable; a failed call is not feedback. A structural check is not a scientific grade. Autonomous completion never advances the learner.

Switching mode changes the work surface only. It neither launches nor cancels a job; inspect active work separately. Unsupported or missing-model operations show real errors rather than simulated outputs.

The native mentor entry, hosted How it works dialog and native conversation panel warn that native chat may access local private files even after a simple greeting. There is no verified per-agent file isolation: Research Studio writes a deny for Claude built-in file, shell and web tools into each linked project folder, but no live host has confirmed that it holds. Public or synthetic prompts do not isolate local files. Use Studio controls for private project work and approvals. The launch control and chat panel reference their warning through accessible descriptions. See SECURITY.md for the observed limitation and required Core verification.

## Drafts and explicit saving

Typing is not committing a record. Text, checkbox and selector drafts are held in memory per project, scope revision, view/task and (where relevant) module/document page/manuscript section. Moving among views restores them. Closing and reopening a form dialog restores its unsubmitted text. An active file selection cannot be recreated after the DOM rerenders: select the file again.

The Unsaved drafts control shows recoverable text, supports an explicit private JSON download and lets you discard individual drafts. The JSON is a personal recovery aid, not an executable project archive or something that restores approval authority. **Closing/reloading the tab, disabling/remounting the app, or losing the browser process loses drafts unless you save or export them.** Nothing silently saves research text to localStorage or a provider. Page-exit warnings are browser-dependent, not a guarantee of recovery.

Drafts from a previous research-question scope remain recoverable but are not silently applied to the revised question. Saved historical attempts remain in the controller. Manuscript Methods and Results have separate edit buffers. The reading preview displays your unsubmitted text safely; it neither saves a revision nor publishes anything.

## Evidence, documents and methods

Add source identity and rights/access notes under Evidence. Named record checkboxes replace most raw-ID fields when linking sources, claims and runs. They submit exact record IDs and do not assert support. The selector uses the current bounded snapshot; older records can be fetched through Data & recovery. Existing selected older links are preserved when present in a restored draft; inspect the exact record before relying on them.

Documents & review imports authorized text/Markdown or optional PDF text. Document import, page reading, exact quotation location and human support judgment remain distinct. No OCR, figure/table interpretation, automatic full-text permission or scientific entailment is inferred. Screening decisions are linked to the reviewed protocol and can become stale when it changes.

Method packs contain procedures and examples; they are not a comprehensive specialist accreditation. Foundation practice checks defined answer types while preserving reasoning and declared assistance. The learning portfolio reports observations, not intelligence or doctoral readiness.

## Runs and approvals

An approval dialog shows the run kind, external destinations, scope/hash and expiry, followed by the exact machine-readable plan. Review those details before checking the acknowledgment. The plan is authoritative and invalidates when protected inputs change. Disabled actions explain their prerequisite; the controller enforces it even outside this UI.

Pause waits for an action boundary. Cancel requests a stop. Interrupted/unconfirmed status is not “stopped”: inspect the actual native execution and use Resolve only with evidence. No button turns an ambiguous launch into permission for a duplicate retry.

## Writing, improvement and data

Saved manuscript revisions are distinct from drafts and model suggestions. Adoption, prompt promotion, rollback, archival and erasure have explicit review surfaces. Permanent erasure has a distinct danger action and still requires the exact controller-issued preview and title. Successful project erasure clears this mounted tab’s related draft buffers and closes its supplemental native conversation view. Other tabs must be closed or cleared separately. Native sessions, exports/backups and provider logs are not deleted by local project erasure.

The Improve view operates on a scoped evidence-triage prompt; public regressions and prospective challenge cases feed a comparison, not a general “AI got smarter” claim. Three reviewed trial uses have substantive acceptable/wrong/uncertain outcomes. No model-weight training occurs.

Activity exposes actual records and diagnostics. Large bodies use exact-record disclosure rather than pretending list summaries contain all evidence. Use stopped-controller backups for complete data-home recovery; project exports and draft exports are different formats.

## Screenshots

GUI_GALLERY.html is an offline gallery of actual interface captures made with a real isolated HTTP controller and executed Iris teaching data. It is not an interactive app or proof of native integration. Run the application for interaction. The capture bridge and browser restrictions are described in GUI_VALIDATION.md.
