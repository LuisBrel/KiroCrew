# 3.0.0 — illustrated, reproducible single-guide compiler

- Pinned Python, uv and dependency lock; preserved runtime CLI entry points.
- Deterministic DOCX package metadata and figure generation; repeat-build checks.
- One toolchain-aware renderer and fail-closed evidence policy across entry points.
- Inline explanatory scenes, attributed local image assets and interpretation checks.
- Topic-specific notes replace recognized circular generated scaffolds; source prose
  and existing lesson/exercise identities are retained.
- Twelve maintained practice studios each for Python and the combined German program.
- Safer tables (no silent extra-cell truncation), proofing metadata and worked-row layout.
- Reusable local/CI checks, safe cache cleanup, documented main-only ownership.
- Review downloads remain distinct from full visual/pedagogical approval and mastery.

## Earlier changes

# Changelog

## Unreleased — 2026-08-22

### Learning Protocol cleanup and verification refresh

- Canonicalized the project-facing name as **Learning Protocol** while retaining
  `kopfsprung` package and assistant identifiers where compatibility requires them.
- Removed the duplicate project-local study-pack skill; the portable runtime is
  documented under the shared `skills/study-pack` skill.
- Added domain-manifest and MCP-binding validation, relocated the portable
  study-pack virtual environment outside the skill tree, and removed generated
  cache residue from the package.
- Current inventory is 43 Agent Skills and 34 workflows; the full test suite is
  116/116 passing and the 89-case benchmark suite is valid.
- Added the Python zero-to-production-AI master guide, aligned the competency
  matrix with the 15 P00-P14 phases and projects, added explicit CNN and
  recurrent-model gates, retained a dated official-source refresh, and made
  publication validation require the new guide and exact phase alignment.

## 2.0.0 — 2026-08-02

### Unified learning platform

- Merged the Aion Learning OS faculty/runtime with the University Study-Pack Harness into one repository and one CLI.
- Added a seven-layer architecture: source authority, optional compiled reference, content contract, study artifacts, runtime curriculum, learner evidence, and governance.
- Added deterministic course intake, transcription handoff, content-contract validation, DOCX compilation, OOXML scanning, PDF/page rendering, roadmap generation, publication, and source-version migration.
- Added safe continuation behavior: the pipeline stops at the model-synthesis boundary instead of creating a shallow substitute when `study_package.json` is absent.

### Agents, skills, workflows, and state

- Expanded to 24 assistant Rule profiles, 42 focused Agent Skills, 34 workflows, and 14 persistent JSON schemas.
- Added compiler-team roles for source intake, content-contract architecture, study-pack publishing, document QA, and runtime governance.
- Added course-specific private Agent Skill publication and evidence-preserving republishing.
- Preserved all v1 learner-state, mastery-gate, review, verification, research, accessibility, and high-stakes capabilities.

### Course factory and examples

- Integrated 9 configured course projects and 8 validated content contracts, including German A1–B2, Mathematics: Analysis, Statistics, Cloud Computing, and Intercultural/Ethical Decision-Making.
- Added aggregate course auditing that separates structural validity from source reproducibility.
- Preserved 24 IU Applied Artificial Intelligence core topic maps and recorded source-edition conflicts explicitly.
- Added optional dual compilation with pinned `book-to-skill` v1.3.0 for progressive-disclosure reference skills.

### Document quality and mathematical rendering

- Added native OMML equations, deterministic tables, non-splitting rows, course-type-specific document components, and up to four learner-facing DOCX artifacts per course.
- Corrected LibreOffice interoperability for absolute values, mixed interval delimiters, ASCII implication arrows, decimal exponents, bracketed scripts, unit superscripts, star scripts, and legacy formula segmentation.
- Prevented language exercise blanks and parenthesized lexical stems from being misclassified as mathematics.
- Added representative full-document render QA for a 56-page Mathematics guide and a 72-page German A1 guide; both passed text-level replacement-glyph scans.

### Validation and packaging

- Expanded to 98 unit/integration tests and 89 behavioral benchmark definitions.
- Added course-contract audit to the smoke suite.
- Added deterministic release manifest, checksums, single-root ZIP packaging, clean-extraction smoke testing, and container/personal-path leakage checks.

## 1.0.0 — 2026-08-02

- Initial Aion Learning OS package.
- Added 19 assistant Rule profiles and 36 Agent Skills.
- Added 27 workflows, persistent state schemas, workspace template, automations, source-to-mastery bridge, IU examples, benchmarks, and local validation.
