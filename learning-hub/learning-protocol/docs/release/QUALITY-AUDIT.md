# Quality Audit — Learning Protocol 2.0.0

**Audit date:** 2026-08-02

**Verification refresh:** 2026-08-22
**Release verdict:** **PASS for packaged release and controlled deployment.** Target-host acceptance remains required because model behavior, enabled tools, document rendering, and permissions vary by host/backend installation.

> Historical evidence boundary: the inventory and pass counts below describe the
> 2026-08-22 release. The 2026-08-26 learning extensions bring the current tree to
> 45 skills and 37 workflows and add German/Python knowledge exports, tutor
> handoffs, and a living roadmap. Their current acceptance evidence is recorded in
> `output/learning-extension-validation.json`; the older 99-test result must not be
> presented as certification of those later additions.

The project is now user-facing as `Learning Protocol`. Historical `KopfSprung`
names remain only in compatibility-sensitive package, assistant, and schema
identifiers.

## 1. Scope audited

The audit covered the unified source-to-mastery repository rather than only the original tutoring prompt or the deterministic document generator.

| Area | Audited inventory |
|---|---:|
| Assistant Rule profiles | 24 |
| Agent Skills | 45 |
| Workflows | 34 |
| Persistent JSON schemas | 14 |
| Operational scripts | 29 |
| Deterministic compiler Python tools | 14 |
| Configured course projects | 9 |
| Validated `study_package.json` contracts | 8 |
| IU Applied AI core topic maps | 24 |
| Unit/integration tests | 116 |
| Static behavioral benchmark cases | 89 |

The reviewed scope includes source intake and authority mapping, optional `book-to-skill` reference compilation, content-contract synthesis, prerequisite and roadmap design, deterministic study-document generation, runtime publication, teaching, assessment, learner evidence, spaced review, source updates, security, and release packaging.

## 2. Automated validation

The final release gate executes:

```bash
python scripts/validate_package.py
python scripts/run_portability_checks.py
python aion.py courses-audit
python -m unittest discover -s tests -v
python scripts/run_static_benchmarks.py
```

Final results:

| Check | Result |
|---|---|
| Repository structure and required files | PASS |
| Agent Skill frontmatter, names, triggers, and references | PASS |
| Assistant manifest Rules/Skill references | PASS |
| JSON parsing and Python syntax | PASS |
| Relative links, control characters, and path-leak checks | PASS |
| Shell/PowerShell portability checks | PASS |
| Unit/integration suite | **116/116 PASS** (verification refresh: 2026-08-26) |
| Static benchmark integrity | **89/89 PASS** |
| Aggregate course-contract audit | **8/8 structurally valid** |
| Locally source-reproducible contracts | **4/8** |
| Clean single-root ZIP extraction and smoke suite | PASS |

## 3. Course-contract and provenance findings

Structural validity and source reproducibility are intentionally reported separately.

| Provenance class | Courses | Audit interpretation |
|---|---|---|
| `local_sources_complete` | German A1, A2, B1, B2 | The files named in `meta.generated_from` are present locally. |
| `contract_only` | Mathematics: Analysis, Statistics, Cloud Computing, Intercultural/Ethical Decision-Making | The imported contract validates, but one or more named proprietary authoring sources are not redistributed. Re-intake is required before claiming a locally reproducible or authoritative rebuild. |
| Pending synthesis | Artificial Intelligence | `COURSE_PROJECT.md` exists; a model-authored content contract has not yet been produced. |

The aggregate audit therefore reports **8/8 structurally valid, 4/8 source-reproducible, four provenance warnings, and one pending synthesis project**. Contract-only examples remain useful as schema and compiler fixtures but are not represented as independently source-verifiable editions.

## 4. Source reconciliation finding

Two supplied records describe different scopes for IU course `DLBDSMFC01`:

- the April 2024 IU handbook includes sequences and series, functions and inverse functions, differential calculus, integral calculus, and differential calculus in $\mathbb{R}^n$;
- the imported Mathematics contract identifies a 2025 coursebook edition and substitutes first-order differential equations for the $\mathbb{R}^n$ unit.

The repository preserves both versioned views. It does not silently merge them or label the contract-only 2025 view as the current official scope. Course publication must select and record the governing source edition.

