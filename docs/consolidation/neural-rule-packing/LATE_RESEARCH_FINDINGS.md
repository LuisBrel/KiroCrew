# Late Neural Rule Packing research retained for retirement

Source: `nibelung-vault/neural-rule-packing-lab`,
`integration/v1.10-consolidated-research` at
`b5092b978c66ab209409a730bb5c3e2bd77a4ca7`.

This is a compact preservation summary of useful late findings. It does not
promote the historical runtime or turn exploratory measurements into validated
general claims.

## Scientific-validity correction

The v1.11 audit found test-selection leakage in earlier adaptive tensor-budget
and probe-selector experiments: fixed sample splits were reused across donor
seeds and test accuracy influenced selection. Those affected results are
exploratory, not independent holdout confirmation. New seeds do not create a new
dataset. The replacement protocol separates validation-only selection from a
later evaluation phase. Stronger claims still require genuinely new protected
data/donors.

This correction is a durable rule for Venture Research: exact reproducibility
does not repair leakage, and a passing artifact-integrity test is not evidence
of statistical validity.

## Reuse and retention findings

v1.12/v1.13 tested reuse mechanisms on small CPU tasks. CERA matched rather than
beat a simpler frozen linear head on the reported rotated-digits target average.
A capability-fusion candidate improved rotated domains but lost clean-task
accuracy and failed the registered retention budget in all five v1.12 runs.
A later validation-only blend guard preserved a base fallback and admitted only
same-layout blends within per-domain tolerance. It is now adapted as
`model_research/retention_guard.py`. This remains a validation safeguard, not
an unseen-retention guarantee or permission to merge unrelated LLMs.

Nested-selection Wine experiments in v1.13 reported only small held-out changes
for selected head refits; the source explicitly warns against treating this as
strong evidence for a universal architecture.

## Training-efficiency findings

v1.16 reproduced four useful training-boundary defects:
- caller-owned mutable batch metadata can corrupt accounting;
- masked nonfinite logits can contaminate loss through later zero masking;
- invalid padded targets must not reach cross entropy;
- finite forward loss does not imply finite gradients before optimizer mutation.

Its right-padding reduction improved measured CPU update throughput in the
registered small decoder setup, but did not improve model capability and was not
an Apple/CUDA result.

v1.17 introduced an exact-objective selected/streamed vocabulary-loss reference.
For a synthetic 4,096-output stress case, the reported family-median full versus
streamed speed ratios were 1.196–1.422x; on the small 83-token vocabulary the
streamed path was slower for every family. A separate head-only 8,192-output
experiment reported median maximum process RSS of 504.57 MiB conventional versus
322.97 MiB streamed (~36% lower). These are Linux/CPU reference measurements,
not whole-model Mac memory or universal speed claims. The useful standalone
objective and batch-accounting mechanics are adapted as
`model_research/training_efficiency.py`.

## Architecture portfolio disposition

The late branch also contains structured operators, cached embeddings,
distribution selectors, fold recovery, goal curricula, Metal probes, scratch
decoders, routed experts and numerous experiment runners. They remain historical
hypotheses/evidence rather than active KiroCrew services. The active migration
keeps general mechanisms that transfer cleanly into Venture Research; it does
not copy every versioned experiment runner.

Important source conclusions retained:
- no universal architecture/operator winner was established;
- hardware availability is not hardware performance evidence;
- direct/materialized/frozen execution choices depend on batch and family;
- validation selection and protected evaluation must be separated;
- exact source/data/checkpoint identities and negative results are evidence;
- private/protected evaluation must not become an optimization oracle.

## Preservation boundary

The old repository remains the only verified complete remote carrier of its
162 branch refs and detailed historical evidence until a full mirror/metadata
backup is made on an authorized machine. This summary is intentionally not a
substitute for that backup.
