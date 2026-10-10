# How to improve the evidence-triage prompt safely

**Improve the harness** lets you replace this project's evidence-triage prompt with a better candidate, but only after a repeated comparison against a challenge suite you froze first, your promotion, and three trial uses you review by hand. No model weights, code, permissions or learner gates change. Allow about an hour. Evaluation and **Ask for a candidate** need the app inside KiroCrew with an advertised model.

## Goal

Promote a candidate prompt that beats the baseline on your frozen suite without regressions, observe three trial uses, and roll back if it fails.

## Before you start

- Record the failure you want to fix: a feedback, note, triage or report record.
- **Freeze the suite before the candidate.** A suite must predate the candidate it judges, and each suite serves one candidate.
- The model picker lists the models your KiroCrew advertises; check which one is selected before you approve.

## Steps

### 1. Freeze a challenge suite

1. Open **Improve the harness** and choose **Create a challenge suite**.
2. In **Freeze a prospective challenge suite**, give the **Suite name**, the **Case author/reviewer**, and explain how the cases were built independently (at least 40 characters).
3. Paste 4–24 cases into the JSON field and choose **Freeze suite**.

Each case needs exactly these seven fields. `access` is `metadata`, `abstract`, `full_text` or `provided_material`; `expected` is `supported`, `contradicted` or `insufficient`; `critical` is `true` or `false`; `rationale` is at least 10 characters. Use at least two distinct `expected` values and at least one critical case. Do not copy the bundled regression cases.

```json
[
  {"claim": "Doubling sample size halves the standard error.", "access": "provided_material", "passage": "The standard error falls with the square root of n.", "expected": "contradicted", "critical": true, "rationale": "Halving needs four times the sample, not double.", "source": "Written by the reviewer for this suite"},
  {"claim": "The trial reduced mortality.", "access": "metadata", "passage": "Title: A randomized trial of drug X.", "expected": "insufficient", "critical": true, "rationale": "A title alone cannot establish an outcome.", "source": "Written by the reviewer for this suite"},
  {"claim": "Model A outperformed model B on accuracy.", "access": "full_text", "passage": "Model A reached 91% accuracy; model B reached 84%.", "expected": "supported", "critical": false, "rationale": "The passage states both values directly.", "source": "Written by the reviewer for this suite"},
  {"claim": "The survey covered all EU countries.", "access": "abstract", "passage": "Respondents came from twelve EU member states.", "expected": "contradicted", "critical": false, "rationale": "Twelve states is not all member states.", "source": "Written by the reviewer for this suite"}
]
```

### 2. Write or ask for a candidate

- **Write a candidate**: describe the failure it fixes, list the record IDs, write the prompt and choose **Save candidate, not deployment**.
- **Ask for a candidate**: list the record IDs, choose the model and **Review proposal-generation plan**, then approve. The `rs-methodologist` agent drafts one candidate; it cannot activate it.

### 3. Run the repeated evaluation

1. On the candidate card, choose **Plan a repeated baseline/candidate evaluation**.
2. In **Compare the exact candidate**, pick your **Challenge suite**, **Independent repetitions (2–3)**, the ceilings and the model. **Public regression only** is for diagnostics and can never qualify a promotion.
3. Choose **Review evaluation plan** and approve. The budget is 16 public calls plus 2 × cases × repetitions (32 for four cases twice).

### 4. Promote, review three trials, roll back

1. If the card shows **Eligible for human review**, choose **Review promotion**. In **Approve a scoped canary?**, give your reason, tick the acknowledgement and choose **Promote exact candidate**.
2. Use **Request evidence triage** in **Evidence** as usual. Each use appears under **Canary decisions waiting for judgment**; choose **Review this trial output**, pick **Acceptable**, **Semantic failure** or **Uncertain**, explain and choose **Record semantic review**. Three acceptable reviews complete the canary.
3. To restore the previous prompt, choose **Roll back active candidate**, give a reason and choose **Roll back**.

## What you should see

- Eligibility needs every critical case passed on every repetition, no case where the baseline passed and the candidate failed, valid candidate outputs, no public regression, and a higher candidate total.
- A **Semantic failure** review rolls the prompt back automatically. **Uncertain** earns no successful use.

## Common errors and fixes

- **"Cases must be a JSON array."** — wrap the cases in `[ ]` and check the JSON.
- **"Provide 4–24 independent challenge cases."** / **"Include at least one critical failure case."** / **"Include at least two distinct expected decisions."** — fix the suite.
- **"Challenge cases must not duplicate each other or a bundled regression case."** — write new cases.
- **"Create the independent challenge suite before proposing the candidate."** — freeze a fresh suite, then create a new candidate.
- **"This challenge suite was used for another candidate. Use fresh independent cases rather than tune repeatedly against it."** — freeze a new suite.
- **"This evaluation did not make the candidate eligible for promotion."** — revise the candidate; do not tune against the same suite.
- **"Evaluate again; this comparison expired."** — evaluations older than seven days must be re-run.
- **"Review the prior canary output semantically before another use."** — review the pending trial first.

## Where to go next

- [Evidence triage](EVIDENCE_TRIAGE.md) · [Run control and recovery](RUN_CONTROL_RECOVERY.md)
- [GUI guide](../GUI_GUIDE.md) · [Known limitations](../KNOWN_LIMITATIONS.md)

<!-- Verified against: ui/app.mjs:31-32,254,439-441,445,519-521; ui/extensions.mjs:35,41-43,90-95,108-110; backend/improvement.py:13-29,58-127; backend/planning.py:30-34,79-92; backend/jobs.py:203-230; agents/rs-methodologist.json (Research Studio 0.5.1) -->
