#!/usr/bin/env python3
"""Discover mode: find good sources on a topic, score them, propose them.

    1. The agent searches (web_search / web_fetch, read-only) for sources on the
       topic and writes what it found to a candidates JSON file:
         [{"name": "...", "url": "...", "snippet": "...",
           "fetch": "rss|atom|api|page|ego-browser" (optional, inferred if absent),
           "feed_url": "..." (optional), "last_post": "YYYY-MM-DD" (optional)}]
    2. `score` ranks them against the topic and the existing registry. It never
       touches the network and never changes the registry.
    3. The agent shows Luis the proposal. Only after his yes does it run `add`
       with his words in --approved; `add` refuses without them.
    4. On the dashboard panel, accepting a proposal writes it to the user's
       `data/briefing/source-overrides.json` (`added`), through
       `engine.brief.source_overrides.entry_from_proposal` and `add_source`.
       That click is Luis's yes; nothing else adds a source.

Examples
    python scripts/discover_sources.py score --topic "robot learning" --candidates found.json
    python scripts/discover_sources.py score --topic "robot learning" --candidates found.json --save
    python scripts/discover_sources.py add --candidates found.json --url https://example.org/feed \\
        --category research --approved "yes, add the example feed (Luis, 2026-10-01)"

Exit codes: 0 ok · 1 refused (no approval, duplicate, cannot enable) · 2 usage error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPTS_DIR.parent
APP_ROOT = SKILL_ROOT.parents[1]
REGISTRY_PATH = SKILL_ROOT / "config" / "source-registry.yaml"
PROPOSALS_DIR = APP_ROOT / "data" / "briefing" / "proposals"

PROPOSE_AT = 6          # of 10
FETCH_SCORES = {"rss": 3, "atom": 3, "api": 3, "page": 1, "ego-browser": 0}
PRIMARY_HOSTS = (
    "arxiv.org", "github.com", "huggingface.co", "openai.com", "anthropic.com",
    "deepmind.google", "research.google", "ai.meta.com", "mistral.ai", "nvidia.com",
    "microsoft.com", "europa.eu", "nist.gov", "openreview.net",
)
COMMUNITY_HOSTS = (
    "reddit.com", "news.ycombinator.com", "x.com", "twitter.com", "medium.com",
    "linkedin.com", "facebook.com", "quora.com",
)
_WORD_RE = re.compile(r"[a-z0-9][a-z0-9+#.-]{2,}")
_STOP = {"the", "and", "for", "with", "from", "news", "about", "into"}


def _host(url: str) -> str:
    try:
        return (urlsplit(url).hostname or "").casefold().removeprefix("www.")
    except ValueError:
        return ""


def _matches(host: str, domains: tuple[str, ...]) -> bool:
    return any(host == d or host.endswith("." + d) for d in domains)


def _norm_url(url: str) -> str:
    from engine.brief.source_overrides import norm_url  # one normaliser for Discover and the panel

    return norm_url(url)


def infer_fetch(candidate: dict) -> str:
    """Best guess at how a source would be read, from what the candidate says about itself."""
    declared = str(candidate.get("fetch") or "").strip()
    if declared in FETCH_SCORES:
        return declared
    url = str(candidate.get("feed_url") or candidate.get("url") or "").casefold()
    host = _host(url)
    if host.endswith("youtube.com"):
        return "ego-browser"
    if host == "github.com" and len([p for p in urlsplit(url).path.split("/") if p]) >= 2:
        return "atom"
    if re.search(r"(\.xml|\.rss|\.atom|/feed/?|/rss/?|/atom/?)(\?|$)", url):
        return "rss"
    if "/api/" in url:
        return "api"
    return "page"


def load_registry(path: Path = REGISTRY_PATH) -> dict:
    import yaml

    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict) or not isinstance(data.get("sources"), list):
        raise ValueError(f"{path} has no sources list")
    return data


def _known(registry: dict) -> dict[str, str]:
    """Normalised URL / handle -> registry id, for duplicate detection."""
    known: dict[str, str] = {}
    for source in registry.get("sources", []):
        if not isinstance(source, dict):
            continue
        for key in ("url", "handle"):
            value = str(source.get(key) or "").strip()
            if value:
                known[_norm_url(value) if key == "url" else value.casefold()] = str(source.get("id"))
    return known


def _topic_terms(topic: str) -> set[str]:
    return {w for w in _WORD_RE.findall(topic.casefold()) if w not in _STOP}


def _fresh_score(value: object, today: date) -> int:
    try:
        posted = datetime.fromisoformat(str(value)[:10]).date()
    except (TypeError, ValueError):
        return 0
    age = (today - posted).days
    return 2 if 0 <= age <= 14 else 1 if 0 <= age <= 60 else 0


def score_candidates(topic: str, candidates: list[dict], registry: dict, *,
                     today: date | None = None) -> list[dict]:
    """Score every candidate 0-10; duplicates and unusable rows are kept with a reason."""
    today = today or date.today()
    terms = _topic_terms(topic)
    known = _known(registry)
    out: list[dict] = []
    for raw in candidates:
        if not isinstance(raw, dict):
            continue
        url = str(raw.get("url") or "").strip()
        name = str(raw.get("name") or "").strip() or _host(url)
        row = {"name": name, "url": url, "fetch": infer_fetch(raw), "score": 0,
               "propose": False, "reasons": []}
        if not url.startswith("https://"):
            row["reasons"].append("excluded: not a public https URL")
            out.append(row)
            continue
        handle = str(raw.get("handle") or "").casefold()
        dup = known.get(_norm_url(url)) or known.get(_norm_url(str(raw.get("feed_url") or ""))) \
            or (known.get(handle) if handle else None)
        if dup:
            row["reasons"].append(f"excluded: already in the registry as {dup}")
            out.append(row)
            continue
        text = " ".join([name, str(raw.get("snippet") or ""), url]).casefold()
        hit = (sum(1 for t in terms if t in text) / len(terms)) if terms else 0.0
        relevance = 3 if hit >= 0.6 else 2 if hit >= 0.3 else 1 if hit > 0 else 0
        fetch = FETCH_SCORES[row["fetch"]]
        host = _host(url)
        authority = 2 if _matches(host, PRIMARY_HOSTS) or host.endswith(".gov") else 0 \
            if _matches(host, COMMUNITY_HOSTS) else 1
        fresh = _fresh_score(raw.get("last_post"), today)
        row["score"] = relevance + fetch + authority + fresh
        row["reasons"] = [f"relevance {relevance}/3", f"fetch {row['fetch']} {fetch}/3",
                          f"authority {authority}/2", f"fresh {fresh}/2"]
        if relevance == 0:
            row["reasons"].append("not proposed: no topic term in name, snippet or URL")
        row["propose"] = row["score"] >= PROPOSE_AT and relevance > 0
        out.append(row)
    out.sort(key=lambda r: (r["propose"], r["score"]), reverse=True)
    return out


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.casefold()).strip("-") or "topic"


def render_table(topic: str, rows: list[dict]) -> str:
    lines = [f"Discover: {topic} — {sum(r['propose'] for r in rows)} proposed of {len(rows)}",
             "", "| Propose | Score | Source | Fetch | Why |", "|---|---|---|---|---|"]
    for r in rows:
        mark = "YES" if r["propose"] else "no"
        lines.append(f"| {mark} | {r['score']}/10 | [{r['name']}]({r['url']}) | {r['fetch']} | "
                     f"{'; '.join(r['reasons'])} |")
    lines.append("")
    lines.append("Nothing is added until Luis says yes; then run `add` with his words in --approved.")
    return "\n".join(lines) + "\n"


def _yaml_str(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)  # a JSON string is a valid YAML scalar


def registry_entry(candidate: dict, *, category: str, approved: str, today: date) -> tuple[str, str]:
    """(entry id, one YAML flow-mapping line) for an approved candidate."""
    url = str(candidate.get("feed_url") or candidate.get("url") or "").strip()
    name = str(candidate.get("name") or _host(url)).strip()
    entry_id = _slug(name)[:48]
    fetch = infer_fetch(candidate)
    status = "enabled" if fetch in ("rss", "atom") else "manual"
    fields = [
        f"id: {entry_id}", f"name: {_yaml_str(name)}", f"category: {category}", f"fetch: {fetch}",
        f"url: {_yaml_str(url)}", "cadence: D", f"status: {status}", "verified: false",
        "used_by: [brief]",
        f"approved: {{by: Luis, date: {today.isoformat()}, words: {_yaml_str(approved)}}}",
    ]
    handle = str(candidate.get("handle") or "").strip()
    if handle:
        fields.insert(5, f"handle: {_yaml_str(handle)}")
    return entry_id, "  - {" + ", ".join(fields) + "}\n"


def interests_snippet(candidate: dict, *, category: str) -> str:
    """The exact interests.yaml lines that make an approved rss/atom source live."""
    url = str(candidate.get("feed_url") or candidate.get("url") or "").strip()
    host = _host(url)
    if host.endswith("youtube.com"):
        handle = str(candidate.get("handle") or "").strip()
        # Since round 13 the channel list is the user's file, not interests.yaml.
        return ("add to data/briefing/youtube-channels.json (or from the dashboard's YouTube channels page):\n"
                f"      {{\"handle\": \"{handle}\", \"url\": \"{url}\", \"enabled\": true, \"source\": \"luis\"}}\n")
    if host == "github.com":
        repo = "/".join([p for p in urlsplit(url).path.split("/") if p][:2])
        return f"feeds.github_releases.repos:\n      - \"{repo}\"\n"
    name = str(candidate.get("name") or host)
    return (f"feeds.rss:\n    - url: \"{url}\"\n      label: \"{name}\"\n"
            f"      category: \"{category}\"\n")


def cmd_score(args: argparse.Namespace) -> int:
    candidates = json.loads(Path(args.candidates).read_text(encoding="utf-8"))
    if not isinstance(candidates, list):
        print("discover: candidates file must hold a JSON list", file=sys.stderr)
        return 2
    rows = score_candidates(args.topic, candidates, load_registry(Path(args.registry)))
    if args.json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
    else:
        print(render_table(args.topic, rows), end="")
    if args.save:
        PROPOSALS_DIR.mkdir(parents=True, exist_ok=True)
        out = PROPOSALS_DIR / f"{_slug(args.topic)}.json"
        out.write_text(json.dumps({"topic": args.topic, "scored_on": date.today().isoformat(),
                                   "rows": rows}, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"saved proposal -> {out}")
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    approved = (args.approved or "").strip()
    if len(approved) < 3:
        print("discover add REFUSED: no recorded yes from Luis (--approved \"<his words>\")", file=sys.stderr)
        return 1
    registry_path = Path(args.registry)
    registry = load_registry(registry_path)
    if args.category not in (registry.get("categories") or {}):
        print(f"discover add REFUSED: unknown category {args.category!r}", file=sys.stderr)
        return 1
    candidates = json.loads(Path(args.candidates).read_text(encoding="utf-8"))
    match = next((c for c in candidates if isinstance(c, dict) and
                  _norm_url(str(c.get("url") or "")) == _norm_url(args.url)), None)
    if match is None:
        print(f"discover add REFUSED: {args.url} is not in {args.candidates}", file=sys.stderr)
        return 1
    rows = score_candidates("", [match], registry)
    if rows and any(r.startswith("excluded") for r in rows[0]["reasons"]):
        print(f"discover add REFUSED: {rows[0]['reasons'][0]}", file=sys.stderr)
        return 1
    entry_id, line = registry_entry(match, category=args.category, approved=approved, today=date.today())
    if entry_id in {str(s.get("id")) for s in registry["sources"] if isinstance(s, dict)}:
        print(f"discover add REFUSED: id {entry_id} already exists", file=sys.stderr)
        return 1
    text = registry_path.read_text(encoding="utf-8")
    registry_path.write_text(text.rstrip("\n") + "\n" + line, encoding="utf-8", newline="\n")
    load_registry(registry_path)  # the appended line must still parse
    print(f"added {entry_id} to {registry_path.name}")
    if infer_fetch(match) in ("rss", "atom"):
        print("now add this to config/interests.yaml (tests/test_source_registry.py fails until you do):")
        print(interests_snippet(match, category=args.category), end="")
    else:
        print("status manual: not fetched by the live brief (no feed); read it by hand or via ego-browser")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--registry", default=str(REGISTRY_PATH))
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("score", help="rank candidate sources for a topic (read-only)")
    s.add_argument("--topic", required=True)
    s.add_argument("--candidates", required=True, help="JSON list the agent gathered by search")
    s.add_argument("--json", action="store_true")
    s.add_argument("--save", action="store_true", help=f"also write the proposal under {PROPOSALS_DIR}")
    a = sub.add_parser("add", help="add ONE approved candidate to the registry")
    a.add_argument("--candidates", required=True)
    a.add_argument("--url", required=True)
    a.add_argument("--category", required=True)
    a.add_argument("--approved", help="Luis's yes, in his words; refused without it")
    args = ap.parse_args(argv)
    return cmd_score(args) if args.cmd == "score" else cmd_add(args)


if __name__ == "__main__":
    raise SystemExit(main())
