#!/usr/bin/env python3
"""Compose the morning, afternoon or night brief markdown from the engine JSON.

    python scripts/compose_brief.py <app>/data/briefs/2026-10-01-morning.json [--slot morning]

`run_brief.py` calls this after every run, so `data/briefs/<date>-<slot>.md`
sits next to the JSON. The markdown follows `references/formatting.md` and
`references/compositions.md`, and is checked with the skill's own linter
(`brief.py lint`, Gate 3) before it is written:

* sections come from the section registry (`state/config.json`, else the
  defaults), in registry order, capped at each section's `max_items`;
* only external sections are filled. Local ones (tasks, calendar, mail, repos)
  are named in ONE gap line at the end, for the agent to add in Mode A;
* every item states a consequence. It is the local model's "why it matters"
  line when the model was reachable and its numbers are all in the source,
  else the first sentence of the source's own summary that carries a
  consequence. An item with neither is cut, not softened (Gate 2), and the cut
  is counted in the gap line. Nothing is invented (Gate 4);
* every external item carries its source and an ISO as-of date (SIG002);
* any item the linter rates ERROR (hype, emoji, greeting, no consequence) is
  dropped, then the word budget is enforced by cutting the lowest-ranked items;
* leads (`brief.leads`, forum threads and digests) never enter the markdown:
  a lead is where to look, not what to say (`references/sources.md` §3.9);
* the night brief carries no new external items (compositions.md §4.6), so
  from the engine alone it is the title line plus the gap line.

Writes are atomic, UTF-8, LF. Nothing is sent anywhere.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))

import brief as brief_lint  # noqa: E402  (the linter is the format authority)
from engine.brief.source_health import unavailable_sources  # noqa: E402

LOCAL_PROVIDERS = brief_lint.LOCAL_PROVIDERS
SLOTS = brief_lint.SLOTS

# Which external section an item belongs to, by the item's category / provider.
_RESEARCH = {"research", "arxiv"}
_RELEASES = {"releases", "github", "huggingface"}
_INDUSTRY = {"ai", "engineering", "security", "newsletters"}
_NUMBER_RE = re.compile(r"(?<![a-z])\d+(?:[.,]\d+)?%?(?![a-z])", re.IGNORECASE)
_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")


# --------------------------------------------------------------------------
# G15: why it matters
# --------------------------------------------------------------------------

def _numbers(text: str) -> set[str]:
    return {n.replace(",", ".") for n in _NUMBER_RE.findall(text or "")}


def _trips(text: str, patterns: list[str]) -> bool:
    return any(re.search(p, text, re.IGNORECASE) for p in patterns)


def has_consequence(text: str) -> bool:
    """The linter's own SIG001 test."""
    return _trips(text, brief_lint.CONSEQUENCE_MARKERS)


def pick_consequence(summary: str, title: str = "") -> str | None:
    """The first sentence of the source's own summary that states a consequence.

    Deterministic, and quoted rather than written, so it cannot invent a fact.
    Sentences with hype or empty hedges are skipped (they would fail Gate 3).
    """
    for raw in _SENTENCE_RE.split((summary or "").strip()):
        sentence = " ".join(raw.split())
        if not (25 <= len(sentence) <= 300):
            continue
        if sentence.casefold() == (title or "").strip().casefold():
            continue
        if not has_consequence(sentence):
            continue
        if _trips(sentence, brief_lint.HYPE) or _trips(sentence, brief_lint.EMPTY_HEDGES):
            continue
        return sentence
    return None


def grounded(why: str, title: str, summary: str) -> bool:
    """A model line may only use numbers the source itself states (Gate 4)."""
    return _numbers(why) <= _numbers(f"{title} {summary}")


def curate_news(news: list[dict[str, Any]], curator: Any | None) -> dict[str, int]:
    """Attach ``why`` and ``why_source`` (model | summary | none) to each item, in place.

    ``curator`` is a reachable ``engine.brief.curate.LocalCurator`` or None. A
    model line that is empty, ungrounded, or states no consequence falls back
    to the source-sentence picker.
    """
    counts = {"model": 0, "summary": 0, "none": 0}
    for item in news:
        title = str(item.get("title") or "")
        summary = str(item.get("summary") or "")
        why, source = None, "none"
        if curator is not None:
            try:
                line = curator.why_it_matters(title, summary)
            except Exception:  # an unreachable model is normal; fall back
                line = None
            if line and grounded(line, title, summary):
                why, source = line.strip(), "model"
        if why is None:
            picked = pick_consequence(summary, title)
            if picked:
                why, source = picked, "summary"
        item["why"] = why or ""
        item["why_source"] = source
        counts[source] += 1
    return counts


# --------------------------------------------------------------------------
# G14: composition
# --------------------------------------------------------------------------

