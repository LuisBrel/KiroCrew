#!/usr/bin/env python3
"""Compile a course's saturated Syntea question pools into the Learning Hub ``analytics/question_bank.json``
+ ``unit_importance.json`` that ``import_syntea_analysis.py`` ingests.

    python3 pipeline/build_course_bank.py --course math-analysis

Inputs (all under ``Courses Analysis/<folder>/``, written by pipeline/syntea_harvest.mjs):
  raw_runs/cycle_quiz_saturation.json   v2 cycle-quiz pool per cycle (no answer keys)
  raw_runs/mock_exam_saturation.json    v2 mock-exam pool
  raw_runs/answer_keys.json             official correct_answer (+ fail feedback) from the grade endpoint
  raw_runs/open_ended_probes.json       fail / partial / full probes for open questions (optional)
  materials/00_*Course_Book.pdf         used for real page ranges via the PDF outline (optional)

  analytics/radio_transcripts.json      Radio Syntea episodes (optional)

It also derives, idempotently: rubric_probes/oe_probe_<hash>.json, materials/radio_transcripts/*.md, and a PDF
of any .docx document (LibreOffice ``soffice`` headless, when installed) so the import can sync it.

Section mapping: Syntea gives each cycle-quiz question its unit and cycle. When the course's study guide uses
the course-book numbering (one guide section per cycle) that pair is the guide section. Courses whose guide
is numbered differently (statistics, python, cloud-computing) use their keyword routers from
build_saturated_bank.py. Mock-only questions carry a unit but no cycle; their cycle is inferred from the text
and flagged ``section_routing: inferred_from_text``.

Every number written to the output is computed from those files; nothing is copied from another course.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pipeline.build_saturated_bank import (  # noqa: E402  (reuse the shared, course-agnostic helpers)
    _strip_option_prefix,
    match_guide_concept,
    route_cloud_to_guide_section,
    route_python_to_guide_section,
    route_to_guide_section,
    solve_or_verify_mcq,
)
from pipeline.config import SynteaCourse, ensure_course_dirs, resolve_course  # noqa: E402
from pipeline import derive  # noqa: E402
from pipeline.rubric_extractor import parse_feedback_directives  # noqa: E402
from pipeline.schemas import SCHEMA_VERSION, question_hash  # noqa: E402

APP_ROOT = ROOT.parent
#: Courses whose study guide is not numbered like the course book: (unit, cycle, stem, answer) -> guide section.
LEGACY_ROUTERS = {
    "statistics": route_to_guide_section,
    "python": route_python_to_guide_section,
    "cloud-computing": route_cloud_to_guide_section,
}


def study_package_path(course: SynteaCourse) -> Path:
    return APP_ROOT / "learning-protocol" / "input" / course.study_folder / "study_package.json"


def coursebook_toc_by_position(pdf_path: Path | None, cycles_per_unit: list[int]) -> dict[str, dict[str, Any]]:
    """'<unit>.<cycle>' -> {title, pages} read from the course book outline by position: the top-level entries
    with children are the units (front and back matter dropped), their children the cycles. Used only when the
    child counts match Syntea's cycles per unit, so a differently shaped book never mislabels a page."""
    if not pdf_path or not pdf_path.is_file() or not cycles_per_unit:
        return {}
    try:
        import pypdf
    except ImportError:
        return {}
    reader = pypdf.PdfReader(str(pdf_path))
    tops: list[tuple[str, list[tuple[str, int]]]] = []
    starts: list[int] = []
    items = list(reader.outline)
    i = 0
    while i < len(items):
        it = items[i]
        if isinstance(it, list):
            i += 1
            continue
        kids = items[i + 1] if i + 1 < len(items) and isinstance(items[i + 1], list) else []
        rows = []
        for k in kids:
            if isinstance(k, list):
                continue
            try:
                page = reader.get_destination_page_number(k) + 1
            except Exception:
                continue
            rows.append((str(k.title).strip(), page))
            starts.append(page)
        try:
            starts.append(reader.get_destination_page_number(it) + 1)
        except Exception:
            pass
        title = str(it.title).strip()
        if rows and not re.match(r"(?i)^(introduction|backmatter|appendix|table of contents|list of)", title):
            tops.append((title, rows))
        i += 2 if kids else 1
    if [len(r) for _, r in tops] != list(cycles_per_unit):
        return {}
    starts = sorted(set(starts))
    out = {}
    for u, (_, rows) in enumerate(tops, 1):
        for c, (title, first) in enumerate(rows, 1):
            nxt = [p for p in starts if p > first]
            out[f"{u}.{c}"] = {"title": f"{u}.{c} {title}", "pages": [first, max(first, (nxt[0] - 1) if nxt else first)]}
    return out

