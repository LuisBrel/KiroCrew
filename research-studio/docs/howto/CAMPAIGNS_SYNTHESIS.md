# How to run an investigation campaign or a synthesis workflow

Both are bounded autonomous runs in **Research runs**. A synthesis workflow is a fixed three-step chain: `rs-supervisor` plans, `rs-investigator` synthesises, `rs-examiner` critiques. A campaign lets `rs-supervisor` choose, round by round, among document pages and fixed experiments you approved, then `rs-investigator` writes a synthesis and `rs-examiner` a critique. Plan for 10–20 minutes. Both need the app inside KiroCrew with an advertised model and your approval of the exact plan.

## Goal

Get provisional, evidence-cited reports from a run whose budget, inventory and model you approved in advance.

## Before you start

- Switch the working mode to **Autonomous research** at the top of the page. In other modes both plan buttons are disabled.
- For a campaign, import the documents it may read in **Documents & review** first (at most six documents, forty pages in total).
- The model picker lists the models your KiroCrew advertises; check which one is selected before you approve.
- Only one job can be active per project, and interrupted work must be resolved first.

## Steps

### A synthesis workflow

1. Open **Research runs** and choose **Plan a synthesis workflow**.
2. In **Bounded autonomous investigation**, set **Maximum model calls** (at least 3), **Maximum elapsed time (seconds)**, **Maximum output tokens per call** and the model.
3. Choose **Review plan**, read **Approve this exact run?**, tick the acknowledgement and choose **Approve and start**.

### An evidence-producing campaign

1. Open **Research runs** and choose **Plan an evidence-producing campaign**.
2. Select the **Documents authorized for this run**, a **Fixed experiment** (`iris`, `sampling` or `none`), **Maximum evidence rounds (1–8)**, **Wall-clock ceiling (seconds)**, **Maximum output tokens per call** and the model. The call budget is set for you: one choice call per round plus two for synthesis and criticism.
3. Choose **Review exact inventory**. Under **Review the exact inputs and limits**, check every page and experiment the model may choose. It cannot add a URL, command or tool.
4. Tick the acknowledgement and choose **Approve and start**.

### Review the result

1. Each run card shows reserved model calls, seconds recorded and output records.
2. Reports appear on **Research runs** with their **Limitations**. A campaign also records each page read and each run it executed.
3. Treat every report as provisional. Inspect cited records yourself before you link a claim in **Evidence**.

## What you should see

- A run that stops at its round budget, when the inventory is exhausted, when the model says stop, or when it repeats an action.
- Reports cite only records supplied to the run.

## Common errors and fixes

- **"Available in Autonomous research. Change Working mode at the top of the page to plan this run."** — change the mode, then plan.
- **"Reserve one choice call per round plus two calls for synthesis and criticism."** — raise the call budget or lower the rounds.
- **"At most six approved documents per campaign."** / **"At most forty document pages per campaign; import a selected chapter or smaller document set."** — select fewer or smaller documents.
- **"The proposed action is outside the exact approved inventory. No tool was executed."** — the model went off-inventory; the run failed safely. Plan again.
- **"Report cited evidence not supplied to this run."** — the report was refused; plan again or try another model.
- **"Another job is already active in this project."** — wait for, pause or cancel the active run.

## Where to go next

- [Run control and recovery](RUN_CONTROL_RECOVERY.md) · [Import documents and passages](IMPORT_DOCUMENTS_PASSAGES.md)
- [Working modes](WORKING_MODES.md) · [Evidence triage](EVIDENCE_TRIAGE.md)
- [GUI guide](../GUI_GUIDE.md) · [Known limitations](../KNOWN_LIMITATIONS.md)

<!-- Verified against: ui/app.mjs:30,245,251,433; ui/extensions.mjs:40,86-89; backend/planning.py:71-73,93-101; backend/campaign.py:14-75; backend/jobs.py:160-176; backend/admission.py:17-29; agents/rs-supervisor.json rs-investigator.json rs-examiner.json (Research Studio 0.5.1) -->