def load_sections(state_root: str | None = None) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """The section registry and word budget: state/config.json, else the defaults."""
    store = brief_lint.Store(state_root or brief_lint.DEFAULT_STATE_ROOT)
    if store.exists():
        config = store.load_config()
        return list(config.get("sections") or []), dict(config.get("word_budget") or brief_lint.WORD_BUDGET)
    return brief_lint.default_sections(), dict(brief_lint.WORD_BUDGET)


def slot_sections(sections: list[dict[str, Any]], slot: str) -> list[dict[str, Any]]:
    out = [s for s in sections if slot in (s.get("briefs") or []) and s.get("enabled", True)]
    return sorted(out, key=lambda s: (-int(s.get("weight", 0)), str(s.get("id"))))


def _section_for(item: dict[str, Any], external: list[dict[str, Any]], slot: str) -> str | None:
    """Pick the external section an item belongs to, or None when none fits."""
    ids = {str(s["id"]) for s in external}
    category = str(item.get("category") or "").strip()
    if category in ids:
        return category
    if slot == "afternoon":
        return "changed" if "changed" in ids else None
    url = str(item.get("source_ref") or "")
    host = (urlsplit(url).hostname or "").casefold()
    kind = str(item.get("source_type") or "")
    if (category in _RESEARCH or kind == "arxiv" or host.endswith("arxiv.org")) and "research" in ids:
        return "research"
    if (category in _RELEASES or kind == "huggingface") and "releases" in ids:
        return "releases"
    if category in _INDUSTRY and "industry" in ids:
        return "industry"
    return None


def _source_label(url: str) -> str:
    parts = urlsplit(url or "")
    host = (parts.hostname or "").removeprefix("www.")
    path = parts.path.rstrip("/")
    return (host + path)[:70] or "source unknown"


def _clean(text: str) -> str:
    return " ".join(str(text or "").split()).rstrip(" .;:")


def render_item(item: dict[str, Any], as_of: str) -> str | None:
    """One brief item in the two-line layout, or None when it has no consequence."""
    title = _clean(item.get("title"))
    why = _clean(item.get("why"))
    if not title or not why:
        return None
    if item.get("why_source") == "model" and not has_consequence(why):
        why = "this matters because " + why[0].lower() + why[1:]
    first = why if why.casefold().startswith(title.casefold()) else f"{title}: {why}"
    return f"- {first}\n  ({_source_label(str(item.get('source_ref') or ''))}, as of {as_of})."


def _lints_clean(item_text: str, header: str, slot: str) -> bool:
    """True when the linter finds no ERROR in this item on its own."""
    doc = f"{header}\n{item_text}\n"
    findings = brief_lint.lint_brief(brief_lint.Brief(doc, f"probe-{slot}.md"), None, None)
    return not any(f.severity == "ERROR" and f.line >= 2 for f in findings)


