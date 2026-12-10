# Change log

This is the Learning Hub app's change log. The bundled engine keeps its own in `learning-protocol/CHANGELOG.md`.

## 0.28.6 — 2026-12-10 · Session-Folder Check Works on the Installed App
- **`session_folders_check` and `session_folders_plan` (`mcp/conductor.py`).** An installed app ships its course tutors as `learning-hub--<course>` while `setup/session-folders.json` names the plain course id, so the shared planner refused every installed copy with about 70 errors and the conductor's first-run folder setup stopped. The conductor now compares plain course ids; a real mismatch (a missing or unknown folder) is still refused. New test `test_session_folders_check_accepts_an_installed_copy_with_namespaced_tutors`.
## 0.28.5 — 2026-12-10 · 19 Career Roadmap Courses on `main`, Diagram Full View
- **33 courses, 35 agents from source (`app.json`, `backend/course_catalog.py`, `agents/<roadmap-id>.json`, hub `catalog.json`).** The 19 career and skill roadmap courses (Git and GitHub, Linux, Docker, AWS Cloud Foundations, AI Engineer, Data Analyst, Machine Learning, AI Data Scientist, Full-Stack Web, Rust, iOS Swift, UX Design, System Design, On-Call and Incident Response, AWS CDK and CloudFormation, TypeScript, Algorithms Under Time, Behavioural Interviews, Product Management) existed only in the installed app. A fresh install from `main` registered 14 courses and would have dropped them. `ROADMAP_IDS` names them; `register_course.py` skips their sidebar folders. The opening `canonical-team-modes` marker missing from the pilot tutor prompts is restored.
- **Roadmap sources (corrected 2026-12-10).** The 19 roadmap courses' `study_package.json` sources and per-course source notes were first reported lost with the pilot directory. They survive in the research return `Learning-Hub-Research-Return` (21 courses: the 19 plus the Python and PostgreSQL add-on courses that the pilot merged into `python` and `sql-databases`). Each of the 19 return packages yields exactly the topic list in the hub catalog. They are restored to `learning-protocol/input/<source_folder>/` (git-ignored, local) and are not tracked.
- **Sidebar folders (`setup/session-folders.json`, `register_course.py`, `mcp/conductor.py`).** The shared planner caps an app at 40 folders and wants one folder per agent when an app ships 38 agents or fewer. The declaration is now 37 folders: Learning Hub, Conductor, Study Coach, Courses and one course folder for each of the 33 courses. The Tutor chats child is no longer declared; the gateway creates it on the first tutor session (folders that already exist are untouched). `register_course.py add` and `check` follow the same shape; `session_folders_check` is `ok` and `tests/test_session_folders.py` passes for learning-hub again.
- **Conductor (`agents/learning-hub-conductor.json`).** Knows thirty-three courses and lists the 19 roadmap tutors.
- **First lessons (`backend/tutor_first_lesson.py`).** A level-0 first lesson and a subject pattern for each roadmap course.
- **Diagram full view (`ui/app/views/roadmap-diagram.mjs`, `ui/app/lh.css`).** The roadmap and stage-progression diagrams expand to a full view and back (Escape closes it and returns focus to the button). Argument-map styles for the reader (`ui/app/render-client.mjs`).
- **Tests.** Course-count pins moved from 14 to 33 (`test_conductor_agent.py`, `test_mcp_conductor.py`, `test_frontier_harness.py`, `test_eight_course_preparation.py`, `test_integration.py`); `test_stage_progression_map_expands_and_collapses`.
## 0.28.4 — 2026-12-09 · Mathematics: Analysis from Syntea, Syntea-Format Mock Exam & Reusable Ingestion
- **Math Analysis exam prep (`data/tutor/exam_prep/math-analysis.json`).** 1,033 Syntea questions (718 single-choice, 315 open) with official answer keys for all of them, from a cycle-quiz sweep (895 questions, 18 cycles) and a mock-exam saturation (1,032 questions, 558 papers, last 200 with nothing new). All 18 Radio Syntea episodes with transcripts attach to their sections; the course book, formulary, review book (converted from .docx), practice exam, master solution and 11 session decks are synced.
- **Graded sample answers on open questions (`backend/practice.py`, `backend/service.py`, `ui/app/syntea-deck.mjs`).** `probe_evidence` keeps one Syntea-graded non-answer, half answer and full answer per question (points and feedback), exposed by `get_open_ended_rubric` and section intelligence and shown on the open-question card.
- **Syntea-format mock exam (`backend/exam.py`, `backend/tutor_routes.py`, `ui/app/exam.mjs`, `ui/app/views/exam-prep.mjs`).** `POST /practice/exam {source: "syntea"}` draws a timed paper in the course's recorded Syntea shape (Math: 14 single-choice + 6 open, 90 points) from the exam-prep bank, holds no answer before the hand-in, scores in exam points (a written answer marked "partly" earns half) and files no practice review. The Mock exam card gets a Paper choice when the course has a Syntea bank; Exam prep gets "Start Syntea-format mock exam".
- **University slides for Math units (`backend/unit_slides.py`).** 11 sha256-pinned decks: 2023 sessions 1–5, the session-6 recap (pp. 6–10) and the Q4-2024 slides 1–5.
- **Math tutor (`agents/math-analysis.json`).** Adds the Syntea exam-prep block the other course tutors carry, with the Math point scheme and what partial answers lost.
- **Reusable Syntea ingestion (`skills/syntea-ingestion`, `syntea-research/pipeline/syntea_course.py`, `syntea_harvest.mjs`, `build_course_bank.py`, `derive.py`).** One CLI with `status` and modes `from-zero`, `refresh-all`, `documents`, `assessments`, `radio`; grading needs `--yes`. The conductor maps the new skill (`prepare_install.py` allowlist updated).
- **Tests.** `tests/test_syntea_mock_exam.py`, `tests/ui/test_syntea_mock_exam_ui.py`, `tests/test_syntea_pipeline.py`, a probe-evidence import test, and Math in `tests/test_unit_slides.py`.

## 0.28.3 — 2026-12-08 · Unclipped SVG Diagrams, Channel-Routed Edges, Bullet Requirements & 4-Column Stages

- Fix SVG text clipping in `roadmap-diagram.mjs` by removing `objectBoundingBox` `clipPath` and widening diagram nodes (`220px`/`224px`), plus unobstructed channel routing for long/cyclic edges across mixed-parity rows.
- Move `Market` and `Level` out of overflowing badges into clean notes, convert **Role requirements** into a scannable bulleted list (`.lh-paths-req-list`), and arrange **Stages** in a responsive 4-column grid (`.lh-paths-stages-grid`) where opened stages span full width (`learning-paths.mjs`, `lh.css`).

## 0.28.2 — 2026-12-08 · Interactive Career & Skill Roadmap Diagrams, Hours & Layout Polish

- Add interactive SVG flowcharts (`roadmap-diagram.mjs`: `buildRoadmapDiagram`, `buildCareerDiagram`) across all 14 skill roadmaps and 4 career paths, with cycle-safe Kahn topological layering, non-colliding edge routing, clickable topic inspection, and stage jump navigation.
- Sort skill roadmap pills from easiest to hardest with full-mastery hour estimates (`~25h`–`~110h`), and remove the redundant `Learning path` `<select>` dropdown (`learning-paths.mjs`).
- Fix horizontal `.lh-paths-lesson-row` alignment, `Coverage:` label typography (`.lh-paths-note strong`), dotted section parsing in `cleanCoverageText`, ARIA `role="group"` + keyboard focus management, and mobile `.lh-diagram-scroll` scrolling (`lh.css`).

## 0.28.1 — 2026-12-08 · Dedicated Career Paths Tab, Skills Matrix & Course Tag Prefixes

- Promote **Career paths** (`ui/app/views/career-paths.mjs`) to a top-level section immediately after **Degree**, showcasing selectable career track cards, role skills/requirements matrices, structured stage progress, portfolio projects, and titled skill roadmaps.
- Add clear `(Tag)` prefixes (such as `(Linux)`, `(SQL · Postgres)`, `(Python)`, `(AWS CDK · IaC)`) across all 21 integrated courses via `scripts/roadmap-return/display-titles.json`, `catalog.json`, `course_catalog.py`, and readable roadmap titles in `compile_roadmap_paths.py`.
- Group **Choose a course** (`ui/app/shell.mjs`) cleanly into **Degree & core courses** and **Career & skill track courses** while keeping search filtering fast and intact.

## 0.28.0 — 2026-12-08 · 21 Integrated Roadmap Guides, Career & Roadmap Learning Paths & 4,151 Verified Python Checks

- Integrate all 21 courses from `Learning-Hub-Research-Return` into Learning Hub (`33` total courses): merge `python_zero_to_ml_ai` and `sql_databases` into `python` (`123` guide sections preserving all `55` baseline sections) and `sql-databases` (`146` guide sections preserving all `12` baseline sections), and register `19` new roadmap courses (`agents/`, `course-contracts/`, `imported-projects/`, `299` project briefs, and per-course MCP servers).
- Add the interactive **Learning Paths** workspace (`study_paths.py`, `learning-paths.mjs`, `degree.mjs`, `tutor-project.mjs`) with **`14` roadmap paths** (`2,396` lesson links), **`4` career paths** (`874` lesson links + `12` career projects), and shared completion syncing via `/api/courses/<id>/done-sections`.
- Author, bind, repair, and verify all **`4,151/4,151` `python_checks`** across all **`4,133/4,133` worked examples** (`0` errors, `0` missing, `QUALITY OK 14/14` across all `21` integrated courses) inside `scripts/roadmap-return/method-checks/`, `method-bindings/`, and `method-check-repairs/`.
- Harden fenced-code math skipping (`_PROSE_BOUNDARY` excluding inline `<math>`/`<annotation>`, multi-backtick fences in `quality.py`), spreadsheet/CLI escapes (`mathdetect.py`, `render.py`, `render-repairs.json`), and shared portable-visual parity (`skills/study-pack/runtime`).

## 0.27.16 — 2026-12-07 · Full MathML Environment Support, Missing-Element Rearrangements & Interactive Widget Parity

- Extend `mathml.py` (and synced `skills/study-pack/runtime/tools/guide_html/mathml.py` + `shared-renderer-manifest.json`) to support `aligned*`, `gathered*`, `equation`, and `equation*` environments without `md-math-error`.
- Add `lh-check` JSON schema and topic-matched `lh-sim` explorer hints to `local_tutor.dialogue()`, plus single pre-output `_TransientStreamError` retry resilience in `local_tutor._tutor_reply()`.
- Add explicit missing-element formula rearrangement guidance to `SKILL.md`, `tutor_math_methods.py` (`s-4-3`, `s-4-2`, `s-1-1`, `P0.16/P0.20`, `P0.5`, `P0.8/P0.9`), and `tutor_course_methods.py` (`statistics` + expanded `artificial-intelligence` & `computer-vision` entries).

## 0.27.15 — 2026-12-07 · Zero-to-Expert Local & Host Tutor Parity, MathML Hygiene & 14-Course Method Coverage

- Add Learning Hub LaTeX/MathML rendering hygiene (`$...$`, `\[...\]`, `\frac`), zero-to-expert explanation structure (symbol tables, purpose-indexed formula tables, preconditions/pitfalls, one-step-per-line worked examples + checks), and `lh-options` / `lh-check` widget guidance to `local_tutor.dialogue()` for Qwen 4 and local models (while keeping `supplied_source_only` and `unaided` modes strictly clean).
- Prevent premature `save_checkpoint` tool calls during ordinary Turn-1 explanations in `course-tutor` `SKILL.md` so host Tutor turns never stall on unexpected permission prompts.
- Complete 14-course method & artifact parity by adding `research-methods` to `tutor_course_methods.py` and `ARTIFACT_BINDINGS` in `tutor_modes.py`, and expand `_SEQUENCE_FORMULA_GUIDANCE` to include arithmetic & geometric sums (`S_n`, `S_\infty`) with validity conditions when requested.

## 0.27.14 — 2026-12-04 · Qwen 4 + Effort, Image Paste/OCR, Guided Study & Practice Consolidation

- Add **Qwen 4 · Local** (`qwen4-35b-a3b-oq8e-mtp`, 1M ctx, native vision, `high` model default) and per-conversation thinking effort selection (`off`, `low`, `high`, `xhigh` for Qwen 4; `low`, `medium`, `high`, `xhigh` for other local oMLX models).
- Expand local Tutor activity handoffs (Worksheet, Projects, Guided Study, Quiz, Flashcards, Exam Prep) and add proactive Guided Study coaching.
- Enable image paste and attachment across all Tutor models including Gemini 4 Hydrogen/Neon (with GLM-OCR + Qwen 4 VLM transcription fallback) and native multimodal pixels for Qwen 4 / Inkling.
- Widen the "Your conversations" rail, add a Delete button beside Rename (`POST /courses/<id>/sessions/<sid>/delete`), fix Guided Study inline layout/alignment, and clean up desktop and mobile composer/action bars.
- Consolidate **Practice**, **Exam prep**, and **Progress** into a unified **Practice & Progress** tab (`practice-hub.mjs`) with kept-alive sub-tabs and route aliases.

## 0.27.13 — 2026-12-03 · Tutor gateway compatibility and interactive teaching

- Keep native course sessions on the verified Claude Code member route when the gateway defaults to Antigravity or another backend outside course isolation.
- Make explicit interactive examples available across all 13 courses. Recover a missing Antigravity explorer through the opted-in local formatter.
- Space the columns of matrices in Tutor replies.

## 0.27.12 — 2026-12-03 · Exact convolution comparisons

- Compute paired pixel and kernel products for explicit top-left cross-correlation and mathematical convolution comparisons.
- Preserve the learner’s matrices and zero-padding choices when teaching the two kernel orientations.

## 0.27.11 — 2026-12-03 · Short Tutor explanations and hints

- Keep requested brief explanations and answer checks focused, with enough reasoning to understand the result.
- Give one hint when asked and preserve the separate case requirements of German approval verbs.

## 0.27.10 — 2026-12-03 · Tutor explanations and independent practice

- Preserve German voting roles and modal particles. Keep the grammatical subject and indirect object distinct in Spanish agreement explanations.
- Give both route costs and check for the applicable breadth-first and uniform-cost search guarantees before saving the reply.
- Keep a standalone unaided exercise to one problem. Distinguish matching Study material from adjacent and off-syllabus explanations.
- Show exact telescoping partial sums and a separate limit in pointer, keyboard, touch and accessible chart readouts.
- Keep learner state revisions stable when reopening a Tutor chat with the same binding.

## 0.27.9 — 2026-12-02 · Tutor precision on scoped teaching checks

- Count calendar streaks from the actual final bucket, and distinguish both possible comparisons between interval and point probabilities.
- State the breadth-first and uniform-cost search guarantees and show how atomic claims prevent duplicate conversion results.
- Keep brief decision notes to one approval request. Preserve voting roles, the quoted verb forms, and grammatical agreement in language feedback.

## 0.27.8 — 2026-12-02 · Tutor assumptions, feedback and independent exercises

- Separate endpoint separation from total distance traveled. Use a consistent signed percentage rate, verify rearranged equations against the original, and clarify substitution and inverse branch conditions.
- Explain the binomial point masses at the probability boundaries and the assumptions behind density, skewness and kurtosis.
- Give a standalone problem when the learner asks for one without hints. Keep requested Python self-check examples separate from implementation, and count current calendar streaks through the last closed period.
- Ground explanations of graph search, camera projection, cloud retries and experiment reproducibility in their actual assumptions. Preserve the facts, scope and ask in requested business drafts.
- Preserve grammatical roles, register, causal direction and attribution when giving German and Spanish feedback.
- Show focused source notes for standardized moments, graph search, safe retries, grammatical agreement and reported speech.

## 0.27.7 — 2026-12-02 · Tutor follow-ups and probability controls

- Preserve the learner's equations, numbers and code across longer follow-ups. When a Python learner replaces a line, replay the changed program and check every final list slot, including untouched values.
- Check the admissible variance and integer trial count when recovering a binomial model from its moments. Distinguish the deterministic zero and all-success cases.
- Work the same integrand using two applicable methods, and check percent recovery against the original changes. Teach descriptive averages and standard scores in Statistics Foundations.
- Explore partial sums and limits with a geometric ratio control. Explore the binomial distribution, mean and variance with trial-count and probability inputs. Ground both activities in the learner's givens and honor their prediction timing.

## 0.27.6 — 2026-12-02 · Choosing formulas and methods

- Organize a requested formula overview by what the learner needs to find, what they know, and the applicable conditions. Show reverse operations, same-example alternatives, and the checks that distinguish a unique answer from an ambiguous case.
- Ground Math Analysis and Statistics teaching in section-specific method references. Reuse the same decision pattern for code, languages, and applied courses.
- Keep hints, formulas, and setup out of independent attempts. Follow explicit source-only and answer-only requests.
- Reflow wide reply tables into labeled rows on phones. Larger screens retain the comparison columns.
- Keep Reveal in view on a phone when changing the interval in an extrema activity whose answer was already open.

## 0.27.5 — 2026-12-02 · Math explanations and Tutor models

- Explain why a method fits, work through the learner’s example, and check its result. Organize sequence formulas by how they describe terms and what they help find.
- Turn both supported quick-reply formats into suggestion buttons and keep incomplete option markup out of the reading view.
- Add an owner-enabled Antigravity text provider with a separate thinking effort for each conversation. Show its model families alongside native and local Tutor options.

## 0.27.4 — 2026-12-02 · Foundations tutoring

- For an explicit fresh beginner start, show a short first lesson in each course with one worked example and one unanswered question. Keep an unrelated active study section out of early follow-ups.
- Start requested foundations lessons with one concrete example and explain the prerequisite each worked step needs. Keep the recent learner pace within the chat and follow an explicit request to advance or step back.
- Use the learner’s own example to correct a first mistake and keep a separate independent practice task unsolved.
- Show requested fraction bars with equal-sized wholes and the learner’s supplied pieces. Offer matching partitions when requested and keep the sum for the learner to work out.
- Show exact reciprocal-sequence values and their plain-language meaning for supported introductory limit requests. Keep rigorous notation and threshold calculations for a follow-up that asks for them.

## 0.27.3 — 2026-12-02 · Fold and language practice

- Step through both operand orders in a subtraction fold and reveal each final total separately.
- Start German ordering exercises with unsolved cards. Explain V2 in terms of constituents and compare directional and locative cases at the same landmark. In supported ticket role-play, choose a fare before seeing the destination question.
- Explain Spanish venue and display meanings in ser and estar examples. Check supported place and size cards individually after each choice. Follow the learner’s requested feedback timing and recognize standalone HTML requests in German and Spanish.
- When the app provides an exact sequence activity, point to the available controls and ask for the learner’s prediction.
- Keep the working activity and its companion reply free of errors from extra simulator blocks.
- Switch between exact SQL window ranks and compare their cutoffs. The SQL query follows the selected window and cutoff. A supported leaderboard retains its rows and tie order when the learner adds a player in the next turn.

## 0.27.2 — 2026-12-02 · Tutor practice and reply clarity

- Plot scaled reciprocal sequences at exact fractional tolerances. Identify terms on the boundary and check a predicted cutoff.
- Explore candidate extrema for a supported cubic. Open or close either endpoint, then reveal which values the interval attains.
- Step through a Python list iterator shared by two names. Inspect closure creation and reveal the results of calling the functions when ready. Supported exercises load from the learner’s example while the Tutor generates its reply.
- Recover incorrectly labeled quiz payloads as chat exercises. Their answer keys and feedback stay out of the reply and streaming preview.
- Keep join examples clear about multiple matches, stored NULLs and rows with no true match. Honor a requested standalone HTML activity when the installed controls cannot represent the example.
- Send Inkling an explicit reasoning setting for standard Tutor turns and answer-only recovery.

## 0.27.1 — 2026-12-01 · Tutor explanations and practice

- Switch between signed integral and geometric area on the same shaded plot for a supported straight-line or absolute-value example. Long Tutor equations scroll inside their own region on phones.
- Read older quiz markup as an exercise you can answer in chat. The display keeps its instructions visible and withholds embedded answers and grading feedback.
- Unsupported simulator configuration stays in a source disclosure beside the explanation.
- Keep the active example in Python follow-ups and German clause transformations. Short German role-play requests begin with one in-character question. Outer join and count-diagram explanations keep the exact example rows and counts in view.

## 0.27.0 — 2026-11-30 · Study and Tutor

- Open the source slides at the start of a mapped university unit. Use Command-F or Ctrl-F to find words in the current lesson or Tutor chat. Reading width and Study tools are in the header.
- Auto mode uses the active course, the learner’s objective and observed practice to choose an approach. Tutor can offer an exam exercise, a worksheet, flashcards or a Gemini Live activity. Progress distinguishes independent work, assisted practice and later retrieval.
- The model picker discovers the configured local models. Inkling and Occamy can receive a pasted image or an image selected with Attach file. When a text-only chat uses OCR, the learner can review and edit the transcription before sending.
- Preview equations while typing. Worked absolute-value inequalities and sequence tolerances have interactive charts with testable endpoints and cutoffs. The mobile composer leaves more of the conversation available for reading.
- Study general German from A1 to C1. The general course includes grammar in context, mediation and listening practice. The specialist course offers a speaking task and a criterion in each of its 33 sections.

