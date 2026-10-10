# Model-generated learning video
Read the [video-generation-only policy](VIDEO_MODEL_ONLY.md) first. It is the owner's hard rule and supersedes all earlier scripted-rendering guidance.

Characters, scenes and animated explanations must be produced by video-generation models. Code may prepare prompts, manage jobs, edit/composite footage, add precise text/formulas/captions and provide playback controls. No SVG/canvas characters, procedural puppet rigs or scripted drawing fallback.

The previous Mira/Pip and saved-story video routes are retired, and so is the FastMetal adapter (`scripts/learning_media_fastmetal.py`, FastVideo MLX runtime) that briefly replaced them. No local video-generation provider is currently wired to the native course request, so it fails closed. The old Make narrated video button remains retired -- do not describe it as a working service.

Runtime wiring: the retired adapter's FastVideo runtime was removed with it, so neither `FASTMETAL_RUNTIME` nor the host-local `output/media-explainers/_runtime.json` wiring remains. There is no drawing fallback.

For a lesson, build a source-grounded text storyboard, generate clean concept footage without text or numbers, verify the mechanism, composite exact overlays, add narration and review the final clip with sound. Ask the learner to predict or explain what changes. Pinhole-camera and human-vision examples are specified in the policy.

Static exact mathematics, typography, course records and interactive controls remain useful. Historical media files are evidence, not eligible new video defaults. New registration requires hash-bound model provenance and remains candidate-only; metadata is not visual or factual certification.

The retired FastMetal adapter did produce one lesson end-to-end (rendered rc=0 in 255 s: 6 clips + narration + captions, registered as candidate `video-caffee000000000000000000`) before it was retired. Remaining gap: a connected local provider plus owner content/listening review of generated lessons. There is no live character stream.
