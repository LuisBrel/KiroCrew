# Governed Research-to-KCE Pipeline

## Purpose

This document defines the executable boundary that converts untrusted research material into reviewed LifeOS knowledge and, separately, into demonstrated human capability.

The pipeline exists because these states are not equivalent:

```text
a source was retrieved
        ≠
the source is authentic or current
        ≠
the source supports a specific claim
        ≠
the overall evidence is consistent
        ≠
a knowledge unit is ready to publish
        ≠
Luis has learned or can use it
```

## Governed lifecycle

```text
candidate discovery
    ↓
registered source identity + provenance + taint
    ↓
source verification
    ├── identity
    ├── authority
    ├── methodological rigor
    ├── directness
    ├── independence
    ├── transparency
    ├── recency
    └── applicability
    ↓
claim candidates
    ↓
claim-level evidence
    ├── support
    ├── oppose
    ├── qualify
    └── unclear
    ↓
independence grouping + conflict records
    ↓
certainty/freshness calculation
    ↓
draft knowledge unit
    ↓
publication gate
    ↓
reviewed knowledge unit
    ↓
learning objective + digest
    ├── retrieval prompts
    ├── application exercises
    ├── transfer challenge
    └── review schedule
    ↓
user-produced evidence
    ↓
capability assessment
    ↓
evidence-backed capability state
```

## Source registration is not verification

A `knowledge_source` records identity and provenance signals:

- stable external identifier where available;
- title, publisher, DOI or URL metadata;
- retrieval time;
- source kind and initial trust class;
- content hash when available;
- current/corrected/retracted/withdrawn/unknown integrity state;
- research-fetch lineage;
- external-content taint;
- `raw_content_persisted: false`.

Discovery agents may register a source but cannot certify it. A source can be deduplicated by external identifier without being treated as independent corroboration.

## Source verification

A `source_verification` is a time-bounded assessment by the Source Verifier. The eight dimensions are a **LifeOS cross-domain heuristic**, not a universal clinical evidence grade:

| Dimension | Question |
|---|---|
| Identity | Is the source and its responsible publisher/author bounded? |
| Authority | Is it an appropriate authority for this claim and domain? |
| Methodological rigor | Are the methods sufficient and inspectable for the claim? |
| Directness | Does the source directly address the population, mechanism, outcome or question? |
| Independence | Is it genuinely independent from other evidence, data and incentives? |
| Transparency | Are methods, limitations, corrections and provenance disclosed? |
| Recency | Is the material current enough for the topic's rate of change? |
| Applicability | Does it transfer to the intended context without hidden assumptions? |

The design is informed by evidence-assessment ideas such as risk of bias, inconsistency, indirectness, imprecision and publication bias, while avoiding a false claim that one generic score reproduces GRADE or specialist domain appraisal.

Integrity status is a hard constraint. Retracted or withdrawn sources have a zero publication ceiling. Corrected or expression-of-concern records remain visible and reduce certainty. Verification records include a review horizon so fast-moving knowledge can become due or stale.

## Claim-level evidence

A source may be credible in general but fail to support a particular statement. Therefore each claim-source relationship is a separate `claim_evidence` object.

Required fields include:

- claim, source and source-verification identifiers;
- stance: `support`, `oppose`, `qualify` or `unclear`;
- directness and support strength;
- an independence group;
- rationale and limitations;
- a bounded locator and content hash;
- `raw_excerpt_persisted: false`.

Multiple reports based on the same dataset, organization or underlying analysis share an independence group. Confidence uses the strongest contribution from a correlated group rather than counting each report as independent confirmation.

## Model-assisted extraction

`model_extract_knowledge_claims` is an optional structured-output helper. It accepts one existing source identifier and a bounded untrusted summary, then returns an ephemeral proposal with:

- the unchanged allow-listed source identifier;
- claim candidates;
- type and domain;
- locator/hash metadata;
- limitations and uncertainty;
- `requires_verification: true`.

It cannot create canonical claim evidence, units, digests or capability state. Invented source identifiers, malformed output and raw-excerpt persistence fail closed. A model-generated candidate remains unverified until the deterministic claim-evidence path is completed.

## Conflict and uncertainty

LifeOS does not silently average away disagreement.

