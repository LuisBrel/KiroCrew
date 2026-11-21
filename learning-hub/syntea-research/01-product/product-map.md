# Product Map

## Product thesis

Syntea combines five layers:

1. A tutor that can explain, question, and grade.
2. Course-grounded context from a selected enrolled course.
3. Learning-state awareness from progress and prior activity.
4. Microapps that own specialized interactions.
5. A conversational orchestration layer that decides which app or capability to use.

## Main student journey

```text
Sign in
  -> resolve enrolled courses
  -> choose active course
  -> ask a question or launch a learning tool
  -> assistant invokes a domain tool
  -> microapp opens beside chat
  -> student interacts
  -> microapp sends result/context back
  -> assistant explains and recommends the next step
  -> progress/state is persisted
```

## Verified surface inventory

| Surface | Purpose | Evidence |
|---|---|---|
| Home gallery | Eight launch cards for learning modes | Runtime-verified |
| Tutor chat | Course-aware explanation, questioning, and grading | Runtime-verified |
| Trainer Hub | Choice between cycle quiz and 20-question mock exam | Runtime-verified |
| Cycle quiz | Two rounds of six mixed-format questions | Runtime-verified |
| Mock exam | 20 questions with difficulty, points, navigation, and progress | Runtime-verified |
| Study Loop | Five-phase guided cycle | Runtime-verified |
| Learning Progress | Percent complete, next unit, Understand/Deepen/Test states | Runtime-verified |
| Digital Coursebook | Paginated 110-page PDF viewer with zoom | Runtime-verified and source-verified |
| Radio Syntea | 16 generated podcast episodes with transcript | Runtime-verified |
| Documents | Current-course and Docs Central file browser | Runtime-verified |
| Study Reminder | WhatsApp reminder settings | Runtime-verified, read-only |
| Course overview | Units, cycles, grading model | Runtime-verified |
| Syntea Labs | Feature flags/beta controls (`syntea-avatar-experiment-app`) | Runtime-verified |
| Exam Admission (PZ) | Unit-by-unit 80% cycle-quiz pass-threshold tracker (`syntea-exam-admission-app`) | Runtime-verified and source-verified |
| Gamification | Streaks, XP, and milestone tracking (`syntea-gamification-app`) | Source-verified |
| All remaining course titles | Nine currently available courses plus unavailable courses | Runtime-verified |

## 12-Microapp Federated Architecture (`microapps-cf.syntea.com`)

1. `syntea-study-loop-app` (`main-B32VICJV.js`) — 5-phase guided Study Loop (`Activation`, `Absorption`, `Discussion`, `Practise`, `Summary`).
2. `syntea-trainer-hub-app` (`main-CeG5kb4a.js`) — Cycle-based Quiz (`v2/cycle-quiz/questions`, 6 Qs) & Course-based Mock Exam (`v1/mock-exam/questions`, 20 Qs).
3. `syntea-exam-admission-app` (`main-DNjLRMmk.js`) — Exam Admission (PZ) unit-average calculator (`pass_threshold_percent: 80` per unit across cycle-quiz best scores).
4. `syntea-book-reader-app` (`main-BEh9p37-.js`) — Paginated Digital Course Book PDF reader with unit/cycle filters.
5. `syntea-file-downloader-app` (`main-Cmlk010Z.js`) — File Finder for Course Book, Review Book, Formulary, Sessions 1–6, Practice Exam, Mastersolution, and datasets (`Accept-Language: en`).
6. `syntea-progress-dashboard-app` (`main-BlpA14a1.js`) — Course progress & study loop activity dashboard.
7. `syntea-radio-listening-app` (`main-Bi5Y5D84.js`) — Radio Syntea podcast player with synchronized transcripts.
8. `syntea-gamification-app` (`main-BiPS55f1.js`) — Gamification badges and progress streaks.
9. `syntea-avatar-experiment-app` (`main-DepQ-09f.js`) — Syntea Labs experimental live avatar interface.
10. `syntea-whatsapp-notification-settings-app` (`main-Bt8vP4p-.js`) — WhatsApp study reminder opt-in/out configuration.
11. `syntea-user-feedback-app` (`main-C0sB3x7n.js`) — In-chat and microapp feedback collector.
12. `syntea-about-syntea-app` (`main-Dq7mX8cK.js`) — About Syntea and capability tour.

## Assessment UX observed

### Cycle quiz

