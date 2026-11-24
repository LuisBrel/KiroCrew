"""IU guideline rules and provenance, with explicit browser-fetch and file intake."""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
import threading
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

GUIDELINES_ROOT = Path(__file__).resolve().parent.parent / "data" / "guidelines" / "iu"
_LOCK = threading.RLock()
_SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
_ASSESSMENTS = {
    "portfolio": "portfolio",
    "project-report": "project-report",
    "written-project-report": "project-report",
    "case-study": "case-study",
    "research-essay": "research-essay",
    "oral-assignment": "oral-assignment",
    "oral-project-report": "oral-project-report",
}
_IU_HOST = "mycampus-classic.iu.org"
STALENESS_POLICY = {"warn_after_days": 28, "expired_after_days": 42}


def load_manifest() -> dict:
    """Read the current manifest. Paths in it are relative to GUIDELINES_ROOT."""
    try:
        manifest = json.loads((GUIDELINES_ROOT / "manifest.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"documents": {}, "staleness_policy": STALENESS_POLICY.copy()}
    if not isinstance(manifest, dict) or not isinstance(manifest.get("documents"), dict):
        raise ValueError("Invalid IU guidelines manifest")
    return manifest


def _guideline(slug: str, entry: dict) -> dict:
    path = (GUIDELINES_ROOT / entry["normalized_path"]).resolve()
    if not path.is_relative_to(GUIDELINES_ROOT.resolve()):
        raise ValueError("Normalized guideline path is outside the guidelines store")
    body = json.loads(path.read_text(encoding="utf-8"))
    if body.get("slug") != slug or body.get("sha256") != entry["sha256"]:
        raise ValueError("Normalized guideline does not match its manifest entry")
    return {**body, **entry}


def get_guideline(slug: str) -> dict | None:
    """Return normalized rules with their provenance, or None for an unknown slug."""
    entry = load_manifest()["documents"].get(slug)
    return _guideline(slug, entry) if entry else None


def get_guideline_for_assessment(assessment_type: str) -> dict | None:
    if not isinstance(assessment_type, str):
        return None
    key = re.sub(r"[\s_-]+", "-", assessment_type.strip().lower())
    slug = _ASSESSMENTS.get(key)
    return get_guideline(slug) if slug else None


def _utc(value: datetime | str | None) -> datetime:
    if value is None:
        return datetime.now(timezone.utc)
    moment = datetime.fromisoformat(value.replace("Z", "+00:00")) if isinstance(value, str) else value
    return moment.replace(tzinfo=timezone.utc) if moment.tzinfo is None else moment.astimezone(timezone.utc)


def check_staleness(slug: str | None = None, now: datetime | str | None = None) -> str | dict[str, str]:
    """Return one document status or a mapping of all document statuses."""
    manifest, moment = load_manifest(), _utc(now)
    policy = manifest["staleness_policy"]

    def status(entry: dict) -> str:
        if entry.get("verified_against_iu") is not True or not entry.get("fetched_at"):
            return "unverified_seed"
        try:
            age = moment - _utc(entry["fetched_at"])
        except (ValueError, TypeError, AttributeError):
            return "unverified_seed"
        if age < timedelta(0):
            return "unverified_seed"
        if age >= timedelta(days=policy["expired_after_days"]):
            return "stale_expired"
        if age >= timedelta(days=policy["warn_after_days"]):
            return "stale_warn"
        return "fresh"

    documents = manifest["documents"]
    if slug is not None:
        return status(documents[slug])
    return {key: status(entry) for key, entry in documents.items()}


def _atomic_write(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)


def _json_bytes(data: dict) -> bytes:
    return (json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def _url(url: str, *, official: bool = False) -> str:
    if not isinstance(url, str) or any(ord(char) <= 32 or char == "\\" for char in url):
        raise ValueError("Invalid guideline source URL")
    parsed = urlsplit(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username is not None:
        raise ValueError("Invalid guideline source URL")
    if official and (parsed.scheme != "https" or parsed.hostname != _IU_HOST or parsed.port not in {None, 443}):
        raise ValueError("Refresh requires an official IU myCampus URL")
    return url


def official_source_url(entry: dict) -> str:
    """Return the known myCampus URL for an assisted refresh."""
    return _url(entry.get("official_source_url", entry["source_url"]), official=True)


def _publish(slug: str, manifest: dict, content: bytes, source_url: str, resolved_url: str,
             *, verified: bool, now: datetime | str | None, normalized: dict | None) -> dict:
    if not isinstance(content, bytes) or not content.startswith(b"%PDF-"):
        raise ValueError("Expected PDF bytes for the IU guideline")
    if normalized is not None and not isinstance(normalized.get("rules"), dict):
        raise ValueError("A normalization must contain a rules object")
    documents = manifest["documents"]
    previous = documents.get(slug, {})
    digest = hashlib.sha256(content).hexdigest()
    body = {"slug": slug, "title": slug.replace("-", " ").title(), "kind": "general", "rules": None}
    if previous:
        current = _guideline(slug, previous)
        body.update(title=current["title"], kind=current["kind"])
        if digest == previous["sha256"]:
            body.update(rules=current["rules"], source_sections_or_pages=current.get("source_sections_or_pages", []))
    if normalized is not None:
        body.update({key: normalized[key] for key in ("title", "kind", "rules", "source_sections_or_pages")
                     if key in normalized})
    provenance = {
        "source_url": source_url,
        "resolved_url": resolved_url,
        "fetched_at": _utc(now).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "sha256": digest,
    }
    body.update(provenance)
    encoded = _json_bytes(body)
    revision = hashlib.sha256(encoded).hexdigest()
    entry = {
        **provenance,
        "raw_path": f"raw/{slug}-{digest}.pdf",
        "normalized_path": f"normalized/{slug}-{revision}.json",
        "verified_against_iu": verified,
        "ingestion_mode": "ego_browser_fetch" if verified else "manual_import",
    }
    if "official_source_url" in previous:
        entry["official_source_url"] = previous["official_source_url"]
    elif previous.get("verified_against_iu") is True:
        entry["official_source_url"] = previous["source_url"]
    documents[slug] = entry
    manifest_bytes = _json_bytes(manifest)
    # Publish the manifest last so readers with either manifest see a complete revision.
    _atomic_write(GUIDELINES_ROOT / entry["raw_path"], content)
    _atomic_write(GUIDELINES_ROOT / entry["normalized_path"], encoded)
    _atomic_write(GUIDELINES_ROOT / "manifest.json", manifest_bytes)
    return {**body, **entry}


def refresh_from_url(slug: str, fetcher: Callable[[str], dict], *, normalized: dict | None = None,
                     now: datetime | str | None = None) -> dict:
    """Refresh a known IU resource through an approved, authenticated browser fetcher.

    The fetcher receives the pinned URL and returns status, resolved_url and
    content_bytes. Supply reviewed normalization for changed PDF bytes, or the
    new revision is available with rules=None until it is normalized.
    """
    entry = load_manifest()["documents"][slug]
    source_url = official_source_url(entry)
    response = fetcher(source_url)
    if response.get("status") != 200:
        raise ValueError("IU guideline fetch was unsuccessful")
    resolved_url = _url(response.get("resolved_url"), official=True)
    with _LOCK:
        return _publish(slug, load_manifest(), response.get("content_bytes"), source_url, resolved_url,
                        verified=True, now=now, normalized=normalized)


def validate_slug(slug: str) -> None:
    if not isinstance(slug, str) or not _SLUG.fullmatch(slug):
        raise ValueError("Invalid guideline slug")


def import_guideline_file(slug: str, filename: str, content_bytes: bytes, source_url: str) -> dict:
    """Import a PDF with user-supplied provenance and no claim of verified IU freshness."""
    validate_slug(slug)
    if not isinstance(filename, str) or Path(filename).suffix.lower() != ".pdf":
        raise ValueError("Expected a PDF filename")
    url = _url(source_url)
    with _LOCK:
        return _publish(slug, load_manifest(), content_bytes, url, url,
                        verified=False, now=None, normalized=None)
