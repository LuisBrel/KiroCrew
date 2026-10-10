# Model knowledge, source evidence and research

The language model is a capable author and reasoning assistant, not a source of
verified facts. Use its knowledge to suggest explanations, prerequisite gaps,
analogies, comparisons, diagrams, examples, possible errors and search questions.
Do not treat fluent wording, model confidence or repeated agreement as evidence.
No supported mode promises zero hallucinations or universal factual completeness.

## Respect the requested basis

**Source-only (default for studying supplied material).** Preserve the supplied
terminology, structure, framing and level of detail. Explain what those materials
support. Do not silently fill gaps, correct a source from memory or replace its
position with a preferred account. Record what is missing. A supplied document
can itself be wrong; attribution is not a declaration that its claim is true.

**Verified expansion (explicit learner request).** Research, verify, compare or
expand when authorized, retaining a record of the request. Keep additions separate
from source-derived teaching. A correction is a visible comparison of the original
statement and the alternative evidence; it is not an invisible rewrite. Do not
infer permission for web research merely because browsing tools are available.

## Useful model contributions

| Contribution | Evidence treatment |
|---|---|
| Restating supplied teaching | Trace to the actual passage; preserve its meaning and boundaries |
| Suggested factual addition from model memory | Candidate until supporting material is retrieved and reviewed |
| Mathematical derivation | Show assumptions and intermediate work; check with an independent oracle where feasible |
| Curriculum order or analogy | Label as authored synthesis/inference, not a mandated official order |
| Dialogue, toy data, exercise or drawing | Label as authored/fictional/synthetic; check answers and assumptions |
| Current API, exam rule, policy or statistic | Consult an appropriate current primary source; record edition and expiry |
| Uncertain or conflicting statement | Retain uncertainty and both relevant accounts; do not average or hide the conflict |

## Research loop

1. Scope the claim and distinguish fact, inference and example. Include what could
   disprove it, narrow it or reveal a mistaken assumption.
2. Search only when permitted and useful: missing evidence, uncertainty, changed
   software/standards, empirical values, official assessments or conflicting accounts.
   Prefer official documentation and primary research; seek counterevidence too.
3. Use built-in search/browser tools through the authorized host. Do not transmit
   private excerpts, identities or complete files as search queries without permission.
4. Open the actual source. Search-result snippets and model-generated citations
   are discovery aids, not sufficient support. Inspect adjacent qualifiers, methods,
   tables or figures where they determine the claim's meaning.
5. Record the source identity, owner, edition, access date, rights and exact location.
   Retain a legally permissible excerpt in `input/<course>/evidence/`, with a checksum.
   A checksum proves consistency with the retained bytes, not publisher authenticity.
6. Bind the proposed claim to its exact course field and the evidence lines. Review
   whether the passage actually supports that wording and scope. Relevant-looking
   vocabulary and a real URL are not enough. Record the review and limitations.
7. Independently test executable examples and calculations when appropriate. A passing
   toy program is not evidence that a full model, deployment or causal claim works.
8. Revisit contradictions and failed checks. Narrow, mark disputed/unverified, or
   withhold a claim rather than upgrading confidence to fill a gap.

## Claim ledger

`study_package.json` may contain `grounding` using
`tools/schemas/claim_evidence.schema.json`. The canonical template requires it for
new authored guides. Existing contracts are migrated as **partial**, never approved
by filling metadata. `tools/claim_evidence.py` verifies:

- exact claim targets and hashes of their surrounding teaching fields;
- confined, bounded UTF-8 evidence snapshots and file hashes;
- real line ranges and exact excerpt membership;
- recorded reviewer decisions bound to the claim and evidence;
- explicit inference reasoning, assumptions and counterexample/check questions;
- authorized external research, edition labels and freshness dates;
- field-level review coverage, stale records and unresolved disagreements.

The reviewer still decides semantic support. The validator does not independently
prove entailment, identify all implicit claims, authenticate a publication, or
establish absolute truth. Field coverage is a conservative review inventory, not
a measured recall score over every possible factual claim. A dishonest or mistaken
reviewer can still make a bad judgement. Consequential claims require competent
independent review, not the author grading its own confidence.

## Commands and no-surprise behavior

```bash
uv run --locked python tools/grounding_cli.py init input/new_course/study_package.json
# Inspect the proposed source-only ledger; write only with --apply.
uv run --locked python tools/grounding_cli.py init input/new_course/study_package.json \
  --mode verified_expansion --authorization 'Explicit learner research request' --apply
uv run --locked python tools/grounding_cli.py inventory input/new_course/study_package.json
uv run --locked python tools/grounding_cli.py audit input/new_course/study_package.json
uv run --locked python tools/grounding_cli.py research-queue input/new_course/study_package.json
uv run --locked python tools/grounding_cli.py audit input/new_course/study_package.json --require-reviewed
```

These commands do not browse, execute source code, launch a model, or change learner
state. The queue contains review targets, not an automatic transmission of private
course content. Editing source content invalidates its bound evidence; re-review
it rather than mechanically rewriting hashes to preserve an approval.

## Rendering and release

The single guide includes an evidence-status notice and selected support records.
Source support, inference, example, unverified claim and dispute have distinct labels.
The technical report and remaining review queue stay inside `assets/`.

Draft/review export may proceed with a clearly disclosed partial review, but a
malformed or falsely claimed complete ledger blocks it. Learner-runtime publication
of a unified guide additionally requires complete declared evidence review and the
existing visual/render gates. No-artefact curriculum operations remain a separate
workflow and do not certify a study guide. A partial migrated guide remains useful
learning material; its appearance must not imply that every claim was checked.

The old `research_sources.json` remains a source-discovery and curriculum manifest.
Its validator checks metadata only, not passage support. It is deliberately not
silently promoted into the stronger evidence ledger.

## Research basis for this design

NIST AI 600-1 (Generative AI Profile) treats confabulation as a risk to manage,
not a solved property. Gao et al., *Enabling Large Language Models to Generate
Text with Citations* (ALCE, 2023), evaluate fluency, correctness and citation quality
separately. These references motivate the separation here; they do not certify our
implementation or supply a benchmark result for it.

- https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-generative-artificial-intelligence
- https://arxiv.org/abs/2305.14627

Consulted 2026-09-06. No claim that this custom implementation reproduces those studies.

## Priority review and related context

Use `grounding_cli.py priorities` to triage unregistered high-impact fields, including
formula/answer text, grammar table rows/notes and assessment signals. The queue is
not a claim extractor or truth score. A reviewed answer may bind additional question,
table or formula context through `target.context`; changes invalidate the record.
See `docs/PRIORITY_REVIEW_AND_CI.md` and the finite correction/oracle manifests for
the first targeted pass. The complete course collection remains only partially reviewed.
