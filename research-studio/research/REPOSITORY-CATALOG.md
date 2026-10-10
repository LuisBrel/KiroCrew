> **Historical prototype-era research review.** Retained for design provenance. The current executable scope and verification boundaries are in `../docs/FEATURE_MATRIX.md`; references below to a prototype, proposed integration or old fixture counts are not claims about this release.

# Repository and concept review

Reviewed 17 September 2026. Primary-source landscape review, not an exhaustive code, license or security audit. No listed package is installed or bundled. License notes refer to the inspected material, not a completed dependency review.

## Index

| ID | Project | Category | Proposed handling |
|---|---|---|---|
| R01 | [ScienceBuddy](https://github.com/Gen-Verse/ScienceBuddy) | Self-improvement | Study architecture |
| R02 | [GEPA](https://github.com/gepa-ai/gepa) | Self-improvement | Optional adapter |
| R03 | [DSPy](https://github.com/stanfordnlp/dspy) | Self-improvement | Optional adapter |
| R04 | [Darwin Gödel Machine](https://github.com/jennyzzt/dgm) | Self-improvement | Study architecture |
| R05 | [autoresearch](https://github.com/karpathy/autoresearch) | Self-improvement | Adapt concept |
| R06 | [AI Scientist v2](https://github.com/SakanaAI/AI-Scientist-v2) | Research | Study architecture |
| R07 | [Agent Laboratory](https://github.com/SamuelSchmidgall/AgentLaboratory) | Research | Adapt concept |
| R08 | [AI-Researcher](https://github.com/HKUDS/AI-Researcher) | Research | Study architecture |
| R09 | [STORM / Co-STORM](https://github.com/stanford-oval/storm) | Research | Adapt concept |
| R10 | [recursive-research](https://github.com/Anjos2/recursive-research) | Research | Adapt concept |
| R11 | [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills) | Research | Curate selected skills |
| R12 | [PaperQA](https://github.com/Future-House/paper-qa) | Evidence | Optional adapter |
| R13 | [ASReview](https://asreview.nl/) | Evidence | Optional adapter |
| R14 | [Docling](https://github.com/docling-project/docling) | Evidence | Optional adapter |
| R15 | [Zotero](https://github.com/zotero/zotero) | Evidence | Optional adapter |
| R16 | [QMD](https://github.com/tobi/qmd) | Evidence | Optional adapter |
| R17 | [The Turing Way](https://book.the-turing-way.org/) | Learning | Curriculum reference |
| R18 | [Carpentries instructor training](https://github.com/carpentries/instructor-training) | Learning | Curriculum reference |
| R19 | [nbgrader](https://github.com/jupyter/nbgrader) | Learning | Optional adapter |
| R20 | [PrairieLearn](https://github.com/PrairieLearn/PrairieLearn) | Learning | Adapt concept |
| R21 | [Py-FSRS](https://github.com/open-spaced-repetition/py-fsrs) | Learning | Optional adapter |
| R22 | [MLflow](https://github.com/mlflow/mlflow) | Reproducibility | Optional adapter |
| R23 | [DVC](https://github.com/treeverse/dvc) | Reproducibility | Optional adapter |
| R24 | [Snakemake](https://github.com/snakemake/snakemake) | Reproducibility | Optional adapter |
| R25 | [Quarto](https://quarto.org/docs/manuscripts/) | Reproducibility | Optional adapter |
| R26 | [RO-Crate Python](https://github.com/ResearchObject/ro-crate-py) | Reproducibility | Optional adapter |
| R27 | [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai) | Evaluation | Optional adapter |
| R28 | [BixBench](https://github.com/Future-House/BixBench) | Evaluation | Domain evaluation pack |
| R29 | [ScienceIDE](https://github.com/aitofound/ScienceIDE) | Evaluation | Study architecture |
| R30 | [Lean / mathlib](https://github.com/leanprover-community/mathlib4) | Evaluation | Domain evaluation pack |

## R01 — ScienceBuddy

**Repository:** `Gen-Verse/ScienceBuddy`. **Review date:** 2026-09-17.

**Observed:** Interactive scientific work plus alternating harness optimization and model training.

**Proposed Research Studio use:** Capture corrected research episodes; separate workflow improvement from model-weight training.

**Caveat:** The repository explicitly excludes the hosted product frontend, account system and product API. New research preview, not a drop-in KiroCrew app.

**License note:** MIT (research code). Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/Gen-Verse/ScienceBuddy) · [Detail or license](https://github.com/Gen-Verse/ScienceBuddy/blob/main/docs/algorithm.md)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R02 — GEPA

**Repository:** `gepa-ai/gepa`. **Review date:** 2026-09-17.

**Observed:** Reflective optimization of text parameters using execution feedback and evolutionary search.

**Proposed Research Studio use:** Evaluate versioned skill and prompt candidates against a baseline with costs and regressions tracked.

**Caveat:** Requires a meaningful external evaluator. Better optimization-set scores do not establish general improvement.

**License note:** MIT. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/gepa-ai/gepa) · [Detail or license](https://github.com/stanfordnlp/dspy/blob/main/docs/docs/api/optimizers/GEPA/overview.md)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R03 — DSPy

**Repository:** `stanfordnlp/dspy`. **Review date:** 2026-09-17.

**Observed:** Modular language-model programs with optimizers for their components.

**Proposed Research Studio use:** Typed research-agent outputs and an adapter for controlled prompt optimization.

**Caveat:** Do not replace the host orchestrator just to add an optimization feature.

**License note:** MIT. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/stanfordnlp/dspy) · [Detail or license](https://dspy.ai/)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R04 — Darwin Gödel Machine

**Repository:** `jennyzzt/dgm`. **Review date:** 2026-09-17.

**Observed:** An experimental agent that proposes code changes and evaluates them using coding benchmarks.

**Proposed Research Studio use:** A candidate archive, parent-child version history and empirical regression checks.

**Caveat:** Code self-modification is a higher-risk research experiment; not permission to rewrite production controls.

**License note:** Apache-2.0. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/jennyzzt/dgm) · [Detail or license](https://github.com/jennyzzt/dgm/blob/main/README.md)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R05 — autoresearch

**Repository:** `karpathy/autoresearch`. **Review date:** 2026-09-17.

**Observed:** A compact single-GPU training experiment loop with a fixed run budget and kept/discarded candidates.

**Proposed Research Studio use:** Small reviewable diffs, fixed experiment budgets, immutable evaluation code and an experiment ledger.

**Caveat:** The published setup is GPU-specific. Do not copy its advice to disable permissions; preserve host approvals.

**License note:** MIT stated in README. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/karpathy/autoresearch) · [Detail or license](https://github.com/karpathy/autoresearch/blob/master/program.md)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R06 — AI Scientist v2

**Repository:** `SakanaAI/AI-Scientist-v2`. **Review date:** 2026-09-17.

**Observed:** Agentic experiment-tree search, experiment management, analysis and manuscript generation.

**Proposed Research Studio use:** Visual experiment branches; bounded debugging; final synthesis budget; inspect generated figures.

**Caveat:** Source-available under a custom responsible-use license, not treated here as ordinary permissive OSS. Research automation is not teaching.

**License note:** Custom AI Scientist Source Code License. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/SakanaAI/AI-Scientist-v2) · [Detail or license](https://github.com/SakanaAI/AI-Scientist-v2/blob/main/LICENSE)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R07 — Agent Laboratory

**Repository:** `SamuelSchmidgall/AgentLaboratory`. **Review date:** 2026-09-17.

**Observed:** Research-assistant workflow spanning literature, planning, experiments and reports; includes copilot mode.

**Proposed Research Studio use:** Editable phase handoffs and explicit human review checkpoints.

**Caveat:** Copilot participation is not evidence that the system trains independent research competence.

**License note:** MIT. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/SamuelSchmidgall/AgentLaboratory) · [Detail or license](https://github.com/SamuelSchmidgall/AgentLaboratory/blob/main/README.md)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R08 — AI-Researcher

**Repository:** `HKUDS/AI-Researcher`. **Review date:** 2026-09-17.

**Observed:** A repository for autonomous scientific-innovation workflows.

**Proposed Research Studio use:** Compare idea-to-experiment-to-report decomposition with our project lifecycle.

**Caveat:** No code reuse until license, dependencies and interface compatibility are resolved. Claims of production readiness are upstream descriptions, not our validation.

**License note:** Not established in this review. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/HKUDS/AI-Researcher) · [Detail or license](https://github.com/HKUDS/AI-Researcher)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R09 — STORM / Co-STORM

**Repository:** `stanford-oval/storm`. **Review date:** 2026-09-17.

**Observed:** Multi-perspective question asking, collaborative discussion and a shared information map.

**Proposed Research Studio use:** An editable question map and a mentor that invites participation before drafting.

**Caveat:** Its output is knowledge curation, not automatically an original or publication-ready scientific contribution.

**License note:** MIT. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/stanford-oval/storm) · [Detail or license](https://github.com/stanford-oval/storm/blob/main/README.md)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R10 — recursive-research

**Repository:** `Anjos2/recursive-research`. **Review date:** 2026-09-17.

**Observed:** A research skill with source tiering, iterative exploration and disk checkpoints.

**Proposed Research Studio use:** Question ledgers, source-quality prompts and resumable research summaries.

**Caveat:** Its PhD-level wording is a project claim, not an independently validated educational outcome. Convert guidance into testable controller rules.

**License note:** MIT. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/Anjos2/recursive-research) · [Detail or license](https://github.com/Anjos2/recursive-research)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R11 — Scientific Agent Skills

**Repository:** `K-Dense-AI/scientific-agent-skills`. **Review date:** 2026-09-17.

**Observed:** A broad collection of scientific package and database skills using the Agent Skills format.

**Proposed Research Studio use:** A curated method-pack catalogue with prerequisites, dependency requests and teaching wrappers.

**Caveat:** Inspect each skill license, instructions and dependencies separately. Do not install the entire library or treat claimed validation as our testing.

**License note:** MIT repository; per-skill terms vary. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/K-Dense-AI/scientific-agent-skills) · [Detail or license](https://github.com/K-Dense-AI/scientific-agent-skills#individual-skill-licenses)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R12 — PaperQA

**Repository:** `Future-House/paper-qa`. **Review date:** 2026-09-17.

**Observed:** Question answering over scientific documents with citations.

**Proposed Research Studio use:** Evidence passages linked to claims; source-grounded answers and inspectable retrieval.

**Caveat:** A generated citation still needs a support check. Metadata access is not full-text permission.

**License note:** Apache-2.0. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/Future-House/paper-qa) · [Detail or license](https://github.com/Future-House/paper-qa)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R13 — ASReview

**Repository:** `ASReview/asreview`. **Review date:** 2026-09-17.

**Observed:** AI-assisted screening with human inclusion decisions and simulation tools.

**Proposed Research Studio use:** A screening queue, inclusion/exclusion reasons and review progress audit.

**Caveat:** Prioritized screening is not a guarantee of complete recall or a valid review protocol.

**License note:** Check selected release. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://asreview.nl/) · [Detail or license](https://github.com/ASReview/asreview)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R14 — Docling

**Repository:** `docling-project/docling`. **Review date:** 2026-09-17.

**Observed:** Document conversion including layout-aware PDF parsing.

**Proposed Research Studio use:** A document ingestion boundary that preserves page locations, tables and extraction confidence.

**Caveat:** Extraction can fail; original pages remain the authority. Review model and dependency licenses separately.

**License note:** MIT (code). Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/docling-project/docling) · [Detail or license](https://github.com/docling-project/docling)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R15 — Zotero

**Repository:** `zotero/zotero`. **Review date:** 2026-09-17.

**Observed:** Reference collection, annotation, citation and organization.

**Proposed Research Studio use:** Connect existing libraries through APIs and exchange formats rather than duplicate a full reference manager.

**Caveat:** Account access and full-text rights are separate from the software license. Prefer an adapter over bundling the desktop app.

**License note:** See upstream COPYING; component review required. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/zotero/zotero) · [Detail or license](https://github.com/zotero/zotero/blob/main/COPYING)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R16 — QMD

**Repository:** `tobi/qmd`. **Review date:** 2026-09-17.

**Observed:** Local search over notes and document collections.

**Proposed Research Studio use:** A project-local retrieval index with original files and provenance preserved.

**Caveat:** Retrieval ranking is not a truth or source-quality judgment.

**License note:** Check selected release. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/tobi/qmd) · [Detail or license](https://github.com/tobi/qmd)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R17 — The Turing Way

**Repository:** `the-turing-way/the-turing-way`. **Review date:** 2026-09-17.

**Observed:** An open handbook covering reproducibility, project design, communication, collaboration and ethics.

**Proposed Research Studio use:** A just-in-time research curriculum with attribution and contextual exercises.

**Caveat:** A handbook is not an assessment engine; build original tasks and check independent transfer.

**License note:** CC BY content; see LICENSE.md. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://book.the-turing-way.org/) · [Detail or license](https://github.com/the-turing-way/the-turing-way/blob/main/LICENSE.md)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R18 — Carpentries instructor training

**Repository:** `carpentries/instructor-training`. **Review date:** 2026-09-17.

**Observed:** Open training material for instructors teaching computational skills.

**Proposed Research Studio use:** Short explanations, guided practice, feedback and reflection on teaching effectiveness.

**Caveat:** Adapt instructional principles; do not assume an AI tutor replicates a trained human instructor.

**License note:** Check content and code terms. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/carpentries/instructor-training) · [Detail or license](https://carpentries.github.io/instructor-training/)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R19 — nbgrader

**Repository:** `jupyter/nbgrader`. **Review date:** 2026-09-17.

**Observed:** Assignment creation, notebook grading and feedback workflows.

**Proposed Research Studio use:** Exercise templates, hidden test separation and a human-review path for open-ended answers.

**Caveat:** Passing notebook tests is narrower than demonstrating scientific judgment. Student code needs execution isolation.

**License note:** BSD-3-Clause. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/jupyter/nbgrader) · [Detail or license](https://nbgrader.readthedocs.io/)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R20 — PrairieLearn

**Repository:** `PrairieLearn/PrairieLearn`. **Review date:** 2026-09-17.

**Observed:** Question authoring with randomized and automatically graded problems.

**Proposed Research Studio use:** Parameterized practice and unseen transfer checks, not repeat-the-same-answer quizzes.

**Caveat:** Do not embed the full platform by default. License scope and question content need separate review.

**License note:** See upstream multi-part LICENSE. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/PrairieLearn/PrairieLearn) · [Detail or license](https://github.com/PrairieLearn/PrairieLearn/blob/master/LICENSE)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R21 — Py-FSRS

**Repository:** `open-spaced-repetition/py-fsrs`. **Review date:** 2026-09-17.

**Observed:** A Python implementation of spaced-repetition scheduling.

**Proposed Research Studio use:** Schedule review of definitions and methods while keeping practical transfer assessments separate.

**Caveat:** Recall scheduling alone cannot establish research competence. The prototype uses a simple demo schedule, not FSRS.

**License note:** MIT. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/open-spaced-repetition/py-fsrs) · [Detail or license](https://github.com/open-spaced-repetition/py-fsrs)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R22 — MLflow

**Repository:** `mlflow/mlflow`. **Review date:** 2026-09-17.

**Observed:** Experiment and AI-system tracking, tracing, evaluation and version-management capabilities.

**Proposed Research Studio use:** Link run configuration, outputs and candidate evaluations in a comparable record.

**Caveat:** Keep it optional for small local projects; exporting research logs can disclose sensitive information.

**License note:** Apache-2.0. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/mlflow/mlflow) · [Detail or license](https://mlflow.org/docs/latest/)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R23 — DVC

**Repository:** `treeverse/dvc`. **Review date:** 2026-09-17.

**Observed:** Data versioning and machine-learning experiment tooling.

**Proposed Research Studio use:** Record data-version identifiers beside code revisions and results.

**Caveat:** Remote data storage remains an explicit user configuration; do not upload datasets by default.

**License note:** Apache-2.0. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/treeverse/dvc) · [Detail or license](https://github.com/treeverse/dvc)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R24 — Snakemake

**Repository:** `snakemake/snakemake`. **Review date:** 2026-09-17.

**Observed:** A workflow manager for reproducible data analysis.

**Proposed Research Studio use:** Dependency-aware experiment steps and selective reruns when inputs change.

**Caveat:** Use for computational pipelines, not as a substitute for the conversational teaching controller.

**License note:** MIT. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/snakemake/snakemake) · [Detail or license](https://snakemake.readthedocs.io/)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R25 — Quarto

**Repository:** `quarto-dev/quarto-cli`. **Review date:** 2026-09-17.

**Observed:** Scientific publishing with executable documents and manuscript projects.

**Proposed Research Studio use:** Manuscripts linked to computations, citations, figures and supplementary materials.

**Caveat:** A rendered document is not a verified manuscript. Check binaries, extensions and underlying dependencies separately.

**License note:** MIT per current upstream README. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://quarto.org/docs/manuscripts/) · [Detail or license](https://github.com/quarto-dev/quarto-cli)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R26 — RO-Crate Python

**Repository:** `ResearchObject/ro-crate-py`. **Review date:** 2026-09-17.

**Observed:** A Python library for packaging research-object metadata.

**Proposed Research Studio use:** Portable project exports that describe datasets, software, people, licenses and outputs.

**Caveat:** Metadata packaging cannot recreate unavailable inputs or missing environment dependencies.

**License note:** Check selected release. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/ResearchObject/ro-crate-py) · [Detail or license](https://www.researchobject.org/ro-crate/)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R27 — Inspect AI

**Repository:** `UKGovernmentBEIS/inspect_ai`. **Review date:** 2026-09-17.

**Observed:** A framework for language-model evaluations and inspection of their results.

**Proposed Research Studio use:** Reusable tasks and scorers, evaluation logs, isolated execution and regression suites.

**Caveat:** Evaluators can be wrong or gamed; retain human review and frozen independent test sets.

**License note:** MIT. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/UKGovernmentBEIS/inspect_ai) · [Detail or license](https://inspect.aisi.org.uk/)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R28 — BixBench

**Repository:** `Future-House/BixBench`. **Review date:** 2026-09-17.

**Observed:** A benchmark of agent tasks in computational biology.

**Proposed Research Studio use:** Domain-specific executable research tasks with defined outputs.

**Caveat:** A narrow benchmark is not a measure of universal PhD-level capability; inspect individual dataset terms.

**License note:** Apache-2.0 repository. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/Future-House/BixBench) · [Detail or license](https://github.com/Future-House/BixBench)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R29 — ScienceIDE

**Repository:** `aitofound/ScienceIDE`. **Review date:** 2026-09-17.

**Observed:** Scientific-code repair and implementation environments with execution-based checks.

**Proposed Research Studio use:** Turn reproducible scientific repositories into guided tasks with testable outcomes and measured difficulty.

**Caveat:** New preview: the repository says only a subset of environments and tasks is released. Training an agent is not automatically teaching a person.

**License note:** Per-environment upstream terms; review required. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/aitofound/ScienceIDE) · [Detail or license](https://github.com/aitofound/ScienceIDE)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.

## R30 — Lean / mathlib

**Repository:** `leanprover-community/mathlib4`. **Review date:** 2026-09-17.

**Observed:** Formalized mathematics and proof infrastructure for Lean 4.

**Proposed Research Studio use:** An optional formal-proof check alongside plain-language derivations and counterexample tasks.

**Caveat:** A formal proof establishes the encoded proposition under its assumptions, not that those assumptions describe a real system.

**License note:** Apache-2.0. Verify the exact component and selected release before reuse.

**Sources:** [Primary repository/documentation](https://github.com/leanprover-community/mathlib4) · [Detail or license](https://github.com/leanprover-community/mathlib4)

**Inspection boundary:** Primary README / documentation; not installed, executed or security-audited.
