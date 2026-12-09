# Syntea Learning System Research

Research date: 2026-10-31  
Primary target: https://syntea.com/  
Research mode: authenticated read-only exploration, generated practice content, and controlled testing  
Implementation stance: clean-room functional reconstruction, not copying proprietary source, content, or branding

## What this folder contains

- `00-index/` - research index and original high-level analysis.
- `01-product/` - product model, user journeys, and feature coverage.
- `02-architecture/` - verified runtime architecture and data flows.
- `03-feature-specs/` - implementable behavior for each major surface.
- `04-agent-probes/` - exact prompts and captured agent responses, including failure analysis.
- `05-assessment-design/` - quiz, trivia, matching, ordering, calculation, open-response, and exam patterns.
- `06-implementation/` - clean-room architecture, data model, delivery plan, and acceptance criteria.
- `07-skills/` - installed Codex skills, operating instructions, and the future skill blueprint.
- `08-audio-analysis/` - local ASR transcripts, aggregate metrics, and style analysis for all 16
  downloaded Computer Vision radio episodes.
- `evidence/` - screenshots, manifests, frontend files, course source copy, and REA outputs.
- `Courses Analysis/` and `pipeline/` - per-course harvests and the ingestion pipeline. Start with
  `../skills/syntea-ingestion/SKILL.md` and `python3 pipeline/syntea_course.py status --course <slug>`.
- `prototype/` - an original interactive quiz/trivia/exam renderer using a separate visual identity.

## Key conclusion

Syntea is not one monolithic chatbot. It is a conversational learning operating system:

1. Auth0 authenticates the student.
2. Course context selects the active course and supplies structure/progress.
3. A conversational backend streams messages and tool calls over SSE.
4. Nine microapps expose 18 domain tools through manifests.
5. Microapps render beside the chat, execute UI-specific RPC work, and return structured results.
6. State is saved as restoration points and can be reopened with the chat.
7. A final exam simulation can run entirely in the artifact/chat layer with a rubric and hidden answers.

## Highest-value findings

- The microapp host and manifest contract are more valuable to replicate than the chat UI.
- The strongest UX pattern is "short chat response plus detailed interactive side panel."
- The product has useful learning-science patterns: active recall, spaced review, interleaving, confidence adaptation, and exam simulation.
- The agent generally explains and grades well when the task is within course context.
- The agent is not fully reliable about its own history. It contradicted the actual quiz result when discussing grayscale dimensionality.
- The coursebook itself contains a real inconsistency: page 26 says grayscale images are a one-dimensional array, while the adjacent figure is a two-dimensional value matrix and normal computer-vision usage describes a grayscale image as `height x width`.
- The generated 45-minute exam blueprint specified a roughly 50-minute schedule, a raw total of 70 points before scaling to 60, and an invented retake policy.
- The microapps are not isolated in iframes. They register as custom elements in the host page and use shadow DOM, which is useful for composition but weak isolation for separately served third-party bundles.
- The app eagerly loads substantial microapp code and assets rather than strict lazy-loading.
- The 16 radio episodes total 198.3 minutes (10.5–14.8 per episode, mean 12.4), average
  2,119 words and 171 words per minute. Four episodes carry explicit intro cues, 11 carry
  recap cues, and 15 carry example cues. The useful teaching shape is strong, but the repeated
  host acknowledgements, recap-and-close shell and broad per-episode scope explain the
  occasional verbosity.

## Evidence status

Use these labels when reading the notes:

- **Runtime-verified**: directly observed in the logged-in browser.
- **Artifact-verified**: read from public JavaScript, CSS, or microapp manifests.
- **Source-verified**: confirmed in the downloaded PDF or extracted text.
- **Inferred**: a design conclusion based on multiple observations.
- **Unknown**: not established.

Machine-readable indexes are in `evidence/tool-catalog.json`,
`evidence/microapp-bridge.json`, and `evidence/evidence-index.json`. The final
artifact hashes are in `evidence/SHA256SUMS`, and the validation record is
`evidence/validation-report.md`.

The final installed Learning Hub acceptance record is in
`evidence/live-install-20261031/README.md`, with screenshots and the exact build,
hash, learner-data preservation, and validation evidence.

## Installed Codex skills

Five skills are installed and discoverable by new Codex tasks:

- `/Users/luisbrel/.codex/skills/course-grounded-tutor`
- `/Users/luisbrel/.codex/skills/learning-assessment-studio`
- `/Users/luisbrel/.codex/skills/study-loop-coach`
- `/Users/luisbrel/.codex/skills/learning-progress-analyst`
- `/Users/luisbrel/.codex/skills/learning-microapp-builder`

Their source and references live under `07-skills/installed/`. The package
includes tested validators for assessment count/section/duration/point/answer/
ordering/tolerance/rubric invariants and for the five-phase Study Loop event
sequence.

## Important limitations

- No private backend source code or server database was available.
- The main minified microapp bundles exceeded the bounded REA static-analysis deadline. Static claims therefore use targeted string inspection plus runtime behavior.
- Voice, microphone, file upload, destructive chat deletion, and external notification changes were not exercised.
- The downloaded course PDF is protected by copyright and belongs to IU Internationale Hochschule. Keep it private and use it only within the user's existing access rights.
- Exact backend prompts, model/provider identity, retrieval code, and complete
  authorization policy remain unavailable.
- The radio transcripts are local Whisper output, not official captions. They support aggregate
  pacing, structure and repetition analysis, not word-perfect quotation or speaker attribution.
- "100% copy" is not a defensible target for proprietary implementation and
  content. The realistic target in this pack is full functional clean-room
  parity with our own visual identity.

