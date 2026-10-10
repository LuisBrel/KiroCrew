# Knowledge & Capability Engine (KCE)

## Purpose

The Knowledge & Capability Engine is the LifeOS branch that turns reliable external knowledge into durable human knowledge, executable capability, and cross-domain transfer. It serves both Luis-B and the user but maintains a strict distinction between what LifeOS has stored and what the user has personally learned or can execute.

## Core principles

1. **Evidence before ingestion.** High-impact or unstable claims require current, authoritative sources and provenance.
2. **Knowledge is not capability.** A stored note does not imply the user can recall, explain, apply, or teach the idea.
3. **Learning is active.** Digests create retrieval prompts, examples, applications, and review schedules rather than passive summaries only.
4. **Transfer is explicit.** Important concepts are linked to analogous structures in other fields and tested through novel problems.
5. **No indiscriminate feed.** The pipeline ranks material by expected value, relevance, novelty, reliability, durability, and cognitive cost.
6. **Uncertainty survives compression.** Summaries retain contested points, assumptions, confidence, and source dates.
7. **Time matters.** Fast-changing knowledge has freshness/expiry rules; foundational knowledge is reviewed less often.
8. **Human agency is preserved.** The system should increase judgment, curiosity, and competence, not outsource all thinking.

## Pipeline

```text
SOURCE DISCOVERY
    ↓
TRIAGE / DOMAIN CLASSIFICATION
    ↓
SOURCE QUALITY + RECENCY + CONFLICT CHECK
    ↓
CLAIM EXTRACTION WITH PROVENANCE
    ↓
SYNTHESIS / CONTRADICTION MAP
    ↓
KNOWLEDGE UNIT
    ↓
PERSONAL RELEVANCE + CAPABILITY GAP
    ↓
LEARNING OBJECTIVES
    ↓
DIGEST / EXPLANATION / EXAMPLES
    ↓
RETRIEVAL + SPACING + INTERLEAVING
    ↓
APPLICATION / PROJECT / DECISION USE
    ↓
TRANSFER CHALLENGE ACROSS DOMAINS
    ↓
ASSESSMENT + SELF-EXPLANATION
    ↓
MASTERY / UNCERTAINTY UPDATE
    ↓
LUIS-B KNOWLEDGE & CAPABILITY MODEL
```

## Knowledge domains

The taxonomy is extensible. Initial high-level domains:

- mathematics and statistics
- physics and astronomy
- chemistry and materials
- biology and evolution
- medicine and public health (informational only; high-stakes boundaries apply)
- neuroscience and cognition
- computer science, AI, cybersecurity, and data
- engineering and systems design
- economics and finance
- business, operations, and entrepreneurship
- law, institutions, and public policy
- history and geopolitics
- philosophy, ethics, logic, and epistemology
- psychology and behavioral science
- sociology and anthropology
- communication, rhetoric, negotiation, and writing
- design, architecture, and human factors
- climate, energy, ecology, and earth systems
- arts, literature, music, and culture
- practical life skills

## Knowledge states

A concept can independently have these states:

- `external_verified`: LifeOS has verified source-backed information.
- `luis_b_indexed`: Luis-B can retrieve the concept as external knowledge.
- `user_exposed`: user has encountered an explanation.
- `user_recognizes`: can identify/recognize it.
- `user_recalls`: can retrieve core idea without prompting.
- `user_explains`: can explain in own words.
- `user_applies_guided`: can apply with scaffolding.
- `user_applies_independent`: can apply independently.
- `user_transfers`: can transfer to a materially different context.
- `user_teaches_or_builds`: can teach, derive, design, or build with it.

Luis-B must never infer a higher mastery state merely because the AI produced a correct answer.

## Digest types

- **Frontier digest:** recent important developments; strong freshness controls.
- **Foundation digest:** durable concepts and models.
- **Decision digest:** knowledge needed for a current decision/project.
- **Cross-domain bridge:** connects a concept to analogues elsewhere.
- **Failure/counterexample digest:** common misconceptions, limits, and cases where a model fails.
- **Capability lab:** practical exercise or small project.
- **Book/paper/course digest:** structured synthesis with provenance and optional reading path.

## Cross-domain transfer protocol

For high-value concepts the engine records:

1. source-domain definition;
2. mechanism/causal structure;
3. mathematical or logical representation when applicable;
4. assumptions and boundary conditions;
5. examples and counterexamples;
6. analogous structures in other domains;
7. a novel transfer problem;
8. user explanation of why the analogy is valid or invalid.

Examples of bridge concepts include feedback loops, bottlenecks, optionality, information asymmetry, incentives, entropy, compounding, Bayesian updating, optimization under constraints, network effects, robustness, redundancy, control systems, evolutionary search, path dependence, and opportunity cost.

## Personalization

KCE consults Luis-B for goals, projects, current knowledge, learning preferences, available time, interests, and known gaps. It may submit:

- evidence that the user demonstrated a capability;
- a learning preference observation;
- an open knowledge gap;
- a cross-domain interest;
- a candidate project or goal.

It may not silently convert reading history into beliefs, identity, or mastery.

## Scheduling

Learning competes for finite attention. KCE coordinates with Time & Execution and Health & Energy. The default schedule favors short recurring review, project-linked learning, and periodic synthesis rather than an unlimited news firehose.

## Research integrity

For unstable or consequential subjects, source selection prioritizes primary/official sources, systematic reviews, standards bodies, and direct data. Secondary sources are used for discovery/context, not as sole support when stronger evidence is available. Conflicts are preserved rather than averaged away.

## Executable verification and publication contract

The current source/claim/conflict/publication/capability state machine is specified in [`37_GOVERNED_RESEARCH_TO_KCE_PIPELINE.md`](37_GOVERNED_RESEARCH_TO_KCE_PIPELINE.md). That contract is authoritative when an older high-level description in this document is less specific.
