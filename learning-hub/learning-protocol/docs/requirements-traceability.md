# Requirements Traceability

| Learner requirement | Primary implementation | Verification/evidence |
|---|---|---|
| Learn any topic from the correct starting point | `learning-orchestrator`, `universal-mastery-tutor`, domain adapters | diagnostic placement + evidence ladder |
| Break ideas to foundations and explain why | `first-principles-explainer`, W09 | explanation, boundary/counterexample, teach-back |
| Solve mathematics on paper step by step | `professor-math`, Three Pages references, W10 | annotated paper layout, independent and transfer problems |
| Select and interpret statistical methods | `professor-statistics`, decision/interpretation references, W11 | design/assumption/estimand card and contextual interpretation |
| Learn programming by doing | `instructor-programming`, W12 | runnable tests, modification task, project artifact |
| Build language ability A1→B2 | `tutor-language-cefr`, W13, IU German example | four-skill can-do gates and spiral review |
| Convert a book/document into a course | upstream `book-to-skill` + `book-to-skill-bridge` + `source-to-mastery` | source audit, coverage map, reviewed prerequisite graph |
| See full milestones and prerequisite order | `curriculum-architect`, W05 | curriculum graph, roadmap, risk/effort ranges |
| Resume consistently across sessions | workspace state, `progress-memory`, `session-continuity`, `session_cli.py` | session receipt and exact next action |
| Retain knowledge long term | `spaced-repetition-planner`, W17/W18 | due queue, recall quality, delayed-retention gate |
| Avoid false mastery | `mastery-assessment`, progress state machine | independent execution, transfer, delayed retention |
| Recover after errors or lapses | `socratic-remediation`, diagnostics, W15/W25 | misconception entry, corrected reattempt, recalibrated schedule |
| Use visuals and accessible formats | `visual-explainer`, `accessibility-adapter` | learner action with visual; equivalent evidence check |
| Research current resources | `research-librarian`, `learning-resource-evaluator`, W21 | source/version/authority evaluation card |
| Verify calculations, code, data, and citations | `verification-engine`, Verification Engineer | reproducibility record and discrepancy protocol |
| Learn safety-critical subjects responsibly | `high-stakes-learning-guardrails`, W26 | current authoritative sources, boundaries, safety case |
| Create or improve missing capabilities | `skill-builder`, Quality Auditor, W22/W24 | valid Agent Skill, trigger cases, tests, version/audit report |
| Operate as one assistant or a faculty | all-in-one Rules + 24-assistant manifest | host setup checklists and routing benchmarks |
| Map supplied IU Applied AI degree | `examples/iu-applied-ai` | 24 core topic maps, dependency roadmap, versioned scope reconciliation |
| Ingest full course/topic source sets | W27, `course_ingestion_pipeline`, `tools/course_intake.py` | manifest, hashes, extracted corpus, authority/conflict map |
| Compile one contract into multiple study outputs | W28/W29, `study-pack-compiler`, `tools/build_docs.py` | validated `study_package.json`, four DOCX variants, scan/render report |
| Distinguish usable contracts from reproducible source builds | `scripts/audit_courses.py`, course inventory | structural-validity and provenance states reported separately |
| Publish a course into the adaptive learner runtime | W30, `course-runtime-publisher`, `scripts/publish_course.py` | curriculum, roadmap, private course skill, source state, preserved evidence |
| Update sources without erasing progress | W32, source diff and stable IDs | changed-topic review flags and retained unaffected evidence |

## Limits that remain external

- The host/backend must provide the tools, file access, model capability, and permissions needed for a given workflow.
- Current or proprietary source material must be supplied or researched legally.
- A generated roadmap cannot guarantee mastery; the learner must produce valid evidence over time.
- Assistant creation is configured in the UI because the package does not write undocumented internal application data.
- Formal accommodations, professional licenses, laboratory supervision, and exam rules remain under the relevant institution or authority.
