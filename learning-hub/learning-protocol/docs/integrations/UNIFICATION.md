# KopfSprung — Unification of overlapping capabilities

This document records the final decisions for every overlap between the
KopfSprung (Aion Learning Forge) package and the existing agents repo at
`~/Desktop/agents/`. Goal: one clear owner per capability, best of each kept.

---

## 1. German tutoring — RESOLVED: keep both, wired contract

**Pieces:**
- `mcps/language-tutor` (existing repo) — `language_assess_level`, `language_correct_text`, `language_explain_error`, `language_generate_dialogue`, `language_review_due_words`, `language_record_mistake`, `language_progress_report`
- `skills/tutor-language-cefr` (KopfSprung) — CEFR pedagogy, can-do outcomes, progression A1→B2
- `input/german_a1`, `input/german_a2`, `input/german_b1`, and `input/german_b2` (KopfSprung) — separately versioned CEFR A1-B2 study packages with vocabulary ledgers

**Decision:** They are **complementary layers**, not duplicates.
- **KopfSprung** owns the *pedagogy*: what to teach, in what order, mastery gates.
- **language-tutor MCP** owns the *mechanics*: structured vocab DB, error detection, spaced-repetition due words, progress reports.

**Contract (what the CEFR tutor does):**
1. Tutor plans the session from the CEFR package (can-do statements, topic maps).
2. Tutor calls `language_correct_text` on every learner answer; `language_explain_error` for grammar points.
3. Tutor calls `language_generate_dialogue` for practice material at the learner's CEFR level.
4. `language_review_due_words` feeds spaced repetition; `language_record_mistake` persists errors.
5. `language_assess_level` at session start / milestone to place the learner.

**Verified MCP tools:** `language_assess_level`, `language_correct_text`, `language_explain_error`, `language_generate_dialogue`, `language_review_due_words`, `language_record_mistake`, `language_progress_report`.

---

## 2. Course management — RESOLVED: KopfSprung owns the pipeline, course-manager MCP owns the archive

**Pieces:**
- `mcps/course-manager` (existing repo) — `course_upload`, `course_index`, `lecture_search`, `assignment_tracker`, `concept_map`, `quiz_generator`, `exam_simulator`, `course_export_syllabus`, `course_study_plan`
- `skills/course-ingestion-pipeline` + `coursepack_cli.py` (KopfSprung) — deterministic intake → transcribe → validate → build → render

**Decision:**
- **KopfSprung pipeline is the ONLY builder** of study packages (source → contract → study_guide/workbook/revision/assessment). It is deterministic, traceable, and validates. The old ad-hoc course building stops here.
- **course-manager MCP stays as the COURSE ARCHIVE + ASSIGNMENT TRACKER.** It registers/indexes what the pipeline produced, tracks deadlines, generates quizzes/exams *from already-built packages*, and exports syllabi.

**Contract:**
1. New materials → the domain-only `coursepack-intake` skill runs the canonical CLI
   (`intake → transcribe → validate → build`) for `input/<course_slug>/`.
2. After a successful build, the **factory team** calls `course_upload`/`course_index` to register the course in the archive.
3. Study-planning (assignments, deadlines, study plans) uses `assignment_tracker` + `course_study_plan` against registered courses.
4. `quiz_generator`/`exam_simulator` only run on built study packages — never on raw, unvalidated sources.

**Owner table:**
| Capability | Owner |
|---|---|
| Source → study package | `coursepack_cli.py` (KopfSprung) |
| Course registry / indexing | `course_upload`/`course_index` (course-manager MCP) |
| Lecture search | `lecture_search` (course-manager MCP) |
| Assignments / deadlines | `assignment_tracker` (course-manager MCP) |
| Concept maps | `concept_map` (course-manager MCP) |
| Quiz / exam generation | `quiz_generator`/`exam_simulator` (course-manager MCP) — on built packages only |
| Syllabus export | `course_export_syllabus` (course-manager MCP) |
| Study plans | `course_study_plan` (course-manager MCP) |

---

## 3. Math & verification — RESOLVED: math-sympy MCP is the deterministic engine, verification-engine skill is the gatekeeper

**Pieces:**
- `mcps/math-sympy` (existing repo) — `math_simplify`, `math_factor`, `math_solve`, `math_integrate`, `math_differentiate`, `math_matrix_ops`, `math_eigenvalues`, `math_verify_solution`, `math_plot_data`, `math_statistics`, `math_limit`
- `skills/verification-engine` (KopfSprung) — independent re-check protocol for math/code/data
- `skills/professor-math`, `skills/professor-statistics` (KopfSprung) — teaching roles

**Decision:** **No conflict — mandated pairing.** KopfSprung rules already require deterministic tools for calculation; math-sympy IS that tool.

**Contract:**
1. Any numeric claim in a lesson/assessment must be checked with `math_simplify`/`math_solve`/`math_integrate`/`math_verify_solution` (as appropriate) before being shown to the learner.
2. `verification-engine` skill runs the independent re-check protocol: solve with sympy, compare with the tutor's claim, log pass/fail.
3. `math_statistics`, `math_plot_data` are used by professor-statistics for data exercises.
4. All proofs of mastery that depend on numbers cite the sympy check result as evidence.

**Verified MCP tools:** `math_simplify`, `math_factor`, `math_solve`, `math_integrate`, `math_differentiate`, `math_matrix_ops`, `math_eigenvalues`, `math_verify_solution`, `math_plot_data`, `math_statistics`, `math_limit`.

---

## 4. Skill names / namespaces — RESOLVED: no rename, KopfSprung is a separate namespace

**Pieces:**
- Existing agents-repo skills (desk-based: research, coding, etc.) + learning skills
- KopfSprung skills (role-based: `professor-math`, `mastery-tutor`, `verification-engine`, …)

**Decision:** **Keep Learning Protocol skills in their own project folder** (`<kirocrew_apps>/learning-hub/learning-protocol/skills/`, 44 skills) registered as a custom skill path in the host application. The `domains/` manifests group those flat skills into a shared core and subject packs without duplicating files. No ID collisions with existing desks (verified). Do not merge the project skills into shared desks — they are coupled to the assistant manifest and learner runtime. The former product, Python package, assistant IDs, and schema IDs remain `KopfSprung`/`kopfsprung` for compatibility.

**Namespace rule going forward:** new learning/pedagogy skills go under KopfSprung; new research/coding tooling skills go under the desks. If a capability genuinely belongs to both, the KopfSprung skill is the pedagogical wrapper and the desk skill is the raw tool.

---

## 5. What was deleted / retired

| Item | Action | Reason |
|---|---|---|
| `agents/aion-learning-os-all-in-one.md` | removed (was a duplicate of `kopfsprung-all-in-one.md`, same bytes) | duplicate |
| Any future ad-hoc course building | banned by contract §2 | pipeline owns building |

---

## Verified inventory used in this document

- language-tutor MCP: 7 tools (listed above)
- course-manager MCP: 9 tools (listed above)
- math-sympy MCP: 11 tools (listed above)
- Learning Protocol skills: 44 folders; 43 are assistant-manifest skills and
  `coursepack-intake` is explicitly domain-only under `course-factory` (verified)
- KopfSprung assistants: 24 definitions, 24 rule files (verified 1:1)
- Learning teams defined: 6 (Math, German, AI, Statistics, Humanities, Factory)
