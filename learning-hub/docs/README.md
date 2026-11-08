# Learning Hub's own documentation

What each file in this folder is for, so a reader (or the next session) finds the one that answers the
question instead of guessing from a filename. Every file here is about *this app*; the bundled engine
keeps its own documentation inside `learning-protocol/`, and the app's change history is `../CHANGELOG.md`.

| File | What it answers |
| --- | --- |
| [CONTENT_GENERATION.md](CONTENT_GENERATION.md) | How a tutor-written script becomes narration, a two-voice podcast, an image, a narrated deck or a **silent deck**: the backends and their states, how a job runs, every setting in `data/content/config.json`, and the rules the code enforces. Start here for "how does generation work". |
| [GEMINI_PROJECT_OVERVIEW.md](../GEMINI_PROJECT_OVERVIEW.md) | **Architecture & context map**: High-level system overview designed for Web Gemini and external AI agents performing reviews, upgrades, or refactorings on the codebase. |
| [MEDIA_WRITING_RULES.md](MEDIA_WRITING_RULES.md) | **How this app asks for teaching audio**, and why: the owner's three complaints, the two-host and single-voice writing rules the briefs now carry, the evidence each rule rests on (and what is inference rather than evidence), what NotebookLM does and where a lesson must differ, what the installed engines actually do with a delivery preset (measured), and two blind A/Bs of the briefs themselves. |
| [ANIMATION.md](ANIMATION.md) | The **animation policy**: the owner's 2026-09-14 ruling quoted verbatim, the routes weighed and their real dependencies, the decision taken (compositing authored frames, not scene animation), the verified prototype and video-model evidence, and the engine's known limits. |
| [MODELS.md](MODELS.md) | Every model this app uses, where it lives, and what was removed or retired. Offline by design: a missing file makes its maker report `not-configured`, never a substitute. |
| [MODEL_OPTIONS_AUDIO.md](MODEL_OPTIONS_AUDIO.md) | The speech models this app *can* run, measured against what is on this Mac (read-only survey, with unverified numbers labelled as such), plus the measured comparison of every installed voice engine that decided the default. |
| [MODEL_OPTIONS_IMAGE.md](MODEL_OPTIONS_IMAGE.md) | The same survey for picture models, and which ones are wired. |
| [STUDY_GUIDES.md](STUDY_GUIDES.md) | The offline `Study_Guide.html` per course: how it is built, why a build refuses to finish, the DOCX export, and the portable-visual checks. |
| [ADD_A_COURSE.md](ADD_A_COURSE.md) | Taking a new course from its own source files to a coverage-gated guide, with the factory command run twice and the gates in between. |
| [FAMILY_ADMISSION.md](FAMILY_ADMISSION.md) | How a new source-level curriculum family is admitted (the prerequisite-first starter routes, and what was added when). |
| [TUTOR_KNOWLEDGE_SEARCH.md](TUTOR_KNOWLEDGE_SEARCH.md) | The opt-in, **off-by-default** host knowledge search a course tutor may be granted, and exactly what changes when it is on. |
| [GUI.md](GUI.md) | The interface: zero-build ES modules, the host adapter, the views, and the accessibility rules the app holds itself to. |
| [DEGREE_PROGRESS.md](DEGREE_PROGRESS.md) | Private transcript truth, credit pace, learning-rate windows, daily accountability and the honest limits of a linear graduation forecast. |
| [INSTALL_CANDIDATE_BOUNDARY.md](INSTALL_CANDIDATE_BOUNDARY.md) | The install candidate's contract: what is copied, what is refused, the bounds, and the failure that shaped it. |

Two rules this folder keeps, because they were learned the hard way:

- **A document that is referenced must exist.** A CHANGELOG entry that says "see `docs/`" is a promise;
  name the file, or write it.
- **Say what was measured and what was not.** Where a claim rests on a render, a probe or a count, the
  number is in the file; where it is a judgement call or an inference, the file says so.
