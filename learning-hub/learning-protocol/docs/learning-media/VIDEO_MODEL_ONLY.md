# Video-generation-only policy
Owner decision: 2026-09-14. This supersedes earlier deterministic-first, Pip, Mira, SVG-storyboard and rig fallback guidance for video.

## Hard rule
All newly produced character performances, scenes and animated concept illustrations must use a video-generation model. Never substitute hand drawing, LLM-written SVG/canvas art, procedural puppets, scripted rigs, drawing APIs, slideshows or camera motion over a still image as scene animation. A video model may generate a cartoon/anime visual style; the ban concerns the creation route, not the appearance.

Code may orchestrate models, edit footage, composite exact labels/equations, add captions, synchronize reviewed narration and provide interactive controls. Exact static mathematical plots/tables and document typography remain educational tools, not a fallback animated scene. Do not delete course books, learner records, numerical exercises or historical evidence.

No accepted model adapter means unavailable, not a silent drawing fallback. Poor model output means reject, simplify the shot or retry a permitted model. It does not authorize switching back to drawing. Provider spending, downloads and publication retain their existing authorization boundaries.

## Explaining a concept with generated footage
1. Start from course sources and one precise question.
2. Write short narration and a text-only shot plan. Separate scientific facts from visual metaphors.
3. Generate text-free concept footage using approved original reference images and consistent camera/lighting. Keep exact numbers and labels out of the generation prompt; composite them afterward.
4. Inspect the mechanism, ordering, identity, geometry, continuity and timing. Reject beautiful but scientifically misleading footage.
5. Add exact overlays and narration, then inspect the complete final video with sound.
6. Keep the video a candidate until its exact bytes receive independent visual, content and audio review. Ask a prediction or transfer question; watching is not mastery.

Example brief — pinhole camera: show a dark enclosure, a small opening and light from distinct upper/lower object points reaching opposite regions of the rear surface. Verify the crossing at the opening and inversion; reject rays bending arbitrarily or passing through opaque walls. Make no claim that a prompt guarantees accurate rays.

Example brief — human vision: show light reaching the retina, then a clearly distinguished conceptual transition to neural signaling and brain processing. Use source-verified anatomy and label any metaphor. Reject depictions implying a tiny literal screen in the brain or that the eye is merely a camera. Rod/cone color and placement must be checked against course sources.

## Current implementation
The previous local scripted video renderer, Mira build/package route, and saved-story job admission now reject generation before creating output or starting speech/render processes. The registrar rejects absent or mismatched video-model provenance and requires retained prompt/output hashes. These checks enforce declared provenance, not truth of a model claim or teaching accuracy.

The FastMetal adapter (`scripts/learning_media_fastmetal.py`, FastVideo MLX runtime) has been retired and removed from the app, and no local video-generation provider is currently wired to the request path, so requests fail closed (no drawing fallback). The lesson it generated before retirement -- `The Human Visual System` (computer-vision), candidate `video-caffee000000000000000000` -- remains historical evidence; causal-correctness and listening review stay with the owner, and generation never promotes. There is still no live stream or automatic arbitrary-topic character-video generation. Existing scripted candidates are retired from the active local catalogue with a retained receipt; historical files remain available as evidence.

## Future model adapter acceptance
Bind model/checkpoint or provider revision, retained prompt, approved references, generation settings, raw output clips, final composite and narration hashes. Test one exact end-to-end request through the course tool, including failure with no drawing fallback. Review pinhole/eye examples for causal correctness and measure real generation latency. Do not promote based solely on a valid receipt, successful decode or visual attractiveness.
