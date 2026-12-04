#!/usr/bin/env python3
"""Read public arXiv and GitHub metadata into a small, source-linked review queue.

The collector never requests LinkedIn, never authenticates, and never sends
personal profile text or account data to a source. It uses only the generic
research terms explicitly stored in the private networking-goals file.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ALLOWED_HOSTS = {"export.arxiv.org", "api.github.com"}
CATEGORIES = {"applied_ai_peer", "career_contact", "research_collaborator"}
MAX_CARDS = 6
MAX_QUERIES = 8
MAX_GITHUB_PROFILES = 12
MAX_RESPONSE = 1_000_000
USER_AGENT = "PersonalCrewRadar/0.20 (read-only public metadata research)"
ATOM = "http://www.w3.org/2005/Atom"
ARXIV = "http://arxiv.org/schemas/atom"
_WORD = re.compile(r"[a-z0-9][a-z0-9+#.-]{1,40}", re.I)
_LOGIN = re.compile(r"^[A-Za-z0-9-]{1,39}$")
_TEAM_NAME = re.compile(r"\b(?:team|consortium|collaboration|working group)\b", re.I)


def _clean_terms(raw) -> list[str]:
    if not isinstance(raw, list) or len(raw) > 30:
        raise ValueError("focus_terms must be a list of at most 30 terms")
    terms = []
    for item in raw:
        if not isinstance(item, str) or not item.strip() or len(item) > 80:
            raise ValueError("each focus term must be short text")
        term = " ".join(item.split()).casefold()
        if term not in terms:
            terms.append(term)
    return terms


def _validate(config: dict) -> tuple[list[str], list[dict]]:
    if not isinstance(config, dict) or config.get("schema_version") != 1:
        raise ValueError("networking-goals schema_version must be 1")
    terms = _clean_terms(config.get("focus_terms", []))
    raw_sources = config.get("sources", [])
    if not isinstance(raw_sources, list) or len(raw_sources) > MAX_QUERIES:
        raise ValueError(f"sources must contain at most {MAX_QUERIES} entries")
    sources = []
    for item in raw_sources:
        if not isinstance(item, dict) or item.get("enabled") is not True:
            continue
        provider, query, category = item.get("provider"), item.get("query"), item.get("category")
        if provider not in {"arxiv", "github"} or category not in CATEGORIES:
            raise ValueError("enabled source uses an unsupported provider or category")
        if not isinstance(query, str) or not query.strip() or len(query) > 180:
            raise ValueError("enabled source query must be short text")
        sources.append({"provider": provider, "query": " ".join(query.split()), "category": category})
    if not terms:
        raise ValueError("at least one generic career or research focus term is required")
    return terms, sources


def _public_api_url(url: str) -> bool:
    parsed = urllib.parse.urlsplit(url)
    return (
        parsed.scheme == "https"
        and parsed.hostname in ALLOWED_HOSTS
        and not parsed.username
        and not parsed.password
    )


class _AllowlistedRedirect(urllib.request.HTTPRedirectHandler):
    """Reject unsafe redirect targets before urllib sends a request to them."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        absolute = urllib.parse.urljoin(req.full_url, newurl)
        if not _public_api_url(absolute):
            raise ValueError("public source redirected outside the HTTPS allowlist")
        return super().redirect_request(req, fp, code, msg, headers, absolute)


def _fetch(url: str, *, timeout: float = 18.0) -> bytes:
    if not _public_api_url(url):
        raise ValueError("public source URL is outside the HTTPS allowlist")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json, application/atom+xml"})
    opener = urllib.request.build_opener(_AllowlistedRedirect())
    with opener.open(request, timeout=timeout) as response:
        if not _public_api_url(response.geturl()):
            raise ValueError("public source redirected outside the HTTPS allowlist")
        data = response.read(MAX_RESPONSE + 1)
    if len(data) > MAX_RESPONSE:
        raise ValueError("public source response exceeded the size cap")
    return data


