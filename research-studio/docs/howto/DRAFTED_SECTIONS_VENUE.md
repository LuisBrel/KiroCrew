# How to request a drafted section and record a venue checklist

In **Manuscript** you can ask the `rs-writer` agent for a provisional section draft built only from the evidence you approve, then review it and adopt it as your own section revision. You can also record what a target venue requires. A draft takes about 5 minutes and needs the app inside KiroCrew with an advertised model; the venue checklist needs neither a model nor a network.

## Goal

Adopt a reviewed, evidence-linked draft as a section revision, and keep a venue and policy checklist beside the manuscript.

## Before you start

- Record evidence-linked claims in **Evidence** first. Without any claim, only **Methods**, **Limitations** and **Disclosures** can be drafted.
- The model picker lists the models your KiroCrew advertises; check which one is selected before you approve.
- A model draft is recorded as assistance, not as your independent writing.

## Steps

### Request and adopt a draft

1. Open **Manuscript** and choose **Request an evidence-linked draft**.
2. In **Request a provisional section draft**, choose the **Section** and the model, then choose **Review drafting plan**.
3. In **Approve this exact run?**, check the evidence records the draft may use under **Review the exact inputs and limits**. Tick the acknowledgement and choose **Approve and start**.
4. When the run finishes, return to **Manuscript**. The draft card is labelled "model suggestion" and says it is not adopted.
5. Read it against its linked claims and runs. Choose **Review and adopt this draft**.
6. In **Adopt this exact draft?**, write **Your review and remaining limitations** and choose **Adopt as a new section revision**.
7. Edit further if needed, then choose **Check provenance links**.

### Record a venue checklist

1. Under **Publication preparation**, choose **Record a venue checklist**.
2. Fill in **Venue name**, **Official venue URL**, **Official author / AI / sharing policy URL**, and **Scope, review, fees, rights, disclosures and remaining requirements**. Check each one with the venue itself.
3. Save the form. The record appears with the badge **No submission**.

## What you should see

- The adopted section is a new revision; the original suggestion stays in history.
- The draft cites only claim and run IDs from the approved context.
- A venue record is for planning only. Nothing is submitted or published.

## Common errors and fixes

- **"Record evidence-linked claims before drafting this section."** — link a claim in **Evidence**, or draft Methods, Limitations or Disclosures.
- **"The draft cited a record not included in the approved context."** — the draft was refused; plan again or try another model.
- **"The draft hash does not match."** — the draft changed after you opened it; reopen it and review again.
- **"Save a venue/policy checklist first."** — the later guided checkpoint needs a venue record.

## Where to go next

- [Tutorial: write the manuscript](../TUTORIAL.md) · [Screening and claim support](SCREENING_CLAIM_SUPPORT.md)
- [Mentor and human review](MENTOR_AND_HUMAN_REVIEW.md) · [GUI guide](../GUI_GUIDE.md) · [Known limitations](../KNOWN_LIMITATIONS.md)

<!-- Verified against: ui/app.mjs:252,428,431-432,438,515,528-529; backend/planning.py:86-88; backend/jobs.py:186-201; backend/engine.py:64,195-206; agents/rs-writer.json (Research Studio 0.5.1) -->