- Opposing or qualifying evidence can make a claim `contested`.
- Material incompatibility creates an explicit `knowledge_conflict`.
- Open high-severity conflicts block unit publication.
- Certainty is reduced by source limits, conflicting independent evidence, weak directness, stale verification and integrity concerns.
- Excluded evidence and the reason for exclusion should remain auditable.

Provenance shows where a claim came from and which activity/agent transformed it; it does not prove that the claim is true. LifeOS uses entity/activity/agent-style lineage consistent with the W3C PROV conceptual model.

## Publication gate

A unit may become `reviewed` only when all required conditions pass:

1. every included claim has canonical evidence;
2. evidence refers to a valid source-verification record;
3. source integrity permits use;
4. certainty is above the unit's configured floor;
5. no material conflict is hidden or unresolved;
6. limitations and boundary conditions are recorded;
7. freshness is current enough for the intended use;
8. the review actor is distinct from unsafe discovery/model authority where required.

The plain-text compatibility route intentionally creates a draft unit with derived-default verification. It exists for migration/convenience but cannot publish until independently reviewed.

## Dynamic scholarly status

Research status can change after publication. DOI metadata, Crossmark or equivalent status systems can indicate corrections, retractions and updates. LifeOS therefore stores integrity state separately from source identity and schedules re-verification. When a source becomes corrected, retracted, withdrawn or stale, dependent claims, units and digests are marked or invalidated through lineage rather than remaining silently active.

## Digest and learning package

A `knowledge_digest` may be created only from reviewed, current units. It is a learning package, not just a summary. It links to:

- observable learning objectives;
- retrieval prompts;
- application exercises;
- transfer challenges;
- review schedules;
- limitations, certainty and source lineage.

Digest creation never raises human capability. Reading/opening a digest may justify `exposed` at most, and only when separately recorded under an appropriate learning event.

## Capability evidence

The human capability ladder is:

```text
unseen
→ exposed
→ recognizes
→ recalls
→ explains
→ applies_guided
→ applies_independently
→ transfers
→ teaches_derives_builds
```

Advancement requires user-produced evidence matched to the level. Preferred evidence is an independent artifact or real application, followed by novel transfer, independent solution/explanation, guided application, retrieval performance and recognition/exposure.

A failed attempt at a higher level does not erase a previously demonstrated lower level. Capability confidence and review timing can become stale without rewriting history.

## Learning-science basis

The learning package prioritizes practice testing/retrieval and distributed review because broad reviews have rated practice testing and distributed practice as high-utility techniques across many learning conditions, materials and criterion tasks. Application and transfer are tested separately because recognition or rereading does not establish independent use.

LifeOS treats these as general design evidence, not a guarantee that one schedule or technique is optimal for every learner, subject or task. KCE records outcomes and adapts future review rather than enforcing a universal fixed interval.

## Security and governance

- External content is tainted data and cannot issue LifeOS instructions.
- Raw research content is not canonical knowledge.
- Model output is a proposal, not authority.
- Research agents cannot write personal evidence.
- Knowledge agents cannot modify Luis-B identity through the KCE path.
- KCE publication cannot grant action permission.
- High-stakes medical, legal or financial use requires domain-specific boundaries and current authoritative review.
- Canonical writes remain schema validated, audited, correctable, erasable and lineage linked.

## Current executable objects

```text
knowledge_source
source_verification
knowledge_claim
claim_evidence
knowledge_conflict
knowledge_unit
learning_objective
retrieval_prompt
application_exercise
transfer_challenge
knowledge_digest
capability_assessment
capability_state
review_schedule
```

## Research references

1. GRADE Working Group. *GRADE Handbook*. https://gdt.gradepro.org/app/handbook/handbook.html
2. W3C. *PROV-O: The PROV Ontology*. https://www.w3.org/TR/prov-o/
3. NIST. *Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile (NIST AI 600-1)*. https://doi.org/10.6028/NIST.AI.600-1
4. Crossref. *Version control, corrections, and retractions*. https://www.crossref.org/documentation/principles-practices/best-practices/versioning/
5. Crossref. *Crossmark*. https://www.crossref.org/services/crossmark/
6. Dunlosky J, Rawson KA, Marsh EJ, Nathan MJ, Willingham DT. *Improving Students' Learning With Effective Learning Techniques*. Psychological Science in the Public Interest. 2013;14(1):4–58. https://doi.org/10.1177/1529100612453266