def _matched(text: str, terms: list[str]) -> list[str]:
    folded = " ".join(text.casefold().split())
    return [term for term in terms
            if re.search(rf"(?<![\w]){re.escape(term)}(?![\w])", folded, re.I)]


def _trim_words(text: str, maximum: int) -> str:
    if maximum <= 0:
        return ""
    clean = " ".join(str(text or "").split())
    if len(clean) <= maximum:
        return clean
    limit = max(0, maximum - 1)  # reserve one character for the ellipsis
    end = clean.rfind(" ", 0, limit)
    if end < max(1, int(maximum * 0.55)):
        end = limit
    return clean[:end].rstrip(" ,;:") + "…"


def _trim_sentences(text: str, maximum: int) -> str:
    """Keep complete sentences when possible; otherwise stop on a word boundary."""
    clean = " ".join(str(text or "").split())
    if len(clean) <= maximum:
        return clean
    excerpt = clean[:maximum]
    sentence_ends = [match.end() for match in re.finditer(r"[.!?](?:[\"’”')\]]?)(?=\s|$)", excerpt)]
    if sentence_ends:
        end = sentence_ends[-1]
        if end >= max(1, int(maximum * 0.45)):
            return excerpt[:end].rstrip()
    return _trim_words(clean, maximum)


def _linkedin_profile_url(value) -> str | None:
    if not isinstance(value, str) or len(value) > 300:
        return None
    try:
        parsed = urllib.parse.urlsplit(value.strip())
    except ValueError:
        return None
    if (parsed.scheme != "https" or parsed.hostname not in {"linkedin.com", "www.linkedin.com"}
            or parsed.username or parsed.password or parsed.query or parsed.fragment
            or not re.fullmatch(r"/in/[A-Za-z0-9_%.-]{1,100}/?", parsed.path)):
        return None
    return urllib.parse.urlunsplit(("https", "www.linkedin.com", parsed.path.rstrip("/"), "", ""))


def _source_identity_url(value: str) -> str:
    parsed = urllib.parse.urlsplit(value)
    path = parsed.path.rstrip("/")
    if parsed.hostname == "arxiv.org":
        path = re.sub(r"(/abs/[^/]+)v[0-9]+$", r"\1", path)
    return urllib.parse.urlunsplit((parsed.scheme.lower(), (parsed.netloc or "").lower(),
                                    path, parsed.query, ""))


def _github_profile_url(value, login: str) -> str | None:
    if not isinstance(value, str) or len(value) > 300:
        return None
    try:
        parsed = urllib.parse.urlsplit(value.strip())
    except ValueError:
        return None
    if (parsed.scheme != "https" or parsed.hostname != "github.com" or parsed.port not in (None, 443)
            or parsed.username or parsed.password or parsed.query or parsed.fragment
            or parsed.path.rstrip("/").casefold() != ("/" + login).casefold()):
        return None
    return "https://github.com/" + login


def _starter(title: str, category: str, provider: str, matched: list[str]) -> str:
    topic = matched[0] if matched else "your recent work"
    quoted = _trim_words(title, 90)
    if provider == "arxiv":
        if category == "research_collaborator":
            return f"I found your paper on {quoted}. Which result would be most useful to test next for {topic}?"
        if category == "career_contact":
            return f"I found your paper on {quoted}. What helped you build experience in {topic}?"
        return f"I found your paper on {quoted}. Which evaluation method do you trust most for {topic}?"
    if category == "career_contact":
        return f"I found your GitHub work on {quoted}. What would you recommend learning first for {topic}?"
    if category == "research_collaborator":
        return f"I found your GitHub work on {quoted}. What experiment would best test its approach to {topic}?"
    return f"I found your GitHub work on {quoted}. How do you evaluate its results on {topic}?"


