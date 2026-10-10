#!/usr/bin/env python3
"""Validate an authoritative research manifest without fetching the network."""
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse


AUTHORITIES = {
    "standard",
    "official-documentation",
    "official-assessment",
    "government",
    "primary-research",
    "reviewed-secondary",
}


def _is_iso_date(value: object) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def validate(data: object) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(data, dict):
        return {"valid": False, "errors": ["manifest must be an object"], "warnings": []}
    if data.get("schema_version") != "1.0":
        errors.append("schema_version must be 1.0")
    if not _is_iso_date(data.get("updated_at")):
        errors.append("updated_at must be an ISO-8601 date-time")
    sources = data.get("sources")
    if not isinstance(sources, list) or not sources:
        errors.append("sources must be a non-empty array")
        sources = []
    seen: set[str] = set()
    claim_count = 0
    for index, source in enumerate(sources, start=1):
        prefix = f"source {index}"
        if not isinstance(source, dict):
            errors.append(f"{prefix} must be an object")
            continue
        source_id = str(source.get("id", "")).strip()
        if not source_id:
            errors.append(f"{prefix} has no id")
        elif source_id in seen:
            errors.append(f"duplicate source id: {source_id}")
        else:
            seen.add(source_id)
        for key in ("title", "owner", "url", "authority", "accessed_at"):
            if not str(source.get(key, "")).strip():
                errors.append(f"{prefix} has no {key}")
        if source.get("authority") not in AUTHORITIES:
            errors.append(f"{prefix} authority is not recognized")
        parsed = urlparse(str(source.get("url", "")))
        if parsed.scheme != "https" or not parsed.netloc:
            errors.append(f"{prefix} url must be an absolute HTTPS URL")
        if not _is_iso_date(source.get("accessed_at")):
            errors.append(f"{prefix} accessed_at must be an ISO-8601 date-time")
        claims = source.get("claims")
        if not isinstance(claims, list) or not claims:
            errors.append(f"{prefix} must contain at least one claim")
            continue
        for claim_index, claim in enumerate(claims, start=1):
            claim_count += 1
            if not isinstance(claim, dict):
                errors.append(f"{prefix} claim {claim_index} must be an object")
                continue
            if not str(claim.get("summary", "")).strip():
                errors.append(f"{prefix} claim {claim_index} has no summary")
            if claim.get("evidence") not in {"direct", "inference"}:
                errors.append(f"{prefix} claim {claim_index} evidence must be direct or inference")
            used_in = claim.get("used_in")
            if not isinstance(used_in, list) or not any(str(x).strip() for x in used_in):
                errors.append(f"{prefix} claim {claim_index} has no used_in targets")
        if source.get("authority") in {"reviewed-secondary", "primary-research"} and not source.get("published_or_updated"):
            warnings.append(f"{prefix} should record published_or_updated")
    return {
        "valid": not errors,
        "validation_scope": "Metadata only; no source retrieval, passage-support review or truth verification was performed.",
        "claim_support_verified": False,
        "source_count": len(sources),
        "claim_count": claim_count,
        "errors": errors,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"Cannot read {args.manifest}: {exc}") from exc
    report = validate(data)
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    print(rendered, end="")
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(rendered, encoding="utf-8")
    return 0 if report["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