## 0.26.28 — 2026-11-24 · Frontier Learning Harness: 18 Native Tutor Actions, 13 Course Simulators & 11-Course Parity

- Expand `backend/tutor_modes.py` and `ui/app/views/tutor.mjs` to cover all 18 native toolbar/coaching/practice `lh-action` handlers (`start_quiz`, `open_guided_study` non-focus, `run_worked_solution` / `run_exam_exercise` non-hijack `fillWithoutHijack`, `start_trivia`, `start_mixed_practice`, `start_mock_exam`, `start_exam_steps`, `open_end_session`, plus existing 9) with 400ms click debounce, anti-meta-narration `DEBATE_CONTRACT`, and explicit Teaching Style × Study Mode orthogonality.
- Ship 7 new offline Pearl/Night DOM/SVG interactive `lh-sim` simulators (`german-syntax-builder`, `search-mdp-stepper`, `cloud-sla-architecture-sim`, `argument-evidence-mapper`, `comm-framework-studio`, `mro-dispatch-stepper` with C3/cycle rejection, and `distribution-ci-explorer` in `backend/render_sims.py` + `ui/app/artifacts/sims/`) giving 100% (11/11) course simulator coverage.
- Extend `ui/app/views/tutor-worksheet.mjs` and `backend/coaching_engine.py` with `python` coverage for `artificial-intelligence` & `cloud-computing` plus structured non-code Writing `scratchpad` mode (live word/char counters & draft saving) for `german`, `interdisciplinary-knowledge`, and `communication-business`.
- Standardize all 11 course `agents/*.json` prompts (fixing the `sql-databases.json` `@learning-hub:python` boundary bug, adding OOP/C3 MRO & Frontier Harness parity to `math-analysis.json` and `oop-functional-python.json`, and updating `learning-hub-conductor.json` across eleven courses) alongside `skills/course-tutor/SKILL.md` and `tests/test_frontier_harness.py`.

## 0.26.27 — 2026-11-24 · Quiz Auto-Math, Gear Settings Header, Starter Course Banks & Course-Book Onboarding

- Pre-wrap bare-ASCII math shorthand (`a_(n+1)-a_n`, `(-1)^n`, `A={2,4,6}`) via `_prewrap_auto_math` (`mathdetect`) in `backend/render_bridge.py` outside code blocks, inline backticks, URLs, and explicit LaTeX delimiters, and route quiz choices, matching/ordering rows, feedback answers, and missed lists through `richInlineInto` in `ui/app/quiz.mjs`.
- Move `Tutor settings` (`data-part="tutor-settings-button"`) into `.lh-chat-head-actions` immediately before `Expand` as a 24×24 SVG `gear` icon (`ui/app/icons.mjs`, `ui/app/views/tutor.mjs`, `ui/app/lh.css`) while keeping accessible label and mobile viewport containment intact.
- Add `course_roadmap` (`next_units`, `cadence`, `onboarding_trigger`) in `backend/coaching_engine.py`, `tutor_modes.py`, and a `"How to study this course"` suggestion chip in `ui/app/views/tutor.mjs`, plus clearer `+ New conversation` guidance in `ui/app/chat.mjs` when switching back to `occamy` from a cloud slot returns host `400`.
- Ship tracked 16-section `study_package.json` question banks (32 MCQ/recall items + flashcards each) and rebuilt HTML guides for `interdisciplinary-knowledge` and `communication-business` via `knowledge/learning-hub/programs/<id>/` and `backend/practice.py:package_path()`, and expand the collapsed `.u0-fold` accordion in `tests/ui/test_search_and_gemini_live.py::test_gemini_live_and_reader_dark_mode`.

## 0.26.26 — 2026-11-24 · Proactive Coaching, Mode Icons, Effort Fix, SQLite Metrics & Opt-In Outreach

- Fix `ui/app/composer.mjs` popover placement (`preferAbove: true`) so `Model`, `Thinking`, and `Mode` menus open upward above the composer without overflowing below the card, add 5 crisp mode SVG glyphs (`ui/app/icons.mjs`), inline option notes inside `.lh-model-status`, and active styling for all non-default modes (`Debate`, `Coach`, `Apply`, `Guided`).
- Align Thinking effort detection with `kiro_crew/effort.py` (`ui/app/chat.mjs`, `backend/gateway_routes.py`, `ui/app/views/tutor.mjs`): enable `claude-haiku-5.5+`, query live `/api/chat/slots/{slot}/selection-capabilities`, enforce `_slot_effort_capabilities` on `resume`/`send`/`effort`, show `Fixed (managed by model)` cleanly when unsupported, and sync `TUTOR_TOOL_NAMES`.
- Add derived SQLite telemetry store (`backend/metrics_store.py`, `<app data>/tutor/metrics.sqlite3`), 6-tier deterministic mode recommender with anti-oscillation hysteresis (`backend/coaching_engine.py`), `get_learning_coach_brief` / `get_cross_course_coach_brief` MCP tools, `lh-mode` & strict allowlisted `lh-action` fence support (`backend/tutor_modes.py`, `backend/render_bridge.py`), inline check/Worksheet metrics capture (`tutor-checks.mjs`, `tutor-worksheet.mjs`), and Gemini Live URL paste confirmation before Ego Lite ingestion (`backend/voice_sessions.py`).
- Add opt-in macOS Apple Reminders & single-handle iMessage study outreach (`backend/apple_outreach.py`, `ui/app/views/tutor-outreach.mjs`), OFF by default and gated by single-use preview tokens, KPI-only digest templates, and zero-`shell=True` Shortcuts bridge execution.

## 0.26.25 — 2026-11-24 · Gemini Audit Polish, Mode Parity & Full Suite Sign-Off

- Harden `ui/app/artifacts/sims/scope-frame-stepper.mjs` (`Array.isArray` guard, `scopeName` fallback, object JSON `fmtVal`, semantic `lh-sim-code`), document `"caption"`, `"worksheet_seed"`, and `"global"` vs `"enclosing"` scope rules in `skills/course-tutor/SKILL.md`.
- Align `backend/tutor_modes.py` (`5-state Socratic turn loop`, `lh-options` in step 3, zero-meta-narration rule in `COACH_CONTRACT` and `APPLY_CONTRACT`, clearer `Unknown tutor mode` error) and add `PRIORITY_TIERS` allowlist validation in `backend/degree_progress.py`.

## 0.26.24 — 2026-11-24 · Balanced-Brace JSON Recovery for Nested Simulators

- Safely recover a single omitted trailing closing brace (`}` when `count("{") - count("}") == 1`) in `backend/render_sims.py` while keeping all schema bounds, duplicate-key guards, and strict allowlists intact, eliminating the `Occamy` `scope-frame-stepper` drop observed live.

## 0.26.23 — 2026-11-24 · Python Scope Frame Stepper, Degree Fix, Clean Chat & Green Suite

- Add the 6th offline pure-DOM simulator `scope-frame-stepper` (`backend/render_sims.py`, `ui/app/artifacts/sims/scope-frame-stepper.mjs`, `registry.mjs`, `skills/course-tutor/SKILL.md`, `agents/python.json`, `agents/oop-functional-python.json`) for interactive LEGB scope, closure cell, and OOP frame stepping with `Open in Worksheet` handoff.
- Accept `priority_tier` and `priority_rationale` in `backend/degree_progress.py` so `GET /api/study/degree` and the `Degree` / `Modules` views load `data/degree/progress.json` cleanly (`200 OK`) alongside `tests/ui/test_e2e_journey.py`.
- Suppress the non-actionable host `kiro-cli telemetry is off` system notice in `ui/app/chat.mjs` (`normalizeRows`) while preserving all error and status messages.
- Restore `--input-dir` portable CLI parity and partial-extraction nonzero exit codes in `skills/study-pack/runtime/tools/course_intake.py` + `learning-protocol/tools/course_intake.py` (`sync_portable_visuals`), and realign `tests/test_content_scope.py`, `tests/test_g2_debate.py`, `tests/test_h3_offers.py`, and `tests/test_podcast_dialogue.py` so every backend and UI test passes.

## 0.26.22 — 2026-11-24 · Zero-Null DOM Polish, Guided Dual-Widget Fix & Study Guide Cleanup

- Fix literal `'null'` text node insertion across `ui/app/views/tutor-checks.mjs` and all 5 `ui/app/artifacts/sims/*.mjs` widgets by routing mounts/updates through `dom.mjs` `replace()`, and add spatial output formula readout (`⌊(W-K+2P)/S⌋+1`) in `conv2d-stepper.mjs` plus runnable `CREATE TEMP TABLE` SQLite seed generation in `sql-join-explorer.mjs`.
- Remove the accidental `"never both"` ban from `backend/tutor_modes.py` (`guided`) so models (`occamy`, `claude-haiku-5.5`) can pair an interactive `lh-check` with `lh-sim`, ban pre/post tool-lookup meta-narration in `skills/course-tutor/SKILL.md` + `tutor_modes.py`, and strengthen `backend/pz_readiness.py` + `backend/render_checks.py` unit/cloze normalization.
- Fix string-vs-list `"sheet"` coercion in `learning-protocol/tools/guide_html/kinds/methods.py` (`sync_portable_visuals`) and regenerate `sql_databases` and `oop_functional_python` (`13/13 QUALITY OK`, zero character-by-character exam-sheet lists).

## 0.26.21 — 2026-11-24 · Tutor Widget Schema Parity & Alias Resilience

- Document exact `lh-check` (`mcq`, `numeric`, `cloze`) and all 5 `lh-sim` parameter schemas inside `skills/course-tutor/SKILL.md` and all 11 course tutor prompts (`agents/*.json`).
- Add defensive alias normalization in `backend/render_checks.py` and `backend/render_sims.py` (while preserving strict bounds, finite numeric validation, allowlisted simulators, and XSS-safe escaping), plus `_norm_unit_id` Syntea/guide deduplication test coverage in `tests/test_p0_p1_upgrades.py`.

## 0.26.20 — 2026-11-24 · Guided Mode, Interactive Checks & Simulators, Unit 0 Repair, PZ Gate & SQL Course

- Add `guided` Socratic 5th tutor mode (`backend/tutor_modes.py`), contextual `Show full answer` opt-out button (`ui/app/views/tutor.mjs`), and clickable `lh-options` quick-reply chips.
- Add validated offline interactive inline checks (`lh-check`, `backend/render_checks.py`, `ui/app/views/tutor-checks.mjs`) with explicit opt-in practice logging and XSS-safe attribute encoding.
- Add 5 offline pure-DOM/SVG parameterized simulators (`lh-sim`, `backend/render_sims.py`, `ui/app/artifacts/sims/*`: Bayes Explorer, Conv2D Stepper, Series Ratio Plot, SQL JOIN Explorer with Worksheet launch, and Function Shift Explorer).
- Fix Unit 0 Math Foundations (`setup/unit0-math-foundations.json`, `backend/render_bridge.py`, `learning-protocol/tools/guide_html/mathml.py`, `ui/app/render-client.mjs`): sort `P0.5.division` and `P0.5.mixed` immediately after `P0.5`, fix 8 misaligned intuitive explanations, add all 17/17 SVG mental models, compact inline prose fractions, fold secondary reference cards, and compile `\underbrace`/`\overbrace` to MathML.
- Add 80% Exam Admission (PZ) per-unit readiness tracker (`backend/pz_readiness.py`, `GET /courses/<id>/exam-prep/readiness`, `ui/app/views/exam-readiness-card.mjs`).
- Build and register `sql-databases` (SQL and Relational Databases, 11th course, 13/13 `QUALITY OK`), upgrade all 11 course tutors with interactive widget/chip/MathML formatting rules, and prioritize pending modules in `data/degree/progress.json`.

## 0.26.19 — 2026-11-24 · Worksheet library startup

- Load bundled libraries such as SymPy during worksheet setup so their startup time does not consume the learner's run limit.

## 0.26.18 — 2026-11-24 · Worksheet layout and exam walkthroughs

- Give the worksheet a larger editor, in-app language controls, line numbers, code highlighting, and an elapsed timer.
- Ask the tutor for a worked solution with setup, justified steps, exam-sheet wording, marks, alternatives, common mistakes, and a check. Keep exam questions available to attempt first.

## 0.26.17 — 2026-11-24 · Tutor exercise checks

- Use exact money representations and tolerances for approximate floating-point comparisons in tutor exercises. Check the expected output against the supplied inputs and intended correction.

## 0.26.16 — 2026-11-24 · Course Tutor workspace

- Put New conversation beside Expand. Add control hints, section-aware suggestions, chat titles and previews, and rename.
- Add Coach and Apply modes. Use bounded earlier study from the current course when enabled for a conversation.
- Give Create explicit format, course scope, and submit controls.
- Run Python, SQL, statistics, and symbolic math in the offline worksheet. Open tutor code for editing and send worksheets back for feedback.

## 0.26.15 — 2026-11-23 · Guided Study recall coverage

- Keep longer authored questions available for matching. When only one distinct question is available, use a recall self-check and record it as self-reported instead of a scored match.
- Keep all 266 assessed sections eligible for a Guided Study warm-up.

## 0.26.14 — 2026-11-23 · Cross-course study and tutor fixes

- Open tutors when a legacy user-owned folder prevents KiroCrew from filing a chat. The conversation remains available in its course history.
- Use the saved Guided Study scope for reading and quizzes. Remove ambiguous warm-up matches and explain when a scope has no quiz.
- Connect all 17 Math Foundations sections to keyed practice, flashcards and Guided Study using the existing lessons and answers.
- Match reply length and exercise count across course tutors. Give OOP and Functional Python its own subject guidance. Load Library videos when played.

## 0.26.13 — 2026-11-23 · Tutor rendering follow-up

- Align the expanded chat controls and composer with the transcript and show when older text is above the visible area.
- Separate cases in piecewise formulas and show one code-language label beside Copy. Render resource offers, diagrams, and debate cards inside lists and quotes.

## 0.26.12 — 2026-11-23 · Tutor layout, reply activity and math rendering

- Group secondary actions beside the composer. On narrow screens, open chat history and reply settings from compact controls.
- Restore message drafts by conversation, keep tool activity and attached resources steady while replies update, and provide a course-tools continuation after a capability is declined.
- Match Mathematics Analysis replies to the requested depth and exercise count. Render math in tables and debate claims, give code blocks their full available width, and format historical tutor options as lists.

## 0.26.11 — 2026-11-23 · Tutor startup approvals

- Use the course guidance already included in the tutor's instructions. Keep approval controls in place during transcript updates and label approval waits separately.

## 0.26.10 — 2026-11-23 · Tutor workspace and reply recovery

- Expand Tutor inside the Learning pane from its top-right icon. Conversation controls sit next to the composer.
- Keep the open conversation for each topic across navigation and reload. Show earlier chats by unit and section, with read-only access for legacy chats.
- Show thinking, streamed replies, retries and provider errors. Ground turns in the open chat's topic and use compact study references for focused questions.

## 0.26.9 — 2026-11-22: Clearer Knowledge Locator, Full Radio Syntea Scripts & Highlights, Recall Pop-Up Modal, Appearance-Count Sorting & Exam Prep Files

- **Knowledge Locator Split-Pill Clarity (`ui/app/views/study.mjs`, `ui/app/lh.css`).** Added an explicit inline Concept Radar legend (`Left: highlight concept in this lesson · Right: practice its Syntea exam questions`) and labelled split-pill buttons (`🔍 Highlight <concept>` | `Practice · X MCQ · Y OE →`).
- **Full Radio Syntea Podcast Scripts & Highlighted Important Parts (`backend/syntea_import.py`, `syntea-research/pipeline/build_saturated_bank.py`, `backend/practice.py`, `backend/tutor_routes.py`, `ui/app/views/study.mjs`).** Eliminated mid-word `[:320]` truncation on Radio Syntea insights across all `61` episodes, enriched full Host/Guest turns with concept-matched `highlights` and `is_key` markers, added `GET /courses/<id>/exam-prep/podcasts/<episode_number>`, and built a within-GUI Radio Syntea Script Reader `<dialog>` with `Full Script` / `Important Parts Only` filters, script search, `Next Key Part →` navigation, and `<mark class="lh-podcast-hl">` term highlighting.
- **Within-GUI Recall Flashcard Pop-Up Modal (`ui/app/views/study.mjs`, `ui/app/lh.css`).** Upgraded `Start Recalling` from an inline player stacked above duplicate `.qa` cards to a focused 4-zone `<dialog class="lh-dialog lh-deck-dialog lh-recall-dialog">` pop-up with `All / Unanswered / To Review / Got Right` filters, keyboard shortcuts, and FSRS persistence, while organizing reference `.qa` items into a clean 2-column grid (`.lh-recall-ref-grid`).
- **Cleaner `Syntea & Exam Qs` Controls & Appearance-Count Sorting (`ui/app/syntea-deck.mjs`, `ui/app/views/study.mjs`, `ui/app/views/exam-prep.mjs`).** Grouped scope buttons into a clean `.lh-syntea-seg` segmented bar, separated filter chips from sorting, and added `SYNTEA_SORT_OPTIONS` (`Most appeared (high → low)`, `Least appeared (low → high)`, `Hardest first`, `Easiest first`, `Exam priority`) across `Syntea & Exam Qs`, `Card Deck`, and `Exam prep`.
- **Readable Exam Prep Tables & Direct Course / Portfolio File Access (`backend/practice.py`, `backend/tutor_routes.py`, `backend/syntea_import.py`, `ui/app/api.mjs`, `ui/app/views/exam-prep.mjs`, `ui/app/lh.css`).** Added `.lh-exam-table` with generous cell padding, tabular right-aligned numbers, inline weight bars, structured Evaluation Route cards, and `GET /courses/<id>/exam-prep/materials` + `/materials/file` streaming all downloaded Portfolio Guidelines, PebblePad/Atlas Manuals, Practice Exams, Master Solutions, Course Books, Session Slides, and Datasets with one-click `Open` and `Download` buttons.

## 0.26.8 — 2026-11-21: `Exercises & Recall` Shared Math Renderer, 100% Green UI Suite & Snapshot Cleanup

- **Shared `renderRichInto` in *Exercises & Recall* (`ui/app/syntea-deck.mjs`, `ui/app/views/study.mjs`).** Exported `renderRichInto` from `syntea-deck.mjs` and replaced the broken `ctx.render.into(promptEl, ex.prompt)` call in `study.mjs`'s Exercises & Recall prompt builder so math prompts render through `main.mjs`'s `ctx.render(md)` DocumentFragment pipeline cleanly.
- **Playwright UI Suite Sync (`tests/ui/test_mobile_responsive.py`, `tests/ui/test_ui_reader_chat.py`).** Updated mobile shell mode assertions (`VIEWS`) to include `exam-prep` (`13` views), allowed expected missing static `<video>` binary under `file://` harness, verified side-by-side stat tile layout geometry on `390×844` portrait phones, and updated `test_b4_screenshots` to switch to `Worked examples` when verifying `<details><pre><code>` blocks.

## 0.26.7 — 2026-11-21: LaTeX / MathML Rendering in Syntea & Exam Qs and Clean `Section` Labels (No `§` Glyph)

