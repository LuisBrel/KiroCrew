# How to keep your learning record, transfer reviews and portfolio

The Studio keeps what you learned separate from what you researched. **Learning record** holds independent assessments and your assistance history; a new-task review records a named reviewer's judgment; the portfolio summarizes practice across your projects. Each takes a few minutes and needs no model, network or KiroCrew. The app records evidence; it never certifies competence.

## Goal

Record an unseen-task assessment, add a reviewer's judgment, and see your practice across projects without mixing assisted and unassisted work.

## Before you start

- Open a project. For transfer reviews and the portfolio, also open **Foundations & practice**.
- Be honest about assistance. Conditions are self-declared; nothing checks them.

## Steps

### Record an independent assessment

1. Open **Learning record** under **Your workspace**.
2. Under **Independent practice and transfer**, read the **Transfer task**. It starts as the current checkpoint's transfer question; edit it if you are using another task.
3. Write **Your answer** without looking at earlier work.
4. Set **Assistance received** to what you actually used, and **Confidence before feedback (0–100)**.
5. If a reviewer assessed it, fill **Reviewer (optional)**, **Reviewer score 0–4 (optional)** and **Reviewer rationale (required for a score)**.
6. Choose **Record assessment**.

### Record a reflection

1. Choose **Record a reflection or next action**.
2. In **Record a research decision**, choose a **Note type** and describe what happened, why it matters and the next action.

### Record a new-task (transfer) review

1. In **Foundations & practice**, choose **Record an independent-task review**.
2. In **Record a new-task review**, choose the **Module** and describe the **New task and assessment conditions**.
3. Enter the **Learner answer**, the **Reviewer name/role** and a **Task-specific rubric**.
4. Set **Rubric score (0–4)**, **Assistance**, and write the **Evidence supporting the assessment**.
5. Choose **Record the review**.

### Review your portfolio across projects

1. In **Foundations & practice**, choose **Review practice across my projects**.
2. **Practice across retained projects** lists each module you have attempted, with its checks, project count, current unassisted correct checks, days observed, and assisted, incorrect and earlier-curriculum checks.

## What you should see

- Under **Your evidence of learning**, each assessment with its assistance, its score (or *Not assessed*) and **Review due:**, a revisit date three days out.
- **Assistance history** with your most recent recorded hints, explanations and examples, by checkpoint.
- The badges **Assistance never disappears** and, on the checkpoint view, **Independent competence: not certified**.
- Portfolio counts that keep assisted checks apart from unassisted ones.

## Common errors and fixes

- **Reviewer score saved without a rationale** -- a score needs **Reviewer rationale (required for a score)**. Add one, or leave the score blank.
- **Portfolio shows no modules** -- it lists only modules with attempts. Complete a task in **Foundations & practice** first ([Foundations and practice](FOUNDATIONS_PRACTICE.md)).
- **Assessment looks "unverified"** -- by design. The software does not certify reviewer identity, independence or task novelty.
- **No independent assessment recorded.** -- you have not saved one yet. Follow the first phase above.

## Where to go next

- [Foundations and practice](FOUNDATIONS_PRACTICE.md)
- [Mentor and human review](MENTOR_AND_HUMAN_REVIEW.md)
- [Backup, archive and erase](BACKUP_ARCHIVE_ERASE.md)
- [Known limitations](../KNOWN_LIMITATIONS.md) and [the tutorial](../TUTORIAL.md)

<!-- Verified against: ui/app.mjs:246 (Independent competence badge), 253 (learning view), 440 (note dialog), 518 (assessment.save); ui/extensions.mjs:23 (transfer/portfolio buttons), 51-52 (portfolio and transfer dialogs), 63 (transfer.review), 121 (portfolio request); ui/presentation.mjs:48-55 (GROUPS, VIEW_META); backend/api.py:187-194 (/projects/{pid}/learning); backend/learning.py:95-104, 229 (Research Studio 0.5.1) -->
