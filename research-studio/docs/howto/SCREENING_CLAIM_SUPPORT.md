# How to record screening decisions and review claim support

In **Documents & review**, a screening decision records whether a source meets your protocol's inclusion rule, and a claim-support review records your judgment of whether exact passages support a claim. Both are human attestations: the app never infers either. Each takes about 5 minutes and needs no model, network or KiroCrew account.

## Goal

Record a reasoned include, exclude or uncertain decision for a source, and a supported, contradicted or insufficient judgment for a claim, so that the manuscript checks can see them.

## Before you start

- A protocol is saved. In **Methods**, fill in **Prospective protocol** and choose **Save protocol revision**. Screening is tied to a protocol.
- For screening, a source exists in **Evidence**. For full-text screening, the source must already carry an inspected passage and its location (see [IMPORT_DOCUMENTS_PASSAGES.md](IMPORT_DOCUMENTS_PASSAGES.md)).
- For a support review, a claim exists that links the source the passage came from (**Evidence** → **Link a claim to evidence**).
- Save all the passages you need first. Saving a passage changes the project scope, which makes an earlier support review stale.

## Steps

### Record a screening decision

1. Open **Documents & review**. Under **Screening and evidence review**, choose **Record a screening decision**.
2. Pick the **Source** and the **Protocol**. Use the latest protocol; a decision made against an older one shows as stale.
3. Set **Stage** to **Title and abstract** or **Full text**. Full-text screening is your attestation that you inspected the full text.
4. Set **Decision** to include, exclude or uncertain.
5. Enter the **Reviewer** and, under **Eligibility rule and reasoning**, the rule you applied and why (at least 10 characters). Choose **Save screening decision**.

### Review claim support

1. In the same card, choose **Review claim support**.
2. Pick the **Claim**. Under **Relevant recorded passages**, select the passages that bear on it (hold Ctrl or Cmd to select several).
3. Set **Evidence relation** to supported, contradicted or insufficient.
4. Enter the **Reviewer** and answer **How does the evidence match or fail to match this exact claim?** (at least 20 characters). Name the passage, the scope it applies to, and why.
5. Choose **Record support review**.

## What you should see

- Under **Screening and evidence review**, one row per source and stage: the short source ID, the stage, the decision badge, and "conflict" or "stale" when they apply.
- When two reviewers disagree, the row shows unresolved with "conflict". Disagreements are never resolved for you, and every decision stays in history.
- In **Manuscript**, **Check provenance links** stops warning "No explicit claim-support review is recorded." for that claim. It warns "Evidence or claim changed since semantic review." if the claim, its linked records or the project scope changed afterwards, and "Latest review does not support this claim." when your latest decision is not supported.

## Common errors and fixes

- **Inspect the full-text material before full-text screening.** -- Save a passage from the source first, or screen at **Title and abstract**.
- **Passages must come from this claim's linked sources.** -- Link the passage's source to the claim in **Evidence**, or deselect that passage.
- **Inspect a passage or link an execution before supporting/contradicting a claim.** -- Select a passage, link a run to the claim, or record insufficient.
- **Not saved. Complete the required field:** followed by a field name -- Fill in that field; the reason and rationale have minimum lengths.
- **A row shows "stale"** -- The source or protocol changed after the decision. Record the decision again against the current protocol.
- **Pause or cancel active work first.** -- A support review is refused while a job is running. Wait, or pause or cancel it in **Research runs**.

## Where to go next

- Ask a model for an advisory second opinion first: [EVIDENCE_TRIAGE.md](EVIDENCE_TRIAGE.md).
- Record a screening protocol or other non-computational work: [NON_COMPUTATIONAL_RECORDS.md](NON_COMPUTATIONAL_RECORDS.md).
- Write sections that cite reviewed claims: [DRAFTED_SECTIONS_VENUE.md](DRAFTED_SECTIONS_VENUE.md) and [../TUTORIAL.md](../TUTORIAL.md).
- Interface overview: [../GUI_GUIDE.md](../GUI_GUIDE.md).

<!-- Verified against: ui/extensions.mjs:24-27,44-45,84-85; ui/app.mjs:43,48,249,474-488; ui/presentation.mjs:330-337; backend/evidence.py:76-140; backend/exports.py:36-45; backend/admission.py:31-35; backend/engine.py:276-283 (Research Studio 0.5.1) -->
