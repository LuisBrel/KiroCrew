"""Hugging Face model-discovery fetcher (keyless).

Reads the public model listing:

    https://huggingface.co/api/models?search=<q>&sort=lastModified&direction=-1

Ported from the retired world-updates wrapper -- it was that skill's one
discovery source the brief did not already have.

Sorting by ``lastModified`` (not ``downloads``) does two things: it ranks by
"what changed recently", which is the brief's whole premise, and it is the form
that makes the API return the ``lastModified`` field at all -- the plain
downloads-sorted listing omits it, which silently disabled the recency window.

No credential is required: the public listing serves without one.

Every item is untrusted content and goes through the quarantine pipeline (SI-1).
Nothing is written to disk.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from engine.brief.fetchers.base import FetchedItem
from engine.brief.textutil import strip_html

API_URL = "https://huggingface.co/api/models"


def _iso(value: object) -> str | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return (parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)).isoformat()


def _summary(pipeline: str, downloads: int, likes: int, modified: str | None) -> str:
    bits = []
    if pipeline:
        bits.append("pipeline: " + pipeline)
    if downloads:
        bits.append("downloads: " + format(downloads, ","))
    if likes:
        bits.append("likes: " + format(likes, ","))
    if modified:
        bits.append("updated: " + modified[:10])
    return " \u00b7 ".join(bits)


def parse_models_payload(
    payload: object,
    *,
    cutoff: datetime,
    seen: set[str] | None = None,
    query: str = "",
    author: str = "",
) -> list[FetchedItem]:
    """Items from one /api/models JSON payload (offline / fixture path). Never raises.

    Shared by the query listing below and the lab-organisation collector
    (``author=<org>``, G10), which reads the same endpoint and shape.
    """
    seen = set() if seen is None else seen
    out: list[FetchedItem] = []
    if not isinstance(payload, list):
        return out
    for item in payload:
        if not isinstance(item, dict) or not item.get("id"):
            continue
        model_id = str(item["id"]).strip()
        if not model_id or model_id in seen:
            continue
        seen.add(model_id)
        modified = _iso(item.get("lastModified"))
        if modified and datetime.fromisoformat(modified) < cutoff:
            continue
        downloads = int(item.get("downloads") or 0)
        likes = int(item.get("likes") or 0)
        pipeline = str(item.get("pipeline_tag") or "")
        url = "https://huggingface.co/" + model_id
        raw = {
            "provider": "huggingface",
            "category": "ai",
            "published_at": modified,
            "downloads": downloads,
            "likes": likes,
            "pipeline_tag": pipeline,
            "tags": [str(t) for t in (item.get("tags") or [])][:8],
            "query": query,
        }
        if author:
            raw["author"] = author
        out.append(FetchedItem(
            source_type="huggingface",
            source_ref=url,
            title=strip_html(model_id),
            text=model_id + "\n\n" + _summary(pipeline, downloads, likes, modified),
            links=[(model_id, url)],
            raw=raw,
        ))
    return out


async def fetch_huggingface_live(
    queries: list[str],
    *,
    max_items: int = 15,
    since_days: int = 30,
    sort: str = "lastModified",
) -> list[FetchedItem]:
    """Recently-updated models matching the queries, newest first."""
    import httpx

    cutoff = datetime.now(UTC) - timedelta(days=max(1, int(since_days)))
    limit = max(1, min(int(max_items), 100))

    out: list[FetchedItem] = []
    seen: set[str] = set()
    async with httpx.AsyncClient(timeout=30) as client:
        for query in queries:
            try:
                resp = await client.get(API_URL, params={
                    "search": query, "sort": sort, "direction": "-1", "limit": limit,
                })
                if resp.status_code != 200:
                    continue
                payload = resp.json()
            except Exception:
                continue
            out.extend(parse_models_payload(payload, cutoff=cutoff, seen=seen, query=query))
    out.sort(key=lambda i: str((i.raw or {}).get("published_at") or ""), reverse=True)
    return out[:limit]
