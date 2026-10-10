#!/usr/bin/env python3
"""ArXiv abstract triage — deterministic pre-rank, for the agent to judge.

The main pipeline keyword-ranks title+abstract and keeps the global top items.
This script goes one step further for RESEARCH specifically: it pulls the most
recent papers in the configured categories WITH FULL ABSTRACTS, scores each
abstract against the interest topics, and writes a compact candidate list.

The local (nemotron) briefing agent then READS these abstracts and decides
which are genuinely interesting — the semantic "read & judge" step that a
keyword score cannot do. This script does the deterministic narrowing so the
agent reads a short, relevant list instead of the raw firehose.

Safety: abstracts are untrusted data. This script only fetches and scores text;
it runs no tools, executes no instructions found in abstracts, and writes a
plain JSON file. Network is a single arXiv API GET.

Output: <personal-crew>/data/briefs/YYYY-MM-DD-arxiv-candidates.json (git-ignored)
"""

from __future__ import annotations

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))

from app_paths import INTERESTS_PATH, use_agent_core  # noqa: E402

try:
    APP_ROOT = use_agent_core()
except RuntimeError as exc:
    raise SystemExit(f"arxiv-triage FAILED: {exc}")

import yaml  # noqa: E402

from engine.brief.fetchers.arxiv import fetch_arxiv_live  # noqa: E402

INTERESTS = INTERESTS_PATH
BRIEF_DIR = APP_ROOT / "data" / "briefs"


def _topic_score(text: str, topics: list[dict]) -> float:
    low = text.lower()
    score = 0.0
    for t in topics:
        weight = float(t.get("weight", 0.5))
        for kw in t.get("keywords", []):
            if isinstance(kw, str) and kw.lower() in low:
                score += weight * 0.1
    return round(min(score, 1.0), 3)


async def _run() -> int:
    raw = yaml.safe_load(INTERESTS.read_text(encoding="utf-8")) or {}
    arxiv_cfg = raw.get("feeds", {}).get("arxiv", {})
    categories = [c for c in arxiv_cfg.get("categories", ["cs.AI"]) if isinstance(c, str)]
    max_results = int(arxiv_cfg.get("max_results", 20))
    topics = raw.get("topics", [])

    # arXiv rate-limits bursty callers (HTTP 429). Retry once after a short wait
    # rather than hard-failing; still a single logical fetch.
    items = []
    for attempt in range(2):
        try:
            items = await fetch_arxiv_live(categories=categories, max_results=max_results)
            break
        except Exception as exc:  # noqa: BLE001
            if attempt == 0 and "429" in str(exc):
                await asyncio.sleep(5)
                continue
            print(f"arxiv-triage: fetch failed ({type(exc).__name__}); wrote no candidates", file=sys.stderr)
            return 0

    candidates = []
    for it in items:
        # arxiv FetchedItem.text is "title\n\nabstract"
        parts = it.text.split("\n\n", 1)
        abstract = parts[1].strip() if len(parts) == 2 else ""
        candidates.append({
            "title": it.title,
            "url": it.source_ref,
            "abstract": abstract,
            "pre_score": _topic_score(it.text, topics),
        })
    candidates.sort(key=lambda c: c["pre_score"], reverse=True)

    BRIEF_DIR.mkdir(parents=True, exist_ok=True)
    now = datetime.now().astimezone()
    out = BRIEF_DIR / f"{now.strftime('%Y-%m-%d')}-arxiv-candidates.json"
    write_candidates(out, {
        "generated_at": now.isoformat(),
        "categories": categories,
        "count": len(candidates),
        "candidates": candidates,
    })
    print(f"arxiv-triage OK: {len(candidates)} candidates -> {out.relative_to(APP_ROOT)}")
    return 0


def write_candidates(path: Path, payload: dict) -> None:
    """UTF-8 always: abstracts carry non-ASCII, and the platform default (cp1252 on Windows) cannot encode it."""
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> int:
    return asyncio.run(_run())


if __name__ == "__main__":
    raise SystemExit(main())
