# How to request a model evidence triage for a claim

Evidence triage is one bounded model call, made by the restricted agent `rs-evidence-triage`, that judges whether the evidence linked to a claim supports it, contradicts it, or is insufficient. The verdict is advisory: it never changes your claim or counts as your review. It takes about 5 minutes. It needs Research Studio running inside KiroCrew with an advertised model, and your approval of the exact plan.

## Goal

Get a second, recorded opinion on one claim's evidence, then make and record your own decision.

## Before you start

- A claim exists. In **Evidence**, choose **Link a claim to evidence**, write the claim, select the sources and runs that bear on it, and save. Triage only sees the records linked to that claim.
- The linked sources carry the passage you want judged. Metadata alone is judged insufficient.
- The app is open in KiroCrew. The standalone controller cannot reach a model.
- No other job is active in the project.
- Use the Studio controls here, not native chat. Native chat is not file-isolated, so do not paste private data into it.

## Steps

### Plan

1. Open **Evidence**. Under **Sources and claims**, find the claim and choose **Request evidence triage**.
2. The **Request evidence triage** dialog shows the claim. The model picker lists the models your KiroCrew advertises; check which one is selected before you approve. Use **Refresh model list** if the list looks out of date.
3. Choose **Review triage plan**. Nothing is sent yet.

### Approve

1. Read **Approve this exact run?** **Action** names the triage. **Destinations** reads "Configured KiroCrew provider: approved task-specific records (evaluation answer keys are withheld)".
2. Open **Review the exact inputs and limits**. The plan holds the claim, the projected source and run records that will be sent (including any passage text), a budget of one model call, and the active triage prompt.
3. If any of that should not leave your machine, close the dialog instead. Otherwise tick the acknowledgement and choose **Approve and start**.

### Read the result

1. The app opens **Research runs**. The run card shows its status, the reserved call and its output record.
2. To read the verdict, open **Data & recovery**, set **Record type** to triage, choose **Load first page**, then **Read exact record**. The record holds `decision` (supported, contradicted or insufficient), `reason`, and the authority note "Advisory only; does not verify or promote the claim."

### Decide yourself

1. Compare the reason with the passage. The model can be wrong in either direction.
2. Record your own judgment in **Documents & review** with **Review claim support** (see [SCREENING_CLAIM_SUPPORT.md](SCREENING_CLAIM_SUPPORT.md)). Your interpretation on the claim itself stays the one you chose under **Your current interpretation**.

## What you should see

- One `triage` record per approved run, linked to the claim and to the hash of the exact prompt used.
- The claim, its relation and your reviews are unchanged by the triage.
- If a promoted candidate prompt is in its trial period, the output also appears in **Improve the harness** under **Canary decisions waiting for judgment**, with **Review this trial output**.

## Common errors and fixes

- **The model picker shows only "Auto" and "The standalone controller cannot list KiroCrew models. Open the app in KiroCrew to choose an advertised model."** -- Open the app inside KiroCrew.
- **Models unavailable** -- KiroCrew advertised no usable model. Check the configured backend, then choose **Retry model list**.
- **No authenticated KiroCrew workflow provider is connected. No simulated answer was substituted.** -- The run card shows this when no provider is connected. Open the app in KiroCrew and plan again.
- **Review the prior canary output semantically before another use.** -- Review the pending trial output in **Improve the harness** first.
- **The active prompt changed. Create a fresh plan.** -- A candidate was promoted or rolled back after planning. Plan again.
- **The plan expired.** -- Approve within 30 minutes of planning, or plan again.

## Where to go next

- Record the human decision: [SCREENING_CLAIM_SUPPORT.md](SCREENING_CLAIM_SUPPORT.md).
- Improve the triage prompt from recorded failures: [IMPROVE_THE_HARNESS.md](IMPROVE_THE_HARNESS.md).
- Pause, cancel or resolve a run: [RUN_CONTROL_RECOVERY.md](RUN_CONTROL_RECOVERY.md).
- Link models and native chat: [NATIVE_LINK_MODELS_CHAT.md](NATIVE_LINK_MODELS_CHAT.md). Read exact records: [HISTORY_ACTIVITY_REFERENCE.md](HISTORY_ACTIVITY_REFERENCE.md).

<!-- Verified against: ui/app.mjs:173-187,248,428,433,530,533,586; ui/extensions.mjs:31-33,40,101-110; ui/presentation.mjs:7,326-329; backend/planning.py:62-79,113-125; backend/jobs.py:44-46,178-185; backend/improvement.py:113-117; backend/engine.py:255-262; agents/rs-evidence-triage.json (Research Studio 0.5.1) -->
