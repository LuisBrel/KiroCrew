"""Bounded ZIP intake with generated-output exclusion and source hashes.

Archives are untrusted data. No member is executed. One resource budget covers
all nested archives; paths, duplicate names, links and encryption are checked.
"""
from __future__ import annotations

import hashlib
import io
import re
import stat
import unicodedata
import zipfile
from pathlib import Path, PurePosixPath

GENERATED_DIRS = {
    "study_pack", "study-pack", "study_outputs", "study_output", "study-outputs",
    "generated", "output", "outputs", "__macosx", ".git", "node_modules",
    ".venv", "venv", "__pycache__",
}
GENERATED_FILES = {
    "study_package.json", "study_content.py", "study_guide.docx",
    "worked_examples.docx", "revision_companion.docx",
    "assessment_companion.docx", "generation_report.md", ".ds_store",
}
SOURCE_SUFFIXES = {".pdf", ".pptx", ".docx", ".txt", ".md", ".mp3", ".mp4", ".wav", ".m4a", ".mov", ".mkv", ".m4v"}
MAX_BYTES = 256 * 1024 * 1024
MAX_MEMBERS = 3000
MAX_DEPTH = 3


def safe_member_name(name: str) -> str:
    name = unicodedata.normalize("NFC", name.replace("\\", "/"))
    path = PurePosixPath(name)
    if not name or "\x00" in name or path.is_absolute() or re.match(r"^[A-Za-z]:", name) or ".." in path.parts:
        raise ValueError(f"Unsafe archive member: {name!r}")
    return str(path)


def excluded(name: str) -> bool:
    parts = PurePosixPath(name).parts
    return any(p.casefold() in GENERATED_DIRS or p.startswith(".") for p in parts[:-1]) or (bool(parts) and (parts[-1].casefold() in GENERATED_FILES or parts[-1].startswith(".")))


def archive_members(data: bytes, *, prefix: str = "", depth: int = 0, budget: dict | None = None, exclusions: list | None = None):
    """Yield (locator, bytes). Locators retain each enclosing ZIP's identity."""
    if depth > MAX_DEPTH:
        raise ValueError("Archive nesting exceeds maximum depth")
    budget = budget if budget is not None else {"bytes": 0, "members": 0}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = set()
        for item in archive.infolist():
            if item.is_dir():
                continue
            name = safe_member_name(item.filename)
            key = name.casefold()
            if key in names:
                raise ValueError(f"Duplicate normalized member: {name}")
            names.add(key)
            if stat.S_ISLNK(item.external_attr >> 16):
                raise ValueError(f"Archive symlink is forbidden: {name}")
            if item.flag_bits & 1:
                raise ValueError(f"Encrypted archive member: {name}")
            locator = f"{prefix}!/{name}" if prefix else name
            if excluded(name):
                if exclusions is not None:
                    exclusions.append({"path": locator, "reason": "generated output or metadata"})
                continue
            budget["members"] += 1
            budget["bytes"] += item.file_size
            if budget["members"] > MAX_MEMBERS or budget["bytes"] > MAX_BYTES:
                raise ValueError("Archive intake budget exceeded")
            if item.file_size > 1024 * 1024 and item.file_size / max(item.compress_size, 1) > 500:
                raise ValueError(f"Suspicious compression ratio: {name}")
            payload = archive.read(item)
            if name.lower().endswith(".zip"):
                yield from archive_members(payload, prefix=locator, depth=depth + 1, budget=budget, exclusions=exclusions)
            elif Path(name).suffix.lower() in SOURCE_SUFFIXES:
                yield locator, payload
            elif exclusions is not None:
                exclusions.append({"path": locator, "reason": "unsupported source format"})


def materialize_archive(path: Path, cache: Path):
    data = path.read_bytes()
    root = cache / hashlib.sha256(data).hexdigest()
    members = list(archive_members(data))  # validate the whole archive before writing
    root.mkdir(parents=True, exist_ok=True)
    result = []
    for locator, payload in members:
        target = root / (hashlib.sha256(locator.encode()).hexdigest()[:24] + Path(locator).suffix.lower())
        target.write_bytes(payload)
        result.append((target, locator))
    return result


def import_course_archive(archive: Path, destination: Path) -> dict:
    """Import to a course directory without replacing differing existing files."""
    data = archive.read_bytes()
    exclusions = []
    items = list(archive_members(data, exclusions=exclusions))
    records, targets = [], []
    seen = set()
    for locator, payload in items:
        # Preserve full member paths: no flattening or ambiguous root stripping.
        relative = safe_member_name(locator.replace(".zip!", "_archive"))
        target = destination / "sources" / relative
        key = relative.casefold()
        if key in seen:
            raise ValueError(f"Import path collision: {relative}")
        seen.add(key)
        if target.exists() and target.read_bytes() != payload:
            raise FileExistsError(f"Refusing to replace differing source: {relative}")
        targets.append((target, payload))
        records.append({"path": target.relative_to(destination).as_posix(), "archive_member": locator, "sha256": hashlib.sha256(payload).hexdigest(), "bytes": len(payload)})
    for target, payload in targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
    return {"archive_name": archive.name, "archive_sha256": hashlib.sha256(data).hexdigest(), "source_count": len(records), "sources": records, "exclusions": exclusions, "rights": "User-supplied course material; originals remain local and are not redistributed in the release."}
