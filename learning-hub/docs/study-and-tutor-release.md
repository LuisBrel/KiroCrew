# Study and Tutor implementation and verification

## Ownership

GPT‑6.2 Sol with high reasoning implements the Tutor correctness changes. GPT‑6.2 Astra with extra-high reasoning owns integration, verification and the release decision. GPT Web High and Gemini Web Deep Research review teaching materials separately. The live native runs use the model registered on the gateway and retain its identity in each case receipt.

## Verified on 29 November 2026

| Check | Observed result |
|---|---|
| Copied work | The Tutor now records the use of a worked solution without assigning an ability to the learner. Across the same 13 course questions, correct descriptions rose from 0 to 13. All four new phrasings also passed. |
| Independent practice | On the repeated questions, 12 of 13 replies provided a solvable unaided check, up from 7. Three of four new phrasings passed on each build. One Cloud task left the relationship between server failures ambiguous. One Statistics task supplied part of the method. |
| Native tutoring | GPT-6.2 Sol High implemented the corrections. The signed tutor under test used Claude Opus 5.5. The same ten scenarios per course produced 100 full passes and 30 partial passes on `4060b96d`, compared with 79 full and 51 partial on `b30208ec`. All 130 answers returned on both builds. The final phone changes preserved all 130 assessed answers, their message IDs and their completion IDs across 117 sessions. |
| Source slides | All 18 mapped decks matched their registered files on the signed gateway. The first, last and unit-linked pages produced 64 verified renders. |
| iPhone 17e | On Apple’s iPhone 17e Simulator, Safari on iOS 27.2 opened Study and Tutor for all 13 courses. In portrait, tapping the composer kept the draft and Send visible before and during typing. In landscape, Done restored the draft, the transcript and the full Send control without a swipe. The system keyboard covered the web area while open. Native Study → Tutor → Study navigation succeeded in the existing session. Physical handset behavior remains unverified. |

The 30 partial replies include overgeneralized programming and language rules, missing assumptions and exercises whose hints disclose part of the answer. Mathematics, Statistics and language lookups, ordinary coaching and scored practice were also tested separately from the independent-practice change. Intermittent course-loading errors occurred during external simulator deep-link tests. The serial reload run passed all 26 routes.

## Local Tutor and teaching checks on 30 November

The Tutor can discover the local inference server’s model catalog when local tutoring is enabled. The installed test gateway listed Inkling, Occamy, Tiel-Coder, Solstice and GLM-OCR. The picker identifies GLM-OCR as a document reader. An iPhone 17e simulator reached the same catalog through the gateway and switched the active conversation to Inkling.

In signed tests, both Inkling and Occamy read an attached equation and solved it. With a text-only model, the Tutor presented the OCR transcription for the learner to review before sending. The German word-order retest on `0d2ff554` returned a visible explanation after the local reasoning budget fix. Creating a quiz with Inkling and creating flashcards with Occamy produced five questions and ten cards respectively.

The Tutor previews pasted math while preserving the editable draft. For a worked absolute-value inequality, learners can move a test point and inspect the interval endpoints. For a reciprocal sequence, learners can vary the tolerance and find the first term strictly inside the band. The app can supply these two visuals for a completed worked reply when the model omits the chart. Hints and independent practice keep the requested level of help.

Five two-turn comparisons in ChatGPT University and four two-turn comparisons in Gemini informed the teaching checks. The cases cover interpreting notation before calculating, checking strict inequalities and endpoints, preserving unmatched rows in SQL, choosing the denominator of a conditional probability and explaining German verb placement. The original Claude results above remain associated with the revision that generated them.

On `4eb61008`, each local model completed the same 13 fresh course questions through the signed Tutor. Inkling met all three criteria on ten questions and Occamy on nine. Both gave away part of the Spanish independent exercise. Revisions after that run distinguish a requested practice date from course scheduling defaults and ask for a production exercise with the target forms left blank. The later four worked-math replies on `e67a8bb1` all completed and displayed a usable chart in desktop Chrome and mobile WebKit. One reciprocal-sequence analogy used repeated halving, which prompted a check against the actual first three terms.

The general German lessons now teach present-tense modals, comparisons, adjective endings, zu-infinitives, weak nouns, indirect questions, pronominal adverbs, unreal past events, clause openings and modal particles in context. The full course and four standalone level editions share the examples. Four everyday mediation tasks and four alternate capstones ask learners to relay source information and preserve who decided what. The specialist course places its 33 speaking tasks and corresponding criteria in the individual lessons. Reading a criterion earns no progress credit.

## Deliverables