- **Rich LaTeX & Inline MathML Rendering across Syntea Cards & Card Deck (`ui/app/syntea-deck.mjs`, `ui/app/lh.css`).** Added `prepareSynteaMath()` and `renderRichInto()` (supporting both `main.mjs`'s functional `ctx.render(md)` DocumentFragment pipeline and `renderClient.into`) across question stems, MCQ options, verification feedback, collapsible hints, `div.lh-syntea-blueprint` step formulas, `What to include` / `What to avoid` checklists, and model answers. Automatically wraps `$...$` math, Unicode summation/limit notations (`∑ ...`, `lim |...| = L`), parenthesized LaTeX expressions (`(\binom{n}{k} = ...)`, `(N=n^{k})`), and algebraic powers/subscripts (`2^n`, `a_n`) for `render_bridge.py` MathML rendering while leaving currency (`$50,000`) and snake_case identifiers (`player_weight`) untouched as plain text.
- **Human-Readable Section References Everywhere (`ui/app/syntea-deck.mjs`, `ui/app/views/study.mjs`, `ui/app/views/exam-prep.mjs`, `syntea-research/pipeline/build_saturated_bank.py`).** Added `formatSectionRefs()` to replace cryptic `§` glyphs after `"Course Book"` / `"Study Guide"` and before section numbers with `"Course Book Section X.Y"` (and `"Sec. X.Y"` in compact scope buttons and card-deck jumper `<select>` labels tuned to avoid `390px` iPhone clipping).

## 0.26.6 — 2026-11-21: Zero-Scroll-Jump Card Updates, Responsive 4-Zone Pop-up Card Deck (Desktop & iPhone 17e) & Bidirectional Lesson Highlight ↔ Syntea Qs

- **4-Zone Pop-up Interactive Card Deck (`ui/app/syntea-deck.mjs`, `ui/app/lh.css`).** Added `openSynteaDeck()` using a native `<dialog class="lh-dialog lh-deck-dialog">` scoped inside `.lh-app` (Pearl/Graphite/Sage Light & Night Dark tokens) with 1-card-at-a-time navigation (`Prev`, `Next`, card-number jumper `<select>`, `Shuffle`), horizontal touch swipe gestures (guarded against `<textarea>`/`<pre>`/`<table>` scrolls), desktop keyboard shortcuts (`ArrowLeft`/`ArrowRight`, `1–4`/`A–D`, `H` Hint, `R` Reveal, `Esc`), interactive What-to-Include rubric self-checklists with live point tallies, open-ended Self-Grade pills (`Got it` / `Partial` / `Missed`), and persistent `localStorage` run state (`learning-hub:syntea-run:v1:<courseId>`). Tuned for **iPhone 17e (`390×844`)** with full-bleed `100dvh` sheet geometry, `env(safe-area-inset-top/bottom)` sticky footer, `>= 44px` tap buttons, `16px` textareas to block iOS auto-zoom, and initial focus on the deck heading so the mobile keyboard stays closed until tapped.
- **Fixed Scroll-to-Top Jumps, 3-State MCQ Semantics & Focus Loss (`ui/app/views/study.mjs`, `ui/app/views/exam-prep.mjs`).** Refactored `paneSyntea` and `Exam prep` bank panels from full-DOM `replace()` teardowns to a persistent header/search shell + per-card in-place updates (`createSynteaQuestionCard`) with 20-card pagination (`Show more`), eliminating scroll jumps when clicking **Reveal Correct Answer** or toggling Open-Ended rubrics and preserving Search input focus; fixed `Reveal Correct Answer` coloring to use neutral Focus Green info tone rather than danger red when no option was picked; and removed hardcoded fallback numbers when `overview.meta.saturation` is absent.
- **Bidirectional Lesson Highlight ↔ Syntea Questions & Cross-Linking (`ui/app/store.mjs`, `ui/app/views/study.mjs`, `ui/app/views/exam-prep.mjs`).** Extracted shared `resolveSectionBySpec(outline, spec)` + `setSynteaJump()`; upgraded Knowledge Locator chips to split buttons (`🔍 Concept` to highlight in Lesson + `X MCQ · Y OE →` to launch the filtered Card Deck); made every yellow `<mark class="lh-concept-mark">` highlight inside Lesson interactive (click or `Enter`/`Space` opens a popover with Concept MCQ + Open-Ended counts and Card Deck / Syntea Tab launch, accompanied by a sticky Concept Highlight Bar with `Resume Card Deck`); fixed `Exam prep`'s broken `ctx.composer?.setDraft` call (now `askTutor()`), `Open in Study →` navigation across `s-*`/`sec-*`/`section-*` IDs, `store.subscribe()` background reload storms, and `.lh-table-wrap` horizontal wrapping; and fixed `lh-meta` / `.lh-badge` mobile viewport expansion (`390×844` zero horizontal overflow).

## 0.26.5 — 2026-11-21: Fix Degree-Passed Course Picker Status, Persistent Section/Unit Completion & `Syntea & Exam Qs` Tab Loading

- **Degree-Passed Status Override in Course Picker (`backend/server.py`, `ui/app/api.mjs`, `ui/app/store.mjs`).** Wired `degree_progress` (`data/degree/progress.json`) into `GET /courses` (`degree_status`, `degree_grade`, `degree_score`, `degree_completed_at`, `degree_module_title`, promoting `status` to `"completed"` when `"passed"`), and updated `courseCompletion()` so passed courses such as `Computer Vision` (`3,7`, `60 / 100`), `Python`, `Cloud Computing`, `Artificial Intelligence`, `Communication & Business`, and `Interdisciplinary Knowledge` display `100% · Passed` with grade and score instead of `0% · In progress`.
- **Server-Persisted Section & Unit Completion (`backend/study_done.py`, `backend/service.py`, `backend/server.py`, `ui/app/main.mjs`, `ui/app/views/study.mjs`).** Added persistent atomic section-tick storage (`data/study/completed_sections.json` via `GET/POST /courses/<id>/done-sections`), merged server ticks into `course_outline` / `published_outline`, added bidirectional sync between server ticks and `localStorage` in `loadCourse()`, added a toolbar **`Mark unit as done` / `Unit done`** toggle next to `Mark section as done`, and allowed toggling server-persisted ticks directly.
- **`Syntea & Exam Qs` Tab & Unit Filter Fixes (`ui/app/views/study.mjs`, `backend/practice.py`, `tests/test_study_completion_and_syntea_tab.py`, `tests/ui/test_ui_study_completion_syntea.py`).** Fixed the silent `current()?.section?.id !== sectionId` race that could leave `Syntea & Exam Qs` stuck on `"Loading Syntea & Exam questions for this section…"`, moved `role="tab"` into proper DOM `attrs` with request sequence (`synteaSeq`) + retry recovery, and fixed `query_exam_prep_questions` `unit-2` normalization (`re.sub(r"^(?:unit[-\s]*|u)(?=\d)", "unit ", ...)` instead of `.replace("u", "unit ")`).

## 0.26.4 — 2026-11-21: Radio Syntea Podcast Transcripts (`61` episodes across `statistics`, `python` & `cloud-computing`) in Pipeline, Study UI & Tutor Context

- **Complete Radio Syntea Podcast Transcript Harvest (`syntea-research/pipeline/ego_workflow.mjs`, `syntea-research/Courses Analysis/*/materials/radio_transcripts/`, `analytics/radio_transcripts.json`).** Added `harvestRadioSynteaTranscripts(page, courseCode)` to the reproducible Ego Lite workflow (`radiocontentservice/v1`, `/episodes/<CODE>`, and `/v1/transcript/<fileId>`), harvesting **100% of all `61` Radio Syntea cycle podcast transcripts** with full timed Host/Guest turns: **`21/21` episodes** for `Statistics - Probability and Descriptive Statistics` (`DLBDSSPDS01-01`), **`22/22` episodes** for `Introduction to Programming with Python` (`DLBDSIPWP01`), and **`18/18` episodes** for `Cloud Computing` (`DLBDSCC01`).
- **Study UI & Grounded Tutor Integration (`syntea-research/pipeline/build_saturated_bank.py`, `backend/syntea_import.py`, `backend/service.py`, `ui/app/views/study.mjs`).** Mapped every Radio Syntea podcast episode to its exact Course Book cycle and Learning Hub Study Guide sub-section (`radio_podcasts` in `question_bank.json` and `radio_syntea_podcasts` in `syntea_section_intelligence`); synced all `.md` transcripts into `learning-protocol/input/<folder>/sources/syntea/radio_transcripts/`; and added a collapsible **`🎙 Radio Syntea Podcast Transcripts & Key Insights`** drawer directly inside the top-of-Lesson **Syntea & Coursebook Knowledge Locator** in Study view.

## 0.26.3 — 2026-11-21: Saturated `Cloud Computing` (`DLBDSCC01`, `1,064` unique Qs), Sub-Section Exam Weights & 3-Phase Portfolio Assessment Specification

- **Saturated `Cloud Computing` (`DLBDSCC01` → `cloud-computing`) Question Bank & 16 Official PDFs (`syntea-research/Courses Analysis/Cloud Computing/`, `data/tutor/exam_prep/cloud-computing.json`, `learning-protocol/input/cloud_computing/sources/syntea/`).** Downloaded all 9 official Cloud Computing PDFs (`00_001-2026-0704_DLBDSCC01_Course_Book.pdf` 186 pp., `03_DLBDSCC01_Practice_Exam.pdf`, `04_DLBDSCC01_Mastersolution.pdf`, `Session_01..06_DLBDSCC01_*.pdf`) plus 7 official IU Evaluation & Portfolio PDFs (`Guidelines_Portfolio.pdf`, `User_Manual_PebblePad_Atlas.pdf`, `Guidelines_Written_Assignment.pdf`, `Guidelines_Project_Report.pdf`, `Guidelines_Case_Study.pdf`, `General_Citation_Guidelines.pdf`, `GUIDELINE_FOR_THE_USE_OF_AI-SUPPORTED_SYSTEMS_IN_STUDIES.pdf`); executed **120 Mock Exam runs** (`2,400` question draws, converging to `443` unique Mock Exam Qs with **20 consecutive zero-new-question runs** on runs 101–120 + `45` fail-first open-ended grader probes) and **180 Cycle Quiz runs** across all **18 Course Book cycles** (`1.1`–`5.4`, yielding `622` unique Cycle Quiz Qs with Occamy-verified MCQ answers), producing **`1,064` combined unique deduplicated questions** (`824` MCQs + `240` Open-Ended) mapped across **19 Study Guide sub-sections** (`1.1`–`6.3`).
- **Sub-Section Exam Weight % & 3-Phase Portfolio Evaluation Specification (`syntea-research/pipeline/build_saturated_bank.py`, `backend/service.py`, `ui/app/views/exam-prep.mjs`).** Added explicit sub-section `exam_weight_pct` and `evaluation_and_portfolio` specifications (Proctored Exam PZ 80% unit-average rule + 3-Phase PebblePad/Atlas Portfolio workflow: Phase 1 Conception, Phase 2 Development/Reflection, Phase 3 Finalization + 2-page PDF Abstract and 10%/20%/40%/20%/10% grading weights) across all three saturated courses (`statistics` `1,091` Qs, `python` `1,198` Qs, `cloud-computing` `1,064` Qs = **`3,353` combined unique questions**), surfaced in both the **Exam prep** UI and `syntea_section_intelligence` / `syntea_exam_overview` for all course tutors.

## 0.26.2 — 2026-11-21: Fix `Syntea & Exam Qs` tab & `Exam prep` UI rendering (`API_BASE` routing + string CSS styles), Section Yield Badge & Single-Repo Consolidation (`syntea-research/`)

- **Fixed `Syntea & Exam Qs` 4th Slider Tab & `Exam prep` Tab Rendering (`ui/app/dom.mjs`, `ui/app/api.mjs`, `ui/app/views/study.mjs`, `ui/app/views/exam-prep.mjs`).** Added `api.paths.examPrepOverview`, `api.paths.examPrepQuestions`, and `api.paths.examPrepRubric` routed through `API_BASE` (`/apps/learning-hub/api/courses/<id>/exam-prep/...`); updated `dom.mjs` (`h()` and `button()`) to accept both CSS style strings and style objects (fixing the character-by-character `style.setProperty` bug that prevented `loadSynteaSectionPane` and `exam-prep.mjs` from rendering); improved section-number extraction across both `sec-*` and `s-*` section IDs with automatic unit/course fallback; and added a clickable **Section Exam Yield Badge** (`🎯 High Exam Yield / Core Exam Section: N Syntea Qs`) in the Study section metadata bar.
- **Consolidated All Syntea Research, Pipeline & Courses Analysis Inside `learning-hub/syntea-research/` (`prepare_install.py`, `import_syntea_analysis.py`).** Consolidated the complete Syntea architecture research (`00-index`..`08-audio-analysis`), saturation pipeline (`syntea-research/pipeline/`), and both saturated `Courses Analysis/` directories (`Statistics - Probability and Descriptive Statistics` and `Introduction to Programming with Python`) directly inside `/Users/luisbrel/Desktop/kirocrew_apps/learning-hub/syntea-research/` so `python3 import_syntea_analysis.py --course <slug>` runs self-contained from a single repository.

## 0.26.1 — 2026-11-21: Saturated Statistics & Python Syntea question banks, 4th Study slider tab, Knowledge Locator & Section-Level Tutor Intelligence

- **Saturated Syntea Question Banks for `statistics` (`1,091` unique Qs) & `python` (`1,198` unique Qs) (`data/tutor/exam_prep/{statistics,python}.json`, `learning-protocol/input/{statistics,python_zero_to_ml_ai}/sources/syntea/`).** Imported 100%-saturated Syntea Mock Exam and Cycle Quiz banks for both `Statistics - Probability and Descriptive Statistics` (`DLBDSSPDS01-01`: 88 Mock Exam runs yielding `306` unique Mock Exam Qs + 210 Cycle Quiz runs yielding `785` unique Cycle Quiz Qs -> `1,091` combined unique deduplicated questions: `776` MCQs + `315` Open-Ended across all `24/24` Study Guide sections) and `Introduction to Programming with Python` (`DLBDSIPWP01`: 150 Mock Exam runs yielding `454` unique Mock Exam Qs with 18 consecutive zero-new-question runs + 220 Cycle Quiz runs across all 22 cycles yielding `748` unique Cycle Quiz Qs -> `1,198` combined unique deduplicated questions: `853` MCQs + `345` Open-Ended across `20` mapped Study Guide sections, plus all 14 official PDFs & datasets).
- **Study Slider 4th Tab (`Syntea & Exam Qs <N>`) & Coursebook Knowledge Locator (`ui/app/views/study.mjs`, `ui/app/views/exam-prep.mjs`).** Added the 4th slider tab (`Lesson` | `Worked examples` | `Exercises & Recall` | `Syntea & Exam Qs`) with interactive MCQ radio practice, Hint/Desired Output toggles, 4-step Open-Ended Answer Format Blueprints (`1. Name Concept/Model -> 2. Map Given Values -> 3. Substitute & Compute -> 4. Interpret`), `What to Include`, `What to Avoid / Fail Traps`, and a top-of-Lesson **Syntea & Coursebook Knowledge Locator** whose concept pills highlight where each tested concept lives in the `Lesson` (`<mark class="lh-search-hit">`).
- **Full Section-Level Tutor Intelligence (`backend/service.py`, `mcp/course.py`, `agents/*.json`, `skills/course-tutor/SKILL.md`).** Upgraded `course_study_section` to attach `syntea_section_intelligence` (exact Course Book sections/pages, question counts, `top_tested_concepts`, `top_high_frequency_questions`, `hardest_questions`, and open-ended rubrics) and `course_outline` to attach `syntea_exam_overview`; extended `get_high_yield_questions` with `section_id` filtering and `"all"` mode; and updated all course tutor prompts and `SKILL.md` so tutors proactively share exam frequency, difficulty, Course Book locations, and 4-step open-ended blueprints.

## 0.26.0 — 2026-11-21: Syntea Courses Analysis importer, Exam Prep UI, Open-Ended Rubric Coaching & MCP Tools

- **Offline Idempotent Syntea Importer (`backend/syntea_import.py`, `import_syntea_analysis.py`).** Validates `Courses Analysis/<Course>/analytics/{question_bank,unit_importance}.json` (`schema_version 1.0.0`), idempotently syncs validated `%PDF` course materials into `learning-protocol/input/<folder>/sources/syntea/` with SHA-256 manifests, and upserts all MCQs, open-ended questions, frequency/difficulty metrics, and open-ended grading rubrics into `backend/practice.py` under `STORE_LOCK` while preserving learner progress.
- **Exam-Prep Store, Read-Only API & Sandboxed MCP Tools (`backend/practice.py`, `backend/tutor_routes.py`, `mcp/course.py`, `agents/*.json`, `skills/course-tutor/SKILL.md`).** Added `upsert_syntea_course_bank`, `get_exam_prep_overview`, `query_exam_prep_questions`, and `get_open_ended_rubric`; exposed `GET /api/courses/<id>/exam-prep/{overview,questions,rubrics/<qid>}`; registered course-bound read-only MCP tools (`get_exam_prep_overview`, `get_high_yield_questions`, `get_open_ended_rubric`) across all 9 course agent manifests and `resume_learning` signals; and added Exam-Prep & Open-Ended Rubric Coaching to `skills/course-tutor/SKILL.md`.
- **Exam Prep UI View (`ui/app/views/exam-prep.mjs`, `ui/app/views/index.mjs`).** Added the **Exam prep** tab with four panels: Unit & Section Importance (with PZ admission summary), Open-Ended Rubrics (Self-Test Mode toggle, `What to Include`, `What to Avoid / Fail Traps`, and `Practice with Tutor`), High-Frequency MCQs, and Hardest Questions leaderboard.

## 0.25.10 — 2026-11-19: Gemini Web Neon High review hardening, clean SVG/MathML/spoken notation, non-verbatim exam phrasing, deduplicated cards, search & Gemini Live reliability

- **Gemini Web (`Neon High`) visual, SVG, MathML & CSS polish (`learning-protocol/tools/guide_html/svg/base.py`, `render.py`, `ui/app/render-client.mjs`, `ui/app/shell.mjs`).** Normalized ASCII `A cap B`/`A cup B`/`Omega` plus Greek subscripts and chained sub/superscripts (`x_i^2`, `\sigma_x^2`) in SVGs alongside theme-aware variables (`--lhv-ink`, `--lhv-paper`), closed `_Pass` HTML parser buffers in `render.py`, activated centered `--lh-soft` formula expression styling on `.formula > .expr`, centered/shrunk `.symbols dt` chips via `justify-self: end`, tightened `.howto-*`/`.worked .exam-phrasing` margins and tricky borders, added `.symref-where`/`.symref-trap` colons and clean last-row borders, and prevented double `P0.x` sidebar prefixing while preserving numeric string `unitNumber()` handling (`v0.25.10`).
- **Spoken legends, expanded `symbol_reference`, zero duplicate card boilerplate & non-verbatim `exam_phrasing` across STEM courses (`learning-protocol/input/`).** Replaced 1,132 raw/missing formula `spoken` strings across `math_analysis`, `statistics`, `introduction_to_computer_vision`, and `artificial_intelligence` with clean spoken English, fixed CV `1.2` magnification trap (`-dH/u`) and Math `1.1` sequence notation traps, eliminated duplicate `same as above` boilerplate across formulas/`how_to_guides`/`worked_examples` meta, rewrote verbatim-echo `exam_phrasing` entries into genuine alternate exam recognition stems, normalized difficulty labels, and added `symbol_reference` tables to `python_zero_to_ml_ai` (`4.2`, `11.1`, `16.1`, `23.1`), `cloud_computing` (`1.4`, `3.1`, `4.1`), `math_analysis` (`1.2`–`5.2`), and `statistics` (`1.4`–`5.4`).
- **Full-text search, Gemini Live ingestion/Ego Lite security & pre-existing suite fixes (`backend/service.py`, `backend/voice_sessions.py`, `backend/scripts/scrape_gemini_chat.mjs`, `ui/app/voice-prompt.mjs`, `ui/app/views/study.mjs`, `ui/app/lh.css`).** Fixed stateful `gi` regex node-skipping and field-aware scrolling in `applySearchJump`, scored search body fields independently from titles, replaced prefix-based sidebar filtering with exact `sectionId` checks plus keyboard listbox navigation, hardened Gemini Live report parsing (schema aliases, string coercion, LaTeX backslash repair, placeholder-template guard, prompt-injection fencing, URL traversal & origin checks, empty-Set weak-spot exclusion, sticky modal actions, `.lh-select` Dark Night borders), and resolved remaining pre-existing failures in `test_content_motion.py`, `test_chat_tutor.py`, `test_chat_gateway.py`, and `course_intake.py`.
- **Deep 4-analyst Gemini Web (`Neon High`) curriculum, SVG diagram & all-11-agent prompt upgrades (`setup/unit0-math-foundations.json`, `learning-protocol/tools/guide_html/svg/`, `agents/*.json`, `skills/course-tutor/SKILL.md`, `ui/app/voice-prompt.mjs`).** Replaced `P0.7`'s misplaced radical limit bridge with Compound Growth `(1+r/n)^n` → `e^r`, populated `priority` and `prerequisite_for` across all 17 Unit 0 topics with topic-specific `real_world_example` notes, eliminated `math_analysis` `worked_examples` `same_lesson` overlaps and 66 templated `statistics` `exam_phrasing` strings, extended `svg/plot.py` (`points`/`area`/`stem`/`bars`, `bands`, `guides`, dynamic margins) and added `layered_stack` (`svg/stacks.py`) & `architecture` (`svg/arch.py`) powering 6 new `cloud_computing` diagrams plus Math `1.1` $\varepsilon$-$N$ and Statistics `5.4` CLT plots, fixed `scenes_models`/`scenes_teach`/`base.py` contrast & ratio bugs, upgraded all 11 agent prompts + `SKILL.md` with Paced Intent Routing, domain Hidden-Element Checklists, voice-recap provisional evidence rules, and fixed `normalizeLiveMode` + backslash-free JSON protocol in `voice-prompt.mjs`.

## 0.25.9 — 2026-11-19: Native `symref` Course-Book Symbol tables, zero unbalanced LaTeX, rebalanced Statistics difficulties, semantic live fallback search & verified cross-course tricky exercises

- **Native Course-Book Symbols & Notation rendering (`symref` / `k_symref` in `guide_html`, `guide.css`, `render-client.mjs`).** Added native `symref` learner-view builder and HTML table renderer (`<table class="symref-table">` with MathML glyphs, spoken reading, meaning/where-seen, and common traps) across opener sections of `math_analysis`, `statistics`, `introduction_to_computer_vision`, and `artificial_intelligence`.
- **Zero unbalanced LaTeX, complete `exam_phrasing`, rebalanced Statistics difficulties & cross-course `method_cards` verification.** Eliminated all truncated/unbalanced `$` delimiters across Unit 0 and quantitative contracts, replaced boilerplate formula contexts with specific `when_to_use`/`when_not_to_use`/`real_world_example`/`exam_clues`, rebalanced Statistics (`easy: 24`, `medium: 48`, `hard: 40`, `Tricky (Hidden Element): 32`), added 18 second distinct Tricky Hidden-Element exercises in `math_analysis` (138/138 verified), and added verified Python/SymPy checks across CV (`41/41`), AI (`124/124`), Python (`8/8` + `22` labs), and Cloud Computing (`16/16`).
- **Semantic published `learner_view.json` fallback search & runtime gateway check (`backend/service.py`).** Added `_collect_view_search_fields` so live installed course search across all 9 courses preserves semantic badges (`symbol_reference`, `worked_examples`, `formulas`, `how_to_guides`, `recall_questions`, `visuals`) and accurate study-tab jumps without source `input/` contracts (`v0.25.9`).

## 0.25.8 — 2026-11-18: End-to-end MathML/SVG rendering overhaul, Course-Book Symbols bridge, Tricky Hidden-Element exercises, Full-Text Body Search & Personalized Gemini Live Sync

- **MathML, SVG & procedural rendering across all courses (`learning-protocol/tools/guide_html/`, `ui/app/render-client.mjs`, `backend/render_bridge.py`).** Fixed Chromium tiny MathML fractions/subscripts/superscripts (`1.18em`/`1.28em` sizing), `.fcard`/`.expr` overflow clipping, raw SVG subscript/inequality ASCII strings via `<tspan baseline-shift>` math rendering in `svg/base.py`, `.fignum`/`.figkind` spacing, `auto=True` math inside Markdown ordered/unordered lists, structured `.howto-card` rendering, `when_to_use`/`when_not_to_use`/`real_world_example`/`exam_clues` formula context boxes, and Tricky Hidden-Element styling (`.worked.is-tricky`).
- **Course-Book Symbols, Unit 0 How-To Recipes & Tricky Hidden-Element coverage (`setup/unit0-math-foundations.json`, `learning-protocol/input/*/study_package.json` & `method_cards.json`).** Added 34 essential university course-book symbols with spoken phrasing and traps (`P0.10.symbol_reference`), filled all 47 Unit 0 `how_to_guides` step lists, added Tricky Hidden-Element examples with SymPy/Python verification checks across `math_analysis` (120/120 checks), `statistics` (141/141 checks), `introduction_to_computer_vision` (30/30), `artificial_intelligence` (115/115), `python_zero_to_ml_ai` (2/2 + 22 labs), and `cloud_computing` (11/11), synced `skills/study-pack`, and published updated HTML guides across all 9 courses (`v0.25.8`).
- **Full-Text Course Body Search (`backend/service.py`, `backend/server.py`, `ui/app/shell.mjs`, `ui/app/views/study.mjs`).** Added `GET /api/courses/<id>/search-guide` searching across Unit 0 (`P0.1`–`P0.15`, `symbol_reference`), guide lessons, formulas, how-to recipes, worked examples, tricky exercises, and recall items, with ranked snippet popovers, sidebar filtering, tab/details expansion, and `<mark class="lh-search-hit">` jumping.
- **Personalized Gemini Live Coach, `"end session"` Report & Ego Lite Chat Scanner (`backend/voice_sessions.py`, `backend/scripts/scrape_gemini_chat.mjs`, `backend/tutor_routes.py`, `backend/gateway_routes.py`, `mcp/course.py`, `ui/app/voice-prompt.mjs`).** Added deterministic revisit/weak-spot ranking (`live-recommendations`), unit/topic/subtopic revisit picker, `"end session"` JSON report protocol (`<<<LEARNING_HUB_SESSION_REPORT_START>>>`), live Ego Lite Gemini chat URL scanning + report ingestion (`voice-sessions/ingest`), automatic follow-up flashcards, and Course Tutor context synchronization.

## 0.25.7 — 2026-11-18: Comprehensive Statistics (DLBDSSPDS01-01) curriculum completion, Units 1–5 formulas/alternatives/visuals, 5.3/5.4 repair & tutor parity

- **All 24 Statistics sections completed (`learning-protocol/input/statistics/study_package.json` + `method_cards.json`).** Added **41** new curated formulas (**139** total formulas, **163/163** method-card covers, **141/141** Python checks, **8,834/8,834** HTML guide atoms rendered with `0` missing/mismatched/visuals missing): Unit 1 Kolmogorov axioms, De Morgan 3-event inclusion-exclusion, multinomial permutations, conditional independence, Bayes odds/sequential updating; Unit 2 Uniform/Bernoulli benchmark, 1D transformation Jacobian, Poisson/Normal approximations to Binomial, Poisson interval scaling & Exponential quantiles, Normal affine invariance, Multinomial covariance `-np_ip_j`, Binomial-to-Normal continuity correction, Geometric 0- vs 1-indexed mean shift, Gamma/Erlang rate vs scale; Unit 3 Joint factorization & 2D LOTUS, Multivariate Hypergeometric variance/covariance FPC & Multinomial limit, Bivariate Normal conditional variance & `aX+bY`, conditional independence & Poisson splitting, `Cov=0` vs independence & Simpson's paradox; Unit 4 Adam's Law, Tail-sum rule, Pearson correlation & variance of `aX-bY`, MGF table, Excess kurtosis & 4th central moment; Unit 5 Cantelli one-sided & Chernoff bounds, Bessel `n-1` sample variance & Bernoulli LLN sizing, squared Cauchy-Schwarz & concave Jensen, and CLT Sum / Proportion / Continuity Correction / Student-t bridges.
- **Full 5.3 (Cauchy-Schwarz & Jensen) & 5.4 (CLT & Sample Means) structural rebuild + pedagogy across Units 1–5.** Restored beginner `intuition`, 5 rule-based `considerations`, 6-step `procedure` dictionaries, structured `{"mistake", "avoid"}` `traps`, 4 `practice_problems` and 4 `recall_questions` on `5.3`/`5.4`; added `how_to_guides` (method steps + Catch/Fix troubleshooting), `2` `alternative_methods` paths, mental `notes`, `exam_phrasing_guide` (Easy/Medium/Hard), and `flow` `visuals` on all 24 sections plus `comparisons` tables across all Units 4–5 sections (`4.1`–`5.4`).
- **Statistics tutor prompt parity (`agents/statistics.json`).** Upgraded `@learning-hub:statistics` tutor prompt with paced 3-turn progressive disclosure, intent routing (pausing at Step 0 + method choice when learners paste exercises), Units 1–5 parameter/convention/sign guards (Gamma rate vs scale, Geometric 0/1-based, Variance vs SD, Chebyshev confidence vs tail error, `Var(aX-bY)`), equivalent-form recognition, and inline contingency/PMF tables (`v0.25.7`).

## 0.25.6 — 2026-11-18: Gemini 4 Argon High deep-gap closure — L'Hopital, Improper Integrals, Continuity/IVT, Unit 0–5 bridges & paced 3-turn tutoring

- **Unit 0 P0/P1 bridge closure (`setup/unit0-math-foundations.json`).** Added polynomial long division ($P=DQ+R$ + worked example), binomial theorem & Pascal coefficients, algebraic inequality sign-flip laws (negatives, same-sign reciprocals, $\\ln r < 0$), discriminant classification $\\Delta = b^2-4ac$, set operations & $\\mathbb{N}/\\mathbb{N}_0$, function power vs inverse notation ($\\sin^2 x$ vs $f^{-1}$), core logarithm laws ($P0.8$), $\\sqrt{x^2}=|x|$, geometric constraint formulary, distance/circle/piecewise notation, and 3-step Mathematical Induction bridge ($P0.15$).
- **Units 1–5 theorem & formula completeness (`learning-protocol/input/math_analysis/study_package.json` + `method_cards.json`).** Added **37** new curated formulas (**171** total formulas, **189/189** method-card covers, **6,637/6,637** HTML guide atoms): Unit 1 Monotone Convergence, Dominance Ladder, Subsequences, Comparison/Integral Tests, Absolute vs Conditional Convergence, Power Series Radius, Ordinary Annuity & Present Value; Unit 2 Continuity (`Stetigkeit`), Discontinuities, IVT, Exp/Log/Trig limits, Logistic vs Limited Growth, Sinusoidal waves, Inverse Trig principal ranges; Unit 3 One-Sided Derivatives, L'Hopital's Rule ($0/0,\\infty/\\infty,0\\cdot\\infty,1^\\infty$), Implicit Differentiation, MVT/Rolle, Taylor $0/0$ truncation, Oblique Asymptotes, `Terrassenpunkt`, Multivariable Chain Rule & Lagrange Multipliers; Unit 4 Repeated Linear/Irreducible Quadratic Partial Fractions, Cyclic IBP, Improper Integrals (Type 1 & Type 2 poles) + $p$-integrals, $y$-axis Surface/Length; Unit 5 Slope Fields, Step 0 Separable Equilibrium check ($h(y^*)=0$), Trig/Logistic ODEs, 2nd-Order Homogeneous ODE Characteristic Roots, d'Alembert $f(x\\pm ct)$, Eigenmodes & PDE Discriminant.
- **Tutor pacing & pedagogy overhaul (`agents/*.json` + `skills/course-tutor/SKILL.md`).** Replaced single-turn overload with paced 3-turn progressive disclosure, intent routing (pause at Step 0 + method choice when learner pastes their own problem), all-unit formula sibling parity (Units 1–5), equivalent-form recognition, inline Markdown sign charts/tables, and two-tier Unit 0 remediation (`tier 1` slip vs `tier 2` checkpointed micro-drill).

## 0.25.5 — 2026-11-17: Full rules & things-to-consider, how-to-fix troubleshooting guides, multi-path alternatives & warm zero-gap teaching across all 9 course tutors

- **Unit 0 & Units 1–5 rules, considerations, and mistake-repair guides (`setup/unit0-math-foundations.json` + `backend/render_bridge.py` + `learning-protocol/input/math_analysis/study_package.json`).** Added structured `considerations` (`4–5` clear domain rules, preconditions, sign-flip & index checks per topic/section) and rendered them natively in `_render_unit0_fragment`; added step-by-step `"How to catch mistakes and fix them"` troubleshooting guides across all 17 Unit 0 topics and all 18 Units 1–5 sections; expanded every section and Unit 0 topic to `>= 2` distinct `alternative_methods` paths and `>= 3` concrete Mistake + Fix entries (`6376/6376` HTML guide atoms rendered, `0` missing/mismatched).
- **Warm, plain, zero-gap teaching standard across all 9 course tutors (`agents/*.json` + `skills/course-tutor/SKILL.md`).** Upgraded all 9 course tutors with access to `get_study_section` and `search_study_guide` plus the `WARM, CLEAR, PLAIN & ZERO-GAP TEACHING STANDARD` requiring plain-English intuition before notation, explicit rules & things to consider, one-move-per-line step-by-step recipes, alternative ways to solve, and step-by-step mistake diagnosis/fixing with prerequisite remediation.

## 0.25.4 — 2026-11-17: Comprehensive Mathematics: Analysis Units 1–5 formulas, multi-path solution recipes & tutor guide MCP tools

- **Complete Units 1–5 curriculum enrichment (`learning-protocol/input/math_analysis/study_package.json` + `method_cards.json`).** Filled all 18 sections with intuitive explanations (`expl_len` populated across every unit), complete Formulary & foundational formulas (explicit vs. recursive rules, 0/1/anchor-$k$ indexing, two-term $d$ & $q$ recovery, harmonic sequence/series, finite geometric sums, convergence tests, derivative & integral tables, trig power-reduction, Lagrange remainder, curve sketching 1st-derivative sign test & asymptotes, multivariable gradient/Hessian, integrating factor/undetermined coefficients/Newton cooling, Heat/Wave/Laplace PDEs), `how_to_guides`, `alternative_methods`, `comparisons`, `exam_phrasing_guide`, `notes`, flow `visuals` (0 missing), and 4 additional SymPy-verified `method_cards.json` checks (102/102 passing).
- **Guide HTML renderer & Unit 0 bridges (`learning-protocol/tools/guide_html/` + `setup/unit0-math-foundations.json`).** Rendered `how_to_guides`, `alternative_methods`, `notes`, and `exam_phrasing_guide` natively with full plain-math & coverage (`6149/6149` atoms rendered, 0 missing, 0 mismatched) and expanded Unit 0 (`P0.11`, `P0.12`, `P0.14`, `P0.15`) bridges.
- **Tutor knowledge tools & prompt (`mcp/course.py` + `backend/service.py` + `agents/math-analysis.json`).** Added strictly course-bound `get_study_section` and `search_study_guide` tools (covering Unit 0, Units 1–5 study packages, method cards, and installed `learner_view.json` fallback) so the `math-analysis` tutor retrieves formulas, steps, and multi-path alternatives directly instead of relying solely on empty uploaded course sources.

## 0.25.3 — 2026-11-17: Unit 0 recognition signals, alternative methods, exam-phrasing guides & universal tutor Exam-Sheet Protocol

- **Unit 0 comprehensive methodology (`setup/unit0-math-foundations.json` + `backend/render_bridge.py` + `ui/app/lh.css`).** Added `recognition_signals` (clue → meaning → action), `alternative_methods` (when to use & comparison), `notes` (mental models), and `exam_phrasing_guide` (Easy / Medium / Hard exam phrasing, what they ask, and expected steps) across all 17 Unit 0 topics, rendered in MathML with styled `.role-recognition`, `.role-alternatives`, `.role-notes`, and `.role-exam-phrasing` sections.
- **Course tutor upgrade (`agents/*.json`).** Added the `EXAM-SHEET & METHOD-RECOGNITION PROTOCOL` across all 9 course tutors so they teach from zero, train signal recognition, and format Easy/Medium/Hard exam-phrased exercises.

## 0.25.2 — 2026-11-17: Unit 0 Argon High gap audit, inequality/trig/log/sigma bridges & MathML how-to titles

- **Unit 0 gap audit & alignment.** Fixed shifted `how_to_guides` across topics and added missing Analysis prerequisites (inequality & reciprocal flipping, sign charts, triangle inequality & $|x-L|<\varepsilon$, sigma notation, log/exp laws, trig unit circle, and quadratic/factoring bridges).
- **MathML how-to titles & tutor prompt.** Rendered `how_to_guides` titles via MathML, styled `.lh-reader .role-howto`, and updated `agents/math-analysis.json` with Unit 1–5 Step 0 checks and `$$...$$` display math.

## 0.25.1 — 2026-11-17: enriched Unit 0 how-to recipes, exam-bridge examples & Math Analysis tutor playbook

- **Enriched Unit 0 (`setup/unit0-math-foundations.json` — 303 KB).** Added from-scratch intuitive explanations, step-by-step how-to recipes (`section.grp.role-howto` rendered with native MathML), Exam-bridge worked examples, and extra trap/exam-bridge exercises across all 17 Unit 0 topics.
- **Math Analysis tutor playbook (`agents/math-analysis.json`).** Added the Unit 0 Foundations Playbook (diagnostic check, concrete-before-symbols, Step 0 safety checks, I-do/We-do/You-do, inverse verification, and exam-style exercise formatting).

## 0.25.0 — 2026-11-17: complete Unit 0 Math Foundations curriculum with MathML rendering

- **Full Unit 0 curriculum (`setup/unit0-math-foundations.json`).** Added complete from-zero-to-Analysis lessons for all 17 Unit 0 topics (`P0.1`–`P0.15`, `P0.5.division`, `P0.5.mixed`) covering intuition, key points, step-by-step procedures, definitions, formulas, 3 graded worked examples per topic, watch-out traps/fixes, and 3–4 recall/exam exercises per topic.
- **Native MathML rendering & responsive Study tabs.** `backend/render_bridge.py` renders all Unit 0 LaTeX via the guide renderer into native MathML (`<math>`) and A3 sections, and `.lh-study-tabs` wraps cleanly on narrow widths.

## 0.24.9 — 2026-11-17: fix normalizeWeakAreas().weak in Gemini Live voice prompt

- **Voice prompt weak-area fix.** `ui/app/voice-prompt.mjs` now reads `normalizeWeakAreas(weak).weak` instead of calling `.filter()` on the returned summary object.

## 0.24.8 — 2026-11-16: preserve unit numbers through normalizeOutline for Unit 0 + Units 1–5

- **Unit 0 + Units 1–5 numbering.** `ui/app/api.mjs` (`normalizeOutline`) now preserves `unit.number` (`0` for Unit 0 · Math Foundations, `1`–`5` for Units 1–5), and bumping to `0.24.8` refreshes browser `?v=0.24.8` module cache.

## 0.24.7 — 2026-11-16: Unit 0 Math Foundations, segmented Study workspace, exam exercises & deterministic Gemini Live modal

- **Unit 0 · Math Foundations in `math-analysis`.** `backend/render_bridge.py` (`augment_course_view`) and `backend/service.py` now prepend Unit 0 (`P0.1`–`P0.15`, `P0.5.division`, `P0.5.mixed`) with structured foundation bridges, worked examples, watch-out traps, and recall checks linked straight into Unit 1.
- **Segmented Study workspace & exam-style exercises.** `ui/app/views/study.mjs` partitions worked examples (`section.grp.role-worked`) and exercises/recall (`section.practice`) out of the plain lesson body into **Lesson**, **Worked examples**, and **Exercises & Recall** tabs, adds an inline **Exam-Style Exercises** board (with math symbol chips, question copy, and tutor checking) and mobile iPhone 17e CSS (`44px` touch targets, `16px` inputs).
- **Deterministic Gemini Live modal.** `ui/app/voice-prompt.mjs` opens `ctx.dialog` synchronously on click with instant store context, mode tabs, live API enrichment, and synchronous WKWebView-safe clipboard copying.

## 0.24.6 — 2026-11-16: tutor containment, expand chat, MCP tool boundary & Gemini Live voice prompts

- **Tutor chat containment & approval fixes.** Fixed horizontal overflow in the approval banner (`.lh-banner-body`, `.lh-approval-input`) and `.lh-tutor`/`.lh-chat`; added a `resolvedApprovals` tombstone in `ui/app/chat.mjs` to prevent poll resurrection, reset state on `reopen()`, eager-loaded models in `bind()`, and added an in-view **Expand chat / Collapse chat** toggle in `ui/app/views/tutor.mjs`.
- **Tutor MCP tool boundary & outline discovery.** Added `get_course_outline` and a 2 MiB stdin limit to `mcp/course.py`, strengthened all 9 `agents/*.json` prompts to forbid shell/filesystem commands, added a **Decline & use course tools** action on non-course tool approvals, and fixed DST drift in `backend/german_pace.py`.
- **Gemini Live voice prompt.** Added `ui/app/voice-prompt.mjs` and one-click copy buttons in Tutor, Study, and the Home German card (with adaptive A1–B2 German immersion and error-correction coaching).

## 0.24.5 — 2026-11-16: exam grades with credit-weighted average, and a consistent layout

- **Grades and weighted average.** The Degree view records an exam result (module, grade, score, date, passed) and shows the ECTS-credit-weighted grade average on the German scale; `grade_summary` in `backend/degree_progress.py` accepts `3,7` or `3.7` and leaves ungraded passed modules out of the average.
- **Layout fixes everywhere.** Paired cards share one row height, a lone last card spans the row, tile rows wrap and grow instead of stranding a tile, Home keeps its left cards in one column beside the German rail, and Owner tools keep the short form in view beside the long review list.

## 0.24.4 — 2026-11-08: audit hardening across backend, content pipeline, UI and learning protocol

- **Backend core and state stores hardened.** Empty and root API requests safely return HTTP 404 rather than 503; resume endpoints handle omitted active topic identifiers without crashing; progress updates run atomically across concurrency boundaries; media streaming validates seek parameters; job records guarantee monotonic transitions.
- **Content pipeline, captions, and media generation aligned.** Captions engine transcribes audio using spec-declared languages with full Unicode character awareness; job outputs record cryptographic SHA-256 digests; worker subprocesses enforce exit status checks.
- **Frontend architecture and reactive stores fortified.** Offline UI avoids empty segment lookups, manages lazy-mounted view lifecycles safely, and handles dynamic slot notifications.
- **Learning Protocol, course factory, and method cards verified.** Guide HTML generator renders multiple method cards per section without dropping cards; verify mode flags unbuilt checks and lab drift; course intake and factory gracefully handle archive media sidecars and partial PDF extractions; session lifecycle enforces journal locking and spaced review seeding; multi-engine audio dispatch supports Dia.

## 0.24.3 — 2026-11-05: completed assessment may accompany a passed module

- **A completed assessment can now remain attached when the learner marks the
  module passed.** The assessment record keeps its submission and marks dates,
  and the passed module adds its credit to the degree position.

## 0.24.2 — 2026-11-05: learner can close a submission for now

- **A completed submission is distinct from a passed module.** The learner can mark
  an enrolled module's assessment `completed` for now while it remains ungraded;
  the Degree view shows “Completed for now” and keeps the marks date.
- **Completion awards no credit.** The module stays enrolled until a real result is
  recorded, so a submission decision cannot silently increase completed credits.

## 0.24.1 — 2026-11-05: submitted assessments have an honest lifecycle

- **An enrolled module can now carry its assessment lifecycle separately from its
  transcript status.** The optional block records submitted, awaiting-correction,
  returned and planned states with submission and due timestamps, marks availability,
  the Turnitin receipt and its source.
- **A submitted paper is no longer described as work still to finish.** Degree next
  actions name the assessment as awaiting correction and show the expected marks
  date without awarding credit or changing the module to passed.
- **The Modules catalogue shows the receipt and dates.** Assessment status, submitted
  time, due time, marks-availability time and receipt are displayed only when the
  learner's private plan contains them.

## 0.24.0 — 2026-10-31: inline Study Loop, linked Library files and learner-safe cards

- **Guided Study is now one inline Tutor artifact.** Opening it no longer swaps
  Tutor chat for a separate surface or hides the composer. The five-phase Study
  Loop renders below the live transcript, the reading guide can dock beside it,
  and the saved phase remains server-owned across reloads.
- **Warm Up feedback is visible per match.** Wrong answers show “Not quite”, the
  correct course match and an aggregate score; the Continue action stays hidden
  until the current matches have been checked on the server.
- **Library now links local files to the course tree.** Add content opens a file
  picker, accepts audio, video, images, PDF, text, Markdown, SRT/VTT and office
  documents, and links the verified copy to the whole course, a unit or a section.
  Imported items can be played, opened, downloaded and removed to recoverable trash.
- **Bad legacy cards cannot surface operational metadata.** Session-pack cards
  containing script ids, job ids or “nothing was rendered” receipts are refused at
  save time and filtered from already-stored legacy decks without deleting the
  audit data on disk.
- **Assessment surfaces fit their content.** Flashcard and quiz dialogs expand to
  the available window, long text remains legible, the Study workspace is centered,
  and the phone Tutor settings popover stays inside the viewport.
- **Course session folders use one grouped hierarchy.** The 22-folder declaration
  keeps the conductor and study coach together and places each course's sessions
  under `Courses/<course>/Tutor chats`; new tutor sessions file there at creation.
  Scope and matching controls use the grouped Learning Hub listbox instead of Apple's
  native dropdown presentation.

## 0.23.6 — 2026-10-31: Tutor-hosted Guided Study and clear assessment controls

- **Guided Study now lives inside Tutor.** `Tutor chat` and `Guided study` are
  two surfaces of one Tutor workspace; there is no separate global Guided study
  tab. Home routes directly into the Tutor-hosted Guided surface, the chosen
  surface is remembered per course, and returning to Tutor chat keeps its shared
  conversation active.
- **Warm Up checks before it advances.** Learners see correct and wrong matches,
  the course answer for each miss and an aggregate score. Reading is unavailable
  until the current answers have been checked on the server; later edits require
  another check. The answer key remains in server storage and is never included
  in learner-facing loop payloads.
- **Selectors match the Learning Hub visual language.** The grouped Study Loop
  scope picker separates the course, entire units and numbered sections.
  Learning Hub's custom keyboard-accessible listbox now replaces native OS
  pickers for scope, matching, exam size, voice, playback speed, timer and owner
  forms while retaining a hidden native `<select>` for compatibility.
- **The release is test-visible.** The new layout, custom selector and Guided to
  Tutor lifecycle have browser regressions, and the module query advances to
  0.23.6.

## 0.23.5 — 2026-10-31: render Deep Dive tutor output like the Tutor pane

- **Deep Dive no longer shows Markdown source.** Tutor questions and feedback now
  pass through Learning Hub's safe renderer for Markdown, so headings, emphasis,
  formulas, tables and lists use the same rich presentation as Tutor chat and
  the quiz surfaces.
- **The renderer keeps the guided layout focused.** Its output is scoped inside
  the existing question and exchange cards, and fallback remains escaped text
  when the renderer is unavailable. The module query advances to 0.23.5.

## 0.23.4 — 2026-10-31: merge host approvals from the slot-list projection

- **Owned course tools now clear during Guided Study.** KiroCrew exposes a
  pending approval on its slot-list projection, while the individual transcript
  read used by Tutor chat omits that field. Active turns now merge the host's
  `pending_approval` and `pending_approval_info` from the slot list before the
  existing app-owned approval filter runs.
- **The wire shape has a real regression test.** The tutor fixture now mirrors
  KiroCrew's split projections instead of placing approval fields on the detail
  response, so the auto-approval path cannot pass by testing a shape the live
  host does not send. The module query advances to 0.23.4.

## 0.23.3 — 2026-10-31: send only after the tutor transcript is usable

- **Deep Dive now waits for the actual sendable state.** A bound tutor session
  can report a ready phase before its transcript read and artifact refresh have
  completed. Guided Study now waits for `ready + transcript read + idle` rather
  than sending during that narrower binding window.
- **The regression is bounded and cache-busted.** Session errors remain visible,
  readiness has a finite timeout, and the released module query advances to
  0.23.3.

## 0.23.2 — 2026-10-31: Guided Study waits for the tutor session

- **Deep Dive no longer competes with tab activation.** Guided Study now waits for the
  shared tutor session to finish binding before it sends the first diagnostic prompt.
  Previously the tab activated the session asynchronously and the prompt attempted to
  send while the session was still binding, which showed a generic load failure even
  though the tutor transport itself was healthy.
- **The wait is bounded and recoverable.** A failed or timed-out session reports that
  specific state, and the released module cache is bumped to 0.23.2.

## 0.23.1 — 2026-10-31: live guided-study and embedded-layout hardening

- **Host-qualified course approvals are recognised.** KiroCrew can report an
  owned-course tool as `mcp__learning-hub_<course>__resume_learning`; Learning Hub now
  accepts that exact app/course form while leaving host tools on human approval. This
  removes the Deep Dive stall that occurred before a question appeared.
- **The version query busts stale UI modules.** The patch release changes every relative
  module URL from `?v=0.23.0` to `?v=0.23.1`, so an in-place Gateway update cannot keep
  serving the previous Guided Study or tutor module from browser cache.

## 0.23.0 — 2026-10-31: guided Study Loops, mixed assessments and on-demand Course Radio

- **Guided study is a saved five-phase Study Loop.** Warm Up → Reading → Deep Dive → Quiz →
  Summary is enforced by `backend/study_loop.py`, not by conversation memory. Reloading
  restores the server phase, warm-up result, Deep Dive exchanges and linked quiz. Reading
  opens the real guide side panel; Deep Dive uses the course tutor one question at a time.
- **Practice supports all six assessment contracts.** Single choice, multiple select,
  matching, ordering, numeric and open response are validated, rendered with keyboard
  paths and graded by the server. Partial credit is explicit: proportional multiple
  select, per-pair matching, adjacent-pair ordering and weighted open-response rubric
  criteria. Written answers offer a course-tutor review without awarding mastery. A
  completed Guided Study quiz is accepted only after every saved review is present, and
  the server derives its score from those review events rather than trusting the page.
- **Course Radio is generated only on demand.** Library groups podcast episodes by
  course section, adds playback speed and download, and turns each cue into transcript
  navigation that seeks the audio. A new “Radio feature” writing method uses one central
  question, concrete examples and one short takeaway to avoid the repetition in long
  reference episodes. Model and voice choices remain in the existing script and voice
  flows; no background episode generation is introduced. “Create an episode” preselects
  the two-voice podcast and Radio feature method.
- **The guided and exam layouts are explicit and recoverable.** Home now has direct
  Guided Study and Mock Exam actions. Embedded widths use container queries, the phase
  rail remains beside a docked guide on wide panes, and a running exam autosaves answers
  and flags so a reload restores the paper instead of presenting a false fresh start.

## 0.22.0 — 2026-10-31: synchronized study-guide section navigation and per-model thinking effort in Tutor chat

- **Main Study view and Study Guide side panel/modal navigate in sync.** Navigating to any section in the sidebar or mobile drawer, with Previous/Next/Continue, or via cross-section reference links automatically scrolls the open Study Guide side panel or full-screen dialog to that exact section across phone, tablet and desktop responsive layouts (and vice versa when clicking sections inside the Study Guide's table of contents or reference links).
- **Tutor chat composer offers KiroCrew per-model thinking effort selection.** Each model that supports thinking effort in KiroCrew displays a Thinking selector (`Default`, `Low`, `Medium`, `High`, `Extra high`, `Max`) beside Model and Mode, automatically applying and persisting the chosen `reasoning_effort` on the KiroCrew chat slot and adjusting capabilities when switching models.

## 0.21.0 — 2026-10-31: study guide side panel, interactive recall, neural listen highlighting and course progress

- **Sidebar sections always open in Study, and course state persists.** Clicking a unit section in the navigation drawer or sidebar switches directly to Study from any tab, remembers the last visited course and section across reloads, and shows a 0–100% completion bar for every course in the course picker dialog.
- **Study Guide opens in a resizable side panel or full screen.** Learners can dock the full Study Guide right inside the Study view, resize it with the splitter or width controls, or expand it to full screen.
- **Listen uses local neural narration with live sentence highlighting.** Study narration uses the local Kokoro MLX / Qwen3-TTS pipeline (with browser speech fallback), highlights the active sentence, and dims already-spoken text.
- **Recall sections launch an interactive flashcard player.** Each Recall block provides a Start Recalling button that presents questions one by one with answer reveal, self-grading, unclipped Why/Example explanations, and one-click tutor handoff.
- **Home, Degree and Content studio layouts are balanced across phone, tablet and desktop.** Home stacks Next up and Course progress alongside the German B2 card without vertical gaps, Current and pending modules on Degree starts collapsed by default, and Content studio cards remain readable at every responsive viewport.

## 0.20.1 — 2026-10-25: touch and embedded-drawer corrections

- **The embedded drawer now stays inside the app pane.** Its viewport offset clears the
  KiroCrew host chrome, its left edge follows the current app pane when the gateway rail
  is docked, and its scrim cannot cover or block gateway navigation.
- **Touch forms and Tutor controls honour the mobile floor.** Text fields stay at 16 px
  on coarse pointers at phone and tablet widths, while the Tutor model, mode, send and
  stop controls reach 44 px.
- **Regression coverage now exercises the responsive contract end to end.** The suite
  checks every mode, dialogs and the embedded drawer at phone and tablet widths in
  addition to the desktop layout.

## 0.20.0 — 2026-10-25: phone, tablet and embedded gateway layout

- **Every Learning mode is reachable from a compact mobile drawer.** At app widths up to
  1080 px, the standalone rail becomes an off-canvas navigation sheet with all nine tabs
  and three side views, Escape/scrim dismissal and focus return. The drawer is inert while
  closed, and a selected hidden tab scrolls into view.
- **Phone chrome no longer consumes the lesson.** Search, appearance and focus controls
  share one compact row; the app title begins below it without the duplicated brand block.
  Tabs are sticky while reading, inputs remain at 16 px, controls reach 44 px on coarse
  pointers, and bottom safe areas are respected.
- **Dialogs and popovers stay inside the viewport.** Native dialogs become bounded bottom
  sheets with sticky actions; Tutor settings and other popovers choose their placement and
  scroll within the available height instead of extending under the phone toolbar.
- **Related sections now use responsive layouts.** Home uses a desktop/tablet bento
  arrangement, metric groups use compact two-column grids on phones, and Progress,
  Practice, Content studio, Owner tools, sets and Library lists form multi-column groups
  when the pane has room. Tables retain contained horizontal scrolling.
- **The gateway host is part of the contract.** The installed app surface is width-safe,
  and app loading/error/crash actions wrap on narrow screens. Browser regression tests
  cover 320, 390, 402, 430, 810, 1080 and 1440 px layouts plus the real KiroCrew gateway.

## 0.19.0 — 2026-10-25: compact German B2 pace card

- **Home now shows the German A1-to-B2 plan beneath the degree position.** A separate
  card records the researched roadmap's 600-800 cumulative 45-minute teaching units,
  which is a 450-600-hour planning range. It does not replace or mutate the existing
  degree, credit, timer or learning-rate metrics.
- **Recorded time drives a current-rate ETA.** The read-only
  `GET /apps/learning-hub/api/study/german-b2` route counts only completed German
  focus-timer sessions. It divides German minutes from the rolling 30 calendar days
  by 30 and calculates the remaining planning range only when that rate is positive.
  With no recent German time, the current-rate ETA is explicitly unavailable.
- **The daily goal is shown separately from measured pace.** When a positive daily
  goal exists, the card also reports the planning ETA if the full goal is allocated
  to German. With the current 60-minute goal and zero recorded German time,
  27,000-36,000 planning minutes equal 450-600 study days, or about 15-20 months.
- **Hours do not claim CEFR mastery.** The card distinguishes planning from recorded
  study, reports rolling 7-day and 30-day windows plus the published
  25-unit/48-section guide's per-level coverage, and leaves the verified CEFR level
  unset. Official four-skill calibration and human review remain separate.

## 0.18.2 — 2026-10-24: end-to-end audit hardening

- **Overlapping study requests are serialized.** A process-wide re-entrant lock now covers
  complete timer, ledger, preference, reflection, exam and migration transactions. Concurrent
  starts cannot create two timers, concurrent stops cannot append duplicate sequence numbers,
  and simultaneous preference saves cannot overwrite each other.
- **Overdue plans no longer invent a required pace.** If credit remains after the graduation
  target, required daily/weekly/30-day/year credit rates are unavailable instead of dividing by
  one fictional day. The scheduled-plan sentence also uses the live remaining-credit value.
- **Deferred and unknown are no longer disguised as pending.** They have separate totals and
  module groups, do not enter the actionable queue, and appear under their own Degree headings.
- **Degree truth uses the fixed core and the learner's local calendar.** Fixed-core statistics
  count only semesters 1-4, and elapsed/remaining days use the host's local date rather than the
  UTC date near midnight.
- **Installed Practice now uses the guide it actually ships.** Practice builds its quiz and
  flashcard index from each published `learner_view.json`, so it no longer depends on the
  authoring `study_package.json` that installation intentionally excludes. Content studio gets
  the same working scope tree. Step practice and step-by-step explainers extract their worked
  procedure from that same published view.
- **Tutor push is declared and mobile tables scroll inside their cards.** The manifest grants the
  `chat_chunk` and `chat_done` events the adapter subscribes to, and the Progress history and
  Degree semester tables no longer clip their final columns at 390 px.
- **Build-gate tests survive a used checkout.** The course-audit test gives ignored `output/` an
  isolated root, while the Field Ecology fixture now stamps all three numeric checks before its
  publication test. `check_build.py` passes in a working installation as well as a clean clone.

## 0.18.1 — 2026-10-24: required study time in hours and minutes

- **Every learning-rate period now states the required study time.** Day, week, 30-day and
  year rows show a planning range based on 25–30 workload hours per CP, using the actual
  number of days left before the 17 March 2028 target. Hours and minutes stay beside the
  measured focus time and the observed/required credit pace rather than replacing them.
- **The current requirement is concrete.** With 155 CP and 510 days left, the table shows
  required study of 7 h 36 min–9 h 7 min per day, 53 h 11 min–63 h 49 min per week,
  227 h 56 min–273 h 32 min per 30 days, and 2,773 h 17 min–3,327 h 56 min per year.
- **The estimate is not presented as a fact about every module.** The range follows the
  existing planning assumption of 25–30 workload hours per ECTS credit. Workload can vary
  by module, so it remains separate from recorded study and official assessment results.

## 0.18.0 — 2026-10-24: complete module catalogue and time-based learning rate

- **Every handbook module now has a dedicated screen.** The new Modules tab renders all six
  semester groups, covering 50 unique modules in 58 catalogue placements. Each card shows module
  and course codes, CP, workload hours, assessment type, prerequisites, handbook pages and current
  transcript status.
- **Catalog options cannot masquerade as selected modules.** Semesters 1-4 are labelled fixed core.
  Semesters 5-6 remain options that the supplied handbook does not assign to this learner; the
  eight modules listed in both later semesters carry a shared-option badge and count once.
- **Recognition stays explicit.** `DLBCSIAW` academic work is shown as passed, while the
  `DLBIAWITT` equivalent is marked as recognition with zero extra credits.
- **Learning rate now shows recorded time and credit pace together.** Day, week, 30-day and year
  rows show timer-confirmed minutes or hours, study days and average time per study day beside
  observed and required credit pace. A measured zero stays `0 min`; a failed summary stays
  unavailable instead of becoming zero.
- **Mobile and accessibility stay intact.** The rate table reflows into labelled cards on narrow
  screens, semester groups are native disclosure controls, and the catalogue has explicit
  loading, retry and refresh states.

## 0.17.1 — 2026-10-24: degree totals refresh after study

- **Returning to Degree reloads the live position.** The Degree view remains mounted while the
  learner visits the focus timer, so its study totals could remain at the previous read. It now
  refreshes both the degree record and the timer-confirmed study summary whenever the Degree view
  becomes active or the app regains focus.
- **Timer minutes still do not award credit.** A refresh can update study time, daily-goal
  progress and streak immediately, while ECTS still change only when an explicitly passed or
  recognized module result is recorded.

## 0.17.0 — 2026-10-24: handbook-backed schedule and no-plan drift warning

- **The complete supplied handbook is recorded rather than inferred.** The app now carries a
  50-module catalog extracted from the IU BAAI module handbook dated 23 April 2024, including
  module/course codes, CP, workload, assessment summary, prerequisite groups, catalog semester
  membership and source page. The owner-supplied PDF and page-preserving text are retained only
  in private app data.
- **A recognized equivalent never becomes duplicate credit.** `DLBIAWITT` Introduction to
  Academic Work for IT and Technology is recorded as satisfying `DLBCSIAW`; the requirement
  remains one five-credit module and the equivalent records zero additional credit.
- **The scheduled target and no-plan drift are separate.** A scheduled result reaches the supplied
  17 March 2028 target only by meeting the required credit pace. Continuing the old recorded
  pace projects 15 July 2035, while stopping new credit has no projected graduation date. The
  drift comparison is labelled as a deterrent, not a proposed plan.
- **The handbook's scope is explicit.** Semesters 1-4 fix 24 core modules and 120 CP. Semesters
  5-6 contain a catalog of options and later components, but the handbook does not identify the
  learner's selected electives. Repeated catalog entries count once, and unconfirmed choices are
  not presented as pending credit.
- **Prerequisite availability drives the next action.** Inferential Statistics depends on
  Probability and Descriptive Statistics; the ML chain depends on both mathematics and statistics
  modules; Deep Learning depends on both ML modules; Reinforcement Learning depends on Deep
  Learning. Modules with unmet prerequisite groups remain visible but are not actionable.
- **Known handbook discrepancies remain visible.** Autonomous Driving is recorded exactly as
  listed: 10 CP with a 150-hour workload, unlike comparable 10-CP modules.

## 0.16.0 — 2026-10-24: degree position, learning rate, accountability, and hardening

- **Home now opens with the degree position.** A new Degree tab and a prominent Home career card
  separate completed credits from elapsed calendar time, show the next module, and state plainly
  when the current pace is behind the graduation date. A linear forecast is labelled as an alarm,
  not a promise, and a result dated before programme start stays visibly marked as recognition.
- **The learner's transcript lives in private app data.** Exactly five explicitly passed five-credit
  modules contribute the current 25 credits; duplicate module/exam rows collapse to one module, and
  blank, enrolled or CE rows never become credit. Updates are bounded, atomic, backed up and
  idempotent. The public source ships only a programme template with no name, matriculation number
  or grades.
- **Credit pace and learning rate are different measurements.** The Degree screen shows observed
  and required credits per day, week, 30 days and year. It also measures only timer-confirmed study
  across today, 7 days, 30 days and 365 days, with study-day counts, a streak, a daily minimum, and
  an explicit check-in state. Reading a page or opening a chat never counts as study.
- **The tutor has a native full-chat handoff and focus mode.** “Open in full chat” opens this same
  app-owned conversation in KiroCrew's native chat, where attachments and dictation are available.
  Focus mode hides navigation chrome while keeping the active view mounted; Escape restores it.
- **Publication now needs the complete quality scorecard.** `--publish` requires `QUALITY OK` across
  the six gates and seven rubric rows instead of accepting `GATES OK` alone.
- **Content admission and local endpoints fail closed.** Concurrent creation requests are serialized
  through worker launch, explainer video serving verifies the opened inode and every containing path,
  and ComfyUI accepts only an exact loopback hostname rather than a `localhost*` prefix.

## 0.15.0 — 2026-10-22: choose the model that writes each script

- **The creation dialog names and changes the writer.** The studio's Model row switched the course
  conversation, but it sat above the makers and the dialog itself never showed which model would
  write the script, so a creation silently inherited Qwen Flash whenever that was the course default.
  The "Write …" dialog now carries the same host-served model list at the point of use: it reads
  **"This script will be written by <model>"**, lets you pick any model KiroCrew serves (course
  default, account models, `qwen::`, `deepseek::`, `openrouter::`), and switches the course
  conversation's model before the request leaves. The choice persists per conversation, and the
  preview says **"Written by <model>"**, so a rewrite on a different model is unambiguous.
- **Opening the dialog loads what is needed to choose.** It performs the same one-time bind the Tutor
  does, then loads the host's model list. A model switch that is still in flight is awaited before
  the script request is sent, so a fast click cannot send under the previous model. If the list
  cannot be read, the row says so and the current model is used — never an invented list.
- **The tutor's own course tools answer themselves; host tools still ask.** The host requests
  approval per tool, and an unattended creation was waiting three minutes and then having the
  whole batch declined. The app now answers approvals for exactly its 17 course-server tools
  (`save_content_script`, `search_course_sources`, `resume_learning`, …) through its existing
  session-approval grant. Host tools (`spawn_run`, `cron_*`, `computer_*`, `bash`, …) are never
  auto-approved and still show the approval card.
- **The studio arms the host's own per-slot trust before writing.** `POST /api/chat/mode`
  (`{"mode":"trust","slot":…}`) is now declared in the app's API permissions and called once per
  conversation before a creation request, so the turn is not left waiting for a human. The app
  grants no shell or host-control tool; the tutor's manifest still names only its course server, and
  any bash attempt stays behind the host's read-only command allowlist.
- **The protocol runtime and learner state may live outside the protocol tree.** `configure.py`
  no longer requires state under `output/`; the supported host layout is the installed
  `learning-protocol` runtime plus a state directory under
  `~/Library/Application Support/LearningHub/`. The README explains why: a backend spawned by the
  gateway is subject to macOS TCC, and a protocol checkout on the Desktop blocks its first hub call
  in `open()`; KiroCrew's own app-data directory is also refused as a tutor project resource.

## 0.14.0 — 2026-10-21: one write-review-approve flow in the studio, and guide cards that read correctly

- **The Content studio has no script dropdown any more.** Each ready maker has one action. It opens a
  dialog where you choose the part of the course (whole course, a unit, a section — the guide's own
  ids), say in your own words what it should cover, and the tutor writes the script with the model the
  studio's Model row already names. Nothing is queued until you read the words and press
  **Approve & generate**; **Ask for a change** sends the revision and shows the rewritten script. The
  separate "Ask the tutor for a narration" button is gone — it was the same request with no review
  step. A script the tutor already saved but that was never rendered is still reachable: the dialog
  offers it as "Review it" instead of a selector.
- **The studio can show a saved script's words.** New read-only route
  `GET courses/<id>/content/scripts/<sid>` returns the script with its payload, bound to its own
  course and bounded by the existing script reader; the preview is plain text (text nodes), never
  markup, and the job is only started from an id the route actually returned.
- **The studio opens and approves the tutor it needs.** Landing straight on the studio used to leave
  the request in the tutor's draft box because the course's chat session had never been bound; the
  flow now binds once, exactly as the Tutor does, before deciding a request cannot go out. When the
  host's per-tool approval gate stops the turn, the dialog shows the tool and the request and answers
  it on the same session (Approve / Decline) instead of waiting three minutes for the host to decline
  the whole batch.
- **A course tutor is its own course server, not the KiroCrew control plane.** The ACP runtime mounts
  the managed servers for every agent, so a tutor spec that listed only `@learning-hub:<course>` was
  still handed 110 host tools (`spawn_run`, `cron_*`, `computer_*`, `browser`, `task_run`, ...) at
  runtime. Every course template now carries a `managedToolPolicy.exclude` with the host-plane tool
  names, which the managed servers honour, leaving the tutor its own course tools. A regression test
  pins the exclusion and proves the course tools are not hidden.
- **The guide's cards are laid out by the app that shows them.** The Study reader had the guide's
  fragments but not the rules for them: "Watch out" cards stacked their labels and drew ✗/✓ twice,
  the Symbols legend put every symbol on its own line, formula cards lost their title/expression
  spacing, and a practice Type chip broke into a stacked label and value. The reader now carries the
  guide's own layout (trap grid, two-column symbols, formula card, one-line tag chips) scoped to
  `.lh-reader`.
- **Practice cards can ask the tutor.** Every `section.practice` question in the reader gets one
  secondary **Ask the tutor** button that names the item and its type, quotes the question, and asks
  for a hint or the first step — explicitly not the answer. It fills the tutor's message box; nothing
  is sent until the learner presses Send. The question type chip is unchanged: it is the guide's own
  `Type` tag and appears whenever the source supplies one.

## 0.13.14 — 2026-10-21: a refused tutor says why, and an unprepared install says so first

- **A refused tutor call shows the server's own reason.** Every 409 from the gateway rendered as the
  same "the tutor is not ready yet" sentence, so an unprepared install, a stale session and an
  oversized checkpoint were indistinguishable -- and the install fault read as "the conductor has not
  set the tutor up". `tutorError` now appends the reason the server sent (from a parsed body or the
  JSON inside a transport message), flattened and capped at 240 characters; when the server sent no
  reason the previous sentence is unchanged. No reason is invented, and no HTML is produced.
- **`/health` reports whether this tree is a prepared install.** Admission requires exactly what
  `prepare_install.py` writes (namespaced agent name, absolute course MCP launch, every sibling
  server disabled). Installing the portable source directory directly leaves all three unprepared,
  and the tutor then refuses before any model turn. `tutor_install` in `/health` names each differing
  file; it reads only, never repairs, and the backend still answers 200 because it is healthy.
- **Why this mattered here.** On this machine the installed app was a byte-identical copy of the
  portable source (a later update replaced the prepared candidate), so all nine courses failed
  admission with `Course native mode name does not match its registered member`, and the ten
  `learning-hub:*` MCP servers were quarantined because their launch argument was the relative
  `mcp/course.py`. Rebuilding from `prepare_install.py` restored both; the app now reports
  `tutor_install.ready: true` and every course server probes `ok`.

## 0.13.13 — 2026-10-14: the brief names the part you chose, and a camera push refuses what it cannot do

- **Every brief names the part you chose, not a placeholder.** A creation's subject sentence was taken
  from the section you had open, so from the course-level tutor tab -- where no section is open -- it
  fell back to the literal `about "this topic"` while the menu right above it named the real part. An
  open section still wins when there is one; when there is not, the brief now carries the guide's own
  title for the part the picker shows (`about "1.2 Series: Definition and Convergence"`). Only a part
  the guide really lists can name one, so the picker cannot put an invented name into a brief.
- **A camera push refuses a duration that is not a positive, finite number of seconds.** `zoom_filter`
  fed `max(0.1, seconds)` straight into the filter, so a zero, negative or NaN duration became a fast
  0.1-second push while the manifest still read `"slow push-in per slide"` -- the same mislabelling the
  module already refused when a push was too *slow* -- and a non-numeric duration escaped as a bare
  `TypeError` past the `ContentError` the GUI renders. `seconds`, `fps` and `amount` are each now
  refused by name. An independent adversarial review of 0.13.12's motion module raised this. Its other
  two suspicions -- the `frame-%04d.png` numbering and the ffmpeg filter quoting -- were checked against
  real ffmpeg and are correct as written, so the review is reported as it came back, not as a rewrite.
- **A real tutor turn, recorded rather than claimed.** The 0.13.12 notes said the app's own generated
  prose had not been observed. It now has been: on this machine a routed model, DeepSeek Flash, wrote
  and saved a 15-turn two-host podcast script for the Analysis course's dividing-fractions topic, and
  the app rendered it -- a real 4 m 54 s AAC file. The turn only completes **unattended** once the
  host's tool-approval mode for that tutor session is `trust`: at the default per-tool prompt and with
  nobody to answer it, the session's own read and write tools are declined after three minutes. That is
  a host setting, not one this app owns, and it is written down here so the next unattended run is not
  a surprise.
- **The measured listening comparison behind the default voice, written into
  `docs/MODEL_OPTIONS_AUDIO.md`.** Every engine this machine can run was given the same 65-word
  teaching paragraph and the same four-turn exchange. `qwen3-tts-local` (the saved setting) is the only
  engine that yields two *distinct* podcast hosts and reads a style direction, so it stays the choice;
  the three reference-clip engines cannot voice a second host at all, and Kokoro's second voice is not
  in the local snapshot. Pitch movement is the only quality proxy used here -- it is not a verdict on
  how an engine sounds.
- **A dangling path in `docs/CONTENT_GENERATION.md` now names the file that exists.** The ComfyUI
  section pointed at `backend/content/workers/comfy_workflow.json`, which has never been in the repo;
  the shipped template is `learning-protocol/scripts/learning_media_comfy_workflow.json`, which is what
  `backend/content/image.py` and `docs/MODELS.md` already said. Found by a final read-only audit across
  every path this app's own documentation names.

**Verified:** 1237 backend tests passed / 16 skipped / 0 failed; 344 UI tests passed. The Create fix
is pinned on the surface that shows it (the request the menu posts), and the new gate was checked
against the old code, where it fails. The motion module's own suite is 17 passed, two of them new.

## 0.13.12 — 2026-10-14: the Content studio can make the study material you actually need

- **The Content studio can make five kinds of material from the part of the course you are reading.**
  Flashcards and a quiz are built **from the study guide itself** for that section or unit, so they
  arrive with **no tutor turn** and nothing to wait for (measured on the bundled Analysis guide: a
  section gives 2 quiz questions and 6 flashcards, a unit gives 8 and 17). A mind map and a concept
  map are sketched by the tutor and drawn by the guide's own engine; **slides without narration** are
  the new one (below). One line says which part it will come from — the section you are on, or the
  whole course when you are not reading one — and everything started there lands in the Library under
  that same part, so a section's material sits together.
- **A slide deck can be asked for without narration** (`POST …/content/create {kind: "video",
  silent: true}`). Switching the audio off is not enough on its own: in a narrated deck the words
  ARE the audio, so a silent deck would say nothing at all. Instead each slide's own text becomes its
  own frame, drawn by the study guide's SVG engine, and every frame is held six seconds — long enough
  to read — before being encoded with no audio track at all. Its manifest says `"audio": null` and
  `"silent": true` (and still `"generated_video": false`, never in the video catalogue), its duration
  is **measured** back off the file rather than derived, and the frames stay in the job folder, so the
  same deck can also be read one picture at a time. A deck asked for without `silent` renders exactly
  as it always did, byte for byte.
- **`silent` is refused anywhere it does not mean something**: it belongs to the video kind alone, and
  a picture or a quiz carrying it is refused with that sentence rather than quietly ignored.
- **Nothing in the app calls a deck with no voice "Narrated slides".** The Library badges an item by
  its backend's name, and a silent deck's backend is still `narrated-slides`, so the job view now says
  which one it was and the badge reads "Slides (no narration)"; the artifact's own manifest label says
  the same thing. And a turn-taking podcast manifest now states its `duration` like every other
  manifest does — it carried only the narration backend's `total_duration`, the same measured number
  under a name a reader had to know the backend to find.

**Verified:** 1226 backend tests passed / 16 skipped / 0 failed; 341 UI tests passed (the studio's
five buttons are covered, including the request each one sends and the scope it uses); and a silent
deck was rendered for real: two slides, **no audio stream at all**, 300 frames, 12.000000 s.

**An independent adversarial review of this release, the same day, found two defects the tests had
missed — both fixed here, and both now pinned on the surface that actually shows them.**
- **A silent deck whose guide card is an ODD number of pixels tall never encoded at all.** The
  engine's card is 188 px plus 21 per wrapped line, so its height is odd as often as not (6 of 15
  sampled sentences), and libx264 encodes yuv420p, which refuses an odd dimension outright: the deck
  failed with "height not divisible by 2" and left a zero-byte mp4 behind. The deck I tested by hand
  happened to be 188. The canvas is now rounded up to even (one row of the guide's own paper), and the
  test **finds** an odd-height card rather than hard-coding one, so it cannot go quietly stale.
- **The Library still called a deck with no voice "Narrated slides", and the row's title said it too.**
  The first attempt added the switch to the job *view* and asserted there — the one route the badge
  does not read (the Library reads the listing). The switch now lives on the job RECORD, the listing
  carries it, and the test asserts what the learner sees: the badge, the title, and that the captions
  check (which needs audio) is not offered on a deck that has none.
- Also fixed from the same review: a creation asked for a silent deck could adopt an already-rendered
  NARRATED job of the same script and report itself done; the deck's own readiness read ffmpeg from
  PATH while the render uses the configured `tools.ffmpeg` (a false refusal on a machine that sets it);
  the manifest stated the canvas it ASKED for rather than the frames it got; and a Mac with sips
  present but not on PATH was refused a deck the rasteriser can draw.

**A measured engine bake-off, the same day, found that the popup was offering a control that does
nothing** — thirty-nine real renders, one fixed exchange per engine, twice (every turn `calm`, every
turn `lively`), each take probed for duration, words per second, levels and median pitch. Chatterbox's
`speed` is inert on the installed MLX port (identical durations, sizes and pitch at 0.70 / 1.00 /
1.30, and the port's own documentation says it ignores it), so it is **no longer offered** in the voice
popup even though the worker still receives it. The bake-off also settled where "the tones were not
vivid enough" comes from: the app is not at fault (the preset sentence really does arrive per turn, and
a blunt explicit job-level direction *is* obeyed, 1.26× faster/slower on the same lines), but
`qwen3-tts-local` **re-draws the performance** rather than changing tempo — one turn varied 2.3× across
three identical runs — and the only engine here whose preset is a real knob is Kokoro, whose two usable
voices share a pitch family (0.0 semitones apart) and narrate English only. Nothing installed both
varies pace per turn and keeps two distinct hosts, so no default was changed: that trade-off is the
owner's. The numbers are in `docs/MEDIA_WRITING_RULES.md`. Also: the one-pass Dia route now says in its
manifest that per-turn presets and pauses are **not applied** to it, instead of dropping them silently.

**The popup now says what each engine's delivery actually does, and the brief itself was tested in a
blind A/B.** The voice dialog shows one measured line per engine (the settings route's new
`delivery_note`), because a preset that promises a pace the engine cannot give is a promise the learner
only discovers in the audio. And the same writer — the tutor's own system prompt, verbatim — given the
same topic, length and course material produced **0 of 14 turns with a delivery preset under the old
brief against 12 of 16 under the new one**, plus the roadmap, the aloud check and the closing question
the old brief never asked for; both takes are kept in
`~/Desktop/lh-walkthrough/76-two-host-{OLD,NEW}-brief.*`. That test also caught a half-followed rule:
the brief said "A states it" of the wrong model and the writer let B name it, so the rule now says **A
has to say the wrong thing in A's own words** before B answers — a host who only asks a naive question
has not stated one — with the shape spelled out.

**Honest limits, stated rather than hidden.** A silent deck's frames are the guide engine's own card
(720 px wide, ~190–300 px tall), not a 16:9 slide — the engine ignores a width hint, and scaling it
would need a rasteriser trick, so it is left as the engine draws it. And the studio's silent-deck
button is gated by the same backend row as the narrated one, which asks for a ready narration engine
even though a silent deck needs none; on this machine the engine is installed, so it does not bite,
but a machine without TTS would be refused a deck it could actually make.

## 0.13.11 — 2026-10-13: teaching audio that teaches, a real choice of what to make it from, and previews that work

- **The two-host podcast is a lesson again, not an argument.** The owner's first complaint was an episode
  that had come out as "convince me it is not heavy maths": the `two-hosts` chip asked for two hosts who
  disagree, and a brief that says nothing else leaves the tutor to invent a framing. Host A is now the
  **Learner Stand-In** -- the beginner's authentic question and the common **wrong model**, never a
  sceptic, never an argument about whether the subject is worth learning -- and the chip asks them to
  push back on the *idea* and to agree wherever the course is unambiguous.
- **Both kinds are told how to be vivid, and where the delivery goes.** Second person, concrete verbs,
  one vivid line per segment, a delivery preset where the mood changes and a pause after every question
  and before every reveal; `"convince me"`, hype words and apologising for the subject are named as
  forbidden. A podcast **turn** can now carry a delivery preset at all: the schema rejected one even
  though the render path had always been able to apply it, so a two-host episode could only ever be one
  temperature. `mcp/course.py`'s tool description says so now, because that is where the tutor reads it.
- **The single voice must ground every sentence in the course.** It was never told to: the narration
  brief now requires a short source list first, every definition, number and claim traced back to it, the
  source named aloud at least once per scene, "never invent", a plain sentence when the course is silent
  -- and **no internet**, so it cannot cite what it cannot see. The evidence, what in it is inference
  rather than measurement, what NotebookLM actually does and where a lesson must differ, and the honest
  position on "shouldn't it search?" are all recorded in `docs/MEDIA_WRITING_RULES.md`.
- **You choose which part of the course the content comes from.** The Create popup now asks -- the whole
  course, a unit, or a section -- from the guide's own outline (`GET /courses/<id>/content/scope`), and
  the choice names the part in the tutor's brief in words ("from section ... (in the unit ...)") rather
  than as a machine id it would have to look up. The choice rides on the **job** as well as the creation,
  so the Library can group finished audio and slides under the part they came from long after the
  creation is gone; a job with no part of its own reads as the whole course, never as an error.
- **The preview bug is fixed: every advertised engine can be auditioned.** Higgs and VoxCPM2 previews
  never worked, in any language, on either route: the preview built its own worker command line and that
  copy ran both engines on the **Kokoro** runtime with a Kokoro flag, so the learner was shown the
  worker's argparse error. The audition now renders through the narration backend itself -- the same call
  a real render makes, with the learner's own saved knobs -- so there is no second command line left to
  drift. Measured live on the installed app afterwards: Kokoro (en), Chatterbox (en+de), Qwen3-TTS
  (en+de), Higgs (en+de) and VoxCPM2 (en+de) all return real WAV, and **zero** failures.
- **An audition no longer offers a voice it cannot render.** Kokoro's loader resolves a voice through its
  own cached copy of the voice pack, not through the model directory, and the app runs engines offline:
  measured on this machine the directory held **54** voices while that cache held **2**, so 52 offered
  voices could only fail -- with the hub's "snapshot is incomplete" text read out to the learner. The
  list is now what the loader can actually open (2 here), and a machine whose loader reads the directory
  keeps the whole list. Dia narrates English but has no single voice at all, so its Audition is disabled
  with the reason instead of failing on the press.
- **A failed audition says something a person can act on.** A non-zero worker exit is the machine's
  complaint, not a sentence: the learner gets "The <engine> engine could not narrate this line on this
  computer. Pick another voice or engine." and the raw text is kept in the record beside it. The voice
  popup's own four sentences were dead code (`friendlyError` was called with a fallback it never
  accepted), so every failure read as the generic server line; the fallback is now real.

