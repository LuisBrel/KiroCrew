# Build Report — Learning Protocol 2.0.0

**Build date:** 2026-08-02

**Project directory:** `learning-protocol`

**Compatibility package:** `kopfsprung`

**Release archive:** `kopfsprung-v2.0.0.zip`

**Verification refresh:** 2026-08-22

The archive and Python package retain the historical `kopfsprung` identifier
for compatibility. The user-facing project name and canonical repository
directory are `Learning Protocol` and `learning-protocol`.

## Purpose

This release unifies two previously separate systems:

1. the agent faculty, mastery runtime, learner-state model, source-to-mastery workflows, and host deployment package from Aion Learning OS;
2. the source-ingestion, course content-contract, deterministic study-document compiler, render QA, and publication mechanisms from the University Study-Pack Harness.

It also retains an optional pinned bridge to `book-to-skill` for compact progressive-disclosure source/reference skills. Reference compilation and mastery-course compilation are intentionally separate layers.

## Resulting operating model

```text
authorized source set
  → intake manifest, hashes, extraction, authority/conflict map
  → optional progressive-disclosure reference skill
  → reviewed study_package.json content contract
  → deterministic study guides, examples, revision, assessment, QA reports
  → prerequisite graph, roadmap, private course skill, learner runtime
  → diagnostic placement, teaching, practice, assessment, evidence, review
  → source diff, selective invalidation, and evidence-preserving migration
```

The model is implemented as seven layers: source authority, compiled reference, course content contract, study artifacts, teaching runtime, evidence/state, and governance/quality.

## Integrated inventory

| Component | Count |
|---|---:|
| Assistant Rule profiles | 24 |
| Agent Skills | 44 |
| Workflows | 34 |
| Persistent schemas | 14 |
| Operational scripts | 29 |
| Compiler Python tools | 14 |
| Configured course projects | 9 |
| Validated course content contracts | 8 |
| IU Applied AI core topic maps | 24 |
| Unit/integration tests | 99 |
| Behavioral benchmark cases | 89 |

## Principal additions over version 1.0.0

- One root CLI for package validation, skills, workspace state, course audit, intake, build, render, publication, and release operations.
- Safe model boundary: the deterministic pipeline stops when a model-authored contract is required instead of manufacturing a shallow substitute.
- Course provenance audit that reports structural validity separately from local source reproducibility.
- Course-type adapters for procedural, conceptual, language, programming, project, and writing/seminar material.
- Native Word equation generation and LibreOffice compatibility fixes for delimiters, scripts, implications, units, exponent forms, and approximation notation.
- Persistent course-runtime publication with stable topic IDs, review state, source versions, and evidence-preserving updates.
- Compiler-team agents and skills for intake, contract synthesis, document QA, publication, and governance.
- Source-edition reconciliation records and third-party/security boundaries.

## Validation evidence

- Package structure and static validation: PASS.
- Portability and leakage checks: PASS.
- Unit/integration suite: **99/99 PASS** (verification refresh: 2026-08-22).
- Static benchmark definitions: **89/89 valid**.
- Course contracts: **8/8 structurally valid**.
- Local source reproducibility: **4/8**; the other four imported contracts are explicitly marked `contract_only`.
- Pending course synthesis: Artificial Intelligence project configuration exists without a completed content contract.
- Mathematics full-guide render: 56 pages, zero replacement glyphs, representative visual inspection complete.
- German A1 full-guide render: 72 pages, zero replacement glyphs, representative visual inspection complete.
- Clean archive extraction and complete smoke-suite rerun: PASS.

## Provenance caveat

The bundled German A1–B2 contracts include their named local source files. The imported Mathematics, Statistics, Cloud Computing, and Intercultural/Ethical contracts do not redistribute every proprietary source named in `meta.generated_from`. They validate as contracts and compiler fixtures but require authorized source re-intake before they can support a source-reproducible or authoritative-edition claim.

## Mathematics scope caveat

The 2024 IU module handbook and the imported 2025 Mathematics content contract describe different final units for `DLBDSMFC01`. Both are retained. A deployment must select and record its governing source edition rather than merging the $\mathbb{R}^n$ and differential-equations scopes implicitly.

## Release boundary

The ZIP contains the framework, examples, contracts, tests, and deployment material. It does not contain generated course output trees, learner data, third-party source repositories, proprietary coursebooks, nested archives, caches, or credentials. Installing the repository establishes a validated learning and evidence framework; it does not itself prove human mastery.
