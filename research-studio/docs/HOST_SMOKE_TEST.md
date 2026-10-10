# Required target-host smoke test

**Not performed in this build environment.** Perform on a disposable data home/project before relying on the app. Record your OS, Python, KiroCrew version and upstream revision. The reviewed upstream revision is `65b08d3f963cb5b81b5ea7c06047e4dca763c602`; the manifest version floor is not a compatibility guarantee.

## 1. Read-only preflight

Run `python tools/doctor.py --json` from the extracted application. A successful package check says only that the files match the release and the local prerequisites are visible. It does not test the gateway.

With a locally obtained owner token kept only in your process environment, `python tools/doctor.py --gateway http://127.0.0.1:5476 --json` probes known read routes using `RS_GATEWAY_TOKEN`. It does not create folders, dispatch models or acquire a token for you. Use the actual local port. Do not forward an untrusted remote address or disable TLS verification to make a probe work. Cookie-authenticated native use does not require this optional CLI probe.

## 2. Install and render

Run the preview installer, review trusted in-process code, then explicitly apply. Stop on an upstream trust/admission refusal. Do not mark the app builtin or weaken a policy to make it load.

Open Apps → Research Studio. Confirm that the ESM module resolves the host React/App SDK, the stylesheet loads and every view renders. Test light/dark appearances and a narrow viewport. Check the browser console. A missing host export or changed hook signature is a compatibility failure, not permission to substitute a fake backend.

## 3. Local end-to-end work

Create a disposable project. Save an attempt, request the structural check, reflect and advance explicitly. Confirm that later steps remain unavailable until their prerequisites exist. Run the fixed synthetic calculation after approving its exact parameters. Inspect the real run record and export it. Run the reviewed reproduction utility in the extracted export and check numerical equality.

## 4. Native association

Select Create native project link. Check the real Sessions sidebar for the new Research Studio tree, project directory and one mentor session. Existing unrelated folders must be unchanged. Repeat the action: it must reuse the same mapping rather than duplicate or repurpose a folder. Open the native conversation, then close it. The embedded chat is supplemental and must not advance learning state.

The binding operation uses the owner-authenticated host APIs. It does not spoof app ownership. If the host creates user-owned folders, that is the actual ownership and should not be relabeled. Renaming/moving or changing the agent of a bound session can require an explicit review/rebind; do not silently repair another owner's arrangement.

## 5. Live model call

Confirm the host accepts CLI 3.0-style agent permission rules and the ambient-resource switches. Do not silently drop fields on an older/alternate parser. Review inherited steering/resources and host memory: a profile's `resources` list is not an assertion that the host adds no other context. Inspect the installed `rs-*` profiles: exactly one matching app-owned profile per role, no native tool grants and no ambient MCP imports. The runtime inventory check is not a proof that an operator-edited configuration is harmless.

Use a non-sensitive saved attempt and request mentor feedback. Review the plan and data destinations; approve a small budget. Verify that a native workflow ID appears, the result is structured, and feedback is labeled provisional. Denied authentication, missing models, empty results or malformed output must become visible failures, not a completed assessment. Confirm provider billing separately; logical call ceilings are not an exact billing cap.

## 6. Pause, cancel and interruption

Run a small bounded research job in autonomous mode, pause at a stage boundary, then resume without duplicated completed phases. Cancel a running model job and inspect the native workflow for a terminal state. A lost response or inability to confirm stopping should leave an interrupted record. Do not acknowledge resolution until you actually inspect and stop the corresponding work.

Restart while no work is running to test persistence. In a controlled disposable test, restart during a live job and verify that no ambiguous remote launch is replayed. Pending learner work and approvals should not auto-advance. Stop all work and test private backup/restore to a fresh data directory.

## 7. Optional adapters

Crossref is off by default: set `RESEARCH_STUDIO_ALLOW_CROSSREF=1` in the controller process environment and restart it, then test Crossref with a deliberately public query and confirm metadata-only labels. Without the variable, confirm Search Crossref metadata is refused with its reason and no request leaves the machine. In the linked project's native mentor chat on the Claude backend, ask for a file read and a shell command; both must be refused by the deny in `.claude/settings.local.json`, and until they are, native chat is not file-isolated. Test custom Docker code only after reviewing the exact local image: no mounts/network and explicit limits. Verify timeout and container cleanup against the actual daemon. Quarto sources require a separate render check. These optional paths must remain visibly unavailable until their real prerequisites work.