def _card(name: str, category: str, title: str, description: str, source_url: str,
          terms: list[str], source_note: str, *, provider: str,
          profile_context: list[str] | None = None, profile_url: str | None = None) -> dict | None:
    name = _trim_words(name, 120)
    title = _trim_words(title, 240)
    description = " ".join(str(description or "").split())
    excerpt = _trim_words(description, 1600)
    evidence = f"{title}. {excerpt}"
    matched = _matched(evidence, terms)
    if not name or not title or not matched:
        return None
    match_list = ", ".join(matched[:5])
    if provider == "arxiv":
        framing = f"Public arXiv author. Paper: {title}."
        fit_source = "paper title and abstract"
        role = "paper"
    else:
        context = [_trim_sentences(item, 180) for item in (profile_context or []) if isinstance(item, str) and item.strip()]
        profile_text = (" GitHub profile metadata: " + "; ".join(context).rstrip(" .;" ) + ".") if context else ""
        framing = f"Public GitHub profile for {name}.{profile_text} Public repository: {title}."
        fit_source = "repository title and description"
        role = "repository"
    description_summary = _trim_sentences(description, 260)
    mini_bio = framing + (f" Public {role} description: {description_summary}" if description_summary else "")
    category_label = {"applied_ai_peer": "applied AI peer", "career_contact": "career contact",
                      "research_collaborator": "research collaborator"}[category]
    card = {"name": name, "category": category,
            "mini_bio": _trim_sentences(mini_bio, 420),
            "fit": f"Matched {match_list} in the public {fit_source}; suggested as a {category_label}.",
            "starter": _starter(title, category, provider, matched), "source_url": source_url,
            "source_note": source_note[:250], "_source_kind": "paper" if provider == "arxiv" else "repository", "_source_title": title,
            "_source_excerpt": excerpt}
    if profile_url:
        card["profile_url"] = profile_url
    return card


def _arxiv(query: str, category: str, terms: list[str]) -> list[dict]:
    return _arxiv_with_fetch({"query": query, "category": category}, terms, _fetch)


def _github(query: str, category: str, terms: list[str]) -> list[dict]:
    return _github_with_fetch({"query": query, "category": category}, terms, _fetch)


