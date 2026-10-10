# How to record a non-computational investigation and request a missing capability

In **Methods** you can record work that needs no computation (a proof, a screening record, a qualitative analysis or a replication observation) and ask for a tool, dataset, review or resource you do not have. Both are records of what you did or need; neither runs, certifies or installs anything. Each takes about 5 to 10 minutes and needs no model, network or KiroCrew account.

## Goal

Save an investigation record that documents your reasoning and its limits, and, if something is missing, a capability request that states the need, the cost and a safer alternative.

## Before you start

- A project is open. Its method pack was chosen at creation in **Method pack**: Computational investigation, Literature investigation, Systematic-review planning, Mathematical investigation, Qualitative-study planning, or Reproduction and replication.
- Save your protocol first: in **Methods**, fill in **Prospective protocol** and choose **Save protocol revision**.
- To cite sources in the record, add them in **Evidence** first.

## Steps

### Read the method pack

1. Open **Methods**. The side card lists your pack's requirements and what it does not claim.
2. Choose **Read the complete method pack** to open **Method procedure**.

### Record the investigation

1. Under **Prospective protocol**, choose **Record a non-computational investigation**.
2. In **Record the investigation**, set **Method artifact** to **Proof or derivation**, **Screening record**, **Qualitative analysis** or **Replication observation**.
3. Under **Definitions, reasoning, observations and conclusions**, write the work itself (at least 20 characters). For a proof, state definitions, assumptions and each intermediate step.
4. Under **Source**, tick the sources the work relies on, if any.
5. Under **What remains unverified or uncertain**, state what has not been checked. Choose **Save**.

### Request a missing capability

1. In the side card **A capability is missing?**, choose **Create a capability request**.
2. In **Request a missing capability**, fill in **Tool, data, review or resource**, **Why it is needed**, **Official source / provider**, **Cost and resource estimate**, **Required access and risks** and **Safer or cheaper alternative**.
3. Choose **Record request; do not install**.

## What you should see

- The investigation appears in **Methods** under the button as a record whose verification note reads "Operator-documented investigation, not an automatically verified proof or empirical result."
- In a project whose pack is not computational or replication, the guided checkpoint that would otherwise need an experiment accepts this record instead.
- The capability request appears in **Activity & diagnostics** under **Requests and imported records**, with the status badge requested. Nothing is installed, bought, or changed in any account.

## Common errors and fixes

- **Save a proof, screening or interpretive investigation record appropriate to this method.** -- Shown when you try to advance that checkpoint without an investigation record. Record one as above.
- **Complete an actual experiment first.** -- Computational and replication projects need a completed run at that checkpoint, not an investigation record. Use **Experiments**.
- **Not saved. Complete the required field:** followed by a field name -- Fill in that field. Every capability field is required.
- **No eligible records in the current snapshot. Add evidence first; older records are available in Data & recovery.** -- No sources exist yet. Add one in **Evidence**, or leave **Source** empty.
- **I need a different method pack** -- The pack is set when the project is created. Create a new project with the pack you need.

## Where to go next

- Screening decisions tied to your protocol: [SCREENING_CLAIM_SUPPORT.md](SCREENING_CLAIM_SUPPORT.md).
- Computational alternatives: [DOCKER_EXPERIMENT.md](DOCKER_EXPERIMENT.md) and [../TUTORIAL.md](../TUTORIAL.md).
- Guided checkpoints and modes: [MENTOR_AND_HUMAN_REVIEW.md](MENTOR_AND_HUMAN_REVIEW.md) and [WORKING_MODES.md](WORKING_MODES.md).
- Find requests later: [HISTORY_ACTIVITY_REFERENCE.md](HISTORY_ACTIVITY_REFERENCE.md).

<!-- Verified against: ui/app.mjs:249,259,394,425,437,441,512,517,580; ui/presentation.mjs:338-345; backend/engine.py:53-63,215-217,271-274; backend/api.py:149-151,187-194; method-packs/index.json (Research Studio 0.5.1) -->
