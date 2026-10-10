#!/usr/bin/env python3
"""Register an existing, hash-verified local media candidate. No generation or promotion."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile

try:  # the protocol's portable O_NOFOLLOW / flock (POSIX and Windows)
    from . import portable_fs
except ImportError:
    import portable_fs  # type: ignore

ROOT = Path(__file__).resolve().parents[1]
COURSES = {"math-analysis", "computer-vision", "statistics", "artificial-intelligence", "german", "python"}
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
MAX_CATALOG_BYTES = 128 * 1024
MAX_ITEMS = 100
HASH = re.compile(r"[0-9a-f]{64}")


def checked_path(root, relative, file=True):
    relative = Path(relative)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("Relative owner paths without traversal are required")
    path = root / relative
    for part in [path, *path.parents]:
        if part.is_symlink():
            raise ValueError("Symlink paths are not allowed")
        if part == root:
            break
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("Path escapes its owner")
    if file and not path.is_file():
        raise ValueError(f"Required file is missing: {relative}")
    return path


def digest(path):
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(block)
    return checksum.hexdigest()


def read_json(path, max_bytes=1024 * 1024):
    if path.stat().st_size > max_bytes:
        raise ValueError("Metadata exceeds its size limit")
    return json.loads(path.read_text(encoding="utf-8"))


def verify_hash(path, expected):
    if not isinstance(expected, str) or not HASH.fullmatch(expected) or digest(path) != expected:
        raise ValueError(f"Hash mismatch: {path.name}")
    return expected


def register(directory, root=ROOT):
    root = Path(root).absolute()
    requested = Path(directory)
    if requested.is_absolute():
        try: requested = requested.relative_to(root)
        except ValueError: raise ValueError("Directory must belong to this Learning Protocol root") from None
    parts = requested.parts
    if len(parts) != 3 or parts[:2] != ("output", "media-explainers") or len(parts[2]) > 100 or not ID.fullmatch(parts[2]):
        raise ValueError("Use output/media-explainers/{safe-id} directly")
    identifier = parts[2]
    bundle = checked_path(root, requested, file=False)
    if not bundle.is_dir(): raise ValueError("Renderer directory does not exist")
    # Reject even unused symlinks, so registration cannot legitimize an escaping bundle.
    if any(path.is_symlink() for path in bundle.rglob("*")):
        raise ValueError("Renderer bundle contains a symlink")
    manifest_path = checked_path(bundle, "manifest.json")
    manifest = read_json(manifest_path)
    lesson_path = checked_path(bundle, "lesson.json")
    lesson = read_json(lesson_path)
    if not isinstance(manifest, dict) or manifest.get("status") != "candidate" or manifest.get("production_accepted") is not False:
        raise ValueError("Only explicit unpromoted renderer candidates may be registered")
    if not isinstance(lesson, dict) or lesson.get("course_id") not in COURSES:
        raise ValueError("Lesson must name one of the six registered courses")
    title = lesson.get("title")
    if not isinstance(title, str) or not title.strip() or len(title) > 200:
        raise ValueError("A bounded lesson title is required")
    video = checked_path(bundle, "explanation.mp4")
    if not 0 < video.stat().st_size <= 25 * 1024 * 1024:
        raise ValueError("Video must be nonempty and at most 25 MiB")
    captions = checked_path(bundle, "audio/narration.srt")
    if not 0 < captions.stat().st_size <= 1024 * 1024:
        raise ValueError("A nonempty bounded caption file is required")
    lesson_hash = verify_hash(lesson_path, manifest.get("lesson_sha256"))
    video_hash = verify_hash(video, manifest.get("video_sha256"))
    verify_hash(checked_path(bundle, "renderer_source.py"), manifest.get("renderer_sha256"))
    verify_hash(checked_path(bundle, "audio/narration.wav"), manifest.get("narration_sha256"))
    refs = lesson.get("source_refs")
    if not isinstance(refs, list) or not 1 <= len(refs) <= 100 or manifest.get("source_refs") != refs:
        raise ValueError("Lesson and manifest source references must match exactly")
    for ref in refs:
        if not isinstance(ref, dict) or not isinstance(ref.get("path"), str):
            raise ValueError("Each source reference requires path and sha256")
        verify_hash(checked_path(root, ref["path"]), ref.get("sha256"))
    from learning_video_policy import require_model_provenance
    require_model_provenance(manifest, bundle, checked_path, read_json, verify_hash)
    declared_visuals = []
    for scene in lesson.get("scenes", []):
        for visual in scene.get("visual_assets", []):
            declared_visuals.append({**visual, "scene_id": scene["id"], "bundled_path": "visual-assets/" + visual["sha256"] + ".svg"})
    if declared_visuals or "visual_assets" in manifest:
        if manifest.get("visual_assets") != declared_visuals: raise ValueError("Visual assets do not match the lesson")
        for visual in declared_visuals:
            verify_hash(checked_path(root, visual["path"]), visual["sha256"])
            verify_hash(checked_path(bundle, visual["bundled_path"]), visual["sha256"])
        verify_hash(checked_path(bundle, "visual_adapter_source.py"), manifest.get("visual_adapter_sha256"))
        verify_hash(checked_path(bundle, "audio_adapter_source.py"), manifest.get("audio_adapter_sha256"))
    record = {"id": identifier, "course_id": lesson["course_id"], "title": title,
        "status": "candidate", "production_accepted": False,
        "video": f"{identifier}/explanation.mp4", "sha256": video_hash,
        "captions": f"{identifier}/audio/narration.srt", "captions_sha256": digest(captions),
        "lesson_sha256": lesson_hash, "manifest_sha256": digest(manifest_path), "source_refs": refs}
    parent = bundle.parent
    lock_path = checked_path(root, requested.parent / ".catalog.lock", file=False)
    fd = portable_fs.open_nofollow(lock_path, os.O_RDWR | os.O_CREAT, 0o600)
    with os.fdopen(fd, "a") as lock:
        if not stat.S_ISREG(os.fstat(lock.fileno()).st_mode): raise ValueError("Invalid catalog lock")
        portable_fs.flock(lock, portable_fs.LOCK_EX)
        catalog_path = checked_path(root, requested.parent / "catalog.json", file=False)
        catalog = read_json(catalog_path, MAX_CATALOG_BYTES) if catalog_path.exists() else {"version": 1, "items": []}
        if not isinstance(catalog, dict) or catalog.get("version") != 1 or not isinstance(catalog.get("items"), list):
            raise ValueError("Unsupported catalog format")
        if len(catalog["items"]) > MAX_ITEMS: raise ValueError("Catalog exceeds 100 items")
        ids = [item.get("id") if isinstance(item, dict) else None for item in catalog["items"]]
        if None in ids or len(set(ids)) != len(ids): raise ValueError("Invalid or duplicate catalog identifiers")
        for item in catalog["items"]:
            if item["id"] == identifier:
                if item != record: raise ValueError("ID already registered with different content")
                return {"registered": False, "idempotent": True, "item": item}
        if len(catalog["items"]) >= MAX_ITEMS: raise ValueError("Catalog is limited to 100 items")
        catalog["items"].append(record)
        encoded = json.dumps(catalog, indent=2, ensure_ascii=False) + "\n"
        if len(encoded.encode("utf-8")) > MAX_CATALOG_BYTES: raise ValueError("Catalog is limited to 128 KiB")
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=parent, prefix=".catalog-", suffix=".tmp", delete=False) as temp:
                temp_path = Path(temp.name)
                temp.write(encoded); temp.flush(); os.fsync(temp.fileno())
            os.replace(temp_path, catalog_path)
            portable_fs.fsync_directory(parent)
        finally:
            if temp_path and temp_path.exists(): temp_path.unlink()
    return {"registered": True, "idempotent": False, "item": record}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", required=True)
    args = parser.parse_args()
    print(json.dumps(register(args.directory), indent=2, ensure_ascii=False))

if __name__ == "__main__": main()
