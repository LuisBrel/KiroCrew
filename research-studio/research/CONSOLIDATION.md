> **Historical prototype-era research review.** Retained for design provenance. The current executable scope and verification boundaries are in `../docs/FEATURE_MATRIX.md`; references below to a prototype, proposed integration or old fixture counts are not claims about this release.

# Research Studio: research and consolidation blueprint

**Dated review: 17 September 2026.** This document separates upstream observations from our proposed design. The accompanying HTML implements a browser-only interaction prototype. It is not a release of the proposed KiroCrew application.

## 1. The product should improve two things independently

Research Studio should help produce inspectable research and help a person develop the ability to conduct and defend research. Those are different outcomes. A paper produced by an autonomous worker does not prove that its owner understands the method. A teaching conversation that feels productive does not establish a reproducible result.

The proposed application therefore has three separate ledgers: execution, scientific evidence and learner performance. Execution records whether an operation ran; scientific evidence records what its outputs support; learner performance records demonstrated work, assistance, feedback and later transfer. Neither model confidence nor a successful process exit can overwrite the other two.

“RSL” is used here as a working label for **recursive self-learning / self-improvement**, not as the name of one confirmed standard or dependency. We distinguish learning from approved experience, optimizing procedures, and changing model weights. The third is not a consequence of installing a skill file.

The current mockup shows this separation. It runs an actual synthetic calculation, but labels mentor responses as scripted and assessment as structural. Its improvement panel compares two fixed rules on visible fixtures; it does not learn a new model or silently alter its own source.

## 2. Review scope and evidence limits

The landscape review covers 30 projects across research agents, self-improvement, evidence, teaching, reproducibility and evaluation. We inspected primary repository READMEs, selected documentation and selected license files. It is not a census of every “PhD” repository, a full code audit or a benchmark reproduction.

The machine-readable inventory records an observed capability, a proposed feature, a caveat, a license note and primary links for every entry. The complete source index is `REPOSITORY-CATALOG.md`. IDs such as **R01** below refer to that index. No repository was installed or executed for this review, and no third-party implementation was copied into the prototype.

Repository marketing, task-specific evaluation and platform behavior have different evidentiary status. A repository describing its workflow as “PhD-level” does not validate its teaching, certify its outputs or imply general scientific competence. Likewise, an open README or hosted demo is not proof that the complete product source is available.

## 3. The most consequential discoveries

### ScienceBuddy: useful separation, incomplete product availability

ScienceBuddy describes an inner loop that revises an agent's harness while the model is fixed, and an outer loop that trains the model while the selected harness is fixed. Its released Simple-SciBuddy implementation is a simplified experiment. The README explicitly excludes the hosted workspace frontend, account system and product API. Its experiment uses a frozen task release and bounded simulated feedback. [R01]

**Proposed adaptation:** retain versioned research episodes and distinguish workflow changes from weight updates. Inspect correction provenance, compare a candidate with its parent under matched conditions and keep a final test set outside the proposal process. Do not present the public repository as a complete embeddable research tutor.

### GEPA and DSPy: optimize a measurable component

GEPA provides reflective optimization of text-defined components, including prompts and programs; DSPy provides structured language-model programs and optimizers. [R02–R03]

**Proposed adaptation:** optimize one constrained component at a time: query formulation, structured extraction, tool-error recovery or a hint policy. Define the evaluator first. Evaluate the existing version again under the same budget. A higher answer score that leaks solutions, raises cost unacceptably or degrades learning is not an acceptable tutor improvement.

### DGM and autoresearch: keep changes small and testable

The Darwin Gödel Machine explores changes to agent code and evaluates them empirically in a coding setting. autoresearch demonstrates a narrow, budgeted training-experiment loop. [R04–R05]

**Proposed adaptation:** candidates live in isolated worktrees or versioned directories; trials have resource ceilings and produce records; the controller can keep or discard changes. These examples do not justify unrestricted self-modification, disabling approval mechanisms or assuming coding results transfer to science education.

### Research agents: stages are useful, generated papers are not evidence of validity

AI Scientist v2, Agent Laboratory, AI-Researcher and recursive-research offer examples of staged investigation, tool execution, role separation or iterative synthesis. [R06–R08, R10]

**Proposed adaptation:** turn each stage into a typed artifact and a reviewable transition. Preserve negative results and evidence gaps. Agent Laboratory's human-collaboration direction is particularly relevant to mode switching. Do not use agreement among agent personas as independent scientific validation.

AI Scientist v2 carries a custom AI Scientist Source Code License. It is not appropriate to describe all reviewed repositories as permissively licensed open source. Reuse requires a review of the selected component and its terms. [R06]