| Area | Implementation | What to check before promotion |
|---|---|---|
| University slides | Open the mapped decks at the beginning of their unit, with page previews and downloads. | Resolve the course and unit before fetching. Check every mapped file, PDF range responses and the absence of an empty player in units without a deck. |
| Lesson and chat navigation | Keyboard Find searches the current lesson or conversation. The optional icon follows bug reporting and expand. Reading-width controls sit beside appearance. The header contains Listen, Study guide and Guide panel. Section and unit completion have separate treatments near the lesson input. | Exercise shortcut, match navigation, dismissal, focus return and global course search separately. Test toolbar overflow on phone and desktop. |
| Mobile gateway | Study prioritizes lesson width. Tutor leaves room for the transcript while preserving the composer and its draft. | Open Study and Tutor in every course on signed mobile WebKit. Check portrait, landscape, short keyboard viewport, menus and scrolling. Record physical-device evidence separately. |
| Teaching and sources | Course-specific summaries, examples, cautions and definitions explain terms before relying on them. How-to instructions emphasize the action. Use the scoped section when checking a tutor explanation. | Exercise beginner, quick lookup, misconception, practice and changed-context cases. Verify original course sources locally, including restricted overlays. |
| General German and specialist C1 | Preserve the original lesson IDs and chat folders. Provide a general A1–C1 route and direct lesson links to the specialist course. Include grammar, vocabulary in context, new production tasks and source-faithful models. | Check all prior IDs, new links and all 22 new C1 model answers. Verify preservation of attribution, uncertainty and chronology. Keep official exam format separate from practice scoring. |
| German listening | Embed ten original recordings and thirty questions in matching lessons. Record the conditions of an explicitly saved answer set per course and section. Make the offline pack playable without a network. | Exercise all twelve general and specialist placements. Verify audio Range responses, playback, previous-player cleanup, offline extraction and immutable save retries. Transcript use, browser-reported playback, writing and demonstrated speech need distinct evidence. |
| Adaptive Tutor | Auto selects a teaching approach using the current goal and scoped evidence. Manual modes survive resume. Recommendations include a reason and a feasible activity. | Test flashcards, exam questions, worksheets, voice invitations, in-chat alternatives, declined handoffs, unavailable tools and fresh-chat exclusion. Inspect actual tool receipts and resulting records. |
| Learning evidence | Track assisted and unaided performance, transfer and elapsed-time retrieval. Keep generated exercises, copied work, checkpoints and saved activities distinct from graded learner submissions. | Verify course, section, session and support condition. Check scheduled intervals against the canonical engine. Verify the later control after real elapsed time. |
| German and Spanish standalone guides | Rebuild exports from the validated source edition. | Check technical validation, extracted local navigation, small screens, answer reveals and audio in German exports. Compare managed targets with the installed source hashes before writing. |
| Live release | Use isolated synthetic learners and the actual installed Tutor for ten scenarios in every course. | Review all raw answers against their hashes. Separate provider failures, instructional defects and punctuation-counter false positives. Check the registered model and its reported remaining context. Preserve the daily learner's history and model preferences on installation. |

## Verification record

The original live sweep on commit `510da86` returned 130 answers across 13 courses. Review found 71 passes, 31 partial passes and 28 failures. The corrections cover evidence scoping, assistance labels, false generalizations in teaching, source retrieval, Auto routing and honoring declined activities. A second 130-case sweep on `c229b80` returned 94 passes and 36 partial passes on semantic review. Remaining issues included missing review intervals, unqualified rules and source drift in generated practice. Later corrections must be checked against the impacted courses, same registered criteria and updated publications. A provider answer and a software test supply different evidence.

The first mobile correction increased the Tutor transcript from 253 to 480 CSS pixels in the 390 × 844 fixture. All 26 signed Study and Tutor course entries opened in mobile WebKit. Twelve signed listening placements and their byte ranges passed at the next edition. The private mobile route requires the learner's normal gateway authentication. A physical iPhone 17e remains a separate verification condition.

The owner selected local-only delivery for the separate consultant collector. Its verified local commit is `55df86b`. The Learning Hub release uses its own remote.

### Results of the third run and targeted repairs

The third independent run on `8a7c41e1` returned all 130 native replies. Semantic review recorded 106 full passes, 23 partial passes and one failure. The provider reported a minimum of 960,804 remaining context tokens. General German, Mathematics, Statistics and Computer Vision passed all ten cases each. In the specialist German failure, a formal rewrite reassigned a colleague’s promise to the learner.

The next revision aligned each language tutor’s onboarding with its own curriculum, corrected a B2 modal explanation and clarified the Python, AI, SQL and OOP learning sources. The focused run on `03e2c71a` produced 30 full passes and ten partial passes across 40 actual replies. The specialist German retest preserved speaker, audience and deadline. SQL, Spanish and Cloud passed all five retests each. Some generated explanations still generalize from an example to a false rule about Python bindings, give an imprecise MDP formula, expand MRO incorrectly or overstate a German rule. The reviewed source and the generated answer have separate verification records.

The signed Course Tutor send path uses the active course, lesson and learner message to select a short, authored source note when the learner asks about a covered concept. Tutor displays the exact text with its source beside the conversation turn. The native prompt receives the same text and checks for common factual errors. Assessment, resource requests and requests for independent practice or withheld hints skip these notes. The source note stays attached to the learner’s message on reload.

The two independent one-day retrieval controls are enrolled on isolated synthetic gateways. All 13 courses in each cohort showed zero premature delayed credit. Their last cases become eligible on 30 November 2026 at 17:51 UTC and 18:22 UTC, respectively. Verify actual later attempts and the daily learner snapshot before production promotion.