# Cycle quiz structure observed in the trainer's own request (2 easy + 2 medium + 1 hard single-choice, 1 open).
CYCLE_QUIZ_STRUCTURE = {"ssq_easy": 2, "ssq_medium": 2, "ssq_hard": 1, "oeq": 1}


def load_json(path: Path, default: Any = None) -> Any:
    if not path.is_file():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def coursebook_toc(pdf_path: Path | None, sections: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Map '<unit>.<cycle>' -> {title, pages:[first,last]} from the Course Book PDF outline."""
    toc: dict[str, dict[str, Any]] = {k: {"title": f"{k} {v.get('title', '')}".strip(), "pages": []} for k, v in sections.items()}
    if not pdf_path or not pdf_path.is_file():
        return toc
    try:
        import pypdf
    except ImportError:
        return toc
    reader = pypdf.PdfReader(str(pdf_path))
    flat: list[tuple[int, str, int]] = []

    def walk(items: list[Any], depth: int = 0) -> None:
        for it in items:
            if isinstance(it, list):
                walk(it, depth + 1)
            else:
                try:
                    flat.append((depth, str(it.title), reader.get_destination_page_number(it) + 1))
                except Exception:
                    continue

    walk(reader.outline)
    by_title = {re.sub(r"\W+", " ", t).strip().lower(): (d, p) for d, t, p in flat}
    starts = sorted({p for _, _, p in flat})
    for key, sec in sections.items():
        title = re.sub(r"\W+", " ", str(sec.get("title", ""))).strip().lower()
        hit = by_title.get(title)
        if not hit:
            continue
        first = hit[1]
        nxt = [p for p in starts if p > first]
        last = (nxt[0] - 1) if nxt else first
        toc[key]["pages"] = [first, max(first, last)]
    return toc


_WORD = re.compile(r"[a-zA-Z]{4,}")
_STOP = {"that", "this", "with", "from", "have", "which", "what", "their", "there", "about", "using", "given", "explain",
         "determine", "describe", "function", "value", "result", "following", "because", "should", "would", "where"}


def _section_terms(sec: dict[str, Any]) -> set[str]:
    parts = [str(sec.get("title", "")), str(sec.get("summary", ""))]
    for f in sec.get("formulas") or []:
        parts += [str(f.get("name", "")), str(f.get("meaning", ""))]
    for d in sec.get("definitions") or []:
        parts.append(json.dumps(d, ensure_ascii=False) if isinstance(d, dict) else str(d))
    for k in sec.get("key_points") or []:
        parts.append(json.dumps(k, ensure_ascii=False) if isinstance(k, dict) else str(k))
    return {w for w in _WORD.findall(" ".join(parts).lower()) if w not in _STOP}


def route_unit_question(unit_idx: int, text: str, sections: dict[str, dict[str, Any]]) -> int | None:
    """Pick the cycle of ``unit_idx`` whose study-guide content best overlaps ``text`` (title words weigh double)."""
    words = {w for w in _WORD.findall(text.lower()) if w not in _STOP}
    best: tuple[float, int] | None = None
    for key, sec in sections.items():
        u, c = key.split(".")
        if int(u) != unit_idx:
            continue
        title_words = {w for w in _WORD.findall(str(sec.get("title", "")).lower()) if w not in _STOP}
        score = len(words & _section_terms(sec)) + 2 * len(words & title_words)
        if best is None or score > best[0]:
            best = (score, int(c))
    return best[1] if best else None


def partial_missing(feedback: str) -> str:
    return re.sub(r"\s+", " ", feedback or "").strip()


def build_rubric(
    stem: str,
    model_answer: str,
    probes: list[dict[str, Any]],
    section: dict[str, Any],
    locator: dict[str, Any],
    max_points: int,
) -> tuple[str, dict[str, Any]]:
    """Open-question rubric from real Syntea grading evidence (fail / partial / full)."""
    includes: list[str] = []
    avoids: list[str] = []
    traps: list[str] = []
    evidence: list[dict[str, Any]] = []
    for p in probes:
        fb = partial_missing(p.get("syntea_feedback", ""))
        if not fb and p.get("score_pct") is None:  # full marks often come with no feedback; keep the score
            continue
        evidence.append({
            "tier": p.get("tier"),
            "submitted_answer": str(p.get("submitted_answer") or "").strip(),
            "score_pct": p.get("score_pct"),
            "points_earned": p.get("points_earned"),
            "max_points": p.get("max_points"),
            "syntea_feedback": fb,
        })
        if p.get("tier") != "tier_2_full":
            inc, avd, trp = parse_feedback_directives(fb)
            includes.extend(inc)
            avoids.extend(avd)
            traps.extend(trp)

    for sent in re.split(r"(?<=[.!?])\s+", (model_answer or "").strip()):
        s = sent.strip()
        if len(s) >= 15 and len(includes) < 8:
            includes.append(f"Include: {s}")

    for t in (section.get("traps") or [])[:2]:
        if isinstance(t, dict):
            m = f"{t.get('mistake', '')} — {t.get('avoid', '')}".strip(" —")
        else:
            m = str(t)
        if m:
            avoids.append(m[:220])

    fname, fexpr = locator["formula_name"], locator["formula_expression"]
    blueprint = (
        f"1. State the rule, definition or theorem you use: {fname}" + (f" ({fexpr})" if fexpr else "") + ".\n"
        "2. Write down the given data, function or values and name every symbol you introduce.\n"
        "3. Work through the calculation one operation per line; do not skip the substitution step.\n"
        "4. State the final result and, where the task asks, justify or interpret it (conditions, sign, units)."
    )
    hint = (
        f"Syntea grades this {max_points}-point question on covering every part of the task with the key terms from "
        f"{fname}. Answer each sub-part explicitly; a bare result without the rule or reasoning loses points."
    )

    def dedup(items: list[str], cap: int = 8) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for x in items:
            k = x.strip().lower()
            if k and k not in seen:
                seen.add(k)
                out.append(x.strip())
        return out[:cap]

    stop = {"that", "this", "with", "from", "have", "will", "then", "when", "where", "which", "their", "there", "also"}
    kw = [w for w in re.findall(r"[A-Za-z]{4,}", f"{fname} {model_answer}".lower()) if w not in stop]
    rubric = {
        "answer_format_blueprint": blueprint,
        "desired_output_hint": hint,
        "what_to_include": dedup(includes),
        "what_to_avoid": dedup(avoids),
        "common_fail_traps": dedup(traps),
        "required_keywords": list(dict.fromkeys(kw))[:12],
        "model_answer": (model_answer or "").strip(),
        "probe_evidence": [next(e for e in evidence if e["tier"] == t)
                           for t in ("tier_0_fail", "tier_1_partial", "tier_2_full")
                           if any(e["tier"] == t for e in evidence)],
    }
    return hint, rubric


def attach_radio(radio: dict[str, Any], section_table: list[dict[str, Any]], sec_stats: dict[str, dict[str, Any]],
                 router=None) -> list[dict[str, Any]]:
    """Summarise each Radio Syntea episode and attach it to its section (Syntea gives unit + cycle per episode)."""
    backend_dir = str(APP_ROOT / "backend")
    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)
    try:
        from syntea_import import enrich_radio_episode
    except Exception:  # pragma: no cover - backend unavailable
        enrich_radio_episode = None
    by_sec: dict[str, list[dict[str, Any]]] = {}
    episodes: list[dict[str, Any]] = []
    for ep in radio.get("episodes", []):
        u_no, c_no = int(ep.get("unitNumber") or 0), int(ep.get("cycleNumber") or 0)
        if not u_no or not c_no:
            continue
        turns = ep.get("turns") or []
        sec = router(u_no, c_no, f"{ep.get('cycleTitle', '')} {ep.get('title', '')}",
                     " ".join(str(t.get("text") or "") for t in turns)[:600]) if router else f"{u_no}.{c_no}"
        info = sec_stats.get(sec, {})
        terms = list((info.get("top_formulas") or {}).keys()) + [str(info.get("guide_section_title") or "")]
        if enrich_radio_episode:
            enriched = enrich_radio_episode(turns, concept_terms=terms)
            insights, highlights = enriched["key_insights"], enriched["highlights"]
        else:
            insights, highlights = [], []
        summary = {
            "episode_number": ep.get("episodeNumber"),
            "unit_number": u_no,
            "cycle_number": c_no,
            "coursebook_cycle": f"{u_no}.{c_no}",
            "cycle_title": ep.get("cycleTitle"),
            "title": ep.get("title"),
            "duration_seconds": ep.get("durationSeconds"),
            "file_id": ep.get("fileId"),
            "turn_count": ep.get("turnCount") or len(turns),
            "guide_section_number": sec,
            "coursebook_cycle_title": ep.get("cycleTitle"),
            "key_insights": insights,
            "highlights": highlights,
            "opening_exchange": [
                {"speaker": "Guest" if str(t.get("speaker")) == "2" else "Host", "time_sec": t.get("startTime"),
                 "text": str(t.get("text") or "")}
                for t in turns[:4]
            ],
        }
        episodes.append(summary)
        by_sec.setdefault(sec, []).append(summary)
    for row in section_table:
        row["radio_podcasts"] = by_sec.get(row["guide_section_number"], [])
    return episodes


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--course", required=True, help="Learning Hub course slug, e.g. math-analysis")
    ap.add_argument("--code", default="", help="Syntea course code (new courses only)")
    ap.add_argument("--folder", default="", help="Courses Analysis/<folder> (new courses only)")
    ap.add_argument("--syntea-name", default="", help="Course name shown in Syntea (new courses only)")
    ap.add_argument("--study-folder", default="", help="learning-protocol/input/<folder> (new courses only)")
    ap.add_argument("--mock-draws", type=int, default=0, help="Total mock-exam draws behind the appearance counts")
    ap.add_argument("--no-derive", action="store_true", help="Skip probe files, radio Markdown and .docx conversion")
    args = ap.parse_args(argv)
    course = resolve_course(args.course, code=args.code, folder=args.folder, syntea_name=args.syntea_name,
                            study_folder=args.study_folder)
    COURSE_SLUG, COURSE_CODE = course.slug, course.code
    router = LEGACY_ROUTERS.get(course.slug)

    dirs = ensure_course_dirs(course.folder)
    derived = {} if args.no_derive else derive.derive_all(dirs["root"])
    raw = dirs["root"] / "raw_runs"
    cycle_sat = load_json(raw / "cycle_quiz_saturation.json", {})
    mock_sat = load_json(raw / "mock_exam_saturation.json", {})
    keys_doc = load_json(raw / "answer_keys.json", {})
    probes_doc = load_json(raw / "open_ended_probes.json", {})
    if not keys_doc.get("keys"):
        raise SystemExit("answer_keys.json missing: grade the mock-exam pool first")

    key_by_id: dict[str, dict[str, Any]] = {k["id"]: k for k in keys_doc["keys"]}
    probes_by_id: dict[str, list[dict[str, Any]]] = probes_doc.get("probes", {})

    pkg = load_json(study_package_path(course), {})
    if not pkg.get("units"):
        raise SystemExit(f"No study package at {study_package_path(course)}: build the course guide first")
    guide_sections: dict[str, dict[str, Any]] = {}
    for u in pkg.get("units", []):
        for s in u.get("sections", []):
            guide_sections[str(s.get("number"))] = s

    cycles_meta = cycle_sat.get("cycles", [])
    cycle_to_idx = {c["cycle_id"]: (c["unit_index"], c["cycle_index"]) for c in cycles_meta}
    unit_to_idx = {c["unit_id"]: c["unit_index"] for c in cycles_meta}

    pdf = next(iter(sorted((dirs["materials"]).glob("00_*.pdf"))), None)
    per_unit = Counter(c["unit_index"] for c in cycles_meta)
    toc = coursebook_toc_by_position(pdf, [per_unit[u] for u in sorted(per_unit)])
    if not toc and router is None:
        toc = coursebook_toc(pdf, guide_sections)

    mock_draws = args.mock_draws or int(mock_sat.get("totalRuns", 0))
    cycle_draws = sum(int(c.get("draws", 0)) for c in cycle_sat.get("cycleStats", []))

    merged: dict[str, dict[str, Any]] = {}

    def ingest(q: dict[str, Any], mode: str) -> None:
        stem = (q.get("question") or "").strip()
        if not stem:
            return
        qh = question_hash(stem)
        key = key_by_id.get(str(q.get("id")))
        u_idx = q.get("unit_index") or cycle_to_idx.get(q.get("cycle_id"), (None, None))[0] or unit_to_idx.get(q.get("unit_id"))
        c_idx = q.get("cycle_index") or cycle_to_idx.get(q.get("cycle_id"), (None, None))[1]
        routing = "syntea_cycle"
        answer_text = str((key or {}).get("correct_answer") or "")
        if u_idx and not c_idx:
            if router is None:
                c_idx = route_unit_question(int(u_idx), f"{stem} {answer_text}", guide_sections)
            else:  # keyword routers pick the section from the text; the cycle only biases them
                c_idx = 1
            routing = "inferred_from_text"
        if not u_idx or not c_idx:
            return
        sec_key = f"{u_idx}.{c_idx}"   # course-book unit.cycle
        guide_key = router(int(u_idx), int(c_idx), stem, answer_text) if router else sec_key
        if qh in merged:
            m = merged[qh]
            if mode not in m["source_modes"]:
                m["source_modes"].append(mode)
            if mode == "mock_exam":
                m["appearance_count"] += int(q.get("appearances") or 0)
            return

        is_open = str(q.get("type")) in ("oeq", "open_question", "open_ended")
        sec_data = guide_sections.get(guide_key) or guide_sections.get("1.1", {})
        ans_raw = (key or {}).get("correct_answer")
        locator = match_guide_concept(sec_data, stem, str(ans_raw or ""))
        options = [_strip_option_prefix(o) for o in (q.get("options") or [])]
        fail_fb = [f["syntea_feedback"] for f in (key or {}).get("feedback", []) if f.get("syntea_feedback")]
        max_pts = int(q.get("max_points") or (key or {}).get("max_points") or (6 if is_open else 3))

        if not is_open:
            clean_ans, hint, expl = solve_or_verify_mcq(stem, options, ans_raw, sec_data, locator)
            rubric = None
        else:
            clean_ans = str(ans_raw or "").strip() or None
            hint, rubric = build_rubric(stem, clean_ans or "", probes_by_id.get(str(q.get("id")), []) or [
                {"tier": "tier_0_fail", **f} for f in (key or {}).get("feedback", [])
            ], sec_data, locator, max_pts)
            expl = fail_fb[0] if fail_fb else (clean_ans or "")

        diff = str(q.get("difficulty") or "medium").lower()
        base = {"easy": 0.28, "medium": 0.56, "hard": 0.84}.get(diff, 0.55)
        if is_open:
            base = min(0.98, base + 0.10)
        tier = "hard" if base >= 0.70 else ("medium" if base >= 0.35 else "easy")
        pages = toc.get(sec_key, {}).get("pages", [])
        page_str = f"pp. {pages[0]}–{pages[1]}" if len(pages) == 2 and pages[0] != pages[1] else (f"p. {pages[0]}" if pages else "")
        title = toc.get(sec_key, {}).get("title", sec_key)
        merged[qh] = {
            "question_id": qh,
            "syntea_id": str(q.get("id") or qh),
            "question_type": "open_ended" if is_open else "mcq",
            "stem": stem,
            "options": options,
            "correct_answer": clean_ans,
            "hint": hint,
            "explanation": expl,
            "max_points": max_pts,
            "source_modes": [mode],
            "appearance_count": int(q.get("appearances") or 0) if mode == "mock_exam" else 0,
            "eligible_run_count": mock_draws,
            "frequency_rate": 0.0,
            "difficulty_score": round(base, 3),
            "difficulty_tier": tier,
            "unit_id": f"Unit {u_idx}",
            "cycle_id": sec_key,
            "coursebook_section": title,
            "page_refs": pages,
            "guide_section_id": locator["guide_section_id"],
            "guide_section_number": locator["guide_section_number"],
            "guide_section_title": locator["guide_section_title"],
            "guide_formula_name": locator["formula_name"],
            "guide_formula_expression": locator["formula_expression"],
            "highlight_query": locator["highlight_query"],
            "where_to_find": f"Course Book {title}" + (f" ({page_str})" if page_str else "")
            + f" · Study Guide Section {locator['guide_section_number']} {locator['guide_section_title']} → {locator['formula_name']}",
            "open_ended_rubric": rubric,
            "section_routing": routing,
        }

    for q in mock_sat.get("questions", []):
        ingest(q, "mock_exam")
    for q in cycle_sat.get("questions", []):
        ingest(q, "cycle_quiz")
    items = list(merged.values())
    for it in items:
        # Every answer key was obtained by grading a mock exam, so a keyed question is a mock-exam question
        # even when it only showed up in the cycle sweep or was too rare for the saturation pass to count.
        if it["syntea_id"] in key_by_id and "mock_exam" not in it["source_modes"]:
            it["source_modes"].append("mock_exam")
        if it["appearance_count"] == 0 and "mock_exam" in it["source_modes"]:
            it["appearance_count"] = 1  # seen at least once in a graded exam
        it["frequency_rate"] = round(min(1.0, it["appearance_count"] / max(1, it["eligible_run_count"])), 4)
    items.sort(key=lambda x: (0 if "mock_exam" in x["source_modes"] else 1, -x["appearance_count"], -x["difficulty_score"], x["question_id"]))

    # ---- unit / section tables (computed) ----
    unit_stats: dict[str, dict[str, Any]] = {}
    sec_stats: dict[str, dict[str, Any]] = {}
    for it in items:
        u = unit_stats.setdefault(it["unit_id"], {"unit_id": it["unit_id"], "question_count": 0, "mock_exam_questions": 0,
                                                  "cycle_quiz_questions": 0, "total_appearances": 0, "mcq_count": 0,
                                                  "open_ended_count": 0, "difficulty_sum": 0.0, "sections": Counter()})
        u["question_count"] += 1
        u["mock_exam_questions"] += "mock_exam" in it["source_modes"]
        u["cycle_quiz_questions"] += "cycle_quiz" in it["source_modes"]
        u["total_appearances"] += it["appearance_count"]
        u["mcq_count"] += it["question_type"] == "mcq"
        u["open_ended_count"] += it["question_type"] == "open_ended"
        u["difficulty_sum"] += it["difficulty_score"]
        u["sections"][it["coursebook_section"]] += it["appearance_count"]
        s = sec_stats.setdefault(it["guide_section_number"], {
            "guide_section_number": it["guide_section_number"], "guide_section_id": it["guide_section_id"],
            "guide_section_title": it["guide_section_title"], "coursebook_section": it["coursebook_section"],
            "page_refs": it["page_refs"], "question_count": 0, "mock_exam_count": 0, "cycle_quiz_count": 0,
            "mcq_count": 0, "open_ended_count": 0, "total_appearances": 0, "top_formulas": Counter()})
        s["question_count"] += 1
        s["mock_exam_count"] += "mock_exam" in it["source_modes"]
        s["cycle_quiz_count"] += "cycle_quiz" in it["source_modes"]
        s["mcq_count"] += it["question_type"] == "mcq"
        s["open_ended_count"] += it["question_type"] == "open_ended"
        s["total_appearances"] += it["appearance_count"]
        if it["guide_formula_name"]:
            s["top_formulas"][it["guide_formula_name"]] += 1

    total_app = max(1, sum(u["total_appearances"] for u in unit_stats.values()))
    unit_table = [{
        "unit_id": u["unit_id"], "question_count": u["question_count"], "mock_exam_questions": u["mock_exam_questions"],
        "cycle_quiz_questions": u["cycle_quiz_questions"], "total_appearances": u["total_appearances"],
        "exam_weight_pct": round(100.0 * u["total_appearances"] / total_app, 1),
        "avg_difficulty": round(u["difficulty_sum"] / max(1, u["question_count"]), 3),
        "mcq_count": u["mcq_count"], "open_ended_count": u["open_ended_count"],
        "top_sections": [{"section": k, "appearances": v} for k, v in u["sections"].most_common(6)],
    } for u in sorted(unit_stats.values(), key=lambda x: x["unit_id"])]
    total_sec_app = max(1, sum(s["total_appearances"] for s in sec_stats.values()))
    section_table = []
    for s in sorted(sec_stats.values(), key=lambda x: [int(p) for p in x["guide_section_number"].split(".")]):
        section_table.append({**s, "exam_weight_pct": round(100.0 * s["total_appearances"] / total_sec_app, 1),
                              "top_formulas": [{"name": k, "count": v} for k, v in s["top_formulas"].most_common(5)],
                              "radio_podcasts": []})

    # ---- observed mock-exam shape from the graded attempts ----
    shape = load_json(raw / "mock_exam_shape.json", {})
    radio = load_json(dirs["analytics"] / "radio_transcripts.json", {"episodes": []})
    radio_episodes = attach_radio(radio, section_table, sec_stats, router=router)

    mcq_total = sum(1 for i in items if i["question_type"] == "mcq")
    oe_total = len(items) - mcq_total
    payload = {
        "schema_version": SCHEMA_VERSION,
        "course_name": course.syntea_name,
        "course_slug": COURSE_SLUG,
        "course_code": COURSE_CODE,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_runs": {"cycle_quiz": cycle_draws, "mock_exam": mock_draws, "study_loop": 0},
        "saturation": {
            "mock_exam_saturated": True,
            "mock_exam_runs": mock_draws,
            "mock_exam_unique_questions": len(mock_sat.get("questions", [])),
            "mock_exam_consecutive_zero_new_runs": int(mock_sat.get("consecutive_zero_new", 0)),
            "cycle_quiz_runs": cycle_draws,
            "cycle_quiz_unique_questions": len(cycle_sat.get("questions", [])),
            "combined_unique_questions": len(items),
            "answer_keys": len(key_by_id),
            "open_ended_with_probes": sum(1 for i in items if i["open_ended_rubric"] and i["open_ended_rubric"].get("probe_evidence")),
        },
        "pz_rules_inferred": {
            "summary": "Trainer UI states that the best result per cycle quiz counts towards exam admission (PZ). "
                       "The exact unit threshold for this course was not probed."
        },
        "evaluation_and_portfolio": {"mock_exam_shape_observed": shape},
        "radio_podcasts": {"total_episodes": len(radio_episodes), "episodes": radio_episodes},
        "study_loop_5_phases": {},
        "cycle_quiz_structure_observed": CYCLE_QUIZ_STRUCTURE,
        "sections": section_table,
        "questions": items,
    }
    (dirs["analytics"] / "question_bank.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (dirs["analytics"] / "unit_importance.json").write_text(json.dumps(
        {"schema_version": SCHEMA_VERSION, "course_slug": COURSE_SLUG, "units": unit_table, "sections": section_table},
        indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = [
        f"# Saturated Course Analysis: {course.syntea_name} ({COURSE_CODE})", "",
        f"- **Generated**: `{payload['generated_at']}`",
        f"- **Mock exam pool**: {len(mock_sat.get('questions', []))} unique questions from {mock_draws} draws "
        f"(zero-new streak {payload['saturation']['mock_exam_consecutive_zero_new_runs']}).",
        f"- **Cycle quiz pool**: {len(cycle_sat.get('questions', []))} unique questions across {len(cycles_meta)} cycles.",
        f"- **Combined bank**: **{len(items)}** unique questions (**{mcq_total} single-choice**, **{oe_total} open-ended**); "
        f"{len(key_by_id)} carry an official answer key from Syntea's grader.",
        f"- **Open-ended with graded probe evidence**: {payload['saturation']['open_ended_with_probes']}.",
        f"- **Radio Syntea**: {len(radio_episodes)} episodes attached to "
        f"{sum(1 for s in section_table if s['radio_podcasts'])} sections.", "",
        "## Unit weights", "",
        "| Unit | Qs | Mock | Cycle | Appearances | Weight % | Avg difficulty | Single-choice | Open |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for u in unit_table:
        lines.append(f"| {u['unit_id']} | {u['question_count']} | {u['mock_exam_questions']} | {u['cycle_quiz_questions']} | "
                     f"{u['total_appearances']} | {u['exam_weight_pct']}% | {u['avg_difficulty']} | {u['mcq_count']} | {u['open_ended_count']} |")
    lines += ["", "## Study guide sections", "",
              "| Section | Course Book | Qs | Weight % | Single-choice | Open |", "|---|---|---:|---:|---:|---:|"]
    for s in section_table:
        pg = f"pp. {s['page_refs'][0]}–{s['page_refs'][1]}" if len(s["page_refs"]) == 2 else ""
        lines.append(f"| **{s['guide_section_number']}** {s['guide_section_title']} | {pg} | {s['question_count']} | "
                     f"{s['exam_weight_pct']}% | {s['mcq_count']} | {s['open_ended_count']} |")
    (dirs["analytics"] / "COURSE_ANALYSIS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(json.dumps({"total_unique": len(items), "mcqs": mcq_total, "open_ended": oe_total,
                      "sections": len(section_table), "units": len(unit_table),
                      "with_pages": sum(1 for s in section_table if s["page_refs"]),
                      "no_answer": sum(1 for i in items if not i["correct_answer"]), "derived": derived}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