### Co-STORM: research with the human in the loop

STORM and Co-STORM focus on knowledge curation, questions, perspectives and reports with citations; Co-STORM includes human participation. [R09]

**Proposed adaptation:** an editable question map with branches for assumptions, evidence, alternatives and unresolved subquestions. The user should be able to reject an unhelpful branch, decide what to investigate next and explain why. Knowledge curation remains distinct from experimental discovery.

### Scientific Agent Skills: curate, do not bulk-trust

K-Dense's repository now uses the Scientific Agent Skills name and contains procedural guidance across scientific tools and domains. Its repository license does not settle every skill's terms; its own documentation calls for reviewing what is installed. [R11]

**Proposed adaptation:** selected method packs with prerequisites, provenance, examples, supported versions and tests. Translate procedures into teaching sequences rather than dumping a large skill collection into every agent context. Remote-service access, software installation and specialist judgments still require their own permissions and validation.

## 4. An evidence workspace, not a citation decoration system

PaperQA, ASReview, Docling, Zotero and QMD cover different parts of the evidence workflow: document-based answering, assisted screening, conversion, reference management and retrieval. [R12–R16] They should not be merged into a single “truth score.”

The proposed pipeline is discovery → access decision → document parsing → deduplication → screening → reading → claim annotation → synthesis. A failed full-text retrieval leaves an abstract-level record, not a fabricated full-paper summary. A matching DOI establishes bibliographic identity, not that a passage supports a particular sentence.

Every source should preserve bibliographic identity, original location, retrieval time, access level, relevant passages, correction/retraction flags and redistribution rights. Every claim should preserve its exact wording, scope, supporting and conflicting evidence, interpretation and unresolved gaps. Every quantitative result should point to a run, inputs, code and an environment.

Retrieval ranking can prioritize reading; it cannot determine truth. AI-assisted screening can prioritize items; exclusion decisions and coverage require a suitable review protocol. Parsing tables or formulas requires checks against the original where important. A source under access restriction must not be silently republished in an export.

The mockup's four evidence cards are explicitly **design references**, not citations to a completed empirical study. This avoids implying that a software README validates a teaching outcome or the numeric result of the bundled simulation.

## 5. An apprenticeship designed around user action

The Turing Way and Carpentries instructor training provide useful curricular and instructional reference points. nbgrader and PrairieLearn provide patterns for executable assignments and structured feedback. Py-FSRS provides a memory-scheduling implementation. [R17–R21]

The proposed interaction is task → explanation → attempt → feedback → revision → explicit next decision. A learner can ask for a demonstration, but the assistance remains recorded. The controller must hold at learner checkpoints, including when autonomous work is active elsewhere in the same project.

Each lesson should carry a clear objective, prerequisites, a short explanation, a worked example, common mistakes, a task, a rubric and a transfer task. Longer explanations should be expandable. Mathematics should define symbols, show substitutions and intermediate steps, and verify the answer. A foundations path must coexist with small authentic investigations rather than postponing research indefinitely.

Assessment should distinguish the artifact's quality from the amount of support used. The student may produce a good result with substantial assistance; that is valuable without proving independence. A later unseen task, completed with less assistance and followed by a delayed check, supplies stronger learner evidence.

Do not score personality or “resolve” as a fixed trait. Record observable habits: stating the next test, logging an unsuccessful attempt, asking a precise question, revising a conclusion and deciding to stop an unproductive approach. Breaks and requests for help should not be penalized.

Spaced review targets memory; it does not by itself measure scientific judgment. Notebook unit tests can establish properties of code; they do not prove the choice of method was appropriate. Open-ended assessment should retain rubric version, actual submission, assistance, feedback rationale, uncertainty and an appeal/reassessment path.

A doctoral-quality goal should be operationalized through demanding work, reproducibility, novel-task transfer and domain-expert criticism. It should not be represented as an app-issued credential or a universal mastery percentage.

## 6. Reproducibility and manuscript production

MLflow, DVC, Snakemake, Quarto and RO-Crate represent useful patterns for run tracking, data versioning, dependency-aware pipelines, computational manuscripts and portable research metadata. [R22–R26]

Use adapters rather than require all five systems for every project. A small theoretical project does not need a machine-learning tracking service. A simple reproduction may need a lockfile, script and dataset hash before it needs a pipeline manager.

A run record should include immutable identity; project and protocol versions; input and code hashes; environment and tool versions; parameters; seed where relevant; start/end times; status; resource consumption; stdout/stderr; output hashes; verification checks; and the reason for cancellation or failure. Keep an honest “not executed” state. Imported records are not automatically authenticated or reproduced.

