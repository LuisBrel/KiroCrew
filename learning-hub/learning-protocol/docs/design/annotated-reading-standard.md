# Annotated reading standard

This extends, rather than replaces, the terracotta single-guide design. A unit
opens with objectives, a complete linked learning route and a link to its full
tutor instructions in the appendix. Preserve authored teaching maps; do not add
a second automatic hierarchy-only copy of the route.
The glossary stays before teaching. Worked examples, practice, hints, answers,
assessment, revision and tutor grounding stay in one `Study_Guide.docx`.

## Make the structure visible

Long explanations should present one named idea at a time. Prefer a short
subheading, a few sentences, and one useful note over a wall of equally weighted
text. The renderer separates questions and independent ideas at safe sentence boundaries
inside the original source blocks; placed-visual block indices stay stable. It must not
truncate sentences, split a decimal, or interpret source code as an equation.
A long indivisible mathematical or code span can exceed the normal prose target;
report it rather than silently deleting part of it.

Use semantic cues sparingly:

| Role | Treatment | Purpose |
|---|---|---|
| `term` | Bold deep terracotta | Name a concept or required quantity |
| `key` | Warm honey fill + dark bold text | Mark a core rule or short takeaway |
| `contrast` | Pale sage fill + dark green bold | Distinguish alternatives |
| `caution` | Pale risk fill + dark red bold | Make a condition or limitation visible |

Colour is not a correctness score. Labels and wording must carry the distinction
without colour. Do not highlight every sentence, bold whole long paragraphs, use
neon backgrounds, or make typography imply certainty the source does not support.
A maximum of four marked spans and a limited character budget is enforced per
reading block. Existing `**bold**`, inline code and native mathematics are protected.

## Source-preserving reading views

A section may supply `reading_views.summary`, `.explanation`, or `.deep_dive`.
Each view is an ordered list of `{title?, text, emphasis?, note?}` blocks.
Concatenating the block text must reproduce the entire original field, ignoring
whitespace only. A rewrite, omission, stale quote, unknown role, overlap with
code/math, or excessive highlighting fails validation.

```json
{
  "explanation": "A name refers to an object. Assignment does not copy the object.",
  "reading_views": {
    "explanation": [{
      "title": "Names are references",
      "text": "A name refers to an object. Assignment does not copy the object.",
      "emphasis": [{"text": "does not copy", "role": "caution"}],
      "note": {"label": "Check your model", "text": "Draw the references before predicting a mutation."}
    }]
  }
}
```

Notes and titles are authored teaching commentary, not new primary evidence.
For existing unannotated contracts, the renderer can emphasize exact defined terms;
it does not generate missing domain facts. Curated CV views are fingerprinted to
the reviewed source text: a changed source requires a reviewed annotation update.

`assets/readability_report.json` records block counts, annotation counts and source
hashes. `unified_quality.py` checks those hashes and that complete executable code
survives rendering unchanged. The report is not a cognitive-science claim or a
substitute for proofreading.

## Practice studios and languages

`learning_studios` add explicitly attributed supplemental practice inside a real
section. They support objectives, annotated teaching, visuals, full model/trace
examples, code/output contracts, independent tasks, voice activities and delayed
review. Their answers join the same internal answer key; no companion is required.

The maintained German extension contains eight studios: a reading/communication
project and a grammar-production clinic at each A1–B2 level. Fictional readings,
model writing, repairs and new constraints are clearly labelled. Text practice is
not listening evidence without actual audio, and a model response is not an
official exam answer or a certified CEFR assessment.

The Python extension contains eight runnable studios on copying, defaults,
iterators, NumPy views, leakage, shared-parameter gradients, eligible retrieval and
idempotent retries. The code is original bounded teaching code, not a production
implementation. Execute only the maintained reviewed corpus with
`python tools/verify_annotated_studios.py`; never treat arbitrary incoming code as trusted.

Vocabulary now uses two usable-width columns while preserving term, meaning,
part of speech, article/gender, forms and example. Python code uses Aptos Mono,
with token-based syntax colour only when explicitly labelled Python. Tokenization
never executes the source, and malformed fragments fall back to unchanged plain code.

## Visuals and verification

In addition to the established figures, `sentence_lanes` expose sentence positions,
`reference_graph` shows names and shared objects, and `timeline` shows labelled
stages. Dimensions, labels, links and counts are bounded. PNG, editable SVG and
original JSON are retained internally. Graphs use the warm palette plus differing
line styles, explicit finite samples, labelled axes and a synthetic/theoretical
caption when appropriate. The CV FOV and phase plots are calculated from the
relations already present in the retained course, not empirical camera results.

Run the core suite, the portable path-first suite separately, the studio verifier,
all affected course builds, and rendered-page checks. Inspect annotations, code
indentation/font, diagrams, tables, navigation and source preservation. Rendering
and page-boundary checks do not certify that every page was manually proofread.
Keep review status truthful and never update learner mastery from a document build.

## Structured reading revision

Follow [structured reading](structured-reading-standard.md) for subject-sensitive
guidance, inherited studio terminology, truthful paragraph/annotation counts,
and conservative repetition handling. `annotated-reading-v2` is the renderer report
version, not a demand to rewrite existing `meta.reading_design` or evidence hashes.
A source-preserving build is not a reviewed rewrite of unclear source prose.
