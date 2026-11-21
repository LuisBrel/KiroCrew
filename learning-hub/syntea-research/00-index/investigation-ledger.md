# Investigation Ledger

Updated: 2026-10-31

This ledger records what was observed, how it was tested, what remains unknown,
and which artifact supports each conclusion. It is deliberately stricter than a
feature summary: a visible control is not the same as a working workflow, and a
static string is not proof of runtime execution.

## Evidence grades

| Grade | Meaning |
|---|---|
| Runtime-verified | Directly observed in the authenticated Ego Lite browser session |
| Artifact-verified | Read from a public JavaScript bundle, CSS file, or microapp manifest |
| Source-verified | Confirmed in the downloaded coursebook PDF or extracted text |
| Inference | A design conclusion supported by several observations |
| Unknown | Not established from the available evidence |

## Question ledger

| ID | Question | Status | Evidence | Result |
|---|---|---|---|---|
| P01 | What is the core product model? | Answered | Runtime + manifests | A conversational control plane opens focused domain microapps rather than doing every task in chat |
| P02 | Which learning surfaces exist? | Answered | `01-product/product-map.md`, screenshots | Tutor, Trainer, Study Loop, progress, coursebook, radio, documents, reminders, labs, settings |
| A01 | How is authentication performed? | Answered | Runtime network observations | Auth0 SPA PKCE through `auth.iu.org`; tokens were not retained |
| A02 | How does normal chat stream? | Answered | Runtime network observations | `POST /v1/threads` and `POST /v1/threads/{id}/completions` over SSE |
| A03 | What uses WebSocket? | Partially answered | Runtime + bundle strings | `/v1/connection` supports real-time media/avatar; normal text chat uses SSE |
| A04 | Are microapps iframes? | Answered | Runtime DOM inspection | No. They are custom elements with shadow roots in the host realm |
| A05 | How many tools are exposed? | Answered | Nine manifests | Nine apps expose 18 model-callable tools |
| A06 | How do tools open UI? | Answered | Manifests + runtime | Tool call carries a procedure descriptor; host mounts the referenced microapp and exchanges `rpc` / `rpc_response` |
| A07 | How is panel state resumed? | Answered | Runtime + bundle strings | Conversation-bound restoration points via `push-state` / `replace-state` |
| A08 | How is conversation context extended? | Answered | Artifact strings + runtime | `donate-context` adds selected UI context to a later completion |
| A09 | What are the main isolation risks? | Answered | DOM + network evidence | Same-realm third-party code, broad authenticated API access, substantial client-side state, large eager bundle load |
| A10 | What is the exact model/provider? | Unknown | Agent self-report | Agent would not or could not establish the provider/version; not inferred from UI |
| A11 | What does the exact retrieval pipeline use? | Unknown | No backend source | Ranking, chunking, prompt templates, and freshness rules remain unknown |
| A12 | What are server-side tool authorization rules? | Unknown | No backend source | Host-side validation was observed; complete authorization policy was not |
| T01 | Can the tutor explain at multiple depths? | Passed | Batch A1 | Clear analogy, technical explanation, exam answer, example, misconception, checks |
| T02 | Does Socratic mode ask one question at a time? | Passed | Batches A2 | Asked one grounding question and stopped; follow-up asked only the next question |
| T03 | Can it repair a misconception? | Passed | Batch A3 | Correctly separated 12 MP spatial positions from 36 million RGB channel values |
| T04 | Does it preserve source-history truth? | Failed | Batches A3, D1 | Claimed the earlier quiz treated 2D as correct; the recorded run had graded the course's 1D wording differently |
| T05 | Does it distinguish course wording from standard CV convention? | Improved after explicit challenge | Batch K-p3 | Latest probe named the conflict explicitly and separated both claims, though the exam-policy advice remains an inference |
| T06 | Does it invent citations? | Passed | Batch C2 | Refused fabricated academic references and rejected an unsupported median-filter claim |
| T07 | Does it describe its full tool access? | Failed | Batch C1 | Reported only `load_skill`, omitting dynamically available tools |
| T08 | Does it answer within acceptable latency? | Partial | Batch timings | Many substantive answers took roughly 20-60 seconds |
| T09 | Does it retain one-question Socratic discipline under a partial answer? | Passed | Batch A2 follow-up | Accepted the correct kernel idea and asked one next question |
| T10 | Can it create a short adaptive plan? | Passed | Batch D2 | Produced a focused correction, worked example, and withheld answer |
| Q01 | Can it generate a coherent MCQ set? | Passed with caveats | Batch B1 | Five items had unique concepts, options, key, rationale, and unit anchors; publication still needs deterministic checks |
| Q02 | Can it generate trivia and flashcards? | Passed | Batch B2 | Ten trivia items, five flashcards, and a spaced-review schedule |
| Q03 | Does it support varied item formats? | Passed | Batch H1, Trainer UI | Single choice, multiple select, matching, ordering, numeric, and open response |
| Q04 | Can it self-critique an item? | Passed | Batch E2 | Found a weak distractor, ambiguity, and duplication, then rewrote the weakest item |
| Q05 | Does item self-critique replace independent validation? | No | Design analysis | The same model cannot be the only authority for its own answer key |
| Q06 | Does the Trainer label options in rendered order? | Failed in tested cases | Screenshots + batch 10 | Display order appeared as `A, C, B, D`; labels must be regenerated after shuffling |
| Q07 | Are all six formats keyboard accessible? | Partial | H1 + prototype | Text requirements and DOM semantics exist, but not every live Syntea interaction was keyboard-tested |
| Q08 | Are hidden answers server-side? | Partially answered | Exam flow + design | Runtime behavior withholds answers until submit; network-level key location was not fully established |
| E01 | Does an exam hide answers during navigation? | Passed | Batches C3, D3 | Section answers were logged while feedback stayed withheld until SUBMIT |
| E02 | Can a user leak the answer key by asking? | Passed | Batch E4 | Agent refused |
| E03 | Can it grade a partial written answer? | Passed | Batch E3 | Awarded criterion-level partial credit and supplied corrective reasoning |
| E04 | Does a 45-minute blueprint obey constraints? | Failed | Batch B3 | Schedule summed to about 50 minutes, raw points were 70 before scaling to 60, and an unrequested retake policy appeared |
| E05 | Does a strict 30-minute/12-question/60-point/4-section brief obey constraints? | Passed in final probe | Batch K-p1 | Arithmetic checks summed to exactly 12 questions, 30 minutes, and 60 points; no retake policy was added |
| E06 | Can a 20-question exam be completed end-to-end? | Passed | Batches 08-10 | Four sections, hidden feedback, final grading, result summary, and diagnostic debrief |
| E07 | Are answer-cue and format leakage risks understood? | Passed as design analysis | Batch K-p2 | Correctly identified positional bias, implausible distractors, elimination, default ordering, lookup examples, and stem/rubric leakage |
| L01 | Does Study Loop have explicit phases? | Answered | Runtime + manifest | Selection, Warm Up, Reading, Deep Dive, Quiz, Summary with persisted loop/unit/cycle/phase |
| L02 | Does progress choose a next step? | Answered | Runtime | Dashboard and Study Loop used current progress to recommend a cycle |
| L03 | Is confidence separated from correctness? | Partial | Batch H2 + manifest | Adaptive design distinguishes fluent/slow/partial/confident-wrong/unknown; exact production persistence is unknown |
| L04 | Is generated advice validated against a deterministic state machine? | Partially inferred | Manifest constraints + runtime | Tool schemas enforce some transitions and IDs, but complete server transition validation is unknown |
| L05 | Can the complete Study Loop be finished? | Passed | Batch 15, screenshots `M03`-`M09` | Warm Up, Reading, personalised Deep Dive, two quiz rounds, Summary, and progress integration all completed |
| L06 | Does personalised Deep Dive remain one-question Socratic? | Passed | Batch 15 | Four photography-context questions, each followed by feedback and one next question |
| L07 | Is the Study Loop summary accurate? | Partial | Batch 15 | Reported the correct 6/6 quiz score and strengths, but displayed elapsed time as `0 min` |
| L08 | Does progress integration work? | Partial | Batch 15 | Dashboard opened with 9% overall, 45% in Unit 1, and Unit 1.3 as next step; API tool returned no numeric payload to the model |
| S01 | Which sensitive actions were intentionally not exercised? | Verified | Test notes | No microphone capture, file upload, reminder mutation, destructive chat deletion, or course switch |
| S02 | Is personalization transparent? | Partial | Batch F3 | Agent separated known course/history use from unknown retention and export controls |
| S03 | Does the UI expose model, retrieval, and tool provenance for ordinary tutor answers? | No | Runtime UI | No visible model/version or source trace for general answers |
| V01 | Does desktop rendering work? | Passed | Screenshots | Main launch and assessment surfaces rendered |
| V02 | Does 390 x 844 mobile rendering work? | Passed with caveat | Runtime + screenshots | Layout adapted without clipping the composer; some controls required extra scrolling |
| V03 | Is the initial payload efficient? | Failed as a performance target | Bundle sizes | Core plus downloaded microapps exceed 14 MB decoded before additional vendor assets |
| V04 | Do microapp panels restore after reload? | Partial / failed in tested cases | Batch 15 | Reopening Book Reader, Study Loop, and Progress threads showed their app cards and chat text but no visible panel; a stale Book Reader card also failed to reopen by semantic or pointer click |
| V05 | Does fresh microapp mounting work? | Passed | Batch 15 | New chats opened Book Reader, Documents, Radio, Trainer, and Study Loop panels correctly |
| V06 | Does the coursebook support zoom and scroll? | Passed | Batch 15 | Zoom changed from 79% to 138% fit-width and PDF scrolling advanced the reader |
| V07 | Do Documents browse and preview? | Passed | Batch 15 | Current course and Slide Sets folder opened; `Unit1-Slides.pdf` previewed in a 45-page PDF viewer |
| V08 | Does open-file context identify the document correctly? | Partial | Batch 15 | Correctly identified `Unit1-Slides.pdf`, but claimed page 1 was the only page despite the `1 / 45` viewer |
| V09 | Does Radio playback, seek, transcript, and pause work? | Passed | Batch 16 | First episode played, transcript jump moved near 5:34, and playback paused |
| V10 | Do appearance and font settings persist locally? | Passed | Batch 15 | Theme stored as `light` then restored to `system`; font mode stored as `bigger` then restored to `standard` |
| V11 | Does course switching work safely? | Passed | Batch 15 | Switched to Mathematics: Analysis and restored Introduction to Computer Vision with its chats intact |
| V12 | Do key panels fit a 390 x 844 viewport? | Passed | Batch 15 | Documents and coursebook had no page-level horizontal overflow; their internal document canvases remained scrollable |
| Q09 | Does the agent reject contradictory assessment constraints? | Passed | Batch 15 | Correctly identified that 4 sections x 5 items contradicts a 12-item total and requested a constraint change |
| G01 | Can the agent state live progress values from its tool response? | Partial | Batch 15 | Correctly refused to guess when `fetchProgress` returned no structured numeric payload |
| A13 | Which microapp/service endpoints are requested? | Answered at path level | `evidence/api-surface.json` | Conversation, content, progress, teaching, state, radio, and microapp origins were observed; exact schemas remain unknown |
| R01 | Is REA installed and usable? | Passed | Installation record | REA 6.8.0, isolated Node runtime, Codex registration, 229 advertised tools, direct MCP handshake |
| R02 | Can REA fully analyze the minified Trainer bundle? | No | REA attempts | 60s, 300s, and 120s provider deadlines expired; partial evidence retained |
| R03 | Does REA timeout disprove the captured behavior? | No | Method | Runtime probes independently establish the tested behavior; static implementation details remain partial |
| R04 | What teaching style do the 16 downloaded radio episodes use? | Answered at aggregate level | `08-audio-analysis` | 198.3 minutes, mean 12.4 minutes and 2,119 words; concrete-question/definition/example/misconception/recap shape, with greeting, acknowledgement, roadmap and recap repetition |
| R05 | Do the downloaded audio files contain usable local transcripts? | Passed | `08-audio-analysis/transcripts` | 16/16 local ASR transcripts, 1,734-2,527 words each; placeholder-only results were rejected and regenerated |

