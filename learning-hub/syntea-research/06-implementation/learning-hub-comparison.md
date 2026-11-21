# Learning Hub comparison with verified Syntea behaviour

Status date: 2026-10-31

This table compares the requested learning surfaces with the local Learning Hub source and tests.
It does not claim that the changed bundle is installed or accepted in a live KiroCrew runtime.

| Capability | Verified Syntea behaviour | Learning Hub implementation | Evidence / remaining boundary |
|---|---|---|---|
| Guided Study Loop | Selection, Warm Up, Reading, Deep Dive, Quiz and Summary; persisted loop state | Five server-enforced phases after scope selection; reload restores phase, warm-up, dialogue turns, linked quiz and derived summary | `backend/study_loop.py`, `views/journey.mjs`, `tests/test_study_loop.py`; live installed runtime not exercised |
| Reading artifact | Coursebook opens beside the guided work | Resizable/full-screen guide dock opens beside Reading; journey layout now receives the dock in its own desktop column | Reading screenshot; guide controls, section synchronization and reload state are source/test verified |
| Question formats | Single choice, multiple select, matching, ordering, numeric and open response | All six validated and rendered; server grading for all six; multiple-select now penalises distractors so selecting every option cannot earn full credit | `backend/assessment.py`, `quiz.mjs`, assessment tests |
| Partial credit | Format-specific partial-credit states | Proportional multiple select with distractor penalty, per-pair matching, adjacent-pair ordering and weighted open-response rubrics | Unit tests plus browser preview |
| Open response | Rubric feedback and written-answer review | Deterministic rubric evidence gives immediate criterion feedback; “Review with tutor” hands the answer and rubric to the course-grounded tutor | Server tests and assessment preview; tutor response quality depends on the configured model |
| Quiz presentation | Hierarchy, type label, progress, score, key and analysable result | Type-labelled modal, progress count, shuffled single choice, native controls, criterion/score cards, keyed-answer reveal and end-of-round pattern summary | Six-format screenshots and UI tests |
| Retention engine | Adaptive practice and progress; exact backend remains unknown | Existing SM-2 review ledger remains authoritative; every server grade files one review and the Study Loop links its review event IDs | Stronger independently observable contract than Syntea’s unknown backend; durable mastery is not claimed from one loop |
| Exam preparation | Mock-exam simulation and hidden answers | Existing Learning Hub Exam Practice and worked-exam-step surfaces remain; mixed six-format sets feed ordinary practice | Verified in existing source/tests; this pass did not rebuild the exam engine |
| Course Radio | Sixteen episodes, speed, seek, transcript navigation and download | On-demand two-voice podcast generation, scope grouping, speed, download, cue-based transcript seeking, current-line highlighting and model/voice selection | Radio preview in light/dark themes; audio rendering itself was not run in this pass |
| Radio writing method | Concrete question, definition, examples, misconception, recap; sometimes verbose | `radio-feature` removes greeting/roadmap/recap repetition, limits the episode to one question and three teaching beats, and asks for one example, misconception, transfer question and short takeaway | All 16 source episodes analysed locally; `08-audio-analysis/STYLE_ANALYSIS.md` |
| Panel restoration | Known tested failures on some Syntea microapps | Study Loop state and phase are server-restored; guide dock reopens from saved loop state | Automated restore test and visual reading preview |
| Accessibility | Several AXE/manual gaps remain in Syntea | Native radio/checkbox/select/text controls, labelled progress, keyboard ordering controls, current transcript state and reduced-motion fallback | Source/UI tests and manual preview; no formal screen-reader acceptance in this pass |

## Practical conclusion

Learning Hub now covers the requested Syntea-style interaction shell with its own visual identity. Its
main differentiator is not a visual copy: assessment evidence and ordinary spaced review share one
server-owned contract, while the guided journey explains only what its saved evidence supports.