## Acceptance record

Keep the tested revision, environment, operation, expected result, actual result and sanitized evidence for each check. Do not write “production verified” based solely on package diagnostics or fixture tests. A failing optional path can remain disabled, but a failing authentication/data-preservation boundary blocks use of the app.

## 8. New 0.3 capabilities and upgrade acceptance

Before opening an old home, make a stopped-controller backup and verify its source schema did not change. Open only a disposable restored copy with the current release (0.5.1) first. Confirm old historical work survives and old prompt/current-gate authority requires review. Do not downgrade the migrated database in place.

Run a foundation task, request a hint, and confirm help survives reload. Revise a project question and resubmit identical answer text; it must create a current-scope attempt and require fresh feedback. Switch modules with an unsaved answer and confirm drafts remain attached to their original modules. Inspect a previous step after a long history; its active attempt must still be accessible.

Import an authorized text and, separately, a trusted-origin text PDF. Verify exact quote offsets and source-reading state. Confirm that image/table material is not falsely marked inspected. Record two conflicting screening decisions and a protocol amendment; unresolved/stale labels must appear.

Run the actual Iris experiment, export and rerun it. Render manuscript HTML and inspect tables/citations. Test Quarto only when explicitly installed; its missing executable must not be hidden. Inspect a campaign's exact action inventory; verify a document read and fixed experiment produce real records, repeated actions stall, and pause/resume does not duplicate a completed run.

Create an independent challenge suite BEFORE proposing a candidate. Use a small budget with a live authorized model; compare public and independent results. A public-only evaluation must not promote. Check that a suite cannot be reused for another candidate and a valid JSON trial response still requires your semantic review. A wrong review must roll back; an uncertain review must not count as success. This tests mechanics, not generalization.

Back up with encryption, restore into a NEW directory, check wrong-passphrase refusal and record preservation. On a disposable archived project, preview erasure, modify its workspace and confirm the stale preview refuses. Use a fresh preview for deletion; unrelated projects and external/native records must remain. Review the cross-project portfolio before/after deletion.

Keep each acceptance result with host revision, OS, package checksum, date, operation, outcome and sanitized evidence. Do not count a blocked optional capability as passed.

## 9. GUI and handoff acceptance for 0.5.1

Read AGENTS.md, HANDOFF.json and KIROCREW_WIRING.md. Confirm the version is consistent between the manifest, local health result and visible UI. All five ESM modules must be present; verify the host serves presentation.mjs and studio.css without a CDN or second React instance.

Test ordinary navigation, grouped view/current-page state, light/dark/automatic theme, a narrow host container, mobile project controls, Jump to via Alt+/, focus mode and Escape/Tab/Shift+Tab. Inspect focus visibility and contrast with the actual host palette and relevant assistive technology; fixture screenshots are not that evidence.

Type an unsaved attempt, switch views and projects, and return. Check that it stays attached to its original context. Switch between Methods and Results drafts; neither can acquire the other's text or section label. Edit a project question, then recover the old-scope buffer without silently attaching it to the new question. Preview writing safely and confirm no backend revision is created by preview.

Check busy/error/retry/success states, duplicate submission exclusion, named evidence links and exact older-record inspection. File inputs must be reselected after rerender. In a disposable test, erase a project and verify this tab's related drafts clear while other projects are preserved. Other tabs, exports and native conversations remain separate responsibilities.

Open and close native ChatPanel, test its actual portals/menus and resizing, and verify ordinary parent hook changes do not remount the Studio and discard edits. A hidden host panel should stop UI polling, not cancel backend work. Preserve/extract drafts before deliberately disabling or remounting the app. Record stylesheet/import-map failures as failures, not permission to bypass the host.

Complete a copy of HOST_ACCEPTANCE_TEMPLATE.json using actual redacted evidence. The shipped template intentionally says not_run.