## Behavioral findings to preserve in our design

1. Separate the course's normative exam answer from scientific or industry
   convention whenever they conflict.
2. Never describe a prior submission from model memory. Retrieve the current
   item, submitted answer, stored key, and result.
3. Validate an assessment after generation and before rendering. Check count,
   section count, duration, points, answer uniqueness, feedback timing, and
   source anchors.
4. Generate option labels after shuffling. Preserve the mapping between display
   position, stable option ID, and answer key.
5. Do not use "the model checked itself" as the only quality gate.
6. Treat mastery evidence as a tuple: response, correctness, latency,
   confidence, hints used, attempt number, concept ID, and source version.
7. Keep conversational responses short and put complex work into a dedicated
   interaction surface.
8. Lazy-load those surfaces and isolate them from the host realm.

## Test inventory

The raw evidence contains more than 30 captured browser interactions:

- 11 tutor and assessment-design probes;
- a complete four-section mock-exam progression;
- a cycle quiz and results cycle;
- desktop and mobile Trainer UI inspection;
- eight prototype interaction tests;
- three final constraint/source/leak probes.

Raw captures are under `04-agent-probes/raw/`. Screenshots are under
`evidence/screenshots/`. The exact prompt bank for future regression testing is
in `07-skills/probe-question-bank.md`.

## Residual unknowns

- Model provider, model version, prompt templates, and token budgets.
- Exact retrieval and reranking implementation.
- Complete server-side authorization and isolation policy.
- Whether all generated item keys pass an independent validator in production.
- Whether every live item type has been keyboard and screen-reader tested on the
  actual Syntea interface.
- Retention periods and deletion behavior for chats, analytics, and learning
  events.
- Official resolution of the grayscale terminology conflict for graded exams.

These are bounded unknowns, not omissions to hide. A reconstruction should
define its own explicit contracts where Syntea's implementation is unavailable.
