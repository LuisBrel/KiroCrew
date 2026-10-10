# Structured reading and non-repetitive course guides

Applies to the canonical Learning Protocol renderer and the portable Study Pack.
This extends the existing content contract; it does not create another course
engine, weaken evidence gates, or turn a presentation change into new mastery.

## Give each surface a different job

The contents page is navigation. A unit opens with its title, learning outcomes,
and a compact linked route containing every full section number/title and the
activities actually available. Do not copy each complete lesson summary into the
route, truncate it into a teaser, or automatically draw a second hierarchy-only
map of the same route. Keep explicitly authored teaching maps and diagrams.

Teach the complete summary inside its lesson, followed by the explanation and
any genuinely additional depth. An identical `summary`, `explanation` or
`deep_dive` may render once only when the later field has no distinct curated
view, note or placed illustration. Record the alias in the readability report.
No source field is deleted. Near-duplicates are review candidates, never
permission for fuzzy deletion. Preserve glossaries, complete worked examples,
independent questions, repeated questions in answer keys, and spaced retrieval.

Keep each unit's full copy-ready tutor prompt in the tutor appendix with a link
from its unit and a return link. Preserve its wording and source scope. Put the
shared revision instructions once before the unit-specific review routes.

## Organise the explanation before adding colour

A change of teaching purpose deserves a visible boundary. Separate an opening
question from its explanation; give a mechanism its ordered steps; keep a
comparison's alternatives and comparison dimension together; place a limitation
beside the claim it limits. Use descriptive subheadings rather than repeating
“In depth” several times. Keep short coherent paragraphs where they connect ideas.
Do not turn every sentence into a bullet, wrap all prose in boxes, or delete
qualifications merely to meet a paragraph-length target.

For existing text use `reading_views.summary`, `.explanation` or `.deep_dive`.
Each block's `text` is an unchanged, contiguous part of the source field; the
ordered block texts must reconstruct that entire field, ignoring whitespace only.
`title` and a visibly labelled `note` are teaching commentary, not primary evidence.
Do not add unsupported facts in either. When changing the actual teaching, review
the source and evidence bindings rather than disguising a rewrite as formatting.

The v2 presentation subdivides the existing source blocks at safe question/idea
boundaries. Original block indices remain stable for `placement.after_block`.
Authored emphasis is kept exactly once. Explicit mathematics, decimals,
abbreviations, existing bold and code are protected from accidental splitting.
An indivisible span may exceed the normal size target and is reported, not cut.

## Choose the cues deliberately

Use the existing semantic roles: `term` for a defined concept (deep terracotta
bold), `key` for a short governing rule (honey fill), `contrast` for an explicit
comparison (sage), and `caution` for a stated limitation (restrained red).
Keep negation and conditions attached: mark “not a uniform grid”, not just
“uniform grid”. Use labels and wording as well as colour. Underline navigation
only where supported; never insert raw HTML underline tags into course text.

Nonempty authored selections are authoritative. Up to four spans and the existing
character budget apply to an explicit block. Automatic fallback marks at most
three exact defined/emphasis terms per rendered paragraph; it does not decide
which term is a governing rule or invent a comparison. Studios inherit their
parent lesson's terminology, not its prose, questions, or reading views. Add local
`definitions` or `emphasis_terms` where inherited terms are insufficient.

## Make decisions understandable

Author `method_selection` as a sequence a learner can actually follow: what to
inspect, the relevant condition, the action to take, and why. Define unfamiliar
language before using it. For example, replace an unexplained instruction about
“discriminating marks” with an explanation of the visible detail that distinguishes
the alternatives, tied to that lesson's evidence and task. Do not manufacture
reasons merely to fill a template.

Use one independent condition per `considerations` entry. Do not mix the limits
of a biological analogy and a metre-conversion prerequisite in one opaque box.
State which calculation the unit requirement belongs to. A safe leading
“If/When …, inspect/use …” instruction can display as labelled Condition and
Action without changing its words; ambiguous syntax stays ordinary prose.
Formatting alone cannot repair a conceptually incomplete instruction.

Headings follow the activity: conceptual approaches and limits; procedural
method choices and pre-solution checks; implementation choices for programming;
expression choices for language. One formula does not turn every conceptual
limitation into a calculation prerequisite. Keep calculations' complete givens,
units, assumptions, substitutions, justified steps, interpretation and checks.

## Adapt without fragmenting language or code

Apply these principles to all course types, but keep connected German readings
and dialogues connected. Use emphasis for the relevant grammar or contrast, not
for every word. Keep vocabulary properties, translations, valid alternatives,
pronunciation limitations and audio evidence. Language practice is not a technical
diagnostic decision tree. Existing source blocks are not silently re-authored.

Programming keeps code in native code fields/blocks with exact indentation and
literal output. Explain state and cause/effect in prose. Do not infer equations
from prose such as `items=[]`, paths or API identifiers. Explicit math still uses
native OMML. Do not execute incoming source code as part of a layout review.

## Checks and truthful reporting

In a complete canonical checkout, run the read-only audit before rebuilding:

```bash
uv run --locked python tools/audit_reading_layout.py
uv run --locked python tools/rebuild_unified_guides.py
```

The first command discovers every available `input/*/study_package.json`, fails
when no authored contracts exist, reports source hashes and exact coverage, and
flags repetition for review. It never rewrites sources or learner state. An
optional `--report <new-path>` refuses to overwrite any existing file. For a
portable pack, provide the explicit contract path:

```bash
python "$SKILL_ROOT/runtime/tools/audit_reading_layout.py" \
  "/path/to/course/study_pack/assets/study_package.json"
```

Run the full core and portable suites separately, schema/evidence gates, numerical
and maintained-code checks, every affected course build, and rendered-page review.
Inspect the first real lesson after each unit route; late route items; questions;
worked examples; diagrams/captions; long tables; source and answer links; and both
screen and print contrast. Keep headings with their content without creating huge
unbreakable paragraphs or preventable blank pages.

`readability_report.json` distinguishes original source fields from supplemental
studio/reference fields and counts actual paragraph/cue projections. Aliases state
where their complete text is rendered and report zero duplicate emitted paragraphs.
`repetition_report.json` records safe exact aliases separately from review-only
candidates. These reports certify neither factual correctness nor visual acceptance.
A component preview, unavailable local course, skipped test, substituted font, or
unstarted CI job must be reported as such, never as a completed all-course release.

Use the current reviewed `input/<course>/study_package.json` as authoring truth.
Do not run historical CV reconstruction scripts over current reviewed contracts.
Keep previous outputs and personal progress protected; source registration after
a changed guide remains a separate owner-reviewed operation.