**Verified:** 1199 backend tests passed / 16 skipped / 0 failed; 330 UI tests passed, including the voice
popup's first test coverage (engines listed honestly, a preview offered only where a voice exists, the
ready and failed flows); and the preview matrix above was run live against the installed app.

**Found and reported, not fixed:** the engine's own voice cache is incomplete and completing it needs one
networked download, which is the owner's call -- the app now offers only what it can serve instead of
promising voices the engine cannot open.

## 0.13.10 — 2026-10-13: the animated explainer, decided and built

- **The animation policy is decided, and it is compositing, not scene animation.** `slides.motion`
  stays **false**: a narrated deck does not move, because camera motion over a still image is the
  ruling's own banned phrase. Animation ships instead as its own artifact built from the app's own
  authored frames, in line 7's "composite exact labels/equations, add captions" band. The three
  routes, why this one, and the two that were not taken are written down in `docs/ANIMATION.md`.
- **A finished step-by-step explainer can be saved as a real mp4.** New `backend/explainer_video.py`
  encodes the frames the card is already showing — one per step, held 2.5 s each — through `sips` and
  `ffmpeg`, into the creation's own folder, with a manifest that says what the file is
  (`generated_video: false`, `registered_in_video_catalogue: false`, and its own `equations` note).
  **Nothing is invented and no model is involved**: the road map and each step's caption are what the
  study guide's own SVG engine drew for that step. This also makes `motion.frames_to_video`
  reachable — it shipped in 0.13.8 reviewed and tested with **no production caller** — and it honours
  `tools.ffmpeg` rather than trusting PATH. Route: `POST`/`GET
  /api/courses/<id>/content/creations/<cid>/video`.
