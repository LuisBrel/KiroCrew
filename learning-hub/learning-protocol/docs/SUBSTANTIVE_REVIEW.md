# Substantive review and proofread-repair pass — 2026-09-07

## Evidence recovered, not fabricated

The previous bounded local-model job completed. Its original 417 review packets
cover Computer Vision (18), Python (38) and German A1–B2 (361). The inventory
includes lesson text, exercise answers, lexical data, table/diagram labels and
numeric values, including repeated render projections. It is not a count of
independently verified factual claims.

Three rejected responses were re-screened as 24 single-record packets. One
additional evidence-basis violation was rejected and re-screened with a schema
that disallows claiming supplied evidence where no passage is present. Original
failed responses remain in the private audit archive. All original packets now
have validated response coverage; that only establishes the response contract.

The second reviewer was a separately loaded local Qwen2.5 7B Instruct instance,
with no tool, source-write, network or paid-provider authority. Eight suggestions
were adjudicated by reading their original context. Seven were false positives,
including misread negations and a correct commutative addition. One teaching
clarification was accepted: a concrete frozen-versus-fine-tuned parameter example.
The no-findings responses are not correctness certificates or a detection benchmark.

The compact adjudication and exact snapshot identifiers are in
`knowledge/completeness/second-review-adjudication-20260907.json`. CV and Python
were then changed by separately journaled repairs; their previous model receipts
must not be silently relabelled as review of the changed files. No learner or
whole-course approval state was promoted.

## Repairs integrated into the canonical generator

Computer Vision now distinguishes the pupil opening from iris regulation, corrects
an obsolete f-versus-d diagram caption, and states when bit-packed byte-equivalent
payload must be rounded up for an actual byte-addressed buffer. The original
statements, retired review record and primary-source excerpts are retained in
`cv-proofreading-journal-20260907.json` and its source registry. Fourteen repeated
visual-answer placeholders now have diagram-specific answers with explicit limits.
The raw CV compiler uses the same repairs rather than reintroducing placeholders.

Python section 21.2 adds an original scalar worked example: output can change
while the pretrained feature weight stays fixed because the head changes; a
separate fine-tuning case changes the pretrained parameter too. The stated values
are checked with exact rational arithmetic, not presented as observed training.
The canonical continuation and current contract contain the same addition.

The shared renderer no longer treats photographic f/4 and f/8 labels or ordinary
words such as 'Rearrange' and 'dioptres' as whole automatic equations. Explicit
LaTeX still takes precedence. Answer-return links stay with the final answer
paragraph rather than becoming isolated at the top of another page.

## Reusable preparation and hard boundaries

```bash
uv run --locked python tools/review_inventory.py introduction_to_computer_vision \
  --out output/my-review/new-packets
```

Preparation is offline and does not call a model, execute examples or mark facts
reviewed. Responses reject changed requests, malformed/duplicate/missing IDs,
foreign quotations, unsupported evidence labels and self-approval fields.

## Still outside a completed acceptance claim

Comprehensive independent expert fact-checking and full manual proofreading of
all three current editions remain incomplete. The previous direct page work
identified specific CV defects; it does not become proof that every German or
Python page was manually read. A rendered-page geometry check remains a separate
technical test.

The current host reports Accessibility permission disabled. The earlier isolated
Word 16.112.3 save attempt timed out, produced no saved copy and left the source
unchanged. Native mouse clicking, closing and reopening in Word have therefore
not passed. Do not change macOS security settings or claim that HTML/XML checks
substitute for that test. A user-authorized Accessibility session is required.

Only the dedicated review model was unloaded at task close; other user-owned
models were preserved. Packet archives and fixtures remain inside Git-ignored
Learning Protocol output. No source originals, personal progress or credentials
are included in the code commit.
