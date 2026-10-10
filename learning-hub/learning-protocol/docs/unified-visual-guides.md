# Unified visual study guides

## Default delivery

Each course or program produces one offline, self-contained `Study_Guide.html` (`aion course build <slug>`); a language programme adds one file per CEFR level and an `index.html`. `Study_Guide.docx` is the Word export (`--format docx`). The glossary and notation appear before lessons. Full worked examples sit beside the relevant teaching; in the HTML guide each question's hints and answer fold open under it, and in the DOCX they are linked elsewhere in the same document. Cumulative assessment, revision, source references and AI/voice tutor instructions are included. Legacy component exports are explicit compatibility options, not the normal delivery.

Internal JSON contracts, source manifests, diagrams, SVG/PNG specifications, test evidence, render caches and previous builds remain under `assets/`. The complete German A1–B2 guide is the primary German deliverable; level-specific builds are optional alternatives. The Python foundation and P00–P14 continuation share one guide.

## Authoring and visual contract

Use `content_profile: unified-visual-v1`. A visual needs a stable ID, kind, title, teaching purpose, caption and alt text. Add an interpretation question with an answer. Use an appropriate representation: a graph for numerical relationships; a process diagram for ordered operations; a concept map for explicitly labelled relationships; an image comparison for visible processing effects. A hierarchy map does not establish causation or prerequisite dependence.

Graphs require finite explicit data and labelled axes. Synthetic examples must be labelled as such. Never invent measured results. Diagrams are generated from a bounded JSON grammar, not arbitrary model-generated plotting code. Editable SVG and the originating JSON remain available as technical assets. PNG images are embedded in Word with captions and text alternatives so tutors can access the intended meaning.

Supported kinds include flow, sequence, concept/mind map, contrast, matrix, plot, camera, synthetic image comparison, neural network, encoder–decoder, segmentation, detection and tracking. Do not add a visual merely to increase the count; it must explain or assess something.

## Source intake

Nested ZIPs are bounded by expanded size, member count, compression ratio and nesting depth. Absolute paths, traversal, duplicate normalized names, links and encrypted members are rejected. Prior `study_pack`, `study_outputs`, generated directories and archive metadata are excluded. Original copyrighted course sources stay local and are not included in release bundles.

Structural validity, source availability and content correctness are distinct. Mathematics, Statistics and Cloud Computing currently retain a contract-only source-basis label where their original university materials are absent. The Computer Vision course preserves its five-unit, sixteen-section hierarchy and explicitly reconciles identified source-edition errors. Artificial Intelligence remains pending when no authored contract or complete source set is supplied.

## Build and verify

Run `python tools/build_docs.py <course>` for the unified guide. Run `python tools/release_checks.py examples` for the maintained supplemental Python and CV reference checks. These checks do not claim to execute every legacy example, entire ML training project or deployment system.

Run `python tools/release_checks.py render <course> --office <soffice-path>` to produce hash-addressed PDF/page-image review artifacts. A private renderer profile may use a declared compatible font substitution; it must not silently rewrite the delivered DOCX typography.

## Release gates

A schema pass is not a rendering pass, and a rendered PDF is not visual approval. Keep source basis, structural audit, numerical/code verification, rendering and human/AI page inspection as separate evidence. Render caches bind the DOCX bytes, renderer profile and resulting PDF. Rebuilding invalidates earlier page-review approval.

The publish command checks the unified quality gate before changing learner state. A reviewer receipt must name the reviewer, the exact DOCX/PDF hashes, the reviewed page set and unresolved issues. Do not synthesize an approval receipt from a successful build or an automated geometry scan. Draft guides can be distributed explicitly as review editions without falsely marking them published or mastered.

`tools/release_checks.py` provides rendering, overview sheets and bounded execution checks. `tools/unified_quality.py` provides the publication gate and answer/visual integrity checks. The two report files expose different layers; neither may infer mastery. Portable office rendering is supported without changing the user's default applications or bypassing OS permissions.

## Tutor and voice use

The same guide contains explanations, visual descriptions, question IDs and answer keys. A tutor should verify that the active section was actually retrieved, ask one question at a time, wait for an attempt, offer progressive hints and diagnose the first specific error. It must distinguish assisted success from independent performance, transfer and delayed retrieval.

Voice practice does not by itself prove executable coding, accurate diagram inspection, listening competence or pronunciation quality. Direct the learner to the relevant visual or practical task when needed. External tutor summaries are proposals; use the existing governed handoff and explicit confirmation mechanism. The guide is reference context, not automatic model training or persistent learner memory.

## Regeneration and provenance

`tools/enrich_unified_courses.py --apply` assembles the maintained German/Python supplements while retaining existing course IDs. `tools/build_cv_contract.py` is the active Computer Vision compiler; its source inventory and correction record explain the source edition and boundaries. The maintained lesson JSON and `author_computer_vision.py` are a separate authoring path requiring their declared intake metadata, not a silent fallback.

A source update must preserve stable IDs where meanings are unchanged and flag changed topics for review. Never reset a learner workspace merely because a document was rebuilt. Source originals, secrets, user records, fonts and local virtual environments must not enter release bundles.

## Batch regeneration

Run `python tools/rebuild_unified_guides.py --render --office <soffice-path>` to rebuild all available authored contracts. It records per-course exit codes and pending unauthored courses, returns failure for failed checks, and never publishes or changes learner state. The authoring template now includes the unified profile and a clearly marked visual placeholder; release inspection rejects unresolved placeholder text.

The recovered `assemble_unified_programs.py` entry point delegates to the maintained German/Python enrichment functions, preserving its dry-run, backup and optional-build behavior without keeping a second conflicting assembler.

## Learning Protocol house design and teaching anatomy

The learner document uses the Learning Protocol warm house system, not a generic blue
report theme. Unit bands use terracotta/deep terracotta, section bands use pale warm
terracotta, the page base is pearl with dark ink, verification uses ochre/gold, successful
checks use sage, connections use restrained plum, and warnings use muted red. Semantic
colour supports hierarchy; it never substitutes for a text label or accessible description.

Every unit visibly retains its copy-ready AI tutor instructions and learning objectives.
It also renders a concise learning-route table (`Section | Focus | Evidence of learning`)
and a unit concept map. Unit maps mean curriculum containment only unless the authored
content explicitly supports a stronger relationship.

For substantive sections, the comprehensive profile requires a mental model (`intuition`),
why/use/limitation framing, connections, recognition cues, method selection,
pre-calculation/implementation considerations, key points, an aloud/voice transfer task,
and the source-grounded definitions/comparisons/formulas/procedures that the topic needs.
Worked/model examples stay next to teaching; independent prompts stay in the lesson while
hints and complete corrections remain later in the same file.

If a section has no authored teaching visual, the renderer may create a bounded visual only
by reorganizing existing contract content: a procedure becomes a sequence diagram, a
comparison becomes a contrast diagram, and authored key ideas/can-do goals can become a
non-causal concept map. This fallback cannot introduce measurements, external facts,
causal claims, or unstated method relationships. Source-authored visuals remain preferable.