def collect(config: dict, *, existing_ids: set[str] | None = None,
            limit: int = MAX_CARDS,
            fetcher=None, sleeper=time.sleep, enricher=None, exclude_candidate=None) -> dict:
    """Collect a deterministic maximum of six source-linked proposals."""
    terms, sources = _validate(config)
    if not isinstance(limit, int) or isinstance(limit, bool) or not 0 <= limit <= MAX_CARDS:
        raise ValueError("candidate limit must be from 0 to 6")
    old_ids = existing_ids or set()
    # Names are not identities. The same name may belong to different people,
    # so history suppression uses deterministic source-backed IDs only.
    fetch = fetcher or _fetch
    candidates, runs = [], []
    github_profiles: dict[str, dict | None] = {}
    github_source_count = sum(source["provider"] == "github" for source in sources)
    github_profile_limit = max(1, MAX_GITHUB_PROFILES // max(1, github_source_count))
    previous_arxiv = False
    for source in sources:
        try:
            diagnostics = {}
            if source["provider"] == "arxiv":
                if previous_arxiv:
                    sleeper(3.0)
                previous_arxiv = True
                cards = _arxiv_with_fetch(source, terms, fetch)
            else:
                cards = _github_with_fetch(source, terms, fetch, profile_cache=github_profiles,
                                           profile_budget=[0], profile_limit=github_profile_limit,
                                           diagnostics=diagnostics)
            candidates.extend(cards)
            partial = bool(diagnostics.get("incomplete_search") or diagnostics.get("profile_lookup_failed"))
            bounded = bool(diagnostics.get("profile_budget_exhausted"))
            runs.append({"provider": source["provider"], "query": source["query"],
                         "status": "partial" if partial else "bounded" if bounded else "ok",
                         "count": len(cards), **diagnostics})
        except Exception as exc:
            runs.append({"provider": source["provider"], "query": source["query"], "status": "failed",
                         "error": type(exc).__name__})
    dedup, seen = [], set()
    for row in candidates:
        key = (row["name"].casefold(), row["source_url"].casefold())
        canonical_source = _source_identity_url(row["source_url"])
        ident = hashlib.sha256((key[0] + "\n" + canonical_source.casefold()).encode()).hexdigest()[:24]
        identity_url = row.get("public_identity_url")
        identity_key = ("profile:" + identity_url.casefold()) if isinstance(identity_url, str) else ("source:" + canonical_source.casefold())
        if key in seen or identity_key in seen or ident in old_ids or (exclude_candidate and exclude_candidate(row)):
            continue
        seen.add(key)
        seen.add(identity_key)
        dedup.append((row["category"], row))
    by_category = {category: [] for category in sorted(CATEGORIES)}
    for category, row in dedup:
        by_category[category].append(row)
    selected, selected_sources, category_counts = [], set(), {}
    for category in sorted(CATEGORIES):
        for row in by_category[category]:
            source_key = row["source_url"].casefold()
            if category_counts.get(category, 0) >= 2 or source_key in selected_sources or len(selected) >= limit:
                continue
            selected.append(row)
            selected_sources.add(source_key)
            category_counts[category] = category_counts.get(category, 0) + 1
    for _category, row in dedup:
        source_key = row["source_url"].casefold()
        if len(selected) >= limit:
            break
        if source_key not in selected_sources:
            selected.append(row)
            selected_sources.add(source_key)
    enrichment = {"status": "not_requested", "laya_classified": 0,
                  "local_summaries": 0, "accepted_candidates": 0}
    if enricher and selected:
        try:
            result = enricher([{"name": row["name"], "title": row["_source_title"],
                                "excerpt": row["_source_excerpt"], "source_kind": row["_source_kind"]} for row in selected])
            if isinstance(result, dict):
                rows = result.get("items", [])
                if isinstance(rows, list) and len(rows) == len(selected):
                    for index, item in enumerate(rows):
                        if not isinstance(item, dict):
                            continue
                        topic = item.get("topic")
                        if isinstance(topic, str) and topic in {
                            "research paper", "code repository or tool", "AI model release",
                            "AI engineering technique", "career or learning", "other"}:
                            selected[index]["topic"] = topic
                            enrichment["laya_classified"] += 1
                        summary = item.get("summary")
                        if isinstance(summary, str) and 20 <= len(summary.strip()) <= 700:
                            model = result.get("model") if isinstance(result.get("model"), str) else "local model"
                            selected[index]["local_summary_draft"] = _trim_sentences(summary.strip(), 700)
                            attribution = f" · local draft ({model}); verify at source"
                            base_note = selected[index]["source_note"]
                            selected[index]["source_note"] = _trim_words(base_note, max(1, 250 - len(attribution))) + attribution
                            enrichment["local_summaries"] += 1
                enrichment.update({key: result[key] for key in (
                    "error", "laya_status", "laya_error", "summary_status", "model") if key in result})
                enrichment["accepted_candidates"] = sum(
                    row.get("topic") is not None or bool(row.get("local_summary_draft"))
                    for row in selected)
                total = len(selected)
                enriched = min(enrichment["laya_classified"], total) + min(enrichment["local_summaries"], total)
                if enrichment["laya_classified"] == total and enrichment["local_summaries"] == total:
                    enrichment["status"] = "complete"
                elif enriched:
                    enrichment["status"] = "partial"
                else:
                    enrichment["status"] = "fallback"
        except Exception as exc:
            enrichment = {"status": "fallback", "error": type(exc).__name__,
                          "laya_classified": 0, "local_summaries": 0}
    for row in selected:
        row.pop("_source_title", None)
        row.pop("_source_excerpt", None)
        row.pop("_source_kind", None)
    return {"candidates": selected, "runs": runs, "enrichment": enrichment,
            "source_count": len(sources), "failed_sources": sum(run["status"] in {"partial", "failed"} for run in runs)}


def _arxiv_with_fetch(source: dict, terms: list[str], fetcher) -> list[dict]:
    query_url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode({
        "search_query": source["query"], "start": 0, "max_results": 30,
        "sortBy": "submittedDate", "sortOrder": "descending"})
    root = ET.fromstring(fetcher(query_url))
    out = []
    for entry in root.findall(f"{{{ATOM}}}entry"):
        title = entry.findtext(f"{{{ATOM}}}title", "")
        summary = entry.findtext(f"{{{ATOM}}}summary", "")
        link = next((node.get("href") for node in entry.findall(f"{{{ATOM}}}link") if node.get("rel") == "alternate"), "")
        link = (link or "").replace("http://arxiv.org/abs/", "https://arxiv.org/abs/")
        if not link.startswith("https://arxiv.org/abs/"):
            continue
        for author in entry.findall(f"{{{ATOM}}}author")[:4]:
            name = author.findtext(f"{{{ATOM}}}name", "")
            if _TEAM_NAME.search(name):
                continue
            card = _card(name, source["category"], title, summary, link, terms,
                         "arXiv public API · paper author and abstract metadata", provider="arxiv")
            if card:
                out.append(card)
    return out


def _github_with_fetch(source: dict, terms: list[str], fetcher, *,
                       profile_cache: dict[str, dict | None] | None = None,
                       profile_budget: list[int] | None = None, profile_limit: int = MAX_GITHUB_PROFILES,
                       diagnostics: dict | None = None) -> list[dict]:
    diagnostics = diagnostics if diagnostics is not None else {}
    profile_cache = profile_cache if profile_cache is not None else {}
    profile_budget = profile_budget if profile_budget is not None else [0]
    url = "https://api.github.com/search/repositories?" + urllib.parse.urlencode({
        "q": source["query"] + " in:name,description", "sort": "updated", "order": "desc", "per_page": 30})
    payload = json.loads(fetcher(url))
    if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
        raise ValueError("GitHub search response has no item list")
    if payload.get("incomplete_results") is True:
        diagnostics["incomplete_search"] = True
    out = []
    for repo in payload["items"]:
        if not isinstance(repo, dict) or repo.get("fork") is True or repo.get("archived") is True:
            continue
        owner = repo.get("owner") or {}
        login = owner.get("login")
        if owner.get("type") != "User" or not isinstance(login, str) or not _LOGIN.fullmatch(login):
            continue
        cache_key = login.casefold()
        if cache_key not in profile_cache:
            if profile_budget[0] >= profile_limit:
                diagnostics["profile_budget_exhausted"] = True
                continue
            profile_budget[0] += 1
            try:
                profile_payload = json.loads(fetcher("https://api.github.com/users/" + login))
                profile_cache[cache_key] = profile_payload if isinstance(profile_payload, dict) else None
            except Exception:
                # Public profile lookups can be rate-limited independently of repository search.
                profile_cache[cache_key] = None
        profile = profile_cache.get(cache_key)
        if profile is None:
            diagnostics["profile_lookup_failed"] = True
        if (not isinstance(profile, dict) or profile.get("type") != "User"
                or str(profile.get("login") or "").casefold() != cache_key):
            diagnostics["profile_lookup_failed"] = True
            continue
        name = profile.get("name")
        if not isinstance(name, str) or not name.strip():
            continue
        title = repo.get("full_name") or repo.get("name") or "Public repository"
        description = repo.get("description") or ""
        source_url = repo.get("html_url")
        try:
            repo_url = urllib.parse.urlsplit(source_url) if isinstance(source_url, str) else None
        except ValueError:
            repo_url = None
        if (not isinstance(source_url, str) or repo_url is None or repo_url.scheme != "https"
                or repo_url.hostname != "github.com" or repo_url.path.count("/") < 2):
            continue
        context = [profile.get("bio"), profile.get("company")]
        card = _card(name, source["category"], title, description, source_url, terms,
                     "GitHub public repository search · repository owner and description", provider="github",
                     profile_context=context, profile_url=_linkedin_profile_url(profile.get("blog")))
        if card:
            identity_url = _github_profile_url(profile.get("html_url"), login)
            if identity_url:
                card["public_identity_url"] = identity_url
            out.append(card)
    return out


def load_config(path: Path) -> dict:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 30_000:
        raise ValueError("networking-goals file is missing, unsafe or too large")
    config = json.loads(path.read_text(encoding="utf-8"))
    _validate(config)
    return config
