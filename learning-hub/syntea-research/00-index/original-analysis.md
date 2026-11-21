# Syntea Product and Implementation Analysis

Date: 2026-10-31  
Scope: Logged-in Syntea web app, public frontend artifacts, runtime behavior, and the `morluto/rea` installation.  
Mode: Read-only product exploration plus generated chat/quiz state. Reminder settings and destructive controls were not changed.

## Executive summary

Syntea is best understood as a course-grounded learning operating system with a conversational front end. The chat is not the whole product: it is the control plane that selects, opens, and coordinates independent learning microapps.

The core loop is:

1. Authenticate through Auth0.
2. Resolve the student's available courses and active course context.
3. Stream a conversation through an SSE-based conversation service.
4. Let the model call tools declared by independent microapp manifests.
5. Render the requested microapp beside the chat.
6. Route UI events and answers back into the conversation.
7. Persist panel state through restoration points so the student can resume work.

This is a strong product architecture and can be reproduced as a clean-room system. Exact proprietary branding, course content, illustrations, or copied implementation cannot honestly be promised as "100% copy"; full functional parity can be a defined engineering target instead.

## Verified feature inventory

| Surface | What was verified | Important mechanics |
|---|---|---|
| Conversational home | Course greeting, eight launch cards, recent chats, course switcher, labs, settings, reminders | The home cards send prepared messages to create tool-driven threads |
| Trainer Hub | Cycle quiz and course mock exam | Two quiz rounds with six cycle questions; mock exam has 20 questions, difficulty, points, navigation, progress, grading, result analysis, and focused-practice recommendations |
| Study Loop | Five phases: Warm Up, Reading, Deep Dive, Quiz, Summary | Recommended cycle selection, interactive card matching, automatic phase advancement, coursebook handoff, persisted loop identity |
| Learning Progress | Percentage, next step, unit/cycle progress, Understand/Deepen/Test statuses, feedback prompt | Aggregates progress and recommendation data into a focused next-action dashboard |
| Digital Coursebook | PDF-like book reader with zoom and page navigation | Opens in a side panel at the requested unit/cycle and can be reached from Study Loop |
| Radio Syntea | Sixteen podcast episodes, playback, speed, seek, transcript, read-along, download | Podcast and transcript APIs, timed turns, audio player state, optional generated unit summaries |
| Documents | Course and Docs Central folders, file counts, file browser, preview target | Separate document microapp and authenticated content service |
| Study Reminder | WhatsApp reminders and phone action | View-only reminder readback tested; no notification preference was changed |
| Course overview | Five units and grading model | Answers from course context; states that the written exam determines the grade |
| Labs | Beta feature registry | Live Avatar is the currently exposed beta feature |
| Settings | Dark/light/system appearance, font size, privacy, imprint | Local preference handling and mobile adaptation |
| Mobile shell | 390 x 844 viewport | Responsive navigation, two-card carousel with an edge control, persistent chat composer |

## Runtime architecture

### Front end

- Vue-based SPA served by CloudFront/S3.
- Core JavaScript bundle: about 2.41 MB before compression.
- Core CSS: about 1.08 MB before compression.
- Downloaded microapp JavaScript: about 10.98 MB across nine microapps.
- The nine microapps and their assets are preloaded or requested during the initial shell session, before most are opened.
- No public source maps were available from the tested URLs.

### Authentication

- Auth0 SPA PKCE flow against `auth.iu.org`.
- Access tokens are used with the Syntea service APIs.
- Auth0 cache keys and consent/tool state were present in browser storage. Token values were not inspected or retained.

### Conversation transport

- Thread creation and completion use SSE.
- A WebSocket path exists for real-time media/avatar sessions.
- Completion messages can contain text, images, audio, transcripts, function calls, references, chain-of-thought fields, and artifacts.
- Tool calls can carry an RPC procedure to the UI; the resulting `rpc_response` is streamed back into the same conversation.

### Backend domains observed

- Conversation core: threads, completions, contexts, feature briefs, feature flags, modules, nudges, notifications, artifacts, sessions, and beacons.
- Content: coursebook structure and content.
- Teaching: recommendations and learning activity data.
- Progress: course progress and next-step data.
- Trainer: cycle quizzes, mock exams, grading, and attempts.
- Radio: episodes, disclosure audio, transcripts, and generated summaries.
- Personalization: Study Loop activity and WhatsApp registration.
- User feedback service.

These are separate service domains behind one conversational host. They are not one monolith from the browser's perspective.

## Microapp model

Nine manifests exposed 18 model-callable tools:

