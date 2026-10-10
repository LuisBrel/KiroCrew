"""Governed DOI/Crossref/Crossmark status observation boundary.

Metadata refreshes are read-only research operations.  They create reviewable
observations and never silently rewrite a knowledge source, claim, digest, or
human capability state.  Applying an observation is a distinct source-verifier
action and propagates integrity changes through the KCE lineage.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import quote, urlencode, urlsplit
from xml.etree import ElementTree

from .store import utc_now


class ScholarlyStatusError(RuntimeError):
    pass


class ScholarlyStatusProviderUnavailable(ScholarlyStatusError):
    pass


class ScholarlyStatusIntegrityError(ScholarlyStatusError):
    pass


_DOI_RE = re.compile(r"^10\.\d{4,9}/\S+$", re.IGNORECASE)
_INTEGRITY = {
    "current", "corrected", "expression_of_concern", "retracted",
    "withdrawn", "unknown",
}
_UPDATE_TYPE_STATUS = {
    "retraction": "retracted",
    "partial_retraction": "retracted",
    "removal": "retracted",
    "withdrawal": "withdrawn",
    "expression_of_concern": "expression_of_concern",
    "correction": "corrected",
    "corrigendum": "corrected",
    "erratum": "corrected",
    "clarification": "corrected",
    "addendum": "corrected",
    "new_edition": "corrected",
    "new_version": "corrected",
    "reinstatement": "current",
}
_STATUS_SEVERITY = {
    "unknown": 0,
    "current": 1,
    "corrected": 2,
    "expression_of_concern": 3,
    "withdrawn": 4,
    "retracted": 5,
}

_DISCOVERY_UPDATE_TYPES = {
    "retraction", "correction", "expression_of_concern", "withdrawal",
    "reinstatement",
}
_DISCOVERY_TYPE_ALIASES = {
    "partial_retraction": "retraction",
    "removal": "retraction",
    "corrigendum": "correction",
    "erratum": "correction",
    "clarification": "correction",
    "addendum": "correction",
    "new_edition": "correction",
    "new_version": "correction",
}
_DATE_FILTER_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:\d{2})?)?$"
)
_ARXIV_BASE_URL = "https://export.arxiv.org/api/query"
_ARXIV_ID_RE = re.compile(
    r"^(?P<identifier>(?:\d{4}\.\d{4,5}|[a-z][a-z0-9.-]*/\d{7}))(?P<version>v\d+)?$",
    re.IGNORECASE,
)
_ARXIV_DATE_FILTER_RE = re.compile(r"submitteddate\s*:", re.IGNORECASE)


def normalize_doi(value: str) -> str:
    raw = str(value or "").strip()
    lowered = raw.casefold()
    for prefix in ("https://doi.org/", "http://doi.org/", "doi:"):
        if lowered.startswith(prefix):
            raw = raw[len(prefix):].strip()
            break
    if not 6 <= len(raw) <= 300:
        raise ScholarlyStatusError("DOI length is invalid")
    if any(ord(ch) < 33 or ord(ch) == 127 for ch in raw):
        raise ScholarlyStatusError("DOI contains whitespace or control characters")
    if not _DOI_RE.fullmatch(raw):
        raise ScholarlyStatusError("DOI syntax is invalid")
    return raw.casefold()


def crossref_work_url(base_url: str, doi: str) -> str:
    normalized = normalize_doi(doi)
    if not str(base_url).startswith("https://api.crossref.org/"):
        raise ScholarlyStatusError("Crossref provider base URL is not allow-listed")
    return str(base_url).rstrip("/") + "/" + quote(normalized, safe="")


def _canonical_discovery_type(value: Any) -> str:
    normalized = str(value or "").strip().casefold().replace("-", "_")
    return _DISCOVERY_TYPE_ALIASES.get(normalized, normalized)


def _validated_discovery_types(values: list[str] | tuple[str, ...] | set[str]) -> list[str]:
    if isinstance(values, (str, bytes)):
        raise ScholarlyStatusError("update types must be a collection")
    normalized = sorted({_canonical_discovery_type(value) for value in values})
    if not normalized or any(value not in _DISCOVERY_UPDATE_TYPES for value in normalized):
        raise ScholarlyStatusError("unsupported scholarly update type")
    if len(normalized) > 6:
        raise ScholarlyStatusError("too many scholarly update types")
    return normalized


def _validated_filter_date(value: str | None, field: str) -> str | None:
    if value is None:
        return None
    normalized = str(value).strip()
    if not _DATE_FILTER_RE.fullmatch(normalized):
        raise ScholarlyStatusError(f"invalid {field} filter")
    try:
        parsed = datetime.fromisoformat(normalized.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ScholarlyStatusError(f"invalid {field} filter") from exc
    if parsed.tzinfo is None and "T" in normalized:
        raise ScholarlyStatusError(f"{field} timestamp requires a timezone")
    return normalized


def _parse_timestamp(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except Exception as exc:
        raise ScholarlyStatusIntegrityError("invalid scholarly timestamp") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def crossref_update_query_url(
    base_url: str,
    update_types: list[str] | tuple[str, ...] | set[str],
    *,
    from_index_date: str | None = None,
    until_index_date: str | None = None,
    rows: int = 100,
) -> str:
    """Construct a bounded Crossref update-discovery query.

    Repeating the same Crossref filter key expresses multiple accepted values.
    Discovery remains advisory: every affected DOI still requires a direct
    refresh and human review before canonical status can change.
    """
    base = str(base_url).rstrip("/")
    if base != "https://api.crossref.org/v1/works":
        raise ScholarlyStatusError("Crossref discovery base URL is not allow-listed")
    normalized_types = _validated_discovery_types(update_types)
    try:
        row_count = int(rows)
    except (TypeError, ValueError) as exc:
        raise ScholarlyStatusError("invalid discovery row limit") from exc
    if not 1 <= row_count <= 100:
        raise ScholarlyStatusError("discovery row limit is outside safe bounds")
    start = _validated_filter_date(from_index_date, "from-index-date")
    end = _validated_filter_date(until_index_date, "until-index-date")
    if start and end and _parse_timestamp(start) > _parse_timestamp(end):
        raise ScholarlyStatusError("discovery date range is reversed")
    filters = [f"update-type:{value}" for value in normalized_types]
    if start:
        filters.append(f"from-index-date:{start}")
    if end:
        filters.append(f"until-index-date:{end}")
    query = urlencode({
        "filter": ",".join(filters),
        "select": "DOI,title,update-to,updated-by,relation,indexed",
        "rows": str(row_count),
    })
    return f"{base}?{query}"


def _validated_arxiv_query(value: str) -> str:
    query = " ".join(str(value or "").split())
    if not query or len(query) > 1000:
        raise ScholarlyStatusError("arXiv search query is empty or too long")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in query):
        raise ScholarlyStatusError("arXiv search query contains control characters")
    return query


def _arxiv_date_bound(value: str | None, field: str) -> str | None:
    normalized = _validated_filter_date(value, field)
    if normalized is None:
        return None
    return _parse_timestamp(normalized).strftime("%Y%m%d%H%M")


def arxiv_query_url(
    base_url: str,
    query: str,
    *,
    max_results: int = 100,
    from_submitted_at: str | None = None,
    until_submitted_at: str | None = None,
) -> str:
    """Construct a bounded arXiv Atom API query.

    The base search expression is user-authorized watchlist configuration. Date
    bounds are added by the scheduler/refresh caller so a recurring watchlist
    can stay bounded without persisting arbitrary URLs.
    """
    if str(base_url).rstrip("/") != _ARXIV_BASE_URL:
        raise ScholarlyStatusError("arXiv provider base URL is not allow-listed")
    normalized_query = _validated_arxiv_query(query)
    try:
        limit = int(max_results)
    except (TypeError, ValueError) as exc:
        raise ScholarlyStatusError("invalid arXiv result limit") from exc
    if not 1 <= limit <= 100:
        raise ScholarlyStatusError("arXiv result limit is outside safe bounds")
    start = _arxiv_date_bound(from_submitted_at, "from-submitted-at")
    end = _arxiv_date_bound(until_submitted_at, "until-submitted-at")
    if start and end and start > end:
        raise ScholarlyStatusError("arXiv submission date range is reversed")
    if (start or end) and _ARXIV_DATE_FILTER_RE.search(normalized_query):
        raise ScholarlyStatusError(
            "arXiv search query must not contain submittedDate when date bounds are supplied"
        )
    search_query = normalized_query
    if start or end:
        search_query += f" AND submittedDate:[{start or '*'} TO {end or '*'}]"
    query_values = {
        "search_query": search_query,
        "start": "0",
        "max_results": str(limit),
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    }
    return f"{_ARXIV_BASE_URL}?{urlencode(query_values)}"


def _arxiv_text(element: ElementTree.Element | None) -> str:
    if element is None:
        return ""
    return " ".join("".join(element.itertext()).split())


def _arxiv_identifier(value: str) -> tuple[str, str | None]:
    raw = str(value or "").strip()
    parsed = urlsplit(raw)
    if parsed.scheme and parsed.hostname:
        if parsed.hostname.casefold() not in {"arxiv.org", "export.arxiv.org"}:
            raise ScholarlyStatusIntegrityError("arXiv entry identifier escaped the allow-list")
        if parsed.path.startswith("/abs/"):
            raw = parsed.path[len("/abs/"):]
        else:
            raise ScholarlyStatusIntegrityError("arXiv entry identifier is not an abstract URL")
        if parsed.query or parsed.fragment:
            raise ScholarlyStatusIntegrityError("arXiv entry identifier contains unexpected URL data")
    match = _ARXIV_ID_RE.fullmatch(raw)
    if not match:
        raise ScholarlyStatusIntegrityError("arXiv entry identifier is malformed")
    identifier = match.group("identifier").casefold()
    return identifier, match.group("version")


def parse_arxiv_feed(content: str | bytes, *, max_results: int = 100) -> dict[str, Any]:
    """Normalize bounded arXiv Atom metadata without persisting paper text."""
    raw = content if isinstance(content, bytes) else str(content).encode("utf-8")
    if not raw or len(raw) > 4_000_000:
        raise ScholarlyStatusIntegrityError("arXiv response is empty or too large")
    lowered = raw.lower()
    if b"<!doctype" in lowered or b"<!entity" in lowered:
        raise ScholarlyStatusIntegrityError("arXiv response contains forbidden XML declarations")
    try:
        root = ElementTree.fromstring(raw)
    except Exception as exc:
        raise ScholarlyStatusIntegrityError("arXiv response is not valid XML") from exc
    try:
        limit = int(max_results)
    except (TypeError, ValueError) as exc:
        raise ScholarlyStatusIntegrityError("invalid arXiv result limit") from exc
    if not 1 <= limit <= 100:
        raise ScholarlyStatusIntegrityError("arXiv result limit is outside safe bounds")
    entries = [element for element in root if element.tag.rsplit("}", 1)[-1] == "entry"]
    if len(entries) > limit:
        raise ScholarlyStatusIntegrityError("arXiv response exceeded the requested result limit")
    records: list[dict[str, Any]] = []
    seen: set[tuple[str, str | None]] = set()
    for entry in entries:
        identifier, version = _arxiv_identifier(
            _arxiv_text(next((item for item in entry if item.tag.rsplit("}", 1)[-1] == "id"), None))
        )
        key = (identifier, version)
        if key in seen:
            continue
        seen.add(key)
        title = _arxiv_text(next((item for item in entry if item.tag.rsplit("}", 1)[-1] == "title"), None))
        abstract = _arxiv_text(next((item for item in entry if item.tag.rsplit("}", 1)[-1] == "summary"), None))
        published = _arxiv_text(next((item for item in entry if item.tag.rsplit("}", 1)[-1] == "published"), None))
        updated = _arxiv_text(next((item for item in entry if item.tag.rsplit("}", 1)[-1] == "updated"), None))
        if not title or not abstract or not published:
            raise ScholarlyStatusIntegrityError("arXiv entry is missing required metadata")
        if len(title) > 1000 or len(abstract) > 100_000:
            raise ScholarlyStatusIntegrityError("arXiv entry metadata is too large")
        published_at = _parse_timestamp(published).isoformat()
        updated_at = _parse_timestamp(updated).isoformat() if updated else published_at
        authors = []
        for author in [item for item in entry if item.tag.rsplit("}", 1)[-1] == "author"][:50]:
            name = _arxiv_text(next((item for item in author if item.tag.rsplit("}", 1)[-1] == "name"), None))
            if not name or len(name) > 200:
                raise ScholarlyStatusIntegrityError("arXiv author metadata is malformed")
            authors.append(name)
        categories = []
        for category in [item for item in entry if item.tag.rsplit("}", 1)[-1] == "category"][:50]:
            term = " ".join(str(category.attrib.get("term", "")).split())
            if term and len(term) <= 100 and term not in categories:
                categories.append(term)
        primary = next(
            (
                " ".join(str(item.attrib.get("term", "")).split())
                for item in entry
                if item.tag.rsplit("}", 1)[-1] == "primary_category"
            ),
            None,
        )
        if primary and primary not in categories:
            categories.insert(0, primary)
        suffix = version or ""
        canonical_id = identifier + suffix
        records.append({
            "arxiv_id": identifier,
            "version": version,
            "title": title,
            "authors": authors,
            "categories": categories,
            "primary_category": primary or None,
            "published_at": published_at,
            "updated_at": updated_at,
            "abs_url": f"https://arxiv.org/abs/{canonical_id}",
            "pdf_url": f"https://arxiv.org/pdf/{canonical_id}.pdf",
            "abstract_sha256": hashlib.sha256(abstract.encode("utf-8")).hexdigest(),
            "abstract_length": len(abstract),
        })
    return {
        "records": records,
        "metadata_sha256": hashlib.sha256(raw).hexdigest(),
        "raw_content_persisted": False,
        "automatic_application": False,
    }


def parse_crossref_update_discovery(
    content: str | bytes,
    requested_types: list[str] | tuple[str, ...] | set[str],
    *,
    rows: int = 100,
) -> dict[str, Any]:
    """Normalize Crossref update discovery without applying any status."""
    raw = content if isinstance(content, bytes) else str(content).encode("utf-8")
    if not raw or len(raw) > 2_000_000:
        raise ScholarlyStatusIntegrityError("Crossref discovery response is empty or too large")
    try:
        body = json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise ScholarlyStatusIntegrityError("Crossref discovery response is not valid JSON") from exc
    if not isinstance(body, dict) or body.get("status") not in {None, "ok"}:
        raise ScholarlyStatusIntegrityError("Crossref discovery response status is not successful")
    message = body.get("message", body)
    if not isinstance(message, dict):
        raise ScholarlyStatusIntegrityError("Crossref discovery message is malformed")
    items = message.get("items", [])
    if not isinstance(items, list):
        raise ScholarlyStatusIntegrityError("Crossref discovery items are malformed")
    try:
        limit = int(rows)
    except (TypeError, ValueError) as exc:
        raise ScholarlyStatusIntegrityError("invalid discovery row limit") from exc
    if not 1 <= limit <= 100 or len(items) > limit:
        raise ScholarlyStatusIntegrityError("Crossref discovery exceeded the requested row limit")
    requested = set(_validated_discovery_types(requested_types))
    records: list[dict[str, Any]] = []
    seen: set[tuple[Any, ...]] = set()

    def append_record(
        *, notice_doi: str | None, affected_doi: str, raw_update: Mapping[str, Any]
    ) -> None:
        update_type = _canonical_discovery_type(raw_update.get("type"))
        if update_type not in requested:
            return
        proposed = _UPDATE_TYPE_STATUS.get(update_type, "unknown")
        source = str(raw_update.get("source"))[:200] if raw_update.get("source") is not None else None
        label = str(raw_update.get("label"))[:500] if raw_update.get("label") is not None else None
        updated_at = _date_value(raw_update.get("updated"))
        key = (notice_doi, affected_doi, update_type, source, label, updated_at)
        if key in seen:
            return
        seen.add(key)
        records.append({
            "notice_doi": notice_doi,
            "affected_doi": affected_doi,
            "update_type": update_type,
            "proposed_integrity_status": proposed,
            "source": source,
            "label": label,
            "updated_at": updated_at,
            "relationship": "update_notice_updates_affected_work",
            "requires_direct_refresh": True,
        })

    for item in items:
        if not isinstance(item, dict):
            raise ScholarlyStatusIntegrityError("Crossref discovery item is malformed")
        raw_item_doi = item.get("DOI") or item.get("doi")
        item_doi = None
        if raw_item_doi is not None:
            try:
                item_doi = normalize_doi(str(raw_item_doi))
            except ScholarlyStatusError:
                item_doi = None
        update_to = item.get("update-to") or item.get("update_to") or []
        if not isinstance(update_to, list):
            raise ScholarlyStatusIntegrityError("Crossref discovery update-to metadata is malformed")
        for update in update_to[:50]:
            if not isinstance(update, dict):
                continue
            raw_affected = update.get("DOI") or update.get("doi") or update.get("id")
            if raw_affected is None:
                continue
            try:
                affected = normalize_doi(str(raw_affected))
            except ScholarlyStatusError:
                continue
            append_record(notice_doi=item_doi, affected_doi=affected, raw_update=update)

        updated_by = item.get("updated-by") or item.get("updated_by") or []
        if not isinstance(updated_by, list):
            raise ScholarlyStatusIntegrityError("Crossref discovery updated-by metadata is malformed")
        if item_doi:
            for update in updated_by[:50]:
                if not isinstance(update, dict):
                    continue
                raw_notice = update.get("DOI") or update.get("doi") or update.get("id")
                notice = None
                if raw_notice is not None:
                    try:
                        notice = normalize_doi(str(raw_notice))
                    except ScholarlyStatusError:
                        notice = None
                append_record(notice_doi=notice, affected_doi=item_doi, raw_update=update)

    records.sort(key=lambda item: (
        item["affected_doi"], item["update_type"], item.get("notice_doi") or "",
        item.get("updated_at") or "",
    ))
    if len(records) > 500:
        raise ScholarlyStatusIntegrityError("Crossref discovery produced too many update records")
    return {
        "records": records,
        "metadata_sha256": hashlib.sha256(raw).hexdigest(),
        "raw_content_persisted": False,
        "automatic_application": False,
    }


def _date_value(value: Any) -> str | None:
    if isinstance(value, str):
        return value[:200]
    if isinstance(value, Mapping):
        for key in ("date-time", "timestamp", "date-parts"):
            if key in value:
                encoded = json.dumps(value[key], sort_keys=True, separators=(",", ":"))
                return encoded[:200]
    return None


def _record_from_update(
    raw_item: Mapping[str, Any],
    *,
    direction: str,
    default_type: str | None = None,
    default_source: str | None = None,
    default_label: str | None = None,
) -> dict[str, Any]:
    raw_doi = raw_item.get("DOI") or raw_item.get("doi") or raw_item.get("id")
    normalized_doi = None
    if raw_doi is not None:
        candidate = str(raw_doi).strip()
        if _DOI_RE.fullmatch(candidate):
            normalized_doi = normalize_doi(candidate)
    update_type = str(raw_item.get("type") or default_type or "unknown")
    update_type = update_type.strip().casefold().replace("-", "_")[:100] or "unknown"
    return {
        "doi": normalized_doi,
        "type": update_type,
        "source": (
            str(raw_item.get("source"))[:200]
            if raw_item.get("source") is not None
            else default_source
        ),
        "updated_at": _date_value(raw_item.get("updated")),
        "label": (
            str(raw_item.get("label"))[:500]
            if raw_item.get("label") is not None
            else default_label
        ),
        "direction": direction,
    }


def parse_crossref_metadata(content: str | bytes, expected_doi: str) -> dict[str, Any]:
    raw = content if isinstance(content, bytes) else str(content).encode("utf-8")
    if not raw or len(raw) > 2_000_000:
        raise ScholarlyStatusIntegrityError("Crossref metadata response is empty or too large")
    try:
        body = json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise ScholarlyStatusIntegrityError("Crossref metadata response is not valid JSON") from exc
    if not isinstance(body, dict) or body.get("status") not in {None, "ok"}:
        raise ScholarlyStatusIntegrityError("Crossref metadata response status is not successful")
    message = body.get("message", body)
    if not isinstance(message, dict):
        raise ScholarlyStatusIntegrityError("Crossref metadata message is malformed")
    observed_doi = normalize_doi(str(message.get("DOI") or message.get("doi") or ""))
    if observed_doi != normalize_doi(expected_doi):
        raise ScholarlyStatusIntegrityError("Crossref response DOI does not match the requested source")

    records: list[dict[str, Any]] = []

    # Current Crossref production metadata uses `updated-by` on the queried
    # work for notices or assertions that update it. These are direct status
    # signals about the requested DOI.
    updated_by = message.get("updated-by") or message.get("updated_by") or []
    if updated_by is None:
        updated_by = []
    if not isinstance(updated_by, list):
        raise ScholarlyStatusIntegrityError("Crossref updated-by metadata is malformed")
    for raw_item in updated_by[:50]:
        if isinstance(raw_item, dict):
            records.append(_record_from_update(
                raw_item,
                direction="updates_queried_work",
            ))

    # `update-to` commonly describes the work that an update notice changes.
    # A direct DOI lookup can therefore be a notice rather than the affected
    # work. Preserve this relationship for human review, but do not silently
    # apply the update type to the queried record itself.
    updates = message.get("update-to") or message.get("update_to") or []
    if updates is None:
        updates = []
    if not isinstance(updates, list):
        raise ScholarlyStatusIntegrityError("Crossref update metadata is malformed")
    for raw_item in updates[:50]:
        if not isinstance(raw_item, dict):
            continue
        if len(records) >= 50:
            break
        records.append(_record_from_update(
            raw_item,
            direction="queried_work_updates_other",
        ))

    # Some metadata producers expose relationship fields instead of update-to.
    relation = message.get("relation")
    if isinstance(relation, dict):
        relation_map = {
            "is-retracted-by": "retraction",
            "is-corrected-by": "correction",
            "is-updated-by": "new_version",
            "is-withdrawn-by": "withdrawal",
            "is-expression-of-concern-by": "expression_of_concern",
            "is-reinstated-by": "reinstatement",
        }
        for key, update_type in relation_map.items():
            values = relation.get(key, [])
            if not isinstance(values, list):
                continue
            for item in values[: max(0, 50 - len(records))]:
                if not isinstance(item, dict):
                    continue
                records.append(_record_from_update(
                    item,
                    direction="updates_queried_work",
                    default_type=update_type,
                    default_source="crossref_relation",
                    default_label=key,
                ))

    direct_records = [
        item for item in records if item["direction"] == "updates_queried_work"
    ]
    direct_statuses = [
        _UPDATE_TYPE_STATUS.get(item["type"], "unknown") for item in direct_records
    ]
    confidence = {
        "retracted": .97,
        "withdrawn": .97,
        "expression_of_concern": .90,
        "corrected": .86,
        "current": .82,
        "unknown": .35,
    }
    title_values = message.get("title") or []
    title = str(title_values[0]) if isinstance(title_values, list) and title_values else str(title_values or "")
    normalized_title = title.strip().casefold()
    title_status = (
        "retracted" if normalized_title.startswith("retracted:")
        else "withdrawn" if normalized_title.startswith("withdrawn:")
        else None
    )
    notes = [
        "The absence of Crossref/Crossmark update metadata is not proof that a work is current.",
        "Metadata provenance supports review but does not by itself establish scientific truth.",
    ]
    if direct_statuses:
        proposed = max(direct_statuses, key=lambda value: _STATUS_SEVERITY[value])
        status_basis = "direct_update"
        status_confidence = confidence[proposed]
    elif title_status:
        proposed = title_status
        status_basis = "title_marker"
        status_confidence = .74
        notes.append(
            "The title carries a retraction/withdrawal prefix without a direct update record; manual review is required."
        )
    elif records:
        proposed = "unknown"
        status_basis = "ambiguous_update"
        status_confidence = .35
        notes.append(
            "Update-to metadata describes a relationship but is not treated as a status assertion about the queried DOI."
        )
    else:
        proposed = "unknown"
        status_basis = "absence_only"
        status_confidence = .25
    if any(item["type"] not in _UPDATE_TYPE_STATUS for item in direct_records):
        notes.append("One or more update types were not recognized and require manual review.")
    update_policy = message.get("update-policy") or message.get("update_policy")
    return {
        "doi": observed_doi,
        "proposed_integrity_status": proposed,
        "status_basis": status_basis,
        "confidence": status_confidence,
        "update_records": records,
        "crossmark": {
            "update_policy_present": bool(update_policy),
            "reported_update_count": len(records),
            "direct_status_signal_count": len(direct_records),
            "ambiguous_update_count": len(records) - len(direct_records),
            "absence_is_not_proof_of_current_status": True,
        },
        "metadata_sha256": hashlib.sha256(raw).hexdigest(),
        "notes": notes,
    }


@dataclass(frozen=True)
class ScholarlyStatusProvider:
    provider_id: str
    mode: str
    status: str
    network_access: bool
    research_provider_id: str
    base_url: str
    authority: str
    description: str


class ScholarlyStatusGateway:
    def __init__(
        self,
        root: str | Path,
        store,
        research_gateway,
        knowledge_engine,
        *,
        enabled_live_providers: set[str] | list[str] | tuple[str, ...] | None = None,
    ) -> None:
        self.root = Path(root).resolve()
        self.store = store
        self.research_gateway = research_gateway
        self.knowledge_engine = knowledge_engine
        config_path = self.root / "config" / "scholarly_status_providers.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        self.default_provider = str(config.get("default_provider", "disabled"))
        enabled = set(enabled_live_providers or [])
        self.providers: dict[str, ScholarlyStatusProvider] = {}
        for raw in config.get("providers", []):
            descriptor = ScholarlyStatusProvider(
                provider_id=str(raw["id"]),
                mode=str(raw.get("mode", "doi_status")),
                status=str(raw["status"]),
                network_access=bool(raw["network_access"]),
                research_provider_id=str(raw["research_provider_id"]),
                base_url=str(raw["base_url"]),
                authority=str(raw["authority"]),
                description=str(raw["description"]),
            )
            if descriptor.network_access and descriptor.provider_id in enabled:
                descriptor = replace(descriptor, status="available")
            self.providers[descriptor.provider_id] = descriptor
        if self.default_provider not in self.providers:
            raise ScholarlyStatusError("default scholarly-status provider is unknown")

    def status(self) -> dict[str, Any]:
        return {
            "default_provider": self.default_provider,
            "providers": [
                {
                    "provider_id": item.provider_id,
                    "mode": item.mode,
                    "status": item.status,
                    "network_access": item.network_access,
                    "research_provider_id": item.research_provider_id,
                    "authority": item.authority,
                    "description": item.description,
                    "raw_content_persisted": False,
                    "silent_application": False,
                }
                for item in sorted(self.providers.values(), key=lambda value: value.provider_id)
            ],
        }

    def _source(self, source_id: str) -> dict[str, Any]:
        row = self.store.get(source_id)
        if not row or row["object_type"] != "knowledge_source":
            raise ScholarlyStatusError("knowledge source not found")
        if not row["payload"].get("doi"):
            raise ScholarlyStatusError("knowledge source has no DOI")
        return row

    def refresh(
        self,
        source_id: str,
        grant_id: str,
        *,
        actor: str,
        provider_id: str | None = None,
        use_cache: bool = True,
    ) -> str:
        source = self._source(source_id)
        selected = provider_id or self.default_provider
        descriptor = self.providers.get(selected)
        if descriptor is None:
            raise ScholarlyStatusProviderUnavailable("scholarly-status provider is unknown")
        if descriptor.status != "available":
            raise ScholarlyStatusProviderUnavailable("scholarly-status provider is disabled")
        if descriptor.mode != "doi_status":
            raise ScholarlyStatusProviderUnavailable(
                "provider is not a DOI scholarly-status provider"
            )
        doi = normalize_doi(source["payload"]["doi"])
        url = crossref_work_url(descriptor.base_url, doi)
        result = self.research_gateway.fetch(
            url,
            grant_id,
            actor=actor,
            provider_id=descriptor.research_provider_id,
            use_cache=use_cache,
        )
        document = result["document"]
        parsed = parse_crossref_metadata(document["content"], doi)
        previous = source["payload"].get("integrity_status", "unknown")
        payload = {
            "source_id": source_id,
            "doi": doi,
            "provider_id": selected,
            "research_provider_id": descriptor.research_provider_id,
            "grant_id": grant_id,
            "fetch_record_id": result["fetch_record_id"],
            "request_record_id": result["request_record_id"],
            "observed_at": utc_now(),
            "previous_integrity_status": previous if previous in _INTEGRITY else "unknown",
            "proposed_integrity_status": parsed["proposed_integrity_status"],
            "status_basis": parsed["status_basis"],
            "update_records": parsed["update_records"],
            "status": "pending_review",
            "confidence": parsed["confidence"],
            "crossmark": parsed["crossmark"],
            "metadata_sha256": parsed["metadata_sha256"],
            "raw_content_persisted": False,
            "notes": parsed["notes"],
            "reviewed_at": None,
            "reviewed_by": None,
            "applied_verification_id": None,
            "propagation": {"claims": [], "units": [], "digests": []},
        }
        # De-duplicate a still-pending observation generated from identical metadata.
        for row in self.store.query(
            ["scholarly_status_observation"], max_sensitivity="ordinary", limit=5000
        ):
            current = row["payload"]
            if (
                current.get("source_id") == source_id
                and current.get("provider_id") == selected
                and current.get("metadata_sha256") == payload["metadata_sha256"]
                and current.get("status") == "pending_review"
            ):
                return row["id"]
        oid = self.store.put(
            "scholarly_status_observation", payload,
            sensitivity="ordinary", privacy_mode="normal", actor=actor,
        )
        self.store.link(source_id, oid, "produced", actor=actor)
        self.store.link(result["fetch_record_id"], oid, "supports", actor=actor)
        return oid

    def _provider(self, provider_id: str | None) -> ScholarlyStatusProvider:
        selected = provider_id or self.default_provider
        descriptor = self.providers.get(selected)
        if descriptor is None:
            raise ScholarlyStatusProviderUnavailable("scholarly-status provider is unknown")
        if descriptor.status != "available":
            raise ScholarlyStatusProviderUnavailable("scholarly-status provider is disabled")
        return descriptor

    def _watchlist_grant(
        self, grant_id: str, descriptor: ScholarlyStatusProvider, *, actor: str
    ) -> dict[str, Any]:
        grant = self.research_gateway._grant(grant_id, actor)
        if descriptor.research_provider_id not in set(grant.get("provider_ids", [])):
            raise ScholarlyStatusError("watchlist grant does not allow this research provider")
        from .research import domain_allowed
        hostname = urlsplit(descriptor.base_url).hostname
        if not hostname or not domain_allowed(hostname, grant.get("allowed_domains", [])):
            raise ScholarlyStatusError(
                f"watchlist grant does not allow {hostname or 'the provider domain'}"
            )
        return grant

    def discover(
        self,
        grant_id: str,
        *,
        actor: str,
        provider_id: str | None = None,
        update_types: list[str] | tuple[str, ...] = ("retraction",),
        from_index_date: str | None = None,
        until_index_date: str | None = None,
        rows: int = 100,
        use_cache: bool = True,
    ) -> str:
        if actor != "source_verifier":
            raise ScholarlyStatusError("only the source verifier may discover scholarly updates")
        descriptor = self._provider(provider_id)
        if descriptor.mode != "doi_status":
            raise ScholarlyStatusError("provider is not a DOI update-discovery provider")
        self._watchlist_grant(grant_id, descriptor, actor=actor)
        normalized_types = _validated_discovery_types(update_types)
        url = crossref_update_query_url(
            descriptor.base_url,
            normalized_types,
            from_index_date=from_index_date,
            until_index_date=until_index_date,
            rows=rows,
        )
        result = self.research_gateway.fetch(
            url,
            grant_id,
            actor=actor,
            provider_id=descriptor.research_provider_id,
            use_cache=use_cache,
        )
        parsed = parse_crossref_update_discovery(
            result["document"]["content"], normalized_types, rows=rows
        )
        payload = {
            "provider_id": descriptor.provider_id,
            "research_provider_id": descriptor.research_provider_id,
            "grant_id": grant_id,
            "request_record_id": result["request_record_id"],
            "fetch_record_id": result["fetch_record_id"],
            "query": {
                "update_types": normalized_types,
                "from_index_date": from_index_date,
                "until_index_date": until_index_date,
                "rows": int(rows),
            },
            "records": parsed["records"],
            "metadata_sha256": parsed["metadata_sha256"],
            "status": "observed",
            "observed_at": utc_now(),
            "raw_content_persisted": False,
            "automatic_application": False,
        }
        for row in self.store.query(
            ["scholarly_update_discovery"], max_sensitivity="ordinary", limit=5000
        ):
            current = row["payload"]
            if (
                current.get("provider_id") == descriptor.provider_id
                and current.get("metadata_sha256") == payload["metadata_sha256"]
                and current.get("query") == payload["query"]
                and current.get("status") in {"observed", "matched"}
            ):
                return row["id"]
        oid = self.store.put(
            "scholarly_update_discovery", payload,
            sensitivity="ordinary", privacy_mode="normal", actor=actor,
        )
        self.store.link(result["fetch_record_id"], oid, "supports", actor=actor)
        return oid

    def discover_publications(
        self,
        grant_id: str,
        *,
        actor: str,
        query: str,
        provider_id: str | None = None,
        max_results: int = 100,
        from_submitted_at: str | None = None,
        until_submitted_at: str | None = None,
        use_cache: bool = True,
    ) -> str:
        if actor != "source_verifier":
            raise ScholarlyStatusError("only the source verifier may discover arXiv publications")
        descriptor = self._provider(provider_id)
        if descriptor.mode != "arxiv_publications":
            raise ScholarlyStatusError("provider is not an arXiv publication provider")
        self._watchlist_grant(grant_id, descriptor, actor=actor)
        normalized_query = _validated_arxiv_query(query)
        url = arxiv_query_url(
            descriptor.base_url,
            normalized_query,
            max_results=max_results,
            from_submitted_at=from_submitted_at,
            until_submitted_at=until_submitted_at,
        )
        result = self.research_gateway.fetch(
            url,
            grant_id,
            actor=actor,
            provider_id=descriptor.research_provider_id,
            use_cache=use_cache,
        )
        parsed = parse_arxiv_feed(result["document"]["content"], max_results=max_results)
        payload = {
            "provider_id": descriptor.provider_id,
            "research_provider_id": descriptor.research_provider_id,
            "grant_id": grant_id,
            "request_record_id": result["request_record_id"],
            "fetch_record_id": result["fetch_record_id"],
            "query": {
                "search_query": normalized_query,
                "from_submitted_at": from_submitted_at,
                "until_submitted_at": until_submitted_at,
                "max_results": int(max_results),
                "sort_by": "submittedDate",
                "sort_order": "descending",
            },
            "records": parsed["records"],
            "metadata_sha256": parsed["metadata_sha256"],
            "status": "observed",
            "observed_at": utc_now(),
            "raw_content_persisted": False,
            "automatic_application": False,
        }
        for row in self.store.query(
            ["scholarly_publication_discovery"], max_sensitivity="ordinary", limit=5000
        ):
            current = row["payload"]
            if (
                current.get("provider_id") == descriptor.provider_id
                and current.get("metadata_sha256") == payload["metadata_sha256"]
                and current.get("query") == payload["query"]
                and current.get("status") in {"observed", "matched"}
            ):
                return row["id"]
        oid = self.store.put(
            "scholarly_publication_discovery", payload,
            sensitivity="ordinary", privacy_mode="normal", actor=actor,
        )
        self.store.link(result["fetch_record_id"], oid, "supports", actor=actor)
        return oid

    def create_watchlist(
        self,
        title: str,
        source_ids: list[str],
        grant_id: str,
        *,
        principal: str | None,
        provider_id: str | None = None,
        update_types: list[str] | tuple[str, ...] = (
            "retraction", "correction", "expression_of_concern", "withdrawal"
        ),
        refresh_interval_days: int = 7,
        max_sources_per_run: int = 25,
        use_discovery_query: bool = True,
        mode: str = "doi_status",
        publication_query: str | None = None,
        publication_lookback_days: int = 7,
        actor: str = "user",
    ) -> str:
        if principal != "user":
            raise PermissionError("explicit user authorization required")
        title_value = " ".join(str(title).split())
        if not 1 <= len(title_value) <= 500:
            raise ScholarlyStatusError("watchlist title is empty or too long")
        ids = list(dict.fromkeys(map(str, source_ids)))
        if len(ids) > 500:
            raise ScholarlyStatusError("watchlist source count is outside safe bounds")
        descriptor = self._provider(provider_id)
        self._watchlist_grant(grant_id, descriptor, actor="source_verifier")
        if mode not in {"doi_status", "arxiv_publications"}:
            raise ScholarlyStatusError("invalid scholarly watchlist mode")
        if descriptor.mode != mode:
            raise ScholarlyStatusError("watchlist mode does not match the selected provider")
        if mode == "doi_status":
            if not 1 <= len(ids) <= 500:
                raise ScholarlyStatusError("DOI watchlists require at least one source")
            for source_id in ids:
                row = self.store.get(source_id)
                if not row or row["object_type"] != "knowledge_source":
                    raise ScholarlyStatusError("watchlist contains an unknown knowledge source")
                if row["privacy_mode"] == "sealed":
                    raise ScholarlyStatusError("sealed sources cannot be placed on a watchlist")
                if not row["payload"].get("doi"):
                    raise ScholarlyStatusError("watchlist sources must have a DOI")
                normalize_doi(row["payload"]["doi"])
            normalized_query = None
            lookback_days = None
            normalized_types = _validated_discovery_types(update_types)
        else:
            if ids:
                raise ScholarlyStatusError("arXiv publication watchlists cannot contain DOI sources")
            normalized_query = _validated_arxiv_query(publication_query or "")
            try:
                lookback_days = int(publication_lookback_days)
            except (TypeError, ValueError) as exc:
                raise ScholarlyStatusError("invalid arXiv publication lookback") from exc
            if not 1 <= lookback_days <= 365:
                raise ScholarlyStatusError("arXiv publication lookback is outside safe bounds")
            normalized_types = []
        interval = int(refresh_interval_days)
        maximum = int(max_sources_per_run)
        if not 1 <= interval <= 365:
            raise ScholarlyStatusError("watchlist refresh interval is outside safe bounds")
        if not 1 <= maximum <= 100:
            raise ScholarlyStatusError("watchlist run limit is outside safe bounds")
        now = utc_now()
        payload = {
            "title": title_value,
            "source_ids": ids,
            "provider_id": descriptor.provider_id,
            "mode": mode,
            "grant_id": grant_id,
            "update_types": normalized_types,
            "publication_query": normalized_query,
            "publication_lookback_days": lookback_days,
            "refresh_interval_days": interval,
            "max_sources_per_run": maximum,
            "status": "active",
            "next_due_at": now,
            "last_run_at": None,
            "last_run_id": None,
            "created_at": now,
            "updated_at": now,
            "created_by": actor,
            "policy": {
                "use_discovery_query": bool(use_discovery_query),
                "direct_refresh_required": True,
                "human_review_required": True,
                "automatic_application": False,
                "absence_is_current": False,
            },
        }
        oid = self.store.put(
            "scholarly_watchlist", payload,
            sensitivity="private", privacy_mode="private", actor=actor,
        )
        for source_id in ids:
            self.store.link(oid, source_id, "watches", actor=actor)
        return oid

    def set_watchlist_status(
        self,
        watchlist_id: str,
        status: str,
        *,
        principal: str | None,
        actor: str = "user",
    ) -> str:
        if principal != "user":
            raise PermissionError("explicit user authorization required")
        if status not in {"active", "paused", "retired"}:
            raise ScholarlyStatusError("invalid watchlist status")
        row = self.store.get(watchlist_id)
        if not row or row["object_type"] != "scholarly_watchlist":
            raise ScholarlyStatusError("scholarly watchlist not found")
        payload = dict(row["payload"])
        payload["status"] = status
        payload["updated_at"] = utc_now()
        payload["next_due_at"] = utc_now() if status == "active" else None
        return self.store.put(
            "scholarly_watchlist", payload, object_id=watchlist_id,
            sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"], actor=actor,
        )

    def watchlists(self, *, limit: int = 500) -> list[dict[str, Any]]:
        return self.store.query(
            ["scholarly_watchlist"], max_sensitivity="private",
            privacy_modes=("normal", "private"), limit=limit,
        )

    def refresh_watchlist(
        self,
        watchlist_id: str,
        *,
        actor: str,
        force: bool = False,
        max_sources: int | None = None,
        from_index_date: str | None = None,
        until_index_date: str | None = None,
        from_submitted_at: str | None = None,
        until_submitted_at: str | None = None,
        use_cache: bool = True,
    ) -> dict[str, Any]:
        if actor != "source_verifier":
            raise ScholarlyStatusError("only the source verifier may refresh a scholarly watchlist")
        row = self.store.get(watchlist_id)
        if not row or row["object_type"] != "scholarly_watchlist":
            raise ScholarlyStatusError("scholarly watchlist not found")
        config = dict(row["payload"])
        if config["status"] != "active":
            raise ScholarlyStatusError("scholarly watchlist is not active")
        now_dt = datetime.now(timezone.utc)
        if not force and config.get("next_due_at") and _parse_timestamp(config["next_due_at"]) > now_dt:
            raise ScholarlyStatusError("scholarly watchlist is not due")
        descriptor = self._provider(config["provider_id"])
        self._watchlist_grant(config["grant_id"], descriptor, actor=actor)
        started = utc_now()
        mode = config.get("mode", "doi_status")
        if mode == "arxiv_publications":
            return self._refresh_publication_watchlist(
                watchlist_id,
                row=row,
                config=config,
                descriptor=descriptor,
                actor=actor,
                force=force,
                max_sources=max_sources,
                from_submitted_at=from_submitted_at,
                until_submitted_at=until_submitted_at,
                use_cache=use_cache,
                started=started,
                now_dt=now_dt,
            )
        if mode != "doi_status":
            raise ScholarlyStatusError("scholarly watchlist mode is unsupported")
        discovery_id = None
        discovery_status = "not_requested"
        discovery_error_class = None
        matched: set[str] = set()
        if config["policy"].get("use_discovery_query"):
            try:
                discovery_id = self.discover(
                    config["grant_id"], actor=actor, provider_id=descriptor.provider_id,
                    update_types=config["update_types"], from_index_date=from_index_date,
                    until_index_date=until_index_date, rows=100, use_cache=use_cache,
                )
                discovery_status = "completed"
                discovery = self.store.get(discovery_id)
                affected = {item["affected_doi"] for item in discovery["payload"].get("records", [])}
                for source_id in config["source_ids"]:
                    source = self._source(source_id)
                    if normalize_doi(source["payload"]["doi"]) in affected:
                        matched.add(source_id)
                discovery_payload = dict(discovery["payload"])
                if matched:
                    discovery_payload["status"] = "matched"
                    self.store.put(
                        "scholarly_update_discovery", discovery_payload,
                        object_id=discovery_id, sensitivity=discovery["sensitivity"],
                        privacy_mode=discovery["privacy_mode"], actor=actor,
                    )
            except Exception as exc:
                # Discovery is advisory. A failed global query must not suppress
                # the stricter direct DOI refreshes that actually create reviewable
                # status observations.
                discovery_status = "failed"
                discovery_error_class = type(exc).__name__[:200]
        ordered = list(dict.fromkeys(
            sorted(matched) + [sid for sid in config["source_ids"] if sid not in matched]
        ))
        configured_max = int(config["max_sources_per_run"])
        requested_max = configured_max if max_sources is None else int(max_sources)
        if not 1 <= requested_max <= 100:
            raise ScholarlyStatusError("watchlist run limit is outside safe bounds")
        selected_sources = ordered[: min(configured_max, requested_max)]
        observations: list[str] = []
        skipped: list[dict[str, Any]] = []
        attempted: list[str] = []
        for source_id in selected_sources:
            attempted.append(source_id)
            try:
                observations.append(self.refresh(
                    source_id,
                    config["grant_id"],
                    actor=actor,
                    provider_id=descriptor.provider_id,
                    use_cache=use_cache,
                ))
            except Exception as exc:
                skipped.append({
                    "source_id": source_id,
                    "reason": "direct scholarly-status refresh failed; review the research audit",
                    "error_class": type(exc).__name__[:200],
                })
        status = (
            "completed" if observations and not skipped
            else "partial" if observations
            else "failed"
        )
        completed = utc_now()
        payload = {
            "watchlist_id": watchlist_id,
            "provider_id": descriptor.provider_id,
            "grant_id": config["grant_id"],
            "status": status,
            "source_ids_attempted": attempted,
            "observation_ids": list(dict.fromkeys(observations)),
            "discovery_id": discovery_id,
            "discovery_status": discovery_status,
            "discovery_error_class": discovery_error_class,
            "matched_source_ids": sorted(matched),
            "skipped": skipped,
            "started_at": started,
            "completed_at": completed,
            "raw_content_persisted": False,
            "automatic_application": False,
            "initiated_by": actor,
        }
        run_id = self.store.put(
            "scholarly_watchlist_run", payload,
            sensitivity="private", privacy_mode="private", actor=actor,
        )
        self.store.link(watchlist_id, run_id, "has_run", actor=actor)
        for observation_id in payload["observation_ids"]:
            self.store.link(run_id, observation_id, "produced", actor=actor)
        next_due = (now_dt + timedelta(days=int(config["refresh_interval_days"]))).isoformat()
        config.update(
            last_run_at=completed,
            last_run_id=run_id,
            next_due_at=next_due,
            updated_at=completed,
        )
        self.store.put(
            "scholarly_watchlist", config, object_id=watchlist_id,
            sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"], actor=actor,
        )
        return {
            "run_id": run_id,
            "status": status,
            "observation_ids": payload["observation_ids"],
            "discovery_id": discovery_id,
            "discovery_status": discovery_status,
            "discovery_error_class": discovery_error_class,
            "matched_source_ids": payload["matched_source_ids"],
            "skipped": skipped,
            "automatic_application": False,
        }

    def _refresh_publication_watchlist(
        self,
        watchlist_id: str,
        *,
        row: dict[str, Any],
        config: dict[str, Any],
        descriptor: ScholarlyStatusProvider,
        actor: str,
        force: bool,
        max_sources: int | None,
        from_submitted_at: str | None,
        until_submitted_at: str | None,
        use_cache: bool,
        started: str,
        now_dt: datetime,
    ) -> dict[str, Any]:
        del force  # due/active validation is handled by the common entrypoint
        configured_max = int(config["max_sources_per_run"])
        requested_max = configured_max if max_sources is None else int(max_sources)
        if not 1 <= requested_max <= 100:
            raise ScholarlyStatusError("watchlist run limit is outside safe bounds")
        if from_submitted_at is None:
            previous = config.get("last_run_at")
            if previous:
                from_submitted_at = previous
            else:
                from_submitted_at = (
                    now_dt - timedelta(days=int(config.get("publication_lookback_days") or 7))
                ).isoformat()
        if until_submitted_at is None:
            until_submitted_at = now_dt.isoformat()
        discovery_id = None
        discovery_status = "completed"
        discovery_error_class = None
        publication_ids: list[str] = []
        status = "completed"
        try:
            discovery_id = self.discover_publications(
                config["grant_id"],
                actor=actor,
                provider_id=descriptor.provider_id,
                query=config["publication_query"],
                max_results=min(configured_max, requested_max),
                from_submitted_at=from_submitted_at,
                until_submitted_at=until_submitted_at,
                use_cache=use_cache,
            )
            discovery = self.store.get(discovery_id)
            publication_ids = [
                record["arxiv_id"] + (record.get("version") or "")
                for record in discovery["payload"].get("records", [])
            ]
        except Exception as exc:
            status = "failed"
            discovery_status = "failed"
            discovery_error_class = type(exc).__name__[:200]
        completed = utc_now()
        payload = {
            "watchlist_id": watchlist_id,
            "provider_id": descriptor.provider_id,
            "mode": "arxiv_publications",
            "grant_id": config["grant_id"],
            "status": status,
            "source_ids_attempted": [],
            "observation_ids": [],
            "discovery_id": None,
            "publication_discovery_id": discovery_id,
            "publication_ids": publication_ids,
            "discovery_status": discovery_status,
            "discovery_error_class": discovery_error_class,
            "matched_source_ids": [],
            "skipped": [],
            "started_at": started,
            "completed_at": completed,
            "raw_content_persisted": False,
            "automatic_application": False,
            "initiated_by": actor,
        }
        run_id = self.store.put(
            "scholarly_watchlist_run", payload,
            sensitivity="private", privacy_mode="private", actor=actor,
        )
        self.store.link(watchlist_id, run_id, "has_run", actor=actor)
        if discovery_id:
            self.store.link(run_id, discovery_id, "produced", actor=actor)
        next_due = (now_dt + timedelta(days=int(config["refresh_interval_days"]))).isoformat()
        config.update(
            last_run_at=completed,
            last_run_id=run_id,
            next_due_at=next_due,
            updated_at=completed,
        )
        self.store.put(
            "scholarly_watchlist", config, object_id=watchlist_id,
            sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"], actor=actor,
        )
        return {
            "run_id": run_id,
            "status": status,
            "observation_ids": [],
            "discovery_id": None,
            "publication_discovery_id": discovery_id,
            "publication_ids": publication_ids,
            "publication_count": len(publication_ids),
            "discovery_status": discovery_status,
            "discovery_error_class": discovery_error_class,
            "matched_source_ids": [],
            "skipped": [],
            "automatic_application": False,
        }

    def _propagate(
        self,
        source_id: str,
        verification_id: str,
        integrity_status: str,
        *,
        actor: str,
    ) -> dict[str, list[str]]:
        claim_ids: set[str] = set()
        for evidence in self.store.query(
            ["claim_evidence"], max_sensitivity="ordinary", limit=10000
        ):
            if evidence["payload"].get("source_id") != source_id:
                continue
            payload = dict(evidence["payload"])
            payload["verification_id"] = verification_id
            self.store.put(
                "claim_evidence", payload, object_id=evidence["id"],
                sensitivity=evidence["sensitivity"], privacy_mode=evidence["privacy_mode"],
                actor=actor,
            )
            claim_ids.add(payload["claim_id"])
        for claim_id in sorted(claim_ids):
            self.knowledge_engine.finalize_claim(claim_id, actor=actor)

        unit_ids: set[str] = set()
        for unit in self.store.query(
            ["knowledge_unit"], max_sensitivity="ordinary", limit=10000
        ):
            if not any(oid in claim_ids for oid in unit["payload"].get("claim_ids", [])):
                continue
            payload = dict(unit["payload"])
            gate = dict(payload["publication_gate"])
            reason = f"supporting source status changed to {integrity_status}"
            gate["ready"] = False
            gate["reasons"] = sorted(set(list(gate.get("reasons", [])) + [reason]))
            payload["publication_gate"] = gate
            payload["freshness_status"] = "stale"
            payload["status"] = "stale"
            self.store.put(
                "knowledge_unit", payload, object_id=unit["id"],
                sensitivity=unit["sensitivity"], privacy_mode=unit["privacy_mode"],
                actor=actor,
            )
            unit_ids.add(unit["id"])

        digest_ids: set[str] = set()
        for digest in self.store.query(
            ["knowledge_digest"], max_sensitivity="ordinary", limit=10000
        ):
            data = dict(digest["payload"]["data"])
            if not any(oid in unit_ids for oid in data.get("unit_ids", [])):
                continue
            payload = dict(digest["payload"])
            uncertainty = list(data.get("uncertainty", []))
            uncertainty.append(
                f"A supporting scholarly source now has integrity status: {integrity_status}."
            )
            data["uncertainty"] = sorted(set(uncertainty))
            payload["data"] = data
            payload["status"] = "stale"
            payload["updated_at"] = utc_now()
            self.store.put(
                "knowledge_digest", payload, object_id=digest["id"],
                sensitivity=digest["sensitivity"], privacy_mode=digest["privacy_mode"],
                actor=actor,
            )
            digest_ids.add(digest["id"])
        return {
            "claims": sorted(claim_ids),
            "units": sorted(unit_ids),
            "digests": sorted(digest_ids),
        }

    def review(
        self,
        observation_id: str,
        decision: str,
        *,
        actor: str = "source_verifier",
        notes: list[str] | None = None,
    ) -> dict[str, Any]:
        if actor != "source_verifier":
            raise ScholarlyStatusError("only the source verifier may review scholarly status")
        row = self.store.get(observation_id)
        if not row or row["object_type"] != "scholarly_status_observation":
            raise ScholarlyStatusError("scholarly status observation not found")
        if row["payload"].get("status") != "pending_review":
            raise ScholarlyStatusError("scholarly status observation is not pending review")
        if decision not in {"apply", "dismiss", "defer"}:
            raise ScholarlyStatusError("unknown scholarly status review decision")
        payload = dict(row["payload"])
        payload["reviewed_at"] = utc_now()
        payload["reviewed_by"] = actor
        payload["notes"] = list(payload.get("notes", [])) + [str(item) for item in (notes or [])]
        if decision == "dismiss":
            payload["status"] = "dismissed"
        elif decision == "defer":
            payload["status"] = "deferred"
        else:
            source = self._source(payload["source_id"])
            previous = source["payload"].get("integrity_status", "unknown")
            proposed = payload["proposed_integrity_status"]
            if proposed == "unknown":
                raise ScholarlyStatusIntegrityError(
                    "an unknown or ambiguous observation cannot change canonical source status"
                )
            if _STATUS_SEVERITY[proposed] < _STATUS_SEVERITY.get(previous, 0):
                raise ScholarlyStatusIntegrityError(
                    "metadata review cannot downgrade or clear a prior integrity warning"
                )
            if proposed == "current" and payload.get("status_basis") != "direct_update":
                raise ScholarlyStatusIntegrityError(
                    "absence of reported updates cannot promote a source to current"
                )
            source_payload = dict(source["payload"])
            source_payload["integrity_status"] = proposed
            metadata = dict(source_payload.get("metadata", {}))
            metadata["last_scholarly_status_observation_id"] = observation_id
            metadata["last_scholarly_status_observed_at"] = payload["observed_at"]
            metadata["last_scholarly_status_provider"] = payload["provider_id"]
            source_payload["metadata"] = metadata
            self.store.put(
                "knowledge_source", source_payload, object_id=source["id"],
                sensitivity=source["sensitivity"], privacy_mode=source["privacy_mode"],
                actor=actor,
            )
            latest = self.knowledge_engine.latest_verification(source["id"])
            kwargs: dict[str, Any] = {
                "integrity_status": proposed,
                "method": "metadata",
                "actor": actor,
                "notes": [
                    f"Applied reviewed {payload['provider_id']} observation {observation_id}."
                ],
                "limitations": [
                    "Crossref/Crossmark metadata is authoritative provenance for registered updates but may be incomplete; absence of an update is not proof of currency."
                ],
            }
            if latest:
                latest_payload = latest["payload"]
                kwargs["dimensions"] = dict(latest_payload["dimensions"])
                kwargs["freshness_class"] = latest_payload["freshness"]["class"]
                kwargs["stale_after_days"] = latest_payload["freshness"]["stale_after_days"]
            verification_id = self.knowledge_engine.verify_source(source["id"], **kwargs)
            propagation = (
                self._propagate(source["id"], verification_id, proposed, actor=actor)
                if proposed != "current" else {"claims": [], "units": [], "digests": []}
            )
            payload["status"] = "applied"
            payload["applied_verification_id"] = verification_id
            payload["propagation"] = propagation
        self.store.put(
            "scholarly_status_observation", payload, object_id=observation_id,
            sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"],
            actor=actor,
        )
        return {
            "observation_id": observation_id,
            "status": payload["status"],
            "applied_verification_id": payload["applied_verification_id"],
            "propagation": payload["propagation"],
        }

    def candidates(self, *, limit: int = 500) -> list[dict[str, Any]]:
        latest_by_source: dict[str, dict[str, Any]] = {}
        for row in self.store.query(
            ["scholarly_status_observation"], max_sensitivity="ordinary", limit=5000
        ):
            source_id = row["payload"]["source_id"]
            current = latest_by_source.get(source_id)
            if current is None or row["payload"]["observed_at"] > current["payload"]["observed_at"]:
                latest_by_source[source_id] = row
        output = []
        for source in self.store.query(
            ["knowledge_source"], max_sensitivity="ordinary", limit=5000
        ):
            doi = source["payload"].get("doi")
            if not doi:
                continue
            latest = latest_by_source.get(source["id"])
            verification = self.knowledge_engine.latest_verification(source["id"])
            due_at = verification["payload"]["freshness"].get("review_due_at") if verification else None
            output.append({
                "source_id": source["id"],
                "title": source["payload"]["title"],
                "doi": normalize_doi(doi),
                "integrity_status": source["payload"].get("integrity_status", "unknown"),
                "last_observation_id": latest["id"] if latest else None,
                "last_observed_at": latest["payload"]["observed_at"] if latest else None,
                "pending_review": bool(latest and latest["payload"].get("status") == "pending_review"),
                "verification_review_due_at": due_at,
            })
        return sorted(
            output,
            key=lambda item: (
                not item["pending_review"],
                item["last_observed_at"] is not None,
                item["last_observed_at"] or "",
                item["title"].casefold(),
            ),
        )[: int(limit)]