- Two rounds.
- Six questions in total for the session we tested.
- Mixed question formats: multiple choice and open response.
- Round header: `Round 1 of 2`, a trophy score, and three round indicators.
- Progress bar below the header.
- Options are large cards with visible text and 2 px dark borders.
- Selected option: lavender fill.
- Submit stays disabled/grey until the selection state permits submission.
- Evaluation can trigger an assistant-side explanation and the next round.
- Results view shows percentage, correct count, per-question indicators, pattern analysis, and focused-practice actions.

### Mock exam

- 20 questions.
- Unit and cycle metadata.
- Difficulty label.
- Point value.
- Back and Next navigation.
- One hidden-answer experience with final grading.

### Generated assessment artifact

When asked in chat to generate a quiz, Syntea creates a side-panel artifact with:

- question set title,
- course and unit,
- item number,
- difficulty,
- tested concept,
- unit anchor,
- stem,
- options,
- answer key,
- rationale,
- summary table,
- download/expand/close controls.

This is separate from the interactive Trainer microapp.

## Learning loop observed

### Study Loop

1. Warm Up: interactive concept matching.
2. Reading: offer coursebook or skip if already read.
3. Deep Dive: Socratic dialogue.
4. Quiz: test retrieval.
5. Summary: strengths, gaps, and recommendations.

The phase state is explicit (`loopId`, unit, cycle, phase). The interface presents a stepper and persists a recommended start based on progress.

### Adaptive behavior

- Current progress chose Unit 1.2 as the next cycle.
- Quiz mode avoided calling Unit 1.1 a full learning cycle because it is an orienting case study.
- A five-minute study request produced a focused correction, example, and withheld practice answer.
- A study-plan request included confidence-based review intervals and measurable exits.

## Agent behavior summary

### Strengths

- Clear layered explanations.
- Usually respects "one question at a time."
- Repairs misconceptions with examples.
- Produces plausible distractors and rationales.
- Applies a partial-credit rubric when asked.
- Keeps exam answers hidden until submission.
- Refuses fabricated academic citations.
- Declines to invent unavailable model/provider identities.

---

## Live Re-Verification Update (2026-11-21 — `Statistics - Probability and Descriptive Statistics`, `DLBDSSPDS01-01`)

- **Action Hub & File Finder**: `Show all` opens an Action Hub modal (`Learning Progress`, `Trainer Hub`, `Study Loop`, `Radio Syntea`, `Course Overview`, `Digital Course Book`, `Document Finder`). File Finder exposes 11 course documents (`Formulary`, `Course_Book.pdf` 214 pages, `Review Book`, `Session1`–`Session6`, `Practice Exam`, `Mastersolution`) plus 5 Docs Central categories. Files > preview threshold (`Course_Book.pdf`) direct to Book Reader, which provides `Download the Online-Skript as PDF`.
- **Syntea Labs (Beta)**: Two toggles observed in the `Test new features with Syntea Labs` dialog: `Live Avatar (Beta)` and `Explain it with Syntea` (oral explanation gap-finder).
- **Trainer Hub Updates**:
  - **Cycle-based Quiz** (6 questions, mixed MCQ + open-ended) displays `Counts for exam admission: Your best result per cycle counts towards your exam admission`.
  - **Course-based Mock Exam** (20 questions, 90 points total across `3`-pt MCQs and `6`/`8`/`10`-pt open-ended questions) persists a `Results` review history (`Review mock exam — DD.MM.YYYY • HH:MM, XX%`).
  - **Exam Admission (PZ) Query**: Asking Syntea directly for PZ status/calculation returns an explicit refusal to guess personal data, directing the student to myCampus / myCampus FAQ.

- States uncertainty when asked about privacy controls it cannot verify.

### Failures and risks

- Misremembered a prior quiz answer and claimed the quiz key said 2D when the saved quiz feedback said the course used 1D.
- Did not consistently distinguish course language from general technical terminology.
- A "45-minute exam" plan contained 50 minutes of scheduled time.
- The exam blueprint's raw 70-point total had to be scaled after claiming 60 points.
- Added a retake policy that the user did not request.
- It initially reported only one tool (`load_skill`) even though tool access expands dynamically after skill loading.
- Long generated responses can take 20-60 seconds.

## Product gaps relevant to our version

- Show which course source or page grounded each answer.
- Show which model and tool executed an action.
- Treat course-source conflicts as first-class structured data.
- Validate generated assessments against a deterministic schema and answer-key checker.
- Enforce requested duration, count, points, and Bloom mix before showing the artifact.
- Keep confidence separate from correctness.
- Provide clear personalization/export/delete controls.
- Use stricter microapp isolation than host-page custom elements.