- **Two rasterisation walls, found by rendering a picture and looking at it.** `sips` ignores an SVG
  `<style>` block, so the first road map came back as solid black chevrons with *invisible labels*;
  new `backend/svg_inline.py` folds the engine's own stylesheet into presentation attributes
  (resolving `var(..., fallback)`, `currentColor` and `rgba()`), leaving the engine as the single
  source of every value. And `sips` renders no `foreignObject` and no MathML at all (measured) — which
  is exactly why the exact equations stay in the card and the manifest says so, instead of shipping a
  video that pretends to show them.
- **A step can be read, not just played:** `motion.frames_to_video(..., seconds_each=...)` holds every
  frame for that long, expressed as the input rate plus `fps`, so the file is still an ordinary
  constant-rate h264 and no frame is copied into dozens of files. The road map also grows a line
  taller as steps are revealed (194/214/214/234 px for one real worked example), so frames are padded
  onto one canvas — ffmpeg takes a single size, and refuses a mismatch rather than guessing.
- **The stale-file bug class is closed everywhere, not just where it was first found.** ffmpeg's `-n`
  refuses to overwrite an existing output and still exits **0** (measured), so an old file could pass
  the "did it write it" check and be reported as this render's result. `motion.py` and `slides.py`
  were fixed in 0.13.9; the **narration and podcast** backends still passed `-n` for their own muxes
  and are fixed here, with tests that pre-create a stale output and assert it is gone before the
  encode starts.

