# Illustrated teaching: concept-specific v2

The default is one terracotta offline `Study_Guide.html` (a Word copy is the
`--format docx` export), with glossary first, real
unit/section hierarchy, unit objectives and AI tutor prompts. Teaching text,
formulas, original examples, questions, answers and source references are retained.

## No circular callouts

A callout must teach a distinction or support a decision. “Use this section when
a task asks about this section” is not a recognition cue. Known generated
boilerplate is removed with a field/hash record; original explanations are not
silently rewritten. Optional labels may be absent when they add no information.
Missing depth is reported, not filled by repeating a title or inflating page count.

`concept-teaching-notes.json` contains explicitly authored pedagogical synthesis
for the three principal programs. Other courses keep their meaningful original
teaching; they do not automatically receive fictitious specialist commentary.
The language, programming, conceptual and procedural modes use appropriate headings.
A conceptual topic does not automatically need “Before you calculate”.

## Place a visual beside its explanation

A visual may declare `placement: {field: "explanation", after_block: 0}`. It must
reference an actual reading block. Each visual is emitted once, with caption,
text alternative and a linked interpretation question/answer. Existing maps are
retained, while concrete scenes explain optics, sensor samples, frequency,
state/reference relationships, data partitions, grammatical roles or spatial cases.

All fixed scenes are labelled synthetic schematic teaching examples. They are not
source reproductions, clinical ray-tracing models or measured performance data.
Computed graphs require explicit finite samples and labelled axes. Do not treat
organizational arrows as causal evidence. Use color and labels redundantly.

## Real image assets

`kind: image_asset` needs a confined local PNG/JPEG/WebP `src`, exact `sha256`,
license, attribution, caption and alt text. No URL fetch occurs during rendering.
Eight or fewer numbered normalized rectangle markers may identify details; labels
also appear in document text. File size, dimensions, animation and format are bounded.
Symlinks cannot escape supplied roots. Source EXIF is not carried into the output.
An author must supply evidence of rights; a license string is not proof by itself.

## Text rhythm and quality

Use one named idea per short reading block, limited honey/sage/caution emphasis,
explicit conditions and useful side notes. Do not delete content to improve density.
Extra authored table cells now fail validation instead of silently being truncated.
Worked-solution rows stay together. Code is kept exact, monospaced and marked as
non-prose for proofing. Body defaults use British English or the declared German
language; mixed-language passages still require an author's language-aware review.

The new visual studios include four additional Python examples with checked stdout
and four German reading/production exercises with explicit model responses. There
are twelve studios in each complete program, not twelve fully independent courses.
Text tasks are not audio evidence and small programs do not certify complete systems.

## QA

Use the locked environment and shared checks. Preserve sources, validate all
visual identities/placements/assets, execute maintained programs, compare repeat
DOCX builds, render all pages and inspect meaningful samples and known difficult
layouts. Full-page reviewer approval is a separate claim; do not manufacture it
from geometry checks. Record remaining source or pedagogical gaps explicitly.