## 5. Study-document render QA

Two full learner-facing guides were rebuilt through the production compiler and rendered with LibreOffice for page-level inspection:

| Artifact | Pages | Text anomaly scan | Visual inspection |
|---|---:|---|---|
| Mathematics: Analysis — `Study_Guide.docx` | 56 | 0 occurrences of `¿`, `�`, `□`, or `▯` | Representative pages inspected across formulas, tables, worked procedures, delimiters, integrals, exponents, and final sections. |
| German A1 — `Study_Guide.docx` | 72 | 0 occurrences of `¿`, `�`, `□`, or `▯` | Representative pages inspected across grammar, vocabulary, exercises, tables, and closing sections. |

The mathematics render was additionally checked after the final `\approx` normalization. Page 43 displays the approximation symbol correctly. Table rows are configured not to split across pages.

This was a **representative visual inspection**, not a claim that every page of every generated artifact was manually reviewed. The release retains deterministic scans and a render workflow so each newly compiled course can be inspected before publication.

## 6. Correctness and behavior controls

Resolved design risks include:

1. **Conversation-memory overclaim:** files, evidence records, and session receipts are the durable source of truth.
2. **False mastery:** mastery requires independent execution, transfer, and delayed-retention evidence; a generated guide or assisted answer is insufficient.
3. **Source-to-course gap:** source extraction is separated from pedagogical synthesis, assessment design, and runtime publication.
4. **Prompt injection from sources:** source material is treated as untrusted data and audited before skills or curricula are activated.
5. **Arithmetic and symbolic accuracy:** the mathematics workflow records tool verification and contains regression tests for equation rendering and calculation paths.
6. **One-size-fits-all instruction:** procedural, conceptual, language, programming, project, and writing adapters use different output and assessment contracts.
7. **Progress loss on updates:** stable topic identifiers and source diffs preserve unaffected evidence while changed topics return to review.
8. **Rights and provenance ambiguity:** source manifests, hashes, authority classes, and redistribution boundaries are explicit.
9. **Backend drift:** deterministic validators and static cases are separated from target-model acceptance tests.

## 7. Security and portability findings

- No credentials, learner records, generated source documents, or nested archives are included in the release.
- Personal and container-specific path patterns are rejected by package validation.
- `output/`, caches, bytecode, virtual environments, and temporary workspaces are excluded from the ZIP.
- The optional `book-to-skill` integration is not bundled. Learners install a reviewed upstream tag themselves, which keeps third-party code outside the core package boundary.
- Source files and generated skills remain subject to rights, sensitivity, malware, parser, and prompt-injection review.

## 8. Residual risks and honest limits

- Assistant creation and skill-path registration are completed in the host UI; the package does not write undocumented application internals.
- Model quality and tool availability vary by backend. The 89 benchmark definitions must still be exercised against the selected production model before high-consequence use.
- Deterministic extraction cannot infer every tacit prerequisite, diagram, exception, or assessment convention. A source-grounded synthesis review remains mandatory.
- Four imported course contracts are contract-only until authorized source files are supplied and re-ingested.
- Formal accommodations, laboratory supervision, institutional exam rules, and licensed professional judgment remain external responsibilities.
- Installation cannot guarantee mastery. The framework structures learning and records evidence; the learner must still perform sustained practice, transfer, and delayed retrieval.

## 9. Recommended target-environment acceptance test

1. Install the skills into a disposable custom Skills root and register it in the host.
2. Create the All-in-One assistant from `agents/kopfsprung-all-in-one.md` and `agents/assistant-manifest.json`.
3. Initialize a disposable learner workspace.
4. Ingest one legally available source set and inspect its authority/conflict map.
5. Optionally compile a progressive-disclosure reference skill with an externally installed, reviewed `book-to-skill` tag and run the source-skill audit.
6. Synthesize or review the course contract, then validate, build, render, inspect, and publish it.
7. Complete one diagnostic, one lesson, one independent check, one evidence update, one review scheduling action, and one session receipt.
8. Run representative target-model cases for mathematics paper work, CEFR teaching, programming verification, source conflict handling, state resumption, and prompt injection.
9. Promote to the main learner workspace only after those checks pass.
