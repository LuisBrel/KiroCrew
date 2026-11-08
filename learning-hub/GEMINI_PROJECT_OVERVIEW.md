# Learning Hub — Project Context & Architecture Guide (For Web Gemini & Agents)

> This document provides an executive map of the Learning Hub codebase to accelerate architectural analysis, code audits, UI refinements, or feature development.

---

## 1. Executive Summary

**Learning Hub** is an offline-first, local-first learning companion built for the **KiroCrew** ecosystem.
It connects 9 specialized academic & technical course tutors with:
- **Guided Study Loops**: Multi-phase journeys (Warm Up → Reading → Deep Dive → Quiz → Summary) with server-recorded evidence.
- **Dynamic Assessment Engine**: 6 assessment formats (single choice, multi-select, matching, ordering, numeric, and rubric-graded open response).
- **Degree Progress & Pace Tracker**: Transcript audits, credit accounting, velocity projections, and German A1–B2 CEFR pacing.
- **Content Studio (Media Generation)**: Local text-to-speech (Qwen3-TTS / Kokoro), 2-voice podcast creation, silent/narrated decks, and local image workflows.
- **Zero-Build ES Module GUI**: Modular, vanilla JavaScript (`.mjs`) interface with responsive layouts, accessible focus mode, and zero NPM build overhead.

---

## 2. Directory Map

| Path | Purpose |
| :--- | :--- |
| `backend/` | Python 3 backend services, exam engines, study loops, tutor engines, media generators, and gateway routes. |
| `ui/` | Zero-build ES module interface (`ui/index.mjs` adapter, `ui/app/*.mjs`, `ui/app/*.css`). |
| `agents/` | JSON tutor agent declarations for each course (tools, personas, permissions). |
| `skills/` | KiroCrew skills: `course-tutor`, `learning-protocol`, `study-pack`, `course-factory`. |
| `mcp/` | Model Context Protocol servers (`conductor.py`, `course.py`) exposing restricted tool contracts. |
| `setup/` | Default configurations, degree template schemas, handbook catalogs, and session folder templates. |
| `tests/` | Comprehensive pytest suite for backend services, route wiring, exam models, and UI harnesses. |
| `docs/` | In-depth engineering specifications (GUI, content generation, speech/image models, install boundary). |
| `learning-protocol/` | Bundled curriculum engine containing course builder scripts, schemas, and test fixtures. |

---

## 3. Key Components & Architecture

### A. Backend Services (`backend/`)
- `gateway_routes.py`: HTTP / socket routing integrating Learning Hub into the KiroCrew host.
- `study_loop.py` & `study_routes.py`: Manages guided learning phases, session persistence, and progress states.
- `tutor_engine.py`: Analyzes learner performance across quizzes and sessions, ranking weak spots to propose practice.
- `exam.py`: Standardized 6-format assessment parser, blueprint generator, and strict grading mechanics.
- `degree_progress.py`: Degree audits, prerequisite graphs, and pace forecasts.
- `content/`: Audio/visual creation pipelines (`narration.py`, `podcast.py`, `slides.py`, `motion.py`, `image.py`).

### B. User Interface (`ui/`)
- `ui/index.mjs`: Bridge mounting the application inside KiroCrew.
- `ui/app/main.mjs`: Central state and lifecycle controller.
- `ui/app/chat.mjs` & `composer.mjs`: Tutor conversation interface and study loop drawer.
- `ui/app/quiz.mjs` & `exam.mjs`: Interactive test and examination runners supporting partial credit.
- `ui/app/content-studio.mjs`: Multi-modal media creator and review station.
- `ui/app/lh.css`: Styling system adhering to strict readability, accessibility, and focus contracts.

### C. Agents & MCP Contracts (`agents/`, `mcp/`)
- `learning-hub-conductor`: Main system agent with session and folder management tools.
- `learning-hub-study-coach`: Dedicated diagnostic agent that targets learner weak spots.
- **9 Course Tutors**:
  1. `math-analysis` (Mathematics: Analysis)
  2. `computer-vision` (Computer Vision)
  3. `statistics` (Statistics)
  4. `artificial-intelligence` (Artificial Intelligence)
  5. `german` (German A1–B2)
  6. `python` (Python: Zero to ML/AI)
  7. `cloud-computing` (Cloud Computing)
  8. `interdisciplinary` (Broad Interdisciplinary Knowledge)
  9. `communication-business` (Communication & Business Practice)
- Tutors run with sandboxed tool permissions—they can only access their designated course runtime and cannot read general files or execute arbitrary shell commands.

---

## 4. Coding Conventions & Guardrails

1. **Zero-Build Vanilla ES Modules**: Do NOT introduce Node.js bundlers (Webpack, Vite) into `ui/`. All frontend code runs as native browser ES modules.
2. **Offline-First & Local Integrity**: All media models, tutors, and engines rely on local/deterministic execution or explicit fallback configs.
3. **Immutability of Curriculum Protocol**: Course state stores are immutable snapshots. Backend updates write to `data/` or learner journals without modifying base schemas.
4. **Testing**: All new routes or logic must be verified with `pytest tests/`.

---

## 5. Typical Tasks for Web Gemini

- **Feature Extensions**: Enhancing the Guided Study Loop phases or adding quiz formats.
- **UI Improvements**: Polishing responsive mobile layouts or enhancing keyboard shortcuts in `ui/app/`.
- **Backend Optimization**: Streamlining tutor engine ranking algorithms or assessment rubrics.
- **Documentation**: Keeping API specifications and course contracts in sync.
