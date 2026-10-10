# Declared completeness, lexical metadata and real implementation depth

## What was wrong

A document's length, a named curriculum phase, or a nonempty metadata field did not
establish sufficient teaching. The canonical German exporter guessed 365 verb
principal-part records from spelling, including wrong forms for `lernen` and
`wohnen`. It also coerced missing flags to false. Those records are now preserved
in a migration journal but their unreviewed generated forms are withheld from
learner tables. Suffix guessing is disabled; an explicit review must supply forms.

The first 37 Python sections had no separate developed explanation field. Several
"Minimal complete" worked examples were snippets requiring missing context.
The new authored explanations deepen those sections. Existing snippets remain
useful, but are labelled illustrative fragments rather than complete applications.
Three separate complete programs now demonstrate a transactional repository, a
manual-backpropagation MLP, and a small causal attention language model.

## German requirements

Noun entries require article, grammatical gender, plural and sense/number scope.
The singular gender is masculine, feminine or neuter where applicable; plural
`die` must not be misread as feminine singular. Multiple senses, noun variants,
plural-form entries and genuine restrictions need explicit notes. A dash is not
proof that a word has no plural. Adjectives, adverbs and phrases do not inherit a
noun's fixed lexical gender merely to fill a table cell.

Verb records separate present 3sg, preterite 3sg, Partizip II, perfect auxiliary,
weak/strong/mixed/special inflection, lexical/auxiliary/modal role, separability,
reflexivity and case/construction. These are independent properties. A verb may
be strong and separable; reflexivity or auxiliary choice can depend on meaning.
Special forms such as möchten must not receive an invented independent paradigm.
Three readable table columns expose labelled forms and usage instead of squeezing
ten thin columns across a portrait page. Unknown fields are explicitly shown.

Selected dictionary records have bound review metadata; the full lexical bank is
not thereby reviewed. Existing authored forms and dictionary-reviewed forms remain
distinct. The new `lexical_policy: require-complete` template setting rejects
missing required German data. Migrated review editions disclose remaining gaps;
they are not silently promoted. `curriculum_coverage.py --require-complete` and
reviewed-publication checks remain strict. Do not change a field's status merely
to make a completeness counter green.

## Scope and depth

`coverage_requirements` records the desired outcomes, prerequisites, actual section
links, concrete independent assessment and state (planned/partial/implemented/reviewed).
A claimed implemented coding capability must point to a complete implementation.
Missing references, prerequisite cycles and stale bound reviews fail validation.
Page count, a topic heading and a list of libraries are not competence evidence.

The Python scope map checks broad software/AI needs against ACM CS2023 and SWEBOK
knowledge-area references. It does not claim equivalence to those curricula.
Systems, full-stack development, larger-scale model training, distributed execution
and research-method practice remain named expansion needs rather than being hidden
behind a broad 'AI master' label.

## Complete code versus snippets

The guide embeds each complete maintained implementation, its prerequisites,
source checksum, exact filename/run command, conceptual explanation, assumptions,
acceptance checks and independent extension questions. Long source listings may
span pages without changing the source text. Illustrative fragments remain
labelled and must not be described as complete applications.

The NumPy decoder starts with random weights and includes causal attention,
parameter-free layer normalization, residual/feed-forward paths, manual gradients,
training, validation, JSON checkpoints and sampling. It is a small decoder-style
teaching model, not the original Transformer architecture or a usable general LLM.
A loss reduction on the authored miniature corpus is not language competence.

```bash
uv run --locked python tools/verify_implementation_labs.py
uv run --locked python tools/curriculum_coverage.py input/python_zero_to_ml_ai/study_package.json
uv run --locked python tools/curriculum_coverage.py input/german_a1_b2_researched/study_package.json --require-complete
```

The last command is expected to fail while lexical/scope work remains. Do not
remove the gate to obtain a green complete status. Ordinary review builds remain
possible with explicit disclosures. Full reviewed publication requires coverage,
claim support, document integrity, rendering and actual visual review separately.

Sources: official Python/NumPy/PyTorch references retained by the course;
https://csed.acm.org/knowledge-areas/ ;
https://www.computer.org/education/bodies-of-knowledge/software-engineering/topics ;
https://arxiv.org/abs/1706.03762 . Selected German dictionary URLs, inspected dates,
scoped forms and categories are retained in `lexical-review-20260906.json`.

## Primary dictionary extraction

An explicit `wiktionary_morphology.py --fetch` run queried only public bare lemmas,
not private passages, through the German Wiktionary revision API. Exact revision
URLs, raw-source hashes, extracted form values and attribution are retained in
`knowledge/german-a1-b2/dictionary-morphology.json`. That form-data adaptation is
attributed to German Wiktionary contributors under CC BY-SA 4.0. No audio, images,
example quotations or whole dictionary articles are redistributed by this tool.
The normal generator and CI remain offline.

The parser accepts only bounded plain form values from the German morphology
section. Distinct homograph tables, unresolved markup and unsupported variants
remain unresolved rather than choosing the first result. These are primary-source
transcriptions, not independent expert reviews or a certification of every sense.
Inflection, reflexivity, separability and government remain separate fields; an
unspecified property is never inferred false from absence. Selected dictionary-
reviewed sense records override the general extracted table.

Individual source revisions are linked in learner tables. The form table's past
entry is normally first person singular; its standard German singular form also
serves third person, and the display labels this shared form explicitly. Full
phrase use still requires the sentence's subject and reflexive/case construction.