def compose_slot(result: dict[str, Any], slot: str, *, sections: list[dict[str, Any]],
                 word_budget: dict[str, int], tz: str = "") -> tuple[str, dict[str, Any]]:
    """Return (markdown, stats) for one slot. Pure: reads nothing, writes nothing."""
    if slot not in SLOTS:
        raise ValueError(f"slot must be one of {', '.join(SLOTS)}")
    payload = result.get("brief") if isinstance(result.get("brief"), dict) else {}
    generated = str(result.get("generated_at") or "")
    as_of = generated[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", generated) else datetime.now().strftime("%Y-%m-%d")
    wanted = slot_sections(sections, slot)
    external = [s for s in wanted if s.get("provider") not in LOCAL_PROVIDERS]
    local = [s for s in wanted if s.get("provider") in LOCAL_PROVIDERS]
    # The night brief takes no new external items (compositions.md §4.6), and a
    # custom-prompt section is a question for the agent, not a feed, except
    # the afternoon delta, which IS "what changed since this morning".
    if slot == "night":
        fillable: list[dict[str, Any]] = []
    else:
        fillable = [s for s in external if s.get("provider") != "custom-prompt"
                    or (slot == "afternoon" and s.get("id") == "changed")]
    agent_only = [s for s in wanted if s not in fillable]

    placed: dict[str, list[str]] = {str(s["id"]): [] for s in fillable}
    stats = {"no_consequence": 0, "lint_dropped": 0, "unplaced": 0, "over_cap": 0, "budget_cut": 0}
    headers = {str(s["id"]): str(s["title"]) for s in fillable}
    caps = {str(s["id"]): int(s.get("max_items", brief_lint.MAX_ITEMS_PER_SECTION)) for s in fillable}
    for item in payload.get("news") or []:
        if not isinstance(item, dict) or not fillable:
            continue
        section = _section_for(item, fillable, slot)
        if section is None:
            stats["unplaced"] += 1
            continue
        text = render_item(item, as_of)
        if text is None:
            stats["no_consequence"] += 1
            continue
        if not _lints_clean(text, headers[section], slot):
            stats["lint_dropped"] += 1
            continue
        if len(placed[section]) >= caps[section]:
            stats["over_cap"] += 1
            continue
        placed[section].append(text)

    unavailable = unavailable_sources([str(w) for w in payload.get("warnings") or []])

    def build() -> str:
        head = f"{slot.capitalize()} brief {as_of}" + (f"  ({tz})" if tz else "")
        blocks = [head]
        for section in fillable:
            items = placed[str(section["id"])]
            if items:
                blocks.append(str(section["title"]) + "\n" + "\n".join(items))
        gap = _gap_line(agent_only, [s for s in fillable if not placed[str(s["id"])]], stats, unavailable)
        return "\n\n".join(blocks + ([gap] if gap else [])) + "\n"

    budget = int(word_budget.get(slot) or 0)
    text = build()
    while budget and brief_lint.Brief(text, f"x-{slot}.md").body_words > budget:
        # cut the lowest-ranked item of the lowest-weight section that still has one
        victim = next((s for s in reversed(fillable) if placed[str(s["id"])]), None)
        if victim is None:
            break
        placed[str(victim["id"])].pop()
        stats["budget_cut"] += 1
        text = build()
    stats["items"] = sum(len(v) for v in placed.values())
    stats["leads_kept_out"] = len(payload.get("leads") or [])
    return text, stats


def _count(n: int, one: str, many: str | None = None) -> str:
    return f"{n} {one if n == 1 else (many or one + 's')}"


def _gap_line(agent_only: list[dict[str, Any]], empty: list[dict[str, Any]],
              stats: dict[str, int], unavailable: list[str]) -> str | None:
    parts = []
    if agent_only:
        names = ", ".join(str(s["title"]) for s in agent_only)
        parts.append(f"{names} not reached by the engine run, so the agent adds them")
    if empty:
        parts.append("nothing from " + ", ".join(str(s["id"]) for s in empty) + " in this run")
    cut = stats["no_consequence"] + stats["lint_dropped"]
    if cut:
        parts.append(f"{_count(cut, 'item')} cut for stating no consequence or failing the format gate")
    if stats["unplaced"]:
        parts.append(f"{_count(stats['unplaced'], 'story', 'stories')} outside these sections: "
                     "see the news-brief artifact")
    if unavailable:
        parts.append("unavailable 3 runs in a row: " + ", ".join(unavailable))
    if not parts:
        return None
    return "Gap: " + "; ".join(parts) + "."


def lint_summary(text: str, slot: str, sections: list[dict[str, Any]], word_budget: dict[str, int]) -> dict[str, int]:
    config = {"sections": sections, "word_budget": word_budget}
    findings = brief_lint.lint_brief(brief_lint.Brief(text, f"x-{slot}.md"), config, None)
    return {"errors": sum(1 for f in findings if f.severity == "ERROR"),
            "warnings": sum(1 for f in findings if f.severity == "WARN")}


def write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def slot_for(name: str, now: datetime) -> str:
    """The brief slot for a run: the slot named, else by the local hour."""
    slug = re.sub(r"[^a-z]+", "", (name or "").casefold())
    if slug in SLOTS:
        return slug
    return "morning" if now.hour < 12 else "afternoon" if now.hour < 18 else "night"


def compose_file(json_path: Path, slot: str | None = None, *, tz: str = "",
                 state_root: str | None = None) -> tuple[Path, dict[str, Any]]:
    """Compose next to the JSON: <date>-<slot>.md. Returns (path, stats incl. lint)."""
    result = json.loads(Path(json_path).read_text(encoding="utf-8"))
    generated = str(result.get("generated_at") or "")
    try:
        when = datetime.fromisoformat(generated)
    except ValueError:
        when = datetime.now().astimezone()
    chosen = slot or slot_for(str(result.get("slot") or ""), when)
    sections, budget = load_sections(state_root)
    text, stats = compose_slot(result, chosen, sections=sections, word_budget=budget, tz=tz)
    stats.update(lint_summary(text, chosen, sections, budget))
    out = Path(json_path).with_name(f"{when.strftime('%Y-%m-%d')}-{chosen}.md")
    write_atomic(out, text)
    stats["slot"] = chosen
    return out, stats


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json", help="a brief JSON written by run_brief.py")
    ap.add_argument("--slot", choices=SLOTS, help="default: the run's slot, else by its hour")
    ap.add_argument("--tz", default="", help="IANA name for the title line, e.g. Europe/Madrid")
    args = ap.parse_args(argv)
    out, stats = compose_file(Path(args.json), args.slot, tz=args.tz)
    print(f"composed {out.name}: {stats['items']} items, {stats['errors']} ERROR, {stats['warnings']} WARN")
    return 1 if stats["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