**Verified:** 1148 backend tests passed / 16 skipped / 0 failed, and the real encode was run, not
simulated: four authored frames became a 720×234 H.264 mp4 of 250 frames and exactly 10.000000 s.

## 0.13.9 — 2026-10-13: the animation policy is written down, and an encode stops trusting a stale file

- **`docs/ANIMATION.md` is new — the document the 0.13.8 note promised and never wrote.** That note
  ended "See `docs/` and the walkthrough artefacts"; no such document existed. This one carries the
  owner's 2026-09-14 ruling quoted verbatim (the hard rule banning "slideshows or camera motion over
  a still image" as scene animation, line 7's permission that "Code may orchestrate models, edit
  footage, composite exact labels/equations", and "No accepted model adapter means unavailable, not a
  silent drawing fallback"), the routes and what each really costs (ffmpeg-only motion: **zero new
  dependencies**; Manim CE: one pip dependency, MIT; MiniMax H3: already installed; and the rejected
  Node build chains, browsers in the render path, PyMuPDF/AGPL and Pillow-as-encoder), the verified
  prototype evidence, the video-model verdict below, and the decision **still waiting on the owner**.
- **The video-model route was exercised, not asserted.** MiniMax H3 through ComfyUI
  (`minimax_h3_fl2va_pruned_int8_convrot.safetensors` with its 4-step LoRA, 832×480, 124 frames,
  fixed seed, a still first frame carrying exact labels and numbers) produced a real 5.167 s H.264
  file in **564 s**, with an AAC stream that is effectively silent (`mean_volume -91.0 dB`). Verdict:
  **not usable for teaching a diagram** — the title and `A`/`B`/`C` survived, but `m = 2.5` drifted to
  `m = 2.4` and `r = 3.14` to `r = 3.13`, a hallucinated arc appeared, and the smallest caption became
  illegible. The route stays open for the atmospheric and scene inserts the ruling intends it for.