Manuscript claims should be traceable to those records or inspected passages. Re-running an analysis that changes a table should mark dependent sections stale. Drafting, revising and responding to reviewers are distinct tasks; the user must eventually be able to explain the methods and conclusions being attributed to them.

Quarto is a candidate renderer, not a paper-validity engine. The proposed publication planner should recheck a target venue's current official scope, policies, fees, format, authorship and AI-use rules. No automatic submission, public release, fee payment or author-list alteration should occur without approval of the exact material.

In the mockup, the manuscript editor exports plain Markdown and inserts actual browser-run values. It does not run Quarto, verify bibliography entries or check a journal website.

## 7. Evaluation should precede self-improvement

Inspect AI supplies agent-evaluation infrastructure; BixBench supplies a specialized computational-biology evaluation setting; Lean/mathlib provides formal verification tools for suitable mathematical statements. ScienceIDE explores executable scientific environments, but its reviewed public release is a partial preview. [R27–R30]

Our evaluation should have separate suites for scientific correctness, evidence support, tool reliability, privacy and security, learning behavior, reproducibility, latency and cost. A domain benchmark is not a universal science exam. Formal proof checking confirms the encoded statement under the accepted assumptions, not that the statement models the intended real-world question.

For a tutor, include adversarial cases such as giving the final answer before an attempt, awarding competence for copied work, praising a wrong derivation, skipping a prerequisite, overloading the learner and allowing an unattended loop to bypass a learning checkpoint. Optimize useful assistance and later independent performance, not message length or immediate user approval alone.

For the evidence system, include nonexistent citations, real-but-irrelevant citations, missing full text, contradictory sources, retractions, prompt injection in documents and corrupted parser output. For experiments, include invalid parameters, missing dependencies, wrong environment, stale artifacts, seed handling, partial failure and cancellation.

## 8. Controlled recursive improvement: proposed production contract

The improvement agent is a proposer, not the owner of its own authorization. The application controller should enforce:

**Observe.** Collect approved task episodes, including actual errors, corrected artifacts and successful controls. Minimize personal data and record consent, provenance and retention. A model-generated diagnosis is a hypothesis until supported.

**Propose.** State a concrete failure pattern, a causal hypothesis, the exact allowed files/components to change, an expected benefit and possible regressions. A proposal without adequate evidence can be skipped. Keep candidate and parent versions immutable.

**Preflight.** Validate syntax, schemas, dependency/source restrictions and resource limits before execution. Run in an isolated worker. Do not allow candidate code to modify the controller, approval mechanism, secret store or evaluator answers.

**Evaluate.** Separate development episodes, selection tasks and a sealed final-test set. Compare parent and candidate on matched tasks and budgets, with repeated trials for stochastic behavior and an appropriate uncertainty analysis. Record all candidates and stopping rules. Repeatedly selecting on the same validation set can itself overfit; refresh or rotate the selection process while preserving final-test integrity.

**Decide.** Require all hard safety and data-integrity gates to pass. Evaluate tradeoffs rather than hide them in a single “intelligence score.” A tie or inconclusive result retains the parent. Include human review for changes with new behavioral or data-access consequences.

**Promote and monitor.** Approve an exact artifact hash and dependency set. Apply to a limited canary scope, preserve the parent and watch relevant failure signals. Expire approvals if the candidate bytes or requested permissions change. A rollback must restore the previous usable version, not only change a label.

**Learn again.** The next cycle may use verified consequences of the deployed change. It must not rewrite historical research results, erase mistakes, move the test answers into training, or mark the user's competence higher because the agent improved.

The prototype demonstrates only the decision flow around two prewritten rules. Its 12 cases are public toy fixtures. It computes 6/12 checks passed for the baseline and 12/12 for the candidate. Those numbers are not a learned improvement, generalization estimate or scientific benchmark result. They demonstrate that the UI is connected to real, inspectable local functions.

The candidate itself is intentionally simplistic: inspected, matching, non-retracted evidence may support a claim in the toy model. In real research, source quality, context, methods, replication and applicability still matter; a retracted source may also be valid evidence for a claim about its own retraction. A domain-aware claim model is needed beyond this illustration.

## 9. Three levels of self-improvement

**Approved memory and skill learning** should come first: reusable lessons, checked procedures and versioned examples. Include scope, provenance, confidence, expiry and a way to retract a bad lesson. Do not promote every chat message to permanent truth.

