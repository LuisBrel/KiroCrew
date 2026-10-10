from __future__ import annotations

import hashlib
import json
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import yaml


OFFICIAL_DOMAINS = {
    "developer.apple.com", "support.apple.com", "swift.org", "www.swift.org", "nodejs.org",
    "python.org", "www.python.org", "platform.openai.com", "developers.openai.com", "openai.com", "www.openai.com",
    "github.com", "modelcontextprotocol.io", "spec.modelcontextprotocol.io",
    "www.postgresql.org", "redis.io", "learn.chatgpt.com",
}


class KnowledgeError(ValueError):
    pass


@dataclass(frozen=True)
class SourceCheck:
    source_id: str
    status: str
    sha256: str | None
    accessed_at: str
    message: str


def load_registry(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("sources"), list):
        raise KnowledgeError("source registry must contain a sources list")
    return data


def validate_official_url(url: str, domains: set[str] | None = None) -> str:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise KnowledgeError("sources must use absolute HTTPS URLs")
    allowed = OFFICIAL_DOMAINS if domains is None else domains
    hostname = parsed.hostname.lower().rstrip(".")
    if hostname not in allowed:
        raise KnowledgeError(f"domain not allowlisted: {hostname}")
    if parsed.username or parsed.password or parsed.port not in (None, 443):
        raise KnowledgeError("credentials and non-standard ports are forbidden")
    if hostname == "github.com":
        repository = "/".join(urllib.parse.unquote(parsed.path).strip("/").split("/")[:2]).lower()
        allowed_repositories = {"openai/openai-python", "openai/codex", "modelcontextprotocol/typescript-sdk", "yonaskolb/xcodegen", "vapor/vapor", "apple/swift-openapi-generator", "redis/redis"}
        if repository not in allowed_repositories:
            raise KnowledgeError("Source repository is not allowlisted as authoritative")
    return url


class ValidatedRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_official_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def verify_registry(path: Path) -> list[dict[str, str]]:
    registry = load_registry(path)
    seen: set[str] = set()
    results: list[dict[str, str]] = []
    for source in registry["sources"]:
        if not isinstance(source, dict):
            raise KnowledgeError("source entries must be mappings")
        source_id = str(source.get("id", ""))
        if not source_id or source_id in seen:
            raise KnowledgeError(f"missing or duplicate source id: {source_id}")
        seen.add(source_id)
        validate_official_url(str(source.get("url", "")))
        datetime.fromisoformat(str(source.get("accessed", "")).replace("Z", "+00:00"))
        if not source.get("areas"):
            raise KnowledgeError(f"source {source_id} has no affected areas")
        results.append({"id": source_id, "status": "PASS"})
    return results


def _hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def check_offline(path: Path, fixture_dir: Path) -> list[SourceCheck]:
    registry = load_registry(path)
    now = datetime.now(timezone.utc).isoformat()
    checks: list[SourceCheck] = []
    for source in registry["sources"]:
        source_id = str(source["id"])
        fixture = fixture_dir / f"{source_id}.txt"
        if fixture.is_file():
            checks.append(SourceCheck(source_id, "OFFLINE_FIXTURE_HASHED_NOT_REVIEWED", _hash(fixture.read_bytes()), now, "fixture hashed; content not executed"))
        else:
            checks.append(SourceCheck(source_id, "UNVERIFIED_NO_FIXTURE", None, now, "no offline fixture"))
    return checks


def fetch_source(url: str, timeout_seconds: float = 10.0, max_bytes: int = 1_000_000) -> tuple[bytes, dict[str, str]]:
    validate_official_url(url)
    request = urllib.request.Request(url, headers={"User-Agent": "Apple-Agent-System-Knowledge-Updater/1.0"})
    opener = urllib.request.build_opener(ValidatedRedirectHandler())
    with opener.open(request, timeout=timeout_seconds) as response:  # nosec B310: URL allowlisted above
        final_url = response.geturl()
        validate_official_url(final_url)
        length = response.headers.get("Content-Length")
        if length and int(length) > max_bytes:
            raise KnowledgeError("source exceeds byte limit")
        data = response.read(max_bytes + 1)
        if len(data) > max_bytes:
            raise KnowledgeError("source exceeds byte limit")
        metadata = {
            "etag": response.headers.get("ETag", ""),
            "last_modified": response.headers.get("Last-Modified", ""),
            "content_type": response.headers.get("Content-Type", ""),
            "final_url": final_url,
        }
        return data, metadata


def staleness_report(path: Path, today: date | None = None) -> dict[str, Any]:
    registry = load_registry(path)
    today = today or date.today()
    entries: list[dict[str, Any]] = []
    critical_stale = False
    for source in registry["sources"]:
        accessed = date.fromisoformat(str(source["accessed"])[:10])
        interval = int(source.get("recheck_days", 90))
        age = (today - accessed).days
        if interval <= 0 or age < 0:
            raise KnowledgeError("Invalid review interval or future review date")
        stale = age >= interval
        critical = bool(source.get("critical", False))
        critical_stale = critical_stale or (stale and critical)
        entries.append({"id": source["id"], "age_days": age, "threshold_days": interval, "stale": stale, "critical": critical})
    return {"status": "FAIL" if critical_stale else "PASS", "sources": entries}


def create_proposal(registry_path: Path, fixture_dir: Path, output_dir: Path) -> Path:
    checks = check_offline(registry_path, fixture_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    proposal = output_dir / timestamp
    proposal.mkdir(exist_ok=False)
    records = [check.__dict__ for check in checks]
    (proposal / "changes.json").write_text(json.dumps({"generated_at": timestamp, "changes": records}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    sections = "\n".join([
        "# Knowledge Update Report", "", "## New guidance", "No automatic guidance changes were applied.", "",
        "## Deprecated guidance", "No deprecations inferred from offline metadata.", "",
        "## Potentially breaking changes", "Requires human comparison of source snapshots.", "",
        "## Skills requiring updates", "Review source-linked skills whose hashes or staleness changed.", "",
        "## Examples requiring recompilation", "Recompile affected examples on the declared toolchain.", "",
        "## Evals requiring regeneration", "Rerun source-dependent evaluation cases after approval.", "",
        "## Human decisions required", "Approve, reject, or revise each machine-readable change record.", "",
    ])
    (proposal / "REPORT.md").write_text(sections, encoding="utf-8")
    (proposal / "REVIEW_CHECKLIST.md").write_text("# Reviewer checklist\n\n- [ ] Provenance is intact.\n- [ ] Excerpts remain copyright-safe.\n- [ ] Stable and beta guidance are separated.\n- [ ] Code examples were validated where a toolchain exists.\n- [ ] No downloaded content was executed.\n", encoding="utf-8")
    return proposal
