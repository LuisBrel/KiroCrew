# How to choose and switch working modes

Every project has one working mode. It decides whether the Studio records your own learning attempts or lets you plan delegated runs. Switching takes a few seconds and needs no model, network or KiroCrew. What a mode lets you *plan* is separate from what you *approve*: no mode starts a run on its own.

## Goal

Pick the mode that matches the work you are about to do, switch safely, and know what the switch does not authorize.

## Before you start

- Open a project. The **Working mode** control appears in the page header only when a project is selected.
- Know whether the project is archived. An archived project shows a banner telling you to restore it in **Data & recovery** before changing records.

## Steps

### Understand the three modes

1. **Learn by doing** is the default for every new project. You write each checkpoint attempt; the header hint reads *You attempt. Review. Revise.* Lessons, hints and worked examples are recorded as assistance.
2. **Assisted research** shows the same checkpoint view and the same hint. Assisted work is recorded and never becomes independent mastery.
3. **Autonomous research** is for delegated investigation. The hint reads *Agent outputs, no learner credit*. Runs produce drafts and records with explicit call and wall-clock budgets.

### Switch modes

1. In the page header, open **Working mode**.
2. Choose **Learn by doing**, **Assisted research** or **Autonomous research**.
3. Read the confirmation: *Mode changed. Existing runs are not started or cancelled by this change.*
4. The Studio moves you to the view that fits the mode: **Research runs** after choosing **Autonomous research**, otherwise **Learn by doing**.

### Work in Autonomous research

1. In **Learn by doing**, the page now reads **Delegate the investigation.** with **Plan a synthesis workflow** and **Inspect runs**.
2. In **Research runs**, **Plan an evidence-producing campaign** and **Plan a synthesis workflow** become available.
3. Each choice opens a planning dialog. Read the exact plan in **Approve this exact run?**, tick the acknowledgement and choose **Approve and start** only if you accept its scope.

### Return to learning

1. Switch **Working mode** back to **Learn by doing** or **Assisted research**.
2. Continue the checkpoint you left. Autonomous outputs stay in the record but give no learner credit.

## What you should see

- The header shows your mode and its hint.
- In a learning mode, the run-planning buttons in **Research runs** are disabled. Hover one to see why.
- In **Autonomous research**, saving an attempt, advancing a checkpoint and starting practice are refused.

### What switching does NOT authorize

- It does not start, pause or cancel a run. Help says so too: changing mode does not launch or stop a run.
- It does not approve anything. Every model call or experiment still needs its own **Approve and start**, and that approval *does not authorize publishing or arbitrary tool installation*.
- It does not turn autonomous output into learner progress, or assisted work into independent mastery.

## Common errors and fixes

- **Available in Autonomous research. Change Working mode at the top of the page to plan this run.** -- switch **Working mode** to **Autonomous research**, then plan again.
- **Switch to autonomous mode before planning an autonomous campaign.** -- the controller refused a campaign plan from a learning mode. Switch mode first.
- **Switch to a learning mode before submitting an attempt.** -- you tried to save an attempt in **Autonomous research**. Switch to **Learn by doing** or **Assisted research**.
- **Autonomous work cannot advance learner progress.** -- checkpoints advance only in a learning mode.
- **Switch to a learning mode for learner practice.** -- **Foundations & practice** tasks need a learning mode.
- **No Working mode control** -- choose a project first.

## Where to go next

- [Mentor and human review](MENTOR_AND_HUMAN_REVIEW.md)
- [Campaigns and synthesis](CAMPAIGNS_SYNTHESIS.md)
- [Run control and recovery](RUN_CONTROL_RECOVERY.md)
- [Navigate and focus](NAVIGATE_AND_FOCUS.md) and [the tutorial](../TUTORIAL.md)

<!-- Verified against: ui/app.mjs:30 (AUTONOMOUS_ONLY), 236 (mode-select, hints), 237 (archived banner), 245 (autonomous guide view), 251 (runs view gating), 416 (help shortcut note), 429 (approve checkbox), 615 (mode change toast and view switch); backend/engine.py:87, 95, 134; backend/learning.py:110; backend/planning.py:67; backend/store.py:208 (default mode guided) (Research Studio 0.5.1) -->