- **A stale mp4 can no longer pass as a render (ffmpeg's `-n` really does exit 0).** Measured on this
  host: `ffmpeg -n` refuses to overwrite an existing output, prints "already exists", and returns
  **rc=0** with the old bytes untouched — so a clip left in the folder by an earlier attempt satisfied
  "did it write a video" and would have been reported as this render's result. `frames_to_video` now
  removes its target and passes `-y`, and the narrated-slides backend does the same for each clip and
  the final concat. Two tests pin it, one of them driving a real encode. The narration and podcast
  backends keep `-n` for their own muxes: the same trade-off, pinned deliberately by
  `tests/test_content_narration.py`, and **not** changed here.
- **The independent review's verdict is recorded, not hidden.** An adversarial read-only review of
  `motion.py`, `slides.py`, `config.py` and the new tests rated the camera push and the sequence
  guards sound and returned **no-ship for turning motion on** — consistent with the switch staying off.
  Its remaining findings are written into `docs/ANIMATION.md`: a flat colour card has nothing to push
  in on, so with `slides.motion: true` it would encode a static clip while the manifest claimed a push
  (fix this before choosing option 1); `motion.supported()` resolves ffmpeg from PATH only and demands
  `sips`, so it disagrees with `slides.status()`/`config.find_tool` and has no caller in the app;
  `frames_to_video` takes the ffmpeg path as an argument rather than reading `tools.ffmpeg` (no
  backend calls it yet); `base.png_size` reads 24 header bytes, so a truncated PNG whose header
  survives is accepted — the property `image.py` has always relied on; and the too-slow-push guard is
  about the six decimals ffmpeg receives, not about how far the shot actually moves.
- **One line of the 0.13.8 note was corrected in place, and disclosed here rather than silently:** its
  "See `docs/` and the walkthrough artefacts" now reads "See `docs/ANIMATION.md` and the walkthrough
  artefacts". Nothing else in that entry changed.

**Not verified and not claimed:** no animated content kind is registered anywhere, `slides.motion` is
still false, so nothing in the shipped app moves, and the 900×480 prototype and the H3 clip are route
evidence, not accepted teaching artefacts.

## 0.13.8 — 2026-10-13: a motion engine, and the policy switch it must wait on

- **`backend/content/motion.py` is new**: the two pieces an animated explainer needs, and they are
  production-ready and tested. `svg_to_png` rasterises an authored SVG **at its own size** with
  `sips` (a macOS system tool, like ffmpeg, so it costs no dependency — `qlmanage` also renders SVG
  but pads the result to a square, so it is deliberately not used), and `frames_to_video` turns a
  numbered PNG sequence into an mp4 through ffmpeg. `zoom_filter` is the slow camera push a still
  can be given. None of it invents a pixel: the frames are authored and the motion is arithmetic, so
  the same input always gives the same file.
- **The camera push is implemented for narrated slides but is OFF, and must stay off until the owner
  says otherwise.** `learning-protocol/docs/learning-media/VIDEO_MODEL_ONLY.md` (owner decision
  2026-09-14) bans "slideshows or camera motion over a still image" as a substitute for scene
  animation — so moving a slide is the owner's decision, not a default a backend may quietly take.
  `slides.motion` is the one place that decision is recorded, it defaults to false, a test asserts
  the default still produces the fitted still, and the manifest says `"motion": "still"` or the push
  it actually used. The validation refuses anything that is not a real boolean, because a truthy typo
  must not switch a banned route on.

**Verified separately, nothing shipped:** 24 authored SVG frames rasterised by `sips` in 0.37 s and
encoded to a real 900×480 H.264 mp4 by ffmpeg (~1 s for 2 s of motion), with element-level movement
confirmed frame by frame. See `docs/ANIMATION.md` and the walkthrough artefacts; this is the evidence the
question below is waiting on.

## 0.13.7 — 2026-10-13: the Length chips say how many minutes, and pictures stop being asked for maths

- **The Length row now carries its own estimate.** Under the chips: *"Short: about 1.2 to 2.2 min ·
  Medium: about 2.8 to 4.6 min · Long: about 5.3 to 7.7 min"*, in the minutes of the kind being made (a
  podcast is not a narration). The numbers come from the server's own word budget through a shared
  `styles.minutes_for`, the same function `length_line` uses, so the estimate the picker SHOWS and the
  sentence the tutor is GIVEN cannot disagree about the same choice — a test holds them together.
- **A picture is no longer asked for mathematical notation.** A diffusion model cannot draw a formula;
  it draws confident nonsense, which is worse than nothing. Every look now forbids "letters, numbers,
  labels or mathematical notation" and names `formula, equation, mathematical notation, symbols` in its
  negative prompt. Maths belongs in text, where the app renders real MathML — which it already does.

**Nothing was broken in the maths path.** The `a_n → L` on the owner's screenshot was the *test
harness's* placeholder image (`installMediaStandIns` draws it into a canvas), not a render. Maths is
genuinely rendered everywhere it appears: `POST /render` turns LaTeX into MathML, and the built study
guides carry **hundreds** of `<math>` elements — the Mathematics guide alone has 1850, including the
epsilon definition `∀ε > 0 ∃N ∈ ℕ ∀n ≥ N : |aₙ − L| < ε` with its own symbols glossary, plotted graphs,
and per-formula "Meaning" cards.

## 0.13.6 — 2026-10-13: pick the model where you ask, judge what came back, and fewer pills

- **The Create menu can choose the model.** The tutor bar has always been able to switch it, but a
  learner asking for a script had no way to say *who writes it* without leaving the menu they were in —
  and the script is what the audio and the slides are made from. The row reads the session's own model
  state (`loadModels`/`setModel`/`subscribe`), so the composer's picker and this one are one switch, and
  it offers every model KiroCrew lists beside the course default. It is the composer's own listbox, not
  a `<select>`: the tutor panel is required to carry no select at all.
