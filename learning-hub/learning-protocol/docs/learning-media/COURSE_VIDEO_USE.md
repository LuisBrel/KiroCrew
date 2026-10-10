> Historical status: scripted character/scene video routes below were retired by the owner on 2026-09-14. They are not active generation or reuse guidance. See [current video policy](VIDEO_MODEL_ONLY.md).

# Course video use and Mira revision 4

## Starting a lesson
Open Learning, choose a course, and select **Continue learning**. The Learning Hub verifies the course tutor, workspace and private memory for this route. The six courses have dedicated `learning-hub--<course>` agents. Moving an arbitrary agent into a folder does not establish the same boundary.

Ask: **Explain this with a short narrated video.** The tutor can reuse a registered candidate or save a visual story, request a video and check its job status. It may choose this tool when pedagogically useful; video is not guaranteed on every message. The manual route is **Artifacts → Make narrated video**.

Completed candidates play in **Learning Hub → Video explanations → Load candidate preview → Play**. This is a separate tab in the same app. Native chat currently receives structured tool results, not an embedded video player. Interactive visual stories offer Previous/Next controls.

## What is implemented
The general tutor route produces narrated teaching diagrams using the existing local renderer and speech adapter. The Mira character is a separately authored arithmetic-mean pilot; its rig is not yet an arbitrary-topic tutor renderer.

Mira revision 4 has a softer face and hair silhouette, continuous sleeve and trouser outlines, smaller smoothed mouth movements, calmer pointing, and 24 authored frames per second. The opening question stays above the walking character. Counters still conserve twelve tiles while becoming three equal groups of four.

The standalone packaged HTML adds chapter seeking, speed controls, a caption track, transcript and explained practice feedback. Chapter selection pauses playback. Practice remains local to the page and does not record mastery. This HTML is a separate preview; the Learning Hub uses the registered MP4.

## Verified scope
The 60.199-second revision rendered in 47.179 seconds at 1280×720/24 fps and fully decoded. Video SHA-256: `487ccf794c72360ee51ec9499fc321ffe62c79b154a26d72b673e847cfd3f2b1`.
The qualified local check_build workflow passed all eleven stages. Independent sampled-frame review confirmed the opening text overlap was fixed and the multiplication symbol rendered correctly. It did not constitute full motion or listening acceptance. Headless Chrome verified playback advancement, paused chapter seeking, clock-rounding boundaries, speed changes, six parsed caption cues, explained correct/incorrect practice feedback, keyboard activation and no horizontal overflow at 390 px. No browser errors were observed. The final package is `output/media-explainers/mira-fair-share-polished-v4-player2/`.

## Remaining limits
The walk still uses a frontal limited rig and can look puppet-like. The title could use more top padding. Mouth movement follows speech amplitude, not phonemes. Full normal-speed visual playback review, listening/pronunciation and audiovisual sync acceptance remain pending. The candidate must not be described as full anime production.

There is no continuously adapting livestream or streaming character voice yet. A future live teaching stage should update deterministic diagrams immediately, retain pause/replay and source context, and queue narration; expensive generative video should remain optional. This is a proposed direction, not an implemented feature.
