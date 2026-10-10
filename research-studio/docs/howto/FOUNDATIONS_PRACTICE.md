# How to practise a foundation module

**Foundations & practice** lets you build a prerequisite skill with short formative tasks. There are 24 learning modules, each with its own prerequisites. A task takes 5–15 minutes. It needs no model, network or KiroCrew: tasks are generated and checked locally.

## Goal

Pick the module you need next, study it, attempt a task, and read the checked result honestly, with any assistance recorded.

## Before you start

- Open a project in **Learn by doing** or **Assisted research**. Practice is refused in **Autonomous research** ([Working modes](WORKING_MODES.md)).
- Open **Foundations & practice** under **Your workspace** in the sidebar.

## Steps

### Choose a module

1. Under **Build the next capability.**, open **Learning module** and choose one.
2. Read the status badge and the line under it: **Prerequisites:** lists what the module builds on, and **Pending:** lists those you have not yet practised.
3. Optional: choose **Study the explanation** or **Read the worked example**. Opening either is recorded as assistance.
4. Read the **Self-check** questions.

### Start a task

1. Under **Try a formative task**, choose **Start a new task**.
2. If prerequisites are pending, first write a **Prerequisite override reason (only needed when prerequisites are pending)**. It must be at least 20 characters. Otherwise practise the missing modules first.

### Attempt it

1. Read the problem under **Your current practice**.
2. If you are stuck, choose **Request a hint**. As a last resort, **Show solution; record assistance**. Both are recorded on this task.
3. Enter **Your numerical answer or fraction**, or pick from **Your selected answer** for a choice item.
4. Under **Show the method, intermediate steps, and your check**, write your working.
5. Set **Confidence before checking (0–100)** and, under **Help outside this task**, choose **None declared** or **I used external help**.
6. Choose **Submit my attempt**.

### Withdraw instead

1. To drop an open task, choose **Withdraw this task**.
2. In **Withdraw the open practice**, answer **Why withdraw this task?** and choose **Withdraw; retain history**. The task stays in history.

## What you should see

- **Latest recorded feedback** with **Limited check passed** or **Revise the method**, plus **Assisted** or **No assistance declared**.
- A diagnostic, the worked solution and **Next heuristic review:** with a date.
- **Suggested next work**: scheduled revisits first, then modules whose prerequisites are ready.
- Only the numerical or selected answer is checked. Your reasoning is saved, not graded.
- Revisit spacing is a transparent heuristic (1, 3, 7, 14, 30, 60 days), not a fitted memory model. A choice item can repeat, so you can memorize it; a new task tests transfer.

## Common errors and fixes

- **Practise the missing prerequisites, or explicitly document why to proceed** -- the message ends with the pending modules. Practise them, or write an override reason of 20 or more characters.
- **Switch to a learning mode for learner practice.** -- switch **Working mode** to **Learn by doing** or **Assisted research**.
- **Curriculum is unavailable.** -- the module list did not load. Reload the app; if it persists, check the installation ([operations](../OPERATIONS.md)).
- **Start a new task shows the same task again** -- a module keeps one open task. Answer or withdraw it first.

## Where to go next

- [Learning record and portfolio](LEARNING_RECORD_PORTFOLIO.md)
- [Mentor and human review](MENTOR_AND_HUMAN_REVIEW.md)
- [Navigate and focus](NAVIGATE_AND_FOCUS.md)
- [Known limitations](../KNOWN_LIMITATIONS.md)

<!-- Verified against: ui/extensions.mjs:1 (EXTRA_NAV), 18-23 (practice view), 50 (withdraw dialog), 62 (withdraw submit), 115-117 (module access, hint/solution); ui/presentation.mjs:48-55 (GROUPS, VIEW_META); backend/learning.py:95-118 (recommendations, spacing, start, override length, mode check, open task reuse), 197 (score_scope); curriculum/modules.json (24 modules with prerequisites) (Research Studio 0.5.1) -->
