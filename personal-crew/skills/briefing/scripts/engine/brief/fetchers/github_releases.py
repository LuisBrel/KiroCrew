"""GitHub releases fetcher: each watched repository's public ``releases.atom``.

    https://github.com/<owner>/<repo>/releases.atom

A free, keyless, read-only Atom feed (fetch rule W9-D2). Each entry is one
release: tag title, release-notes HTML, link and update time. Parsed with the
standard library so it needs no feedparser.

Release notes are untrusted text and go through quarantine like every source
(SI-1). The item is anchored to github.com, a primary-source domain.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Any

from engine.brief.fetchers.base import FetchedItem
from engine.brief.textutil import strip_html

RELEASES_FEED = "https://github.com/{repo}/releases.atom"
_ATOM = {"a": "http://www.w3.org/2005/Atom"}
_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def is_repo_slug(value: str) -> bool:
    """True for ``owner/repo`` with GitHub's allowed characters and nothing else."""
    text = (value or "").strip()
    return bool(_REPO_RE.match(text)) and ".." not in text


def release_feed_url(repo: str) -> str:
    """The public Atom URL for ``owner/repo``; raises ValueError for anything else."""
    if not is_repo_slug(repo):
        raise ValueError(f"not an owner/repo slug: {repo!r}")
    return RELEASES_FEED.format(repo=repo.strip())


def fetch_github_releases_from_xml(xml_bytes: bytes, repo: str, max_items: int = 3) -> list[FetchedItem]:
    """Parse one repository's releases.atom (offline / fixture path). Never raises."""
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return []
    feed_url = release_feed_url(repo) if is_repo_slug(repo) else None
    items: list[FetchedItem] = []
    for entry in root.findall("a:entry", _ATOM)[: max(0, max_items)]:
        tag = strip_html(entry.findtext("a:title", "", _ATOM) or "").strip()
        link_el = entry.find("a:link", _ATOM)
        href = ((link_el.get("href") if link_el is not None else "") or "").strip()
        updated = (entry.findtext("a:updated", "", _ATOM) or "").strip() or None
        notes = strip_html(entry.findtext("a:content", "", _ATOM) or "").strip()
        if not tag or not href.startswith("https://github.com/"):
            continue
        title = f"{repo} {tag}"
        body = notes[:4000] if notes else "No release notes published with this tag."
        items.append(
            FetchedItem(
                source_type="rss",
                source_ref=href,
                title=title,
                text=f"{title}\n\n{body}",
                links=[(title, href)],
                raw={
                    "provider": "github_releases",
                    "repo": repo,
                    "tag": tag,
                    "published_at": updated,
                    "category": "releases",
                    "curated_anchor": "github",
                    "feed_url": feed_url,
                },
            )
        )
    return items


async def fetch_github_releases_live(repos: list[str], max_items_per_repo: int = 3) -> tuple[list[FetchedItem], list[str]]:
    """Fetch every watched repo's releases feed. Returns (items, per-repo errors)."""
    import httpx

    items: list[FetchedItem] = []
    errors: list[str] = []
    headers: dict[str, Any] = {"User-Agent": "briefings-skill", "Accept": "application/atom+xml"}
    async with httpx.AsyncClient(timeout=30, follow_redirects=True, headers=headers) as client:
        for repo in repos:
            if not is_repo_slug(repo):
                errors.append(f"github_releases:{repo}:invalid_slug")
                continue
            try:
                resp = await client.get(release_feed_url(repo))
                if resp.status_code != 200:
                    errors.append(f"github_releases:{repo}:http_{resp.status_code}")
                    continue
                items.extend(fetch_github_releases_from_xml(resp.content, repo, max_items_per_repo))
            except Exception as exc:  # only the type: the message can carry untrusted text
                errors.append(f"github_releases:{repo}:{type(exc).__name__}")
    return items, errors
