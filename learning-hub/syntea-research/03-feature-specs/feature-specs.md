# Feature Specifications

## 1. Conversation shell

Required behavior:

- Course selector and current course header.
- Thread list scoped to the current course.
- Streamed assistant responses.
- Tool-call indicators.
- Rich artifact panel.
- Microapp panel.
- Quick replies.
- Feedback controls.
- Upload and voice entry points with clear permission states.

Our improvement:

- Show source badges on grounded answers.
- Show model and tool identity in an expandable execution trace.
- Keep only the top three next actions visible.
- Use explicit progress labels instead of generic "thinking" messages.

## 2. Trainer Hub

### Cycle quiz

- Default: two rounds of three questions.
- Mix single-choice, multi-select, matching, ordering, numeric, and open response.
- Show question number, round number, score, progress, and question-type label.
- Preserve answer selection across reversible navigation.
- Reveal correctness and rationale only after submission.
- Offer focused practice for missed concepts.

### Mock exam

- Default: 20 questions.
- Show time, point value, difficulty, unit, and progress.
- Keep answer keys server-side until final submission.
- Support partial credit.
- Emit a result summary with per-unit and Bloom-level diagnostics.

## 3. Study Loop (`syntea-study-loop-app`)

State machine:

```text
Selection -> Activation (1. Warm Up) -> Absorption (2. Reading) -> Discussion (3. Deep Dive) -> Practise (4. Quiz) -> Summary (5. Summary)
```

Exact 5-phase runtime specification (source-verified from `syntea-study-loop-app/main-B32VICJV.js`):

1. **Phase 1 — `Activation` (`1. Warm Up`)**:
   - Assistant passes `warmupPairs` (3–5 `{term, concept}` pairs for the selected cycle) to `open_learning_loop` / `start_learning_loop_phase`.
   - Microapp renders **"Card snap — tap to match"** (Theories on left, Core ideas on right, deterministically shuffled via FNV-1a).
   - Purely compulsory priming: no score or mistake count is reported back to the assistant; automatically transitions to `Absorption` upon matching all pairs.
2. **Phase 2 — `Absorption` (`2. Reading`)**:
   - Presents a cycle refresher and quick replies to open the Digital Course Book (`@iu/syntea-book-reader-app` via `/private/v1/book/by_filter_query`) or advance (`"I finished reading, take me to Deep Dive"`).
3. **Phase 3 — `Discussion` (`3. Deep Dive`)**:
   - Offers optional personalization (`save_deep_dive_self_description`, saving only industry/field, hobbies/interests, or learning preference, `<= 200` chars, with strict GDPR exclusion of health, religion, politics, finances, or identifiers) using two contrast examples (`Example A` generic vs. `Example B` personalized).
   - Runs a bounded Socratic dialogue: 1 question at a time, 3–4 sentences maximum, no question numbering, must connect multiple core concepts, with a **hard cap of 8 questions**.
   - Calls `track_deepen_learning_activity` once the comprehension threshold is met.
4. **Phase 4 — `Practise` (`4. Quiz`)**:
   - Launches the 6-question Cycle-based Quiz (`POST /trainerservice/private/v2/cycle-quiz/questions`: 2 easy `ssq`, 2 medium `ssq`, 1 hard `ssq`, 1 easy `oeq`, `total_rounds: 6`) which counts toward Exam Admission (PZ).
5. **Phase 5 — `Summary` (`5. Summary`)**:
   - Calls `start_learning_loop_phase(phase="Summary", performanceSummary={ warmUp, reading, discussion, practise, strengths: [2-3], improvementAreas: [2-3] })`.

## 3b. Exam Admission / Prüfungszulassung (`syntea-exam-admission-app`)

- Endpoint: `GET https://api-syntea.iu.de/progressservice/private/v1/exam-admission/tenants/iu/courses/<COURSE_CODE>`
- Pass rule: Each unit passes once the **average of its cycle quizzes' best scores reaches `80%` (`pass_threshold_percent: 80`)**; unattempted cycles count as `0%` in that unit average.
- Course eligibility: The course becomes eligible for exam registration (`eligible_for_exam: true`) once every unit in the course reaches `>= 80%`.
- Parallel routes: Syntea Cycle-based Quizzes and myCampus online tests are two parallel, non-combining routes to exam admission (PZ).

## 4. Coursebook

- Open at a specific unit/cycle/page.
- PDF/page rendering with text layer where available.
- Zoom, fit width, page count, bookmark.
- Selection-to-tutor action.
- Citation chips that carry page and section IDs into chat.
- Highlight and note storage.

Add explicit restoration validation: after reopening a conversation, verify the
reader panel is actually mounted and visible. A fresh chat successfully rendered
the reader, zoom controls, fit-width mode, and 110-page text layer.

## 5. Progress

Display:

- Overall completion percentage.
- Current unit and next cycle.
- Understand/Deepen/Test status.
- Recent activity.
- Mastery by concept.
- Recommended next action.

Data rule:

- A model must not invent progress.
- Recommendation logic should consume server-verified events and return its reason codes.

## 6. Radio

- Episode list grouped by unit/cycle.
- Duration, play state, speed, seek, download.
- Synchronized transcript.
- Transcript-to-audio navigation.
- Generate personal summary only after explicit user action.
- Store persona/career inputs separately from learning evidence.

## 7. Documents

- Tree navigation by course and Docs Central.
- Preview, download, and "ask about this document".
- Never send file content to the model until the user opens or selects it.
- Preserve source name and page citation in every answer.

Verified viewer: `Unit1-Slides.pdf` reported 45 pages. The open-file question
correctly named the file but incorrectly claimed page 1 was the only page, so
the context payload must include total pages, current page, and a rule against
generalising from one rendered page.

## 8. Reminders

- Explicit opt-in/opt-out.
- Show destination phone number in a protected field.
- Confirm every external change.
- Provide audit history for reminder creation, updates, and delivery failures.
- Keep read-only inspection separate from mutation; opening or reading the
  panel must not change notification preferences.

## 9. Labs

- Feature-flagged experiments.
- Per-feature disclosure and consent.
- Live avatar disabled by default.
- No use of microphone or camera before explicit activation.

## 10. Assessment artifacts

All item types need:

- stable item ID,
- version,
- course/unit/cycle anchor,
- learning objective,
- Bloom level,
- difficulty,
- answer key,
- rationale,
- source page,
- validation status,
- accessibility metadata.

Supported renderers:

| Type | Input | Auto-grade | Accessibility baseline |
|---|---|---|---|
| Single choice | Radio group | Yes | Native radio semantics |
| Multiple select | Checkboxes | Yes, partial credit | Explicit "select all" copy |
| Matching | One-to-one selects or keyboard pairing | Yes | No drag-only path |
| Ordering | Up/down controls plus optional drag | Yes | Reorder action announced |
| Numeric | Number input | Yes, tolerance | Unit and format hint |
| Open response | Textarea | Rubric/AI plus review | Word count, draft recovery |

Contradictory constraints must be surfaced. A final probe combining “12 total
questions,” “4 sections,” and “5 questions per section” was correctly rejected
as impossible.

Accessibility evidence is in `../evidence/accessibility-audit.json`. Give every
icon-only control an accessible name and a 44 x 44 px target where practical.
The observed radio play controls were 32 x 32 px, the download control was
34 x 26 px, and ten visible radio images lacked alternative text.

