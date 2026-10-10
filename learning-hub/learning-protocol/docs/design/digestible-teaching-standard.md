# Digestible teaching and explanatory answers

This is the shared authoring and review contract for university courses, German,
Python and new subjects. Apply it alongside the document, annotated-reading and
illustrated-teaching standards and [structured reading](structured-reading-standard.md).
Simpler entry points must preserve the full
concept, conditions, source boundaries and technical depth.

## One guide, a visible route

Deliver one `Study_Guide.docx`. Keep teaching, full worked examples, independent
practice, separated hints and explanatory answers, revision and tutor grounding
in it. Separate component exports are an explicitly requested compatibility mode.

Start every unit with a readable title, learning outcomes and its complete route.
For each route item give its full linked section number/title and the actual
activities available. State learning outcomes once at unit level; keep complete
summary/explanation prose inside each lesson rather than repeating it in the route. A label such as “optical
acquisition” needs a plain-language explanation; an ID such as `VIS-CV-COURSE-MAP`
is navigation metadata, not an explanation. Never shorten a route, map caption,
question or answer to fit a fixed box. Let the content flow across pages with
repeated table headers or use paragraphs; verify the last item and last sentence.

Group the front glossary by the owning unit and use the official unit number in
`glossary[].unit`. Give a short definition, then a concrete use/example where
needed. Define a technical word before relying on it. Keep cross-unit terminology
consistent and distinguish concepts that sound alike. Collect each section's core
definitions into that unit's glossary; do not replace it with a detached global
alphabetical list. Keep shared notation explicitly labelled as shared.

## Teach one idea at a time

1. **Meaning:** say what the concept means in ordinary language, then name it.
2. **Mechanism:** explain the sequence or relationship and why it works.
3. **Example:** use one small, concrete situation with stated assumptions.
4. **Depth:** add formal notation, comparisons, limitations and counterexamples.
5. **Check:** ask one focused question whose answer tests the intended distinction.

Write the actual explanation. Instructions such as “collect definitions”,
“practise the formula” or “write notes about perception” are learner activities;
they are not substitutes for those definitions, the formula procedure or the
explanation. Avoid circular notes that repeat a heading. Separate optional
extension from required source scope, without deleting assessed content.

## Every answer should teach

Keep the independent question separate from hints and solutions. In the answer
key repeat the complete question and its human-readable title. Show the ID only
as a secondary reference and retain return links.

Use these content fields on supported question/answer objects:

- `answer`: the direct answer to exactly what was asked, with conditions/units.
- `answer_explanation`: why it is correct; explain the causal or reasoning steps.
- `answer_example`: a short numerical example, scenario, translation or code trace
  that makes the answer concrete. Label invented teaching examples.
- `common_mistake`: one plausible error and its correction when it helps.

For new packages set `meta.answer_support_required: true` so the validator requires
explanation and example support for every question/answer, including generated
formula recalls and execution predictions. A full worked example already supplies
a concrete question and can meet this requirement with at least two explicit
work-and-reason steps; do not add duplicate filler explanations. Use
`explanation_required: true` on individually migrated questions in legacy packages.
Migrate legacy content through reviewed edits, and report remaining unsupported
answers honestly; never satisfy the gate with automatic filler.

These optional strings preserve compatibility with existing contracts. New or
individually required questions must use the named support fields; putting Why
and Example only inside `answer` does not satisfy strict validation. Legacy
answer strings may retain labelled prose while awaiting reviewed migration, but
report their missing structured support. Convert an unsupported legacy question
shape to the schema-supported question object before enabling the strict gate. Include a short self-check or next independent variant in
practice rather than leaking the method into a diagnostic question.

A comparison must name the alternatives and the dimension being compared. An
explanation must connect cause to effect. A visual answer must explain what the
nodes, arrows, axes or regions mean and walk through one meaningful relationship.
A correct sentence that requires unexplained terminology is not yet a clear answer.

## Adapt to the subject

**University and quantitative courses:** show givens, target, units, assumptions,
formula and symbol meanings, rearrangement, substitution, one justified step per
line, interpreted result and a plausibility check. Name the conditions under which
a rule holds. Distinguish a measured result from a hypothetical teaching example.
Trace page-specific requests to the actual source page: generated guide page
numbers can change after layout fixes. Never invent official exam procedures,
marks or predictions. Explain why a tempting alternative fails.

**German:** give the German model response and an understandable translation;
explain the relevant word order, case, agreement or verb choice. Include valid
alternatives when the prompt permits them and explain any meaning/register change.
An acceptable model response is not the only possible sentence. Preserve gender,
plural, forms and usage examples in unit vocabulary. Text alone is not listening
practice or pronunciation acceptance; use actual audio where required.

**Python:** explain the input, state changes and expected output/behavior. Preserve
code exactly, including indentation, quotes and line breaks; keep code monospaced
and separate from prose/math. Put executable examples in a `code` field or a
worked step with `format: code`; keep `answer_example` as prose describing the
trace/result. It does not render fenced code, so do not paste fenced or multiline
programs into that string. Trace a small example before introducing abstraction,
then show the condition or edge case. Verify maintained executable examples and
report the check. Do not execute arbitrary incoming source code as intake.

## More useful visual cues, accessible without colour

Use bold for defined terms and direct answer labels, honey highlighting for a core
rule, sage for a comparison and a labelled caution for a limitation. The existing
`reading_views` roles (`term`, `key`, `contrast`, `caution`) carry these meanings.
Short underlined labels or navigation links can help orientation where the renderer
supports them; never author raw HTML/Markdown underline syntax that renders literally.
Use wording/labels as well as colour and preserve contrast in print. Keep the
per-block emphasis budget: distribute cues among distinct idea blocks instead of
highlighting whole paragraphs. Use diagrams beside their explanation, with readable
captions, text alternatives and interpretation questions.

## Authoring and release checks

1. Compare the full source hierarchy and unit routes to the rendered guide;
   verify complete text, glossary unit groups and the final route entries.
2. Review every changed question/answer for directness, reasoning, a digestible
   example and explained vocabulary; inspect diagnostic and visual answers too.
3. Verify calculations/code and source locators. Classify examples and inference;
   do not turn a well-written explanation into a claim of independent verification.
4. Run schema/content checks, build the unified guide and render every page.
   Inspect known long routes, answer blocks, glossary tables, formulas and code.
5. Record exact review coverage and remaining defects. A build, scan or geometry
   check is not full manual proofreading, Word acceptance or learner mastery.

## Reading and repetition review

Apply the structured-reading standard to teaching, practice studios and method
guidance, not only the first page. Separate questions and independent conditions;
retain full explanations and source qualifications. Keep tutor prompts linked
from the unit to their complete appendix entries. Run `tools/audit_reading_layout.py`
on the actual authored corpus before rebuilding. Its scope is layout preservation
and repetition candidates, not factual re-verification or rendered-page acceptance.