**Workflow or tool optimization** should come next: constrained changes to prompts, extraction schemas, retrieval strategies or orchestration. GEPA-style optimization is a candidate component, not a replacement for independent testing and human approval. [R02]

**Weight training** is a separate research campaign. It requires a model that may actually be trained, rights to the data, an isolated compute environment, reproducible training configuration, evaluation of the resulting model and a deployment plan. Installing an app into a hosted-model client does not change that hosted model's weights. ScienceBuddy's released experiment is instructive precisely because it names model and harness stages separately. [R01]

Default behavior should therefore be “learn useful verified procedures without changing weights.” Weight-level work can be an explicit later project rather than a promise made by a settings toggle.

## 10. Consolidation into KiroCrew

The proposed production shape is a standalone external App Kit package with a host adapter, a durable research controller, a curriculum/assessment engine, an evidence store and isolated experiment workers. Avoid a core fork unless a necessary extension point is demonstrably unavailable.

The current App SDK documentation confirms host-provided dashboard hooks and distinguishes them from a separately published client package. It also notes host-owned session identity and that a frontend guardrail is not isolation from other JavaScript in the dashboard document. Native calls should be authenticated and authorized at the backend, not trusted merely because the UI hides a button. [K1]

The adapter should resolve actual agent identities, preserve native Sessions folder ownership, create only app-owned trees and maintain stable mappings to durable project/workspace IDs. Existing user folders remain untouched. Folder and session creation need idempotent recovery; a failure between those operations should not produce duplicates on retry. Store workspace paths separately from display names.

The native dashboard should reuse host React and the App SDK rather than bundle a second React instance. Native chat can be embedded where supported. The mockup's DOM is a visual and behavioral specification, not a drop-in ESM app: the production port needs the manifest, permissions, lifecycle hooks, server routes and contract tests for the user's actual KiroCrew version.

No GitHub Actions configuration is included or enabled. A future release must preserve the user's fork/workflow settings rather than silently add remote automation. Routine checks can run locally unless a different execution policy is explicitly approved.

## 11. Recommended implementation order

Start with one complete guided reproduction: create the project, establish the native session, teach a prerequisite, execute a controlled task, inspect the result, write a defensible section and export the research record. Verify persistence, restart recovery and permission errors on the actual host before multiplying features.

Next add the evidence adapters and claim ledger, then reproducible runtime packs and manuscript rendering. Add the first self-improvement loop only after a meaningful evaluation suite exists. Start with one low-risk skill or extraction component. Introduce domain packs, specialized benchmarks and optional model training after their data, execution and review requirements are known.

Use dependencies selectively. Quarto integration does not require forking Quarto. Zotero integration does not require redistributing its desktop application. Study DGM's architecture without importing unrestricted self-modifying behavior. Study ScienceBuddy's model/harness distinction without implying its hosted frontend ships in our ZIP.

Each promoted dependency should have a selected commit or release, recorded license and attribution, transitive dependency review, capability declaration, installation consent and an uninstall plan. The review inventory is not that approval record.

## 12. Acceptance criteria and present status

The delivered prototype has real local editing, rule-based feedback, gated task advancement, a seeded numeric example, exports, filtering and a local rule-version switch with rollback. Autonomous phase events, native folders and mentor interactions are illustrative. Live agents, real search, production security and model learning are not implemented.

`tests/test-report.json` records the executed browser tests and the exact HTML checksum. The managed browser blocked native file/HTTP navigation, so tests rendered the released document using Playwright `set_content`. Native-origin storage durability is not established. Explicit memory-storage fixtures test the persistence protocol; denied storage is tested separately and visibly degrades to memory-only operation.

Before a real KiroCrew release, add native host integration tests, multi-process persistence and isolation checks, real model error/cancellation tests, external-source failure cases, learner-transfer evaluation, dependency/license review and domain-expert scrutiny. Passing a UI suite cannot stand in for those results.

The consolidated direction is a **research apprenticeship with inspectable artifacts and controlled change**, not a claim that assembling enough agents automatically creates a scientist or a doctoral education.

## Primary-source index

See `REPOSITORY-CATALOG.md` and `repository-review.json` for R01–R30. These store the primary repository/documentation links and the reviewed date.

**K1:** KiroCrew App Kit API reference, current `main`, inspected 17 September 2026: https://github.com/kirodotdev/KiroCrew/blob/main/docs/app-kit/api-reference.md

**R01 algorithm supplement:** https://github.com/Gen-Verse/ScienceBuddy/blob/main/docs/algorithm.md — inspected the implemented harness/model procedure, not only the product description.
