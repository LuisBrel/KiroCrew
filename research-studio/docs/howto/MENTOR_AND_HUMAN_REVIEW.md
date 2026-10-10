# How to get mentor review or record a human review

After you save a checkpoint attempt you can ask the mentor (agent `rs-mentor`) for formative feedback, or record feedback from a human reviewer. Each takes about five minutes. Mentor review needs Research Studio inside KiroCrew, an advertised model and your approval of one bounded call. A human review needs no model or network.

## Goal

Get criterion-by-criterion feedback on a saved attempt, read it under **Review and iterate**, and use it to revise and advance.

## Before you start

- Work in **Learn by doing** or **Assisted research**. See [Working modes](WORKING_MODES.md).
- Write your attempt under **Your attempt** and choose **Save my attempt**. The review buttons stay disabled until you do, because reviews read the saved attempt, not unsaved text.
- For mentor review, open the app in KiroCrew. The standalone controller cannot list KiroCrew models.

## Steps

### Request mentor review

1. Under your saved attempt, choose **Ask the mentor to evaluate**.
2. The **Choose a configured mentor model** dialog opens. This prepares a plan only.
3. Under **Model for mentor feedback**, pick a model. The model picker lists the models your KiroCrew advertises; check which one is selected before you approve. **Auto — Kiro chooses per task** lets Kiro choose; it is not the host default.
4. Set **Maximum output tokens for this call (1,000–16,000)**. A higher ceiling allows a longer reply; it does not improve quality or fix provider access.
5. Choose **Review mentor plan**.
6. In **Approve this exact run?**, read the action, the destinations, the validity (scope and expiry) and, under **Review the exact inputs and limits**, the exact inputs. The plan allows one model call.
7. Tick the acknowledgement and choose **Approve and start**.

### Read and use the feedback

1. When the run finishes, **Review and iterate** shows a summary, a table of **Criterion** and **Assessment** scores out of 4, and a **Transfer question:**.
2. Revise your attempt if needed and save it again.
3. Write what you revised or what remains uncertain, tick the acknowledgement and choose **Accept review and advance**.

### Record an external human review

1. Under your saved attempt, choose **Record an external review**.
2. In **Record an external reviewer’s feedback**, enter **Reviewer name/role** and a **Review summary**.
3. For each rubric criterion, give a score (0–4) and a **Rationale for** that criterion.
4. Adjust **Next question** if the reviewer suggested one, then submit the form.
5. The review appears under **Review and iterate** as an operator-entered external review.

## What you should see

- The mentor's feedback is recorded as model feedback and marked provisional.
- An external review is recorded under the reviewer name you typed; the app does not verify who they are.
- Both are guided practice, not independent mastery. The structural check, model and external feedback never become a mastery score.

## Common errors and fixes

- **Save your attempt first. Reviews read the saved attempt, not unsaved text.** -- choose **Save my attempt**, then retry.
- **The standalone controller cannot list KiroCrew models. Open the app in KiroCrew to choose an advertised model.** -- open Research Studio inside KiroCrew, or record an external review instead.
- **Models unavailable** or **KiroCrew returned no selectable models. Check the configured backend, then retry.** -- check your KiroCrew model configuration, then choose **Retry model list**.
- **Model feedback did not cover the complete rubric.** or **Rubric names/scores did not match.** -- the reply was rejected and nothing was recorded as feedback. Plan a new request, or record an external review.
- **Switch to a learning mode before submitting an attempt.** -- switch **Working mode** away from **Autonomous research**.
- **Mentor chat answered but nothing was saved** -- native chat is supplemental. **Create native project link** (or **Open native mentor session** once linked) opens a KiroCrew chat with the mentor, but chat does not save attempts, approvals or reviews. It is not file-isolated, so do not paste private data into it. Use **Ask the mentor to evaluate** for a recorded review.

## Where to go next

- [Foundations and practice](FOUNDATIONS_PRACTICE.md)
- [Learning record and portfolio](LEARNING_RECORD_PORTFOLIO.md)
- [Native link, models and chat](NATIVE_LINK_MODELS_CHAT.md)
- [Known limitations](../KNOWN_LIMITATIONS.md)

<!-- Verified against: ui/app.mjs:29 (SAVE_ATTEMPT_FIRST), 172-180 (modelField), 246 (guide view buttons, Review and iterate, native card), 416 (help chat text), 427 (feedback-model dialog), 429 (plan dialog), 446 (external dialog), 507-509 (attempt, feedback plan max_calls 1, advance); ui/presentation.mjs:6 (NATIVE_CHAT_WARNING); backend/jobs.py:149-160 (feedback kind, rs-mentor call, rubric checks); backend/engine.py:95, 120-129 (external_feedback); agents/rs-mentor.json:2,5-6 (Research Studio 0.5.1) -->
