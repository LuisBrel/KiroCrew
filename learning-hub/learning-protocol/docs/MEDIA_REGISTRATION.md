> Owner rule 2026-09-14: [video-generation-model footage only](learning-media/VIDEO_MODEL_ONLY.md). Old SVG/puppet rendering commands below are historical, not active generation instructions.

# Register a local learning-media candidate

After a renderer bundle has been placed directly in `learning-protocol/output/media-explainers/<id>/`, run from the Learning app root (`learning-hub/`) through its owned session runner:

```bash
python learning-protocol/scripts/register_learning_media.py \
  --directory output/media-explainers/fraction-division-v2
```

The script derives its Learning Protocol owner from its own location. It does not copy files, generate media, contact a provider, publish to a cloud service or write learner progress.

Registration requires a safe lowercase, hyphen-separated ID; one of the six course IDs; an explicit candidate manifest; matching lesson, video, renderer, narration and referenced-source hashes; matching original/bundled SVG and adapter hashes for asset scenes; a nonempty video no larger than 25 MiB; and a nonempty caption file. Escaping paths and symlinks are refused.

The catalog remains compatible with the Learning Hub reader: `version: 1`, `items`, and each video's `sha256`. Registration uses an exclusive catalog lock and atomic replacement. Identical retries leave the existing bytes unchanged. A changed duplicate ID is refused: create a new versioned directory instead. Catalogs are limited to 100 items and 128 KiB, including the proposed append.

Registration does not accept or promote the candidate. Content, listening, accessibility and final-media review remain separate. Watching media does not establish mastery.

Validation: `python -m unittest discover -s learning-protocol/tests -p test_register_learning_media.py`.

Course video requests do not currently route through any local provider: the FastMetal adapter was retired and removed (the scripted worker stays retired). This CLI still registers retained model-video bundles when the provenance requirements pass -- the first registered lesson is `video-caffee000000000000000000` (candidate). Registration never grants factual or listening approval.

## Required model provenance
Every new bundle must supply manifest.visual_generation.method = video-generation-model,
receipt_path and receipt_sha256. The retained JSON receipt requires schema_version 1,
the same method, model_id, model_revision, prompt_path, prompt_sha256,
final_video_sha256, and 1–32 clips with distinct local paths and SHA-256 hashes.
Keep the prompt and raw model outputs inside the bundle. Clips must be nonempty
MP4/WebM/MOV files (at most 25 MiB each) with a positive-duration video stream
verified by bounded ffprobe. Captions, final MP4, narration and source hashes retain
their existing requirements.

The receipt binds declared lineage; it cannot prove that a producer truthfully named
a model or that the concept is correct. Full visual, content and audio review is
still required. No new model adapter is activated by registration. Missing provenance
or verification tools fail closed; there is no scripted drawing fallback.
