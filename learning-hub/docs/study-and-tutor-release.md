# Study and Tutor implementation and verification

## Ownership

GPT‑6.2 Sol with high reasoning implements the Tutor correctness changes. GPT‑6.2 Astra with extra-high reasoning owns integration, verification and the release decision. GPT Web High and Gemini Web Deep Research review teaching materials separately. The live native runs use the model registered on the gateway and retain its identity in each case receipt.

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