- **Everything generated can be judged, with a reason.** Each finished card carries Like / Not-for-me
  and a note, stored against the artifact's own id (`data/content/feedback.json`, `POST/GET
  /content/feedback`) so that later an agent can read the whole set and work out what actually taught
  well. Pressing the same button again takes the judgement back, and a cleared row is deleted rather
  than left as an empty husk.
- **Fewer pills, same teaching.** The picker goes from fifteen chips to **six** (seven on a podcast,
  which also gets *Two hosts debate it*) plus None. Nothing was deleted: the styles that left the row
  are either kept for an existing "explain it differently" link or promoted —
  **One idea at a time**, **Flag what matters** and **With an analogy** are now *always-on*, written into
  every brief without being chosen. That also removes a real duplication: the narration brief used to
  spell out signposting and the one analogy in its own words *as well as* offering them as chips, so
  picking one said it twice. Choosing an always-on method now adds nothing and the brief says it once.
  Nothing is pre-selected any more: a chip shown as chosen would claim a choice the learner never made.
- **Rounder corners and real shadows** across buttons, inputs, cards, dialogs and popovers, on a single
  token scale with its own dark-mode values. Focus rings, `:disabled`, forced-colours and print are
  untouched — a shadow is never the only thing marking a control.

## 0.13.5 — 2026-10-13: a narration no longer advertises a picture's Look

- Found by screenshotting the panel rather than by a test: **"Customize narration" announced
  "Look: Pointed figure"** in its own summary. No narration has a look — the Look row is shown only
  for a picture — but the summary read `draft.look`, which is seeded from the *remembered* setting
  whatever the kind is, so a stale picture setting leaked into a narration's description of what it
  was about to ask for. The line is now gated to the kind that can use it.
- The summary is a **pure function** now (`customizeSummary`), with a test of its own. It was built
  inline in the DOM before, which is exactly why nothing caught this: the Customize panel exists only
  in the running app, and a claim that lives only in the DOM is a claim nothing checks.

## 0.13.4 — 2026-10-13: no words drawn into pictures, transcripts that stop where the talking stops

- **Pictures are no longer asked to contain text.** A diffusion model renders letters as confident
  gibberish, which looks like information and is not — the "labelled figure" that came back reading
  *"A biome sliding Atgari"* was the honest output of asking a renderer to spell. Every look now
  forbids text in the picture and adds the words to its negative prompt, the look formerly called
  **Labelled figure** is a **Pointed figure** whose pointer lines end in plain dots, and every word a
  learner reads is real text the app writes itself (the caption, the alt text, the transcript). A
  test refuses any look that *asks* for text, so the rule cannot rot back in.
- **A podcast transcript stops where the talking stops.** The closing note ("one-pass dialogue … per-turn
  times are not measured") was appended as a bare paragraph after the `---` rule, and the transcript
  parser folded anything that was not a new speaker line into the *last* speaker's turn — so the note
  read as if the second host had said it, microphones and all. The parser now treats everything after
  the `---` rule as notes, never as speech, and the dialogue renderer no longer writes the engine's
  workings into the transcript at all (they stay in `podcast.json`, where they belong).
- **The script picker offers what you can still make.** A script that already became an artifact no
  longer appears in the Content studio dropdown; the artifact keeps it, with the job's own heading
  naming the script and the transcript holding its words. A script whose only attempt *failed* stays
  offered, and when everything written has been made the reason says so instead of claiming no script
  exists.
- **Delete is red**, on the Library card and on the confirm button that does the deleting, so the one
  control that throws work away cannot be mistaken for the safe one. The confirm dialog gained a
  `danger` action for this; "Keep it" still takes the initial focus.
- **The default narration voice is Sohee** (this machine's saved setting; German stays Serena).
- The Customize panel now says plainly what every narration brief already carries — signposting, one
  everyday picture for the hardest idea, delivery variety — so nobody picks a chip to get something
  they already have. Defaults were already published and pre-selected (`medium`, `analogy`).

## 0.13.3 — 2026-10-12: the session-folder tree and three tests that had drifted from the code

- **`setup/session-folders.json` was in the wrong shape.** It declared a `Learning/…` tree with one folder per agent, while `register_course.py` and the conductor both expect the `Learning Hub` tree: a team root, `Conductor`, a `Courses` parent, one folder per course *id* and one per course *title*, plus `learning-hub-study-coach`. Those two never agreed, so seven tests failed on the shipped file (`test_conductor_agent`, `test_mcp_conductor` ×3, `test_register_course` ×3) and the sidebar the app planned was not the one its own registration tool maintained. The file now holds the 22 folders both sides require; `session_folders.py check` and `register_course.py check` both report zero errors.
- The end-to-end journey counted **8** courses; the catalog has shipped **9** since `cloud-computing` was registered. The assertion now says 9.
- The journey's request recorder treated a **deliberately aborted** request as a page fault. Walking from Home to Practice while Home's own fetch is still in flight makes Chromium cancel it (`net::ERR_ABORTED`); that is the walk navigating, not the app failing. Real failures — refused connections, TLS, DNS — are still errors.
- One create-card test read the card's `data-state` the instant the POST returned, when the card is appended `queued` and only shows `waiting` once the server's answer is drawn. It now waits for the state it asserts; the whole UI suite went from a flaky single failure to 314 passing.

## 0.13.2 — 2026-10-12: a deck's size and a diagram's shape, chosen where the deck is asked for

- The composer's **Create** menu now offers the two presets the backend already honoured but no view ever sent. Hovering or arrowing onto **Flashcards** or **Quiz** reveals a **How many** row (Quick drill / Standard set / Deep set / Let the tutor decide); pointing at **Diagram** reveals a **Shape** row (Flow, Sequence, Concept map, Mind map, Contrast, Timeline). A row shows only for the kind about to be created, so the menu never carries a choice that kind cannot use.
- Nothing chosen sends nothing: the row's own default is "Let the tutor decide" and the request keeps **exactly** the keys it always sent (`slot, kind, topic, section_id`). That is a test, not a promise — `tests/ui/test_h2_create_ui.py` compares the whole body. A chosen size or shape is remembered (`create.deck_size`, `create.diagram_kind`) and sent only for its kind.
- The rows are one `data-kind` attribute on the dialog and a stylesheet rule, not per-row hidden flags: an earlier attempt toggled them in JavaScript and a late settings answer re-showed a row the learner had already left. The settings answer may land after the menu opens, so the render reads the kind pointed at *now*, never one captured when the load started.

## 0.13.1 — 2026-10-12: the one file that speaks HTTP stops living in the backend

- The ComfyUI worker and its workflow template moved out of `backend/content/workers/` to `learning-protocol/scripts/learning_media_comfy_worker.py` and `learning_media_comfy_workflow.json`. They are the only two files in this app that open a socket, and the backend is **HTTP-free by construction** — `tests/test_chat_gateway.py::Registration` proves it by refusing `urlopen(`, `requests.post`, `http.client` and the host model list anywhere under `backend/`. Keeping a worker that talks to a renderer inside that package was one `import` away from breaking a promise the app makes on purpose.
- The backend still never speaks HTTP: it runs the worker as a **subprocess**, exactly like every other engine here, and reads the last JSON line the worker prints. The workflow template is passed by path and is still the operator's to edit — no checkpoint name is hard-coded in the app.
- Readiness is now proved by **asking the worker** (`--probe`), not by the backend opening `/system_stats` itself. The worker answers `{engine, endpoint, comfyui_version, device}` and the status row is built from that, so the one socket in the app lives in the one file that is allowed to have it. Measured live: "comfyui loader, 0.37.0 answering at http://127.0.0.1:8000 on mps".
- Two stale gateway tests were corrected: `p::m` and `anthropic::claude` are valid **routed pins** (`ROUTED_MODEL_ID` in `backend/gateway_routes.py`), so the "accepted" test now covers a provider-qualified pin and the refusal tests keep their promise that a refused pin writes nothing. That is 6 failures removed for one line of truth.

## 0.13.0 — 2026-10-12: a look for a picture, a size for a deck, a shape for a diagram

- `backend/content/generators.py` is a new read-only table beside the styles, published as `generator_presets`: five **looks** for a teaching picture (clean diagram, everyday photo, labelled figure, side by side, steps in a row), each carrying the prompt fragment it adds, the negative prompt it implies and the square size it wants; three **deck sizes** (quick / standard / deep) and the six **diagram shapes** the tutor's brief already named. Nothing chosen is the brief that existed before, byte for byte.
- The Studio's Customize dialog gains a **Look** row for the picture maker, and stops showing rows a kind cannot use: a picture now offers Look, Focus and Language, while narration and podcast keep Length and Style. A look is remembered in the settings like the other choices and is written into the brief the tutor is asked for.
- The app-made image path obeys it too: an image creation with a look saves a brief whose prompt carries it, whose negative prompt adds the look's cautions and whose size is the look's own (measured live: a labelled figure came back 1328x1328 with the style's wording in `prompt.json`).
- Deck sizes reach the tutor's sentence ("20 questions with model answers and four choices each"), with one honest limit found while testing: a deck with no focus is built from the study guide instead, so a size shapes the brief only when the learner asks for something specific.

## 0.12.1 — 2026-10-12: the finished card draws itself, and the suite says what it needs

- **A real bug the UI suite had been reporting**: `transcriptToggle` called `append(...)` without importing it, so rendering a *finished* card threw. Nobody saw the error — the card records its render signature *before* drawing, so one failed render left it frozen on "Being made" for the rest of the conversation, with no audio player and no transcript. Fixed both halves: the import, and the order (the signature is now recorded only after the card has actually been drawn, so a future failure cannot freeze a card silently). Seven previously-failing UI tests were this one bug.
- The speaker turns in a transcript keep the card's own `lh-mc-turn` class (its `[data-speaker]` colours live in the app stylesheet) alongside the shared `lh-tx-turn` spacing, so a podcast transcript is coloured again and the card contract holds.
- The "comfortable" reading width is now **capped in pixels as well as characters** (`min(76ch, 640px)`): 76ch alone grows past 640 px when the lesson font grows, which is exactly the case a comfortable measure exists to prevent. The strict "full is wider than wide" check moved to the very-wide-pane test, where the cap actually binds; at a 1440 px pane the pane is what binds, so full can only be never-narrower.
- `requirements-dev.txt` states what the suite needs (`pytest`, `playwright`, `aiohttp`): the debate and end-to-end UI suites import aiohttp for their local proxy, and without it they fail at collection as if the test were broken.

## 0.12.0 — 2026-10-12: the image maker draws through the local ComfyUI

- `image.loader = comfyui` is a new way to draw a picture: instead of requiring a diffusers folder and a torch venv, the backend hands a **running local ComfyUI** the workflow in `backend/content/workers/comfy_workflow.json` and fetches the PNG back. `image.endpoint` names the server (local addresses only — the worker refuses anything else), and `image.python` may be any python3 because the worker needs nothing but the standard library.
- Readiness is **proved by asking the server**, not by loading a model: `status()` reports the ComfyUI version and device it answered with ("0.37.0 answering at http://127.0.0.1:8000 on mps"), and says *not configured* or *nothing answered* with the exact fix otherwise.
- The receipt stays honest about the boundary: it records the endpoint, the server's own output file name and the seconds, and keeps `model_id_verified: false`, because the app cannot know which checkpoint a server loaded. The workflow template is the operator's to edit, and its checkpoint names are their own files.
- Live on this machine: the studio's image maker went from *Needs setup* to **ready** with no download — the Qwen-Image 2.1 int8 + Pruna 8-step LoRA already in the ComfyUI library drew a 1024 px textbook diagram in **62 s** through the app (job `cg-c95030ee8d744fa89bc82b4d`, served as `image/png`).
- Two worker defects were found and fixed while wiring it: the filled workflow was posted one level too deep (ComfyUI answered `missing_node_type: '#prompt'`), and a refusal printed only the status code instead of ComfyUI's own reason for rejecting a node.

## 0.11.0 — 2026-10-12: Dia renders both hosts in one pass

- `dia-mlx-local` joins the engines the audio popup offers, labelled **Dia (two hosts)**: a two-host dialogue rendered in **one pass** from the script's own `[S1]`/`[S2]` tags, which is what the turn-taking podcast cannot do. One generation, one performance — the turns overlap instead of being cut together.
- It is a dialogue engine, so it is honest about what it is not: the **podcast** maker is ready with **no voice pair** (`voice_a`/`voice_b` are neither read nor required), the **narration** maker reports *not configured* with "make a podcast with it", and a single-voice render with Dia is refused with the same sentence rather than rendering a substitute.
- What a learner reads carries no tags: the request file holds `[S1]`/`[S2]`, while the caption, the SRT and the transcript carry the words alone (the tags are direction, not speech — verified by re-transcribing a take, which returns the sentences with no tags at all).
- One generation means one audio stream, so **per-turn times are not measured** and the manifest says so (`one_pass_dialogue: true`, `turn_times: "not measured: … run the caption check for word times"`). The caption check added in 0.10.0 supplies word timings from the finished audio when they are wanted.
- English only (the checkpoint's own card and this port's gate), 44.1 kHz native, and it refuses any other language rather than mangling it. It runs offline from `~/Models/tts/dia-1.6b` with the descript audio codec in the local Hugging Face cache.

## 0.10.0 — 2026-10-12: what the audio actually says

- A finished narration or podcast can now be **checked against its script**: `POST /api/courses/<course>/content/jobs/<job>/captions` transcribes the produced audio locally and writes `captions.json` (transcript, per-word times, and a per-scene comparison of expected / matched / missing / extra words) plus `captions.srt`, a **word-timed** subtitle track that groups into short lines and breaks at pauses. Both are served as job outputs, the subtitle track as WebVTT like the existing one.
- The check is offered where it applies: the Library shows **Check captions** on a finished audio item and reports the result ("all 56 words matched across 3 scenes"), and the item then offers **Word-timed subtitles**.
- The comparison uses the job's own cue windows, so a scene that was never spoken reads as missing instead of being averaged away; spelling that sounds the same (neighbour / neighbor, colour / color) is folded on both sides, and a word the recogniser did not hear is named rather than hidden.
- It stays offline and honest about what it needs: `captions.python`, `captions.model_dir` and an optional `captions.aligner_dir` are settings, `status()` is path-only, and a check with no recogniser configured or no audio to read says exactly that. With an aligner configured, the word times come from the aligner (the words we meant) and the report says which of the two produced them.
- The worker reads both shapes a recogniser can return — whisper's per-segment `words` and the forced aligner's flat `{text, start, end}` list — because a silently dropped shape would make an optional pass look like it had run.

## 0.9.1 — 2026-10-12: The Create button asks the remembered way too

- A creation started from the tutor chat's own **Create** button now carries the same remembered choices as one started from the Content studio: the card reads `create.length` and `create.styles` from the published settings and sends them with the request, so the brief the tutor is given has the length and the methods the learner chose instead of falling back to none. Kinds that are not written words (an image, a diagram, a deck) are untouched and send exactly what they always did.
- A retry keeps them: the card's own record now says which styles and length it was asked with, so "Try again" asks the same way it asked the first time rather than silently becoming a plain request.
- Nothing chosen still reads exactly as before — with no saved choice the request is unchanged, and a settings route that cannot answer leaves it unchanged too.

## 0.9.0 — 2026-10-12: Combine the styles, keep them, and stop paying a model load per preset

- Several teaching styles can be chosen at once (up to three, refused beyond that with the reason): the brief reads them in the table's own order, so the same chips always produce the same words however they were clicked, and a style written for two hosts is dropped for a single voice instead of being stored and ignored.
- The choices are **remembered**: length, styles and focus are written back to the app's own settings, so they follow the learner between devices, and an empty choice means the table's defaults (Medium, and one everyday picture before each new term). An empty focus is not a gap — the brief simply asks about the topic of the card, and the panel says so.
- Direction now travels **per scene** for the two engines that read it as words (Qwen3-TTS and VoxCPM2), so a lesson whose scenes use calm, warm and lively directions costs **one worker call and one model load per voice** instead of one per preset. Measured on the app: three presets, 13.1 s of audio in 9.2 s wall (1.4x realtime, a single `engine-01` group) where the same shape used to take three loads. Engines whose delivery is a knob (Kokoro, Chatterbox) are unchanged, because the knob belongs to the call.
- The picker says how many styles may be combined, offers a `None` chip that clears them all, and shows the exact sentence the brief will carry.

## 0.8.1 — 2026-10-12: Qwen3-TTS is the engine this app uses now

- The saved setting is `narration.engine = qwen3-tts-local` with **Serena** as the voice for English and German and **Serena / Ryan** as the two-voice podcast pair, so the app speaks with the engine that takes plain-language direction instead of Kokoro.
- **Nothing was removed**: Kokoro, Chatterbox, Higgs v2 3B and VoxCPM2 stay installed and are one click away in the voice popup, and the OS voice stays the *shipped* fallback so a machine with no model runtime can still narrate. That distinction is now written down beside the default in `docs/CONTENT_GENERATION.md`, because "the fallback" and "what this app uses" are two different things and were previously conflated.
- Changing only the saved setting, rather than the shipped fallback, is deliberate: the app's test suite encodes the OS baseline for the job, ledger and route contracts, and flipping the fallback moved 65 of them. The value a learner actually hears is the saved one, and that is the value that changed.

## 0.8.0 — 2026-10-12: Choose how long and how it should teach, before anything is written

- The Content studio's rows gain a **Customize** button: length (Short / Medium / Long), style, and what to focus on, with the brief it will send shown as the length's own sentence. "Ask the tutor now" sends it; "Keep for later" honestly sends nothing and only remembers the choice, so the button's own summary says what the next brief will say.
- **Length is counts, not vibes**: Short 3-4 narration scenes or 8-10 podcast turns, Medium 5-6 or 12-16, Long 7-8 or 18-20, each with a word budget and the spoken minutes derived from it at 145 words a minute. Each length states what it *cannot* do as well as what it can, and the long one says to split the track with a question rather than make it longer.
- **Fifteen named styles**, each a method rather than a mood: analogy, simpler words, step by step, as a picture, as a story, with questions, as an exam answer (the seven "explain it differently" ids, unchanged), plus natural, one idea at a time, flag what matters, show me then I try, say it back to me, ask before you tell, fix what I've got wrong, and two hosts debate it — the last one offered to podcasts only.
- Every style names the evidence behind its wording (concreteness fading, the worked-example effect, self-explanation, retrieval practice, dual coding, segmenting, signalling, narrative chaining, refutation text, argumentation), so a later edit can be checked against the research rather than against taste.
- **Debunked ideas are refused by test**: no brief may mention learning styles or the meshing hypothesis, the learning pyramid, left/right brain learners, the goldfish attention span, the Mozart effect, or binaural beats. The style is matched to the material, never to a supposed learner type.
- One source of truth, four consumers fixed: `backend/content/styles.py` now defines the variant ids that `variants.py`, `tutor_engine.py` and the MCP tool had each written out separately, and a test compares the Studio's JavaScript list against the table so the two cannot drift. The tutor brief reads the length and style sentences straight from the published table, so the interface never restates the wording.

## 0.7.0 — 2026-10-12: VoxCPM2 is the fifth voice, and it can be told how to sound

- `voxcpm2-mlx-local` joins the engines the popup offers: VoxCPM2 on MLX, `en` and `de`, at its own 48 kHz, labelled *VoxCPM2*. The checkpoint and its loader were already on this machine, unused; it is now a voice the app can serve.
- It is the first engine here that takes **both** a voice and a description: the voice is a cloned reference clip from the same `data/content/voices/<language>-<voice>.wav` catalogue Chatterbox and Higgs use, and the written direction is the same `narration.instruct` sentence Qwen3-TTS reads. A delivery preset therefore reaches it as words, and a line that names no preset keeps the configured direction.
- The port yields one result per generated segment rather than one per call, so the worker joins the segments of a scene in order into the one clip the cues describe, and it reports how many pieces arrived.
- Its readiness probe reads the runtime, the checkpoint and the worker, so a missing checkpoint shows as *Not installed* with the exact path rather than failing inside a render.
- Five engines now narrate: macOS `say` (the OS default), Windows SAPI, and the model engines Kokoro-82M, Chatterbox, Qwen3-TTS, Higgs v2 3B and VoxCPM2. The two OS voices still drop a delivery preset and say so; every model engine applies it, in knobs or in words.
- A podcast is now *ready* as soon as **one** complete voice pair exists, instead of demanding the English pair: a German course can be a two-voice podcast with two German voices and no English pair at all (verified end to end in German, 4 turns, Serena and Ryan on Qwen3-TTS). When a language is missing, the status says which of the two reasons it is — the pair was never set, or the chosen engine cannot narrate that language at all (Kokoro narrates English only, for example).

## 0.6.0 — 2026-10-12: Higgs v2 3B is the fourth voice, cloned from the clips we already have

- `higgs-mlx-local` joins the engines the popup offers: Higgs Audio v2 3B on MLX, `en` and `de`, so the expressive checkpoint that was downloaded and proven here is now a voice the app can serve. Its label is *Higgs v2 3B*.
- A Higgs voice is a reference clip, exactly like Chatterbox: the same `data/content/voices/<language>-<voice>.wav` catalogue (`house-female` for English and German today) drives it, so the two engines share one place to add a voice and the existing clips needed no conversion.
- The engine's one delivery control is `narration.temperature` (the sampler's own knob), so a `calm`/`warm`/`lively` preset changes how it sounds rather than being dropped, and it is the only slider the popup shows for this engine.
- The checkpoint and its audio codec are two separate local directories, and the port resolves an unset codec by downloading it — which this offline host forbids. The worker therefore always receives `--codec` explicitly, the readiness probe checks `audio_tokenizer/config.json` as well as the model, and a missing codec shows as *Not installed* with the exact path instead of failing mid-render.
- The worker caps generation per scene (`max_new_frames`, derived from the text length) and reports the port's own stop reason, so a long line can never truncate without saying so; it also refuses a request whose runtime, checkpoint, codec or reference clip is missing.
- A scene a worker had to stop at its cap, or scale down, is now named in the job's own cues (`truncated`, `clipped`) rather than only in the worker's log — measured while testing this engine, where one sentence at the `calm` preset's temperature ran to the cap and a `lively` one ended cleanly.
- Two-voice podcasts gain a third engine that can carry German and English, and the German path is documented as *not yet listened to* rather than assumed good.

## 0.5.0 — 2026-10-12: Qwen3-TTS joins the voices, with a style direction you can write

- `qwen3-tts-local` becomes the third engine the voice-settings popup offers, so the app serves the voices it already had installed: English and German, its nine named speakers (Vivian, Serena, Ono_Anna, Sohee, Ryan and the rest) read from the checkpoint's own list, and a female voice on both languages without a reference clip.
- The popup gains the control this engine actually reads: a *style direction* — one sentence saying how it should sound, not how fast. It is a text field beside the sliders, shown only for an engine that reads it, and it is saved as `narration.instruct` (empty means the engine's own delivery). The listening line under it is unchanged, so a style can be auditioned before a job is queued.
- The delivery presets now carry that direction too: `calm`, `warm` and `lively` each ship the sentence an engine with `instruct` should be given ("Speak warmly and encouragingly, like a patient teacher…"), and the preset buttons write it into the style field exactly as they write the knob sliders. An engine without the control never receives the key, so the same table still drives Kokoro and Chatterbox unchanged.
- A script scene or podcast turn that names a delivery therefore sounds different on Qwen3-TTS as well: the preset's sentence reaches the worker's `--instruct` (or, for a line that names no preset, the configured direction), and a preset on this engine is no longer recorded as `delivery_ignored`. Only the two OS voices still drop a preset, and they still say so.
- Two-voice podcasts gain a language: Qwen3-TTS narrates English and German with two different speakers, so a course in German can now be a podcast without a reference clip. The turn-taking is unchanged — clips are still rendered per turn and joined.
- A fresh install starts with a useful default direction ("Speak like a patient teacher explaining something you enjoy…") rather than an empty one, and the default remains editable and may be cleared.

## 0.4.0 — 2026-10-12: Pick the voices before generating, and serve a compact seekable take

- Two local model engines narrate: Kokoro-82M (MLX, English) and Chatterbox multilingual v3 (MLX, English and German, driven by a reference clip). `chatterbox-mlx-local` joins the engine table with its own worker, runtime paths and readiness probe, and these two are the only engines the settings GUI offers.
- A voice-settings popup — opened from the narration and podcast rows in the Content studio and from the Tutor settings popover — chooses the engine, the per-language voices, the pause after each line, and the engine's own delivery parameters (speed for both; Chatterbox adds exaggeration, cfg_weight and temperature). Its audition renders one line through the same worker and plays it in place, so a voice is chosen by ear before a job is queued.
- New settings surface: `GET`/`POST /api/content/settings`, validated and written atomically, plus asynchronous previews (`POST /api/content/previews`, poll, then `GET …/audio`) because a cold model load outlives a proxied request.
- Playback: content files are served with byte ranges (one range answered exactly with 206 and Content-Range, an unsatisfiable range 416, a multi-range ignored rather than mis-answered), HEAD is answered with headers and no body, the registered-video route is range-capable and streams from a handle instead of holding the file, and narrated audio is served as a compact AAC file — 36 MB becomes 4.6 MB for six minutes — with the PCM master kept beside it in the job folder.
- Generated content can be deleted from the Library, behind an in-GUI confirmation that defaults to keeping it. Deleting never unlinks: the job folder moves to a timestamped `<course>/.trash-<UTC>/` folder and the ledger gains one `deleted` line (it is append-only), so the bytes stay recoverable and no record can be lost. A job that is still queued or running is refused, and the route is course-scoped so one course cannot delete another's job.
- A transcript now reads as a transcript: the Library renders it as its title plus one section per scene, each with a `Part n of m` kicker and real paragraphs, instead of one wall of text. The same renderer serves the Create card, so a podcast's speaker turns keep their turns.
- A narration scene may carry two optional delivery hints: `pause` (0-3 seconds of silence after that scene) and `delivery` (a named preset, `calm`, `warm` or `lively`, from one table in `backend/content/config.py`). Scenes are grouped by voice and delivery, so one lesson can open warmly, slow down for the hard idea and lift where it lands, instead of talking at one temperature the whole way through; a podcast turn may carry `pause`. An engine that reads no delivery knob ignores the hint and the drop is recorded as `delivery_ignored`. A script without hints is stored and sounds exactly as before.
- The script the tutor is asked to write is a script to be heard: short sentences, signposted scenes, and one everyday picture or analogy before the hardest term. The Create card's request and the tutor's own `save_content_script` description say so, so the hints above actually arrive.
- Popups are centred. The host dashboard's global `* { margin: 0 }` reset takes away the `margin: auto` that centres a dialog in the top layer, which pinned every dialog to the top-left corner; the app now states its own centring, so the delete confirmation and the zoom, quiz and exam dialogs sit where they should. The voice-settings popup's numeric controls are sliders that show their value and the recommended one, and its preset buttons write those sliders rather than storing a preset. Switching engines reconciles the chosen voice against the new engine's catalogue, which is what made an audition fail with "Something went wrong" instead of previewing.
- The speaking rate applies only to the OS voices; the model engines take a speed multiplier instead, and the GUI shows a control only where the engine reads it.

## 0.3.2 — 2026-10-08: Cloud Computing in the app, Windows narration, book-to-skill dropped

- Engine work from 2026-10-04/05 that 0.3.1 did not log: Cloud Computing's sections re-checked against verified free public sources through a real intake (IU originals stay listed as not on this PC), the AI course's method-card overlays, and the method-card counts the engine tests pin (R24).
- Cloud Computing is course 9: its tutor `agents/cloud-computing.json`, its MCP server, its two sidebar folders, its backend catalog title and its Learning Protocol catalog row with 6 units and 19 sections (R2 G1).
- `register_course.py`: `add` registers a built source course in all six carriers from one record and `check` names any carrier that drifts; see docs/ADD_A_COURSE.md (R2 G2).
- Windows narration: a `windows-sapi` narration engine using the built-in System.Speech voices, no download and no ffmpeg; podcast works with two Windows voices; image generation says plainly that it is unsupported on Windows (R2 G4).
- matplotlib is pinned in `requirements.txt` (3.11.1, the engine lock's version) and imported only to draw, so the contract validator runs in full without it; a missing library the validator needs prints one NOT CHECKED line and exits 4 instead of a traceback (R2 G5).
- Engine tests use temporary roots instead of creating entries in the real `learning-protocol/input` and `output` folders (R2 G6).
- Stale text fixed: the learning-protocol skill is HTML-first, the conductor no longer promises a "not built yet" view, `request_video` says it refuses every new clip, and the conductor MCP docstring matches the shipped providers (R2 G7).
- This release: the version on every carrier and a test that pins this entry (R2 G8).
- Opt-in, default off: `prepare_install.py --tutor-knowledge-search` lets tutors search the owner's KiroCrew knowledge library read-only; without it every tutor stays on its own course server; see docs/TUTOR_KNOWLEDGE_SEARCH.md (R2 G9).
- `platform.os` lists windows beside macos and linux (R2 G11).
- The vendored book-to-skill copy is removed: no app agent could run it and nothing used it. It is an optional external tool now, installed by the learner from a reviewed upstream tag (R2 B2S).

## 0.3.1 — 2026-10-04: R22 clean-up: one course removed, exam priorities, host-test skips

- Intercultural Ethics course removed: its course files, guide and index row are gone; the conceptual test sample keeps its Unit 1 text without the course name (R22 F1).
- Guides: one written rule now sets section priorities in 7 courses, 13 wrong level numbers in the German programme are fixed, 16 exam signals are filled from each course's own files, and 8 courses reach QUALITY OK 13/13; 9 guides rebuilt, HTML only (R22 F3).
- Host-package tests: the tests that need KiroCrew's own package skip with "KiroCrew host package not importable" on a plain Python, and `python tests/run_host_tests.py` runs them in KiroCrew's Python (R22 F4).
- Docs: 4 fixes (GUI.md storage keys, the study-pack CLI path, 2 install excludes) and stale files removed: a leftover engine tool file and old `__pycache__` folders (R22 F5a).
- This release: the version on every carrier, a test that pins it with this entry, and the guides index rebuilt from the current guides (R22 F6).

## 0.3.0 — 2026-10-04: R17 practice and exam tools, Windows fixes, one course factory

- Mock exam: a timed paper with the deadline kept on the server, no answers shown before you hand in, an automatic hand-in at 0:00 and a score per unit; misses feed your weak spots and reviews (R17 K12).
- Exam-date planner: set an exam date per course for a day-by-day plan on Home and Progress (new units spread out, the last 2 days review only) with a warning on overloaded days (R17 K13).
- Exam-sheet steps: practise a worked example one written step at a time; a clean pass hides one more step next time, a miss gives one back (R17 K11).
- Typed number answers and mixed practice: a quiz item whose answer is a number gets an answer field checked with a tolerance, and Mixed practice interleaves due and weak items across topics (R17 K10).
- Debate mode: a Mode picker beside the model picker; in Debate the tutor takes a position, answers your argument and ends with a verdict on your reasoning (R17 K9).
- Step-by-step explainer: a new Create kind that plays a section's worked example one step at a time, made on this computer with no maker (R17 K8).
- Learning features checked in Chrome, every state: 12 bugs fixed, among them a pack ignoring the saved Auto setting, an overdue card left out of a review round, quiz misses counted as flashcard lapses and two errors on the first page load (R17 K5).
- Guides: a diagram per unit in 12 courses (65 in all), intake manifests for 7 courses, priorities set by a written rule in 9 courses and restated key points in the two family courses; all 13 guides rebuilt, HTML only (R17 K7).
- One course-building skill: course-factory replaces the study-pack copies, and `aion course quality <slug>` scores a course on 6 gates and 7 checks with a named fix for each miss (R17 K3).
- Windows: file locks, no-follow opens, junction checks, the install snapshot guard, state writes on Python 3.12 and worktree retirement now work on Windows; tests that need symlinks say why they skip (R17 K2).
- Locked toolchain: the engine's tests and builds run in an environment that matches its lock file exactly, matplotlib included, and the build doctor passes (R17 K1).
- Research Studio, not this app, was released as 0.5.0 in the same round; its own change log has the details (R17 K6).
- This release: the version on every carrier, a test that pins it with this entry, a German A1 test that checks the exact intake sources again, and the guides index refreshed (R17 K4).

## 0.2.0 — 2026-10-02: R16 tutor tools and math in the guides (also carries R13-R15)

- Tutor composer: the message box grows to 8 lines, then scrolls; Enter sends, Shift+Enter adds a line, and an input-method composition never sends. The model picker moved into the composer bar. Send becomes Stop while the tutor writes; Stop ends only this conversation's turn through the host's own stop route, and a cut-short reply is marked "Stopped".
- Create in the chat: Image, Diagram, Narration, Podcast (2 voices), Video explainer, Flashcards and Quiz, about the open section. Each becomes a card with its state, kept per conversation; a missing maker says "Not installed on this computer" with its fix, and nothing is started (`POST courses/<id>/content/create`, `GET courses/<id>/content/creations/<slot>`).
- Resource offers: a tutor reply may end with one `lh-offer` block. Tutor settings → Resource suggestions: Off, Ask (default, a chip) or Auto (made once after a note with Cancel). Nothing is made twice across re-renders, reopens or reloads.
- End session: 6-10 flashcards and a 3-5 question quiz from the conversation, recorded mistakes and weak areas, built offline. Ask mode previews them with Remove before Save; Auto saves at once; an optional idle trigger offers a pack once per conversation (`GET|POST tutor/settings`, `POST courses/<id>/practice/pack[/save]`).
- Rendering: the lesson's Key points card typesets its formulas (59 source entries fixed in Statistics and Mathematics: Analysis) and no longer takes the lesson's glossary highlights; plain-text math in the guides is typeset with the Word export's own detector (1,613 formulas); `|r| < 1` spacing; quiz and flashcard pop-ups go through the client filter; the image viewer fits the window.
- Guides rebuilt: Statistics, Mathematics: Analysis, Computer Vision, Python, German (A1-B2, plus levels/B2), Cloud Computing, Intercultural Ethics and the German B2 level contract changed; every coverage gate is at 100%. The DOCX exports were not rebuilt (they need the locked toolchain with matplotlib, on the Mac).
- Since the installed 0.1.0 (R13-R15): the rebuilt student GUI, the course factory (`aion course factory <slug>`), 95 method cards with build-time Python checks, the Comfortable / Wide / Full reading layout and contents index, the tutor chat with host models, math, tables, code, diagrams and history, and session folders created on install.
- Tests: `tests/test_app_version.py` keeps app.json, the study ledger, the MCP servers and this file on one version.

## 0.1.0 — first packaged version

- Course workspaces, saved learning progress and reusable interactive lessons on the bundled Learning Protocol.