| Microapp | Tools |
|---|---|
| Trainer Hub | `open_trainer_hub`, `th_start_quiz_round`, `th_get_quiz_state`, `th_get_student_answers`, `th_submit_quiz_feedback`, `th_start_mock_exam` |
| Study Loop | `open_learning_loop`, `start_learning_loop_phase`, `save_deep_dive_self_description` |
| Radio Syntea | `open_radio_syntea`, `create_unit_summaries` |
| File Downloader | `ShowAllAvailableFiles`, `GetOpenFile` |
| Coursebook | `show_coursebook_material` |
| Progress | `fetchProgress` |
| WhatsApp settings | `fetchWhatsAppRegistration` |
| About | `open_about_syntea` |
| Feedback | `open_feedback_form` |

Each manifest declares:

- manifest format and bundle version,
- custom element name,
- default and supported panel sizes,
- optional state persistence,
- tool names, descriptions, JSON parameter schemas, and required fields.

The host-microapp bridge supports:

- `completion`: send a UI result back into the conversation,
- `track-event`: product analytics,
- `close-app`: close the panel,
- `push-state` / `replace-state`: persist restoration state,
- `donate-context`: add trusted UI context to the next model request,
- `open-new-thread`: start a related thread,
- `switch-course`: change course context,
- `rpc`: execute a tool procedure requested by the conversation backend.

This bridge is the most reusable part of the design. It lets a small learning app own its domain UI and state without turning the main chat into a monolith.

## Learning design

### Course-grounded behavior

- The model receives course identity, course structure, current progress, and accumulated thread context.
- Microapps fetch authoritative domain data rather than asking the model to invent it.
- The Trainer requests generated questions, renders them natively, submits answers for grading, and returns structured results to the assistant.
- Study Loop preserves a `loopId`, unit, cycle, phase, and performance summary across phase transitions.

### Adaptive progression

- Progress data chooses the next unit and phase.
- Study Loop recommends a starting cycle from current progress.
- Trainer results surface missed concepts and offer focused practice or continuation.
- Radio supports personalized summaries tied to the course and career goal.

### Interaction pattern

- Every major tool has a visible side-panel counterpart.
- Quick replies make common next actions one click away.
- Assistant messages remain concise while the app handles detailed interaction.
- Helpful/not-helpful feedback is available on generated responses.

## Testing results

### Passed

- Logged-in session loaded successfully with the current course.
- All primary launch surfaces were opened or exercised.
- Cycle quiz was completed end-to-end: six answers, two rounds, grading, result screen, 83% score, and next-step recommendation.
- Mock exam opened with 20 questions, a progress indicator, difficulty, points, Back, and Next controls.
- Study Loop opened, selected a cycle, completed the matching Warm Up, advanced to Reading, and opened the coursebook at the correct section.
- Progress dashboard loaded and restored when its chat was reopened.
- Radio episode playback started, the panel showed 16 episodes, and the timed transcript loaded. Playback was then paused.
- Document library loaded current-course and Docs Central folders.
- Reminder settings were read without mutation.
- Settings and About panels loaded.
- Desktop layout and a 390 x 844 mobile layout rendered without clipping the persistent composer.
- A fresh browser load produced 784 CDP events with no failed requests, HTTP 4xx/5xx responses, uncaught exceptions, or error-log entries.

### Intentionally not exercised

- Microphone/Live Avatar capture: would activate microphone permission and potentially upload audio.
- File upload: would transmit a local file to an external service.
- Sending WhatsApp messages or changing reminder preferences.
- Deleting chats, resetting progress, or changing enrolled courses.
- Completing the 20-question mock exam, because opening it established the flow and the remaining interaction is repetitive.

## Quality observations and risks

1. **Initial payload is heavy.** The shell plus microapps represents more than 14 MB of decoded JavaScript/CSS before vendor chunks, while most microapps may not be opened in a session.
2. **Latency is visible.** Several generated flows showed 10–40 seconds of “loading,” “mapping,” or “analysing” states. The UI does communicate progress, but the interaction is still waiting-heavy.
3. **Trust is not transparent.** The visible UI does not expose which model or provider generated an answer, the model version, or retrieval sources for ordinary tutor responses.
4. **Course-grounded grading can diverge from general knowledge.** The quiz explanation treated a grayscale image as a one-dimensional array based on the course material. The grader was internally consistent with the course but the evaluator should distinguish “course answer” from “scientific consensus.”
5. **Microapp coupling is broad.** Every domain microapp has authenticated API access and can donate context to the model. The architecture needs a strict per-app capability and data-scope policy.
6. **Analytics footprint is substantial.** Usercentrics, Amplitude, Datadog RUM/logs, product tours, and product analytics were present. Consent and data-retention behavior must be explicit in a reimplementation.
7. **Browser storage is sensitive.** Auth0 session material and account-dependent state are stored client-side. CSP, XSS prevention, short token lifetimes, and strict dependency review are essential.
8. **State restoration is conversation-bound.** Reloading the shell returns to the home screen; reopening the relevant thread restores the microapp panel. This is acceptable, but a product team should make the distinction explicit.
9. **Accessibility is strong in semantics, incomplete in interaction coverage.** Most controls expose roles and labels, but microapps use clickable styled `div` elements in places, and some panel controls sit behind a fixed composer during pointer automation.

