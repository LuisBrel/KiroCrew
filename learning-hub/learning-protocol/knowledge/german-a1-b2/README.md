# German A1-B2 Knowledge Contract

This directory defines the coverage contract for a progressive German learning
path from beginner A1 through independent-user B2. It is intended to drive
curriculum authoring, study-guide generation, tutoring, learner-state tracking,
and coverage audits inside Learning Protocol.

## Authority boundary

The Council of Europe's *CEFR Companion Volume* (2020) is the authority for
language-neutral communicative outcomes. It describes what a learner can do in
reception, production, interaction, mediation, online interaction, and related
competences. It does **not** prescribe a German grammar sequence or an exhaustive
German vocabulary list.

Accordingly, this directory uses two explicit evidence classes:

- `framework_paraphrase`: a short, rights-safe paraphrase of a CEFR outcome.
- `curriculum_inference`: a German-specific teaching sequence inferred from
  communicative needs, exam-facing references, grammar resources, corpus
  evidence, and prerequisite order. It is not labelled as an official CEFR
  allocation.

`Profile deutsch` is the appropriate German-specific Reference Level
Description, but it is a commercial resource. It may be used for a licensed
coverage audit; its lists must not be copied into this repository.

## Files

- `competency-matrix.json` covers A1, A2, B1, and B2 across listening, reading,
  oral production, oral interaction, written production and interaction,
  mediation, online interaction, pronunciation, orthography, and
  sociolinguistic/pragmatic competence. Every row has an observable evidence
  gate.
- `grammar-inventory.json` gives a cumulative German grammar progression. Every
  allocation is marked `curriculum_inference` and is grouped by form, meaning,
  use, and expected control.
- `vocabulary-taxonomy.json` defines thematic coverage, function-word coverage,
  POS-specific lexical metadata, introduction and recycling rules, and
  rights-safe completeness audits. It deliberately does not reproduce official
  word lists.
- `source-manifest.json` records authority, claim scope, rights status, and
  permitted repository use for each source.

## What "complete through B2" means

No finite list can contain every German word a B2 learner may encounter. This
contract therefore defines operational completeness rather than claiming total
lexical exhaustiveness:

1. Every selected CEFR activity and competence has a teachable task and a
   distinct unseen assessment.
2. Every German grammar family in `grammar-inventory.json` is introduced,
   practised, recycled, and assessed at the stated control level.
3. Every theme and communicative function in `vocabulary-taxonomy.json` is
   populated with high-utility lexeme senses, chunks, collocations, and function
   words appropriate to the level.
4. Applicable Goethe A1, A2, and B1 reference inventories are coverage-audited
   through normalized lemma/sense mappings without copying their contents.
5. B2 lexical coverage is justified through domain/function coverage, corpus
   frequency, productive and receptive performance, and successful unseen B2
   tasks. There is no claim that an official Goethe B2 word list exists.
6. Mastery is awarded only from learner evidence, not from exposure or an AI
   tutor's unsupported judgment.

## Progression model

The inventory is cumulative. A level adds new capabilities while continuing to
retrieve and use earlier material in richer contexts.

- A1 establishes survival interaction, core clause architecture, high-frequency
  morphology, intelligible sound production, and concrete everyday vocabulary.
- A2 expands routine transactions, past events, plans, reasons, comparisons,
  subordinate clauses, case control, and broader public/service domains.
- B1 builds connected discourse, non-routine problem solving, narration,
  explanation, opinions, relative and infinitive clauses, passive and
  hypothetical language, and independent participation in familiar domains.
- B2 builds sustained argument, synthesis, register control, complex reception,
  mediation, online collaboration, dense noun phrases, advanced clause linking,
  reported positions, and broad abstract/professional vocabulary.

Level order does not imply that a structure is forbidden earlier or mastered
immediately when introduced. `introduction`, `controlled_use`, `independent_use`,
and `recycling` are separate states.

## Lexical learning contract

Every lexical record must represent a lemma **and a sense**, not merely a string.
It must carry the fields required for its part of speech. Examples include:

- Nouns: article, gender, plural, genitive singular, countability, semantic
  class, and case-bearing examples.
- Verbs: third-person present, preterite, participle II, perfect auxiliary,
  separability, reflexivity, sense-specific valency, governed case or
  preposition, register, and examples.
- Pronouns and determiners: subtype and complete relevant case/person/number/
  gender paradigm.
- Prepositions: governed case by sense, two-way behavior where applicable, and
  semantic relation.
- Conjunctions and connectors: coordination/subordination/correlation,
  word-order effect, discourse relation, and register.
- Particles: class, scope, position, pragmatic effect, and contrastive examples.
- Collocations and word families: components, syntactic pattern, register,
  frequency evidence, base, affix/process, and related lexeme IDs.

Vocabulary is taught in context and recycled through meaning recall, form
recall, listening recognition, reading recognition, controlled production,
free production, and delayed transfer. A net-new-only display may be generated
for publishing, but canonical learner state must retain cumulative encounters
and sense development.

## Evidence gates

Each level requires all relevant modes, not a single aggregate score. Minimum
evidence includes:

- at least two distinct unseen receptive tasks for listening and reading;
- at least two oral samples, including interaction with repair;
- at least two written samples, including one interactive or transactional text;
- one mediation task and one online-interaction task;
- three pronunciation samples: controlled words, connected sentences, and
  spontaneous speech;
- an orthography edit-and-produce task;
- a sociolinguistic/pragmatic task requiring register and politeness choices;
- grammar and lexical retrieval in an altered context;
- delayed retention after at least seven days.

AI-generated feedback is provisional. Consequential speaking, writing,
mediation, and level-completion decisions require learner confirmation and,
where available, qualified human review.

## Recycling rule

High-priority productive lexemes and grammar patterns must appear in at least
three semantically different task contexts, including one delayed retrieval.
Review intervals are adaptive; suggested checkpoints are same-session retrieval,
then approximately 1, 3, 7, 14, and 30 days. Failure shortens the next interval
and changes the context rather than simply repeating the same item.

## Rights-safe source use

- Link to and paraphrase the CEFR Companion Volume. Do not reproduce descriptor
  banks or long passages without permission.
- Store coverage mappings, hashes, source IDs, and page/section pointers for
  Goethe inventories and `Profile deutsch`; do not embed wholesale lists.
- Treat the 2024 official orthography as the normative rule authority and cite
  rule sections rather than copying its dictionary component.
- Respect corpus and dataset licences. DeReWo is non-commercial; Leipzig
  downloadable corpora and Universal Dependencies have attribution/share-alike
  conditions recorded in `source-manifest.json`.
- Preserve a `rights_status` and `derivation_method` on every imported or
  source-mapped lexical record.

## Generation and audit requirements

A generated German program is acceptable only when it:

1. Maps every taught and assessed item to a stable competency, grammar, theme,
   function, or lexeme ID.
2. Distinguishes receptive from productive targets and introduction from
   mastery.
3. Includes articles with nouns and principal parts plus government with verbs.
4. Covers function words, particles, collocations, and word formation rather
   than counting only content words.
5. Demonstrates cumulative recycling instead of four disconnected level lists.
6. Reports source coverage, rights constraints, unresolved gaps, and the date of
   the last audit.
7. Never presents inferred German sequencing or internal vocabulary totals as
   official CEFR requirements.

