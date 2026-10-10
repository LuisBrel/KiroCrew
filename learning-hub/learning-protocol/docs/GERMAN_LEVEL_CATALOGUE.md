# German level catalogue and required lexical tables

## One lexical system, not three inconsistent tables

The front glossary, lesson vocabulary and complete reference banks share the
same canonical lexical projection. The glossary retains its original definitions
and links to the full entry; it is not a second stripped-down two-column dataset.
Reference order is A1 → A2 → B1 → B2, then word class, then alphabetical entry.
There are separate tables for verbs, nouns, adjectives, adverbs, prepositions,
pronouns/determiners, conjunctions, numbers, participle forms and expressions.

Verb columns explicitly expose present/preterite, Partizip II/auxiliary, inflection
class, role, separability, reflexivity, construction and example. Nouns expose
article/gender, plural and number/sense scope. Other word classes have appropriate
fields rather than fictitious noun genders or verb paradigms. Missing properties
remain explicit; a fill rate is not a dictionary or independent factual review.

## Introductions, inflected forms and review

The canonical inventory now retains 3,590 records: A1 552, A2 550, B1 1,056,
B2 1,432. This comprises 3,539 headword/phrase records, 50 participle-form records,
and one explicitly linked earlier-level spelling-review record. These are authored
curriculum counts, not an exhaustive or official CEFR word inventory.

Sixteen previously missing base verbs are now taught and referenced, including
sagen, warten, sehen, geben, bleiben, einkaufen, anrufen, verstehen and erzählen.
Every retained participle record resolves to one named base verb. Supporting
infinitives outside a standalone level are explicitly earlier-level or reference
material, not a second new-vocabulary introduction. References for gebären and
umziehen distinguish their active construction from being born or changing clothes.

A form such as gemacht is Partizip II of machen; it is not a new infinitive.
The existing A2 spaeter entry is preserved as review of A1 später, with its source
spelling retained and its standard display spelling shown. Matching uses Unicode
normalization but never collapses ß to ss: Maße and Masse must stay distinct.
Homographic word classes such as vergessen require an ID or exact sense match.

The new A1/A2 reconstruction activities teach meaning, finite-verb position,
separable prefixes, case and auxiliary selection progressively. Showing later
forms in the reference does not claim that a beginner has already mastered them.
Repeat vocabulary in meaningful later tasks; deduplicate first introductions,
not deliberate retrieval or different senses/constructions.

## Enforced invariants

`meta.lexical_layout: level-wordclass-v2` declares `meta.lexical_levels` and an
exact `lexical_inventory` of canonical IDs by level. Missing levels, lost IDs,
repeated introductions and invalid form links fail before rendering. The output
audit then compares every expected lexical entry anchor and word-class heading
against the actual Word document. All source glossary meanings remain present.
The shared portable renderer has the same behavior.

Preparation is idempotent. Run the explicit additions/organization commands only
when authoring; ordinary rebuilds consume the saved contract and do not browse.

```bash
uv run --locked python tools/add_german_base_verbs.py --apply
uv run --locked python tools/prepare_german_catalogue.py --apply
uv run --locked python tools/rebuild_unified_guides.py german_a1_b2_researched
```

## What is still not certified

The 909 formerly incomplete records now have all required metadata fields supplied.
Field-level provenance separates dictionary transcriptions, scoped construction
analysis and grammatical inferences. This is metadata completeness, not a claim
that every sense or explanation has been independently fact-checked.
A1–B2 coverage also needs skill tasks and explicit comparison with chosen sources;
there is no universal finite list of every German word for every CEFR learner.
This change verifies the declared inventory and fixes specified forms and links;
it does not certify every German claim, all exam formats or listening competence.


## Latest qualified update

See `docs/reports/catalogue-progress-release-20260907.json` for the current build, metadata and interactive-reader evidence. Main sections retain saved completion controls; percentages are self-reports, never learner mastery. Full factual and pedagogical review remains separately scoped.