## Clean-room replication blueprint

### Phase 1: domain foundation

- Course/unit/cycle graph.
- Lesson content, PDF extraction, citations, and asset provenance.
- Student progress and event model.
- Learning objective and assessment model.
- Account, course, tenant, and permission boundaries.

### Phase 2: conversational runtime

- Thread/message store with SSE streaming.
- Model-agnostic tool calling.
- Structured function-call and RPC response protocol.
- Context assembly with explicit source IDs and freshness.
- Cancellation, retry, idempotency, and resumable runs.

### Phase 3: microapp host

- Versioned manifests.
- Custom-element or iframe sandbox.
- Tool schema registry.
- Host events for completion, state persistence, context donation, navigation, and telemetry.
- Per-app permissions, network allowlist, and storage namespace.
- Lazy loading and bundle budgets.

### Phase 4: learning apps

1. Tutor with citations.
2. Coursebook reader.
3. Study Loop.
4. Adaptive quiz and mock exam.
5. Progress dashboard.
6. Podcast/audio learning with synchronized transcript.
7. Document library.
8. Reminders and scheduling.

### Phase 5: quality and safety

- Objective coverage and question quality checks.
- Independent answer-key validation.
- On-topic and hallucination evaluations.
- Progress and recommendation regression tests.
- WCAG keyboard, screen-reader, focus, and zoom tests.
- Consent, retention, export, deletion, and audit trails.

## Recommended Codex skills for our version

1. `course-grounded-tutor`: answer from supplied course evidence with citations and unknowns.
2. `study-loop-coach`: enforce the five-phase state machine and performance handoff.
3. `retrieval-quiz-generator`: generate balanced, cited, independently validated questions.
4. `learning-progress-analyst`: compute next-step recommendations from evidence, not free-form guesses.
5. `learning-microapp-builder`: scaffold manifests, tool schemas, host bridge, restoration state, and tests.

These skills should be built only after we choose the replacement product's own identity, data model, and source material.

## REA installation status

- REA version: `6.8.0`.
- License: MIT.
- Dedicated global prefix: `/Users/luisbrel/.local/share/rea-runtime`.
- Isolated compatible Node: `24.22.2` under mise. The system Node default was not changed.
- Codex registration: `/Users/luisbrel/.codex/config.toml`.
- Bundled skill: `/Users/luisbrel/.agents/skills/reverse-engineer-anything`.
- Skill metadata reports 229 REA tools.
- Direct MCP initialize handshake succeeded for protocol `2025-06-18`.
- REA doctor reports the scoped Codex checks healthy when launched with the
  configured Node 24.22.2 PATH: package `6.8.0`, skill `49`, 229 MCP tools, and
  aligned Codex registration.
- The broader optional-provider environment remains incomplete: Hopper, Ghidra,
  IDA, JADX, and Kuna are not installed. They are not required for static
  JavaScript or browser evidence.
- Optional native providers (Hopper, Ghidra, IDA, JADX, Kuna) are absent and were not installed. Static JavaScript and browser analysis do not require them.
- Codex must be restarted before the REA tools appear in a live Codex chat.
- Configuration backup before installation:
  `/Users/luisbrel/.codex/config.toml.pre-rea-20261031T155000Z`
  SHA-256 `a11d041fd15d5059dec17f4057b1170aa3de85872755b8ab399f40e08b137e50`

REA static analysis successfully inventoried the downloaded frontend, but
semantic parsing of the 1.47 MB Trainer microapp bundle exceeded 60-second,
300-second, and 120-second bounded attempts. Partial evidence IDs were returned,
including
`ev_967184c4ad73277d632e04d0888d3d1c9f9dde98a1566806954359c8b488984b`
and
`ev_9a8a1908f7ecc19486372030e36c3264c688956186c622aacad3ccec9c3dbb47`.
Those records support inventory/static facts only where explicitly cited;
runtime behavior was independently verified through Ego Lite.

## Evidence

- Runtime screenshots: this directory.
- Downloaded JavaScript, CSS, and manifests: `evidence/frontend/` and
  `evidence/manifests/`.
- Core JavaScript SHA-256:
  `d4b950a2f2c0e6666004fdb9f2a4c8ea78b65564987fdd735a16a4780220019e`
- Core CSS SHA-256:
  `8470dd46231e74abe20ef10b99e6e2e198a324194d012ceaaa6952843182bfcf`

## Recommendation

Do not start by attempting a pixel-for-pixel clone. Build a clean-room "learning operating system" with the same functional principles:

- grounded course content,
- conversational orchestration,
- independently versioned teaching apps,
- persistent learning state,
- verifiable progress,
- concise assistant responses with the detailed work in focused panels.

That approach preserves the valuable product idea while avoiding a brittle copy of proprietary content, branding, and minified implementation details.
