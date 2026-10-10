# Interactive model-video explanations
Owner request: 2026-09-14. Apply VIDEO_MODEL_ONLY.md.

## Tutor decision
Start with the learner's question and the approved sources for this course. The tutor may suggest or prepare video when seeing an action, change, spatial relationship or contrasting outcome will help. Choose the concept itself as the moving subject; a talking presenter alone is insufficient.

Write one observable learning objective, the learner's control, the possible outcomes, a prediction question, a clear answer with reasoning, and a text alternative before generation. Examples: focus near/far for Computer Vision; opening/closing for German; a process example for Python or AI with exact code/state explanations supplied separately.

Do not promise every topic can be generated accurately. Mathematical calculations, numeric state and exact diagrams must remain checked. Generated footage is an illustration, not a physical simulator. A control that selects a pre-generated clip must say so; it does not offer continuous, real-time recomputation.

## Bounded model generation
Use an explicitly available local model or an authorized provider. Bind model revision, prompt, settings, original clip hashes and elapsed time. Keep caches and outputs in the owning session. Do not download models, spend on a cloud provider or change a running service implicitly.

Generate two to six meaningful alternatives. Check entry state, visible action, end state and consistency. Never label a closed book being touched as a closing action. Reject absent changes, broken mechanisms or contradictory labels. After two attempts repeat a failure, retain the diagnostic and change the shot/model plan; never draw a substitute or promote it.

## Reusable review player
The shared player supplies outcome buttons, native timeline scrubbing, replay, playback speed, a prediction question with reasoning, and text/source notes. It contains no canvas, SVG, scene drawing or animation engine. All scene pixels come from retained model MP4s.

Use scripts/build_model_video_review.py with a bundle.json beside the generated clips:
```sh
python3 scripts/build_model_video_review.py output/my-model-review/bundle.json
```
The manifest requires schema_version=1, method=video-generation-model, model_id, model_revision, production_accepted=false and topics. Each topic requires title, question, explanation, text_alternative, source_note, two to six variants and a quiz. Each variant binds a relative video/prompt file and SHA-256 for both, label, review (candidate or rejected), and review_note. It also binds raw_video/raw_sha256 and edit (none or reverse-playback). Reversals must be labeled and separately reviewed; never reverse an irreversible physical process as if it were real. Each quiz has question, two to four choices, zero-based answer and why. The builder checks hashes, real video streams, path containment, distinct outcomes and complete answer reasoning; it refuses overwrite.

This is a review lab, not the course catalogue. Rejected clips stay visibly rejected. No autoplay, network requests, microphone, tracking or mastery writes. The browser's native video player provides playback; check that playback on the actual user's host before claiming live acceptance. A silent test must state that audio is absent, with full text alternatives.

## Integration boundary
The shared tutor skill can choose and author this form and use the builder through its permitted filesystem/terminal tools. The native course media-job button remains unavailable until a bounded generation adapter and acceptance path are connected. A local CLI experiment does not change that status. Models and runtime files held in older owned benchmark directories are read-only dependencies, not a deployed long-term runtime.

Keep private course sources and progress scoped to their course. Review outputs before catalogue registration; watching or choosing a prompted answer does not prove independent mastery. No generated media or runtime cache belongs in source Git.
