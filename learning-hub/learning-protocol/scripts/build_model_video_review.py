"""Build a local interactive review player around real model-generated clips.
This edits no pixels and calls no model. It never marks footage as approved.
"""
import argparse
import hashlib
import json
from pathlib import Path
from learning_video_policy import probe_video

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def local_file(root, relative):
    if not isinstance(relative, str) or not relative or Path(relative).is_absolute():
        raise ValueError("Bundle-relative file required")
    path = root / relative
    if ".." in Path(relative).parts or path.is_symlink() or not path.is_file():
        raise ValueError("Missing or unsafe bundle file")
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("File escapes bundle")
    return path

def validate(data, root):
    if data.get("schema_version") != 1 or data.get("production_accepted") is not False:
        raise ValueError("Review bundle must explicitly remain unapproved")
    if data.get("method") != "video-generation-model":
        raise ValueError("Video-model generation required")
    if not data.get("model_id") or not data.get("model_revision"):
        raise ValueError("Pinned model identity required")
    topics = data.get("topics", [])
    if not isinstance(topics, list) or not 1 <= len(topics) <= 12:
        raise ValueError("One to twelve topics required")
    seen = set()
    for topic in topics:
        for key in ("title", "question", "explanation", "text_alternative", "source_note"):
            if not isinstance(topic.get(key), str) or not topic[key].strip():
                raise ValueError("Topic missing " + key)
        variants = topic.get("variants", [])
        if not isinstance(variants, list) or not 2 <= len(variants) <= 6:
            raise ValueError("Interaction requires two to six real outcomes")
        for variant in variants:
            if variant.get("review") not in ("candidate", "rejected"):
                raise ValueError("Only explicit review candidates/rejections supported")
            for key in ("label", "review_note"):
                if not variant.get(key):
                    raise ValueError("Variant missing " + key)
            clip = local_file(root, variant.get("video"))
            if clip in seen or clip.suffix.lower() != ".mp4":
                raise ValueError("Distinct MP4 clips required")
            seen.add(clip)
            if not 0 < clip.stat().st_size <= 25 * 1024**2 or digest(clip) != variant.get("sha256"):
                raise ValueError("Clip size/hash mismatch")
            prompt = local_file(root, variant.get("prompt"))
            if digest(prompt) != variant.get("prompt_sha256"):
                raise ValueError("Prompt hash mismatch")
            raw = local_file(root, variant.get("raw_video"))
            if digest(raw) != variant.get("raw_sha256"):
                raise ValueError("Raw model video hash mismatch")
            operation = variant.get("edit")
            if operation not in ("none", "reverse-playback"):
                raise ValueError("Explicit supported editorial operation required")
            if operation == "none" and digest(raw) != digest(clip):
                raise ValueError("Unedited clip differs from retained raw output")
            probe_video(raw)
            if raw != clip:
                probe_video(clip)
        quiz = topic.get("quiz", {})
        choices = quiz.get("choices", [])
        answer = quiz.get("answer")
        if (not quiz.get("question") or not isinstance(choices, list)
                or not 2 <= len(choices) <= 4 or not all(isinstance(x, str) and x for x in choices)
                or type(answer) is not int or not 0 <= answer < len(choices)
                or not quiz.get("why")):
            raise ValueError("Question, choices, correct answer and reasoning required")
    return data

def build(manifest):
    root = manifest.parent
    data = validate(json.loads(manifest.read_text()), root)
    template = (Path(__file__).resolve().parents[1] / "templates/model-video-review.html").read_text()
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    output = root / "index.html"
    if output.exists():
        raise ValueError("Refusing to overwrite existing review player")
    output.write_text(template.replace("__BUNDLE_DATA__", payload))
    return output

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    print(build(parser.parse_args().manifest.resolve()))
