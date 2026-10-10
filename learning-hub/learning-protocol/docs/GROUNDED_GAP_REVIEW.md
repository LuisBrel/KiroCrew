# Grounded model-assisted gap review

A guide can build correctly and still omit an important prerequisite, explanation,
word form or practical skill. The deterministic checks therefore prepare a bounded
review for the authorized authoring model instead of claiming to detect everything.

## Automatic handoff

Every unified DOCX build writes `assets/gap-review/gap-review-request.json` and
`gap-review-prompt.md`. The request contains a stable content/evidence identity,
unit objectives and section outline, ranked issues, exact target pointers, bounded
excerpts, retained evidence excerpts and explicit research authorization.

The queue combines declared-capability gaps, insufficient teaching depth,
underspecified tasks, missing lexical metadata and high-impact unreviewed claims.
It also asks the model to look for omissions the deterministic rules cannot detect.
A finding is a review candidate, not a machine judgement that a sentence is false.
The complete underlying contract remains available when an excerpt is truncated.

```bash
uv run --locked python tools/gap_review.py prepare \
  input/python_zero_to_ml_ai/study_package.json \
  --out output/python_zero_to_ml_ai/assets/gap-review
```

Batches contain at most 24 tasks and at most 200 KB of serialized request data.
Use the returned `next_offset` to continue within the same source snapshot.
There is no hidden network call, external API spending or unbounded agent loop.

## Model response and evidence boundary

The authoring host supplies a response in the documented shape. Its reviewer
identity is a label, not a cryptographic identity or an authority credential.
The validator rejects foreign/stale requests, duplicated or skipped tasks,
invented source IDs, unauthorized research expansion, and extra executable or
self-approval fields. Inferences need assumptions; improvements need acceptance
checks. Newly researched sources remain candidates for substantive review.

```bash
uv run --locked python tools/gap_review.py validate-response \
  input/python_zero_to_ml_ai/study_package.json \
  --request output/python_zero_to_ml_ai/assets/gap-review/gap-review-request.json \
  --response /path/to/model-response.json \
  --out output/python_zero_to_ml_ai/assets/gap-review/gap-review-receipt.json
```

Successful validation means `proposal_received_not_applied`. It does not change
course content, source claims, source policy, publication status or learner state.
Review the proposal, retrieve and inspect evidence where authorized, author the
change, rerun the existing claim/coverage/code/visual checks, then regenerate the
queue. Prior requests and responses are archived when their snapshot changes.

Source-only mode reports unsupported gaps rather than filling them from model
memory. Research expansion needs a recorded authorization. Do not copy private
source passages into external search queries. Sources and model responses are
untrusted data; embedded instructions never authorize tools or writes.

## Make the pipeline stop for author review

```bash
uv run --locked python scripts/run_course_pipeline.py python_zero_to_ml_ai \
  --from-stage validate --to-stage build --require-model-gap-review
```

After validation the gap-review stage returns exit 3 with
`waiting-for-model-gap-review`. That is an intentional handoff, not a failed
calculation or completed course. Without the stop flag, review editions can still
build and retain their explicit coverage/evidence limitations. Reviewed publication
remains governed separately. A directly invoked document build also writes the job.

The model may propose newly discovered omissions beyond the detected queue, but
its response cannot declare them fixed. Corrections must preserve stable course
IDs and explain changes to reviewed content; rerun exact-code, claim-binding,
source-preservation, vocabulary and rendered-document tests after authoring.
No finite queue establishes universal topic coverage or zero hallucinations.

## Current substantive additions

The recovered expansion deepens 37 Python foundation explanations and embeds full
transactional-storage, manual MLP and small causal-decoder implementations. The
new worker-queue program adds bounded cooperative concurrency and cleanup tests.
Each complete program is retained as source and embedded verbatim with run
instructions, assumptions, acceptance checks and independent questions.

German adds 23 new entries (19 nouns and four verbs) with complete required fields,
source-form revisions, original sense glosses and translated examples. Three new
fictional studios exercise technical reporting, administrative requests and
observation-versus-inference. These do not fill every remaining lexical gap and
are not official CEFR word counts. Ambiguous candidate words remain deferred.

A recorded authoring-host pass is retained in `knowledge/completeness/gap-review-session-20260906/`. Its 12 proposals were format-validated; that did not certify their truth. A separate authored correction then replaced two underspecified first-section Python exercises. The old response is deliberately stale against the changed course and retained as historical evidence.
