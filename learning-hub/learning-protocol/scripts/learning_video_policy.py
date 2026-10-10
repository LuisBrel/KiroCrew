"""Owner policy: generated footage only; no scripted illustration fallback."""
MESSAGE = (
    "Video generation requires a video-generation model. Script-drawn characters, "
    "scenes and animated illustrations are retired. No approved model adapter is "
    "connected to this request yet; no video was generated. Use the lesson text "
    "while a model-generated, source-checked clip is prepared."
)

def reject_scripted_video():
    raise ValueError(MESSAGE)

def probe_video(path):
    import json
    import subprocess
    try:
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries",
             "stream=codec_type,width,height:format=duration", "-of", "json", str(path)],
            check=True, capture_output=True, text=True, timeout=15)
        data = json.loads(result.stdout)
        streams = data.get("streams", [])
        import math
        duration = float(data.get("format", {}).get("duration", 0))
        if not math.isfinite(duration) or duration <= 0 or not any(
            x.get("codec_type") == "video" and x.get("width", 0) > 0 and x.get("height", 0) > 0 for x in streams):
            raise ValueError("Retained model clip has no nonempty video stream")
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError, TypeError) as exc:
        raise ValueError("Cannot verify retained model video clip") from exc

def require_model_provenance(manifest, bundle, checked_path, read_json, verify_hash):
    """Validate declared, hash-bound provenance; this is not visual acceptance."""
    generation = manifest.get("visual_generation")
    if not isinstance(generation, dict) or generation.get("method") != "video-generation-model":
        raise ValueError("Video-model provenance required; scripted or unknown visuals cannot be registered")
    receipt_path = checked_path(bundle, generation.get("receipt_path", "generation-receipt.json"))
    verify_hash(receipt_path, generation.get("receipt_sha256"))
    receipt = read_json(receipt_path)
    if not isinstance(receipt, dict) or receipt.get("schema_version") != 1:
        raise ValueError("Invalid video-model generation receipt")
    if receipt.get("method") != "video-generation-model":
        raise ValueError("Generation receipt must identify video-generation-model")
    for key in ("model_id", "model_revision", "prompt_sha256"):
        value = receipt.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Generation receipt missing " + key)
    import re
    if not re.fullmatch(r"[0-9a-f]{64}", receipt["prompt_sha256"]):
        raise ValueError("Invalid generation prompt hash")
    prompt = checked_path(bundle, receipt.get("prompt_path", "generation-prompt.txt"))
    verify_hash(prompt, receipt["prompt_sha256"])
    if receipt.get("final_video_sha256") != manifest.get("video_sha256"):
        raise ValueError("Generation receipt does not bind this final video")
    clips = receipt.get("clips")
    if not isinstance(clips, list) or not 1 <= len(clips) <= 32:
        raise ValueError("Generation receipt requires retained model output clips")
    seen = set()
    for clip in clips:
        if not isinstance(clip, dict):
            raise ValueError("Invalid model clip receipt")
        path = checked_path(bundle, clip.get("path", ""))
        if path in seen or path.suffix.lower() not in {".mp4", ".webm", ".mov"}:
            raise ValueError("Distinct retained video files required")
        if not 0 < path.stat().st_size <= 25 * 1024 * 1024:
            raise ValueError("Retained video clip must be nonempty and at most 25 MiB")
        seen.add(path)
        verify_hash(path, clip.get("sha256"))
        probe_video(path)
    return generation
