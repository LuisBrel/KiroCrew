"""Offline, idempotent importer from Syntea Courses Analysis into Learning Hub."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import course_catalog
import practice

SUPPORTED_SCHEMA_VERSION = "1.0.0"

COURSE_SOURCE_FOLDERS = {
    "statistics": "statistics",
    "computer-vision": "introduction_to_computer_vision",
    "math-analysis": "math_analysis",
    "artificial-intelligence": "artificial_intelligence",
    "python": "python_zero_to_ml_ai",
    "oop-functional-python": "oop_functional_python",
    "cloud-computing": "cloud_computing",
    "german": "german_a1_b2_researched",
    "german-c1": "german_b2_c1",
    "spanish": "spanish_a1_b2",
    "interdisciplinary-knowledge": "interdisciplinary-knowledge",
    "communication-business": "communication-business",
}


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _is_valid_pdf(path: Path) -> bool:
    if not path.is_file() or path.stat().st_size == 0:
        return False
    with path.open("rb") as handle:
        return handle.read(4) == b"%PDF"


def validate_analysis_dir(analysis_dir: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    """Validate and load analytics/question_bank.json and unit_importance.json."""
    qb_path = analysis_dir / "analytics" / "question_bank.json"
    ui_path = analysis_dir / "analytics" / "unit_importance.json"
    if not qb_path.is_file():
        raise FileNotFoundError(f"Missing {qb_path}")
    qb = json.loads(qb_path.read_text(encoding="utf-8"))
    if qb.get("schema_version") != SUPPORTED_SCHEMA_VERSION:
        raise ValueError(f"Unsupported question_bank schema_version: {qb.get('schema_version')!r}")
    if not isinstance(qb.get("questions"), list):
        raise ValueError("question_bank.json must contain a questions list")
    ui = json.loads(ui_path.read_text(encoding="utf-8")) if ui_path.is_file() else {"units": []}
    return qb, ui


def sync_materials_to_learning_protocol(
    materials_dir: Path,
    course_slug: str,
    repo_root: Path,
    *,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Idempotently copy validated PDFs from Syntea materials/ into learning-protocol/input/<folder>/sources/."""
    if not materials_dir.is_dir():
        return {"copied": 0, "skipped": 0, "invalid": 0, "target_dir": None}

    folder = COURSE_SOURCE_FOLDERS.get(course_slug, course_slug.replace("-", "_"))
    target_dir = repo_root / "learning-protocol" / "input" / folder / "sources" / "syntea"
    copied = 0
    skipped = 0
    invalid = 0
    records: list[dict[str, Any]] = []

    pdfs = sorted(materials_dir.rglob("*.pdf"))
    for src in pdfs:
        if ".staging" in src.parts:
            continue
        if not _is_valid_pdf(src):
            invalid += 1
            continue
        rel = src.relative_to(materials_dir)
        dst = target_dir / rel
        src_hash = _sha256_file(src)
        if dst.is_file() and _sha256_file(dst) == src_hash:
            skipped += 1
        else:
            copied += 1
            if not dry_run:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
        records.append({"relative_path": str(rel), "sha256": src_hash, "size_bytes": src.stat().st_size})

    # Also sync Radio Syntea podcast transcripts (.md) and datasets (.csv, .tsv)
    for ext in ("*.md", "*.csv", "*.tsv"):
        for src in sorted(materials_dir.rglob(ext)):
            if ".staging" in src.parts or src.stat().st_size == 0:
                continue
            rel = src.relative_to(materials_dir)
            dst = target_dir / rel
            src_hash = _sha256_file(src)
            if dst.is_file() and _sha256_file(dst) == src_hash:
                skipped += 1
            else:
                copied += 1
                if not dry_run:
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dst)
            records.append({"relative_path": str(rel), "sha256": src_hash, "size_bytes": src.stat().st_size})

    if not dry_run and records:
        target_dir.mkdir(parents=True, exist_ok=True)
        manifest_path = target_dir / ".syntea_sync_manifest.json"
        practice.atomic_write_json(manifest_path, {"course_slug": course_slug, "files": records})

    return {"copied": copied, "skipped": skipped, "invalid": invalid, "target_dir": str(target_dir)}


_PODCAST_INTRO_OUTRO_RX = re.compile(
    r"(?:welcome to radio syntea|smart learning on the go|that wraps up|thanks for listening|"
    r"thank you for listening|see you next time|until next time|join us next)",
    re.IGNORECASE,
)
_PODCAST_SIGNAL_RX = re.compile(
    r"\b(?:refers to|means|defined as|definition|difference between|advantage|disadvantage|"
    r"catch|limitation|risk|trade-?off|remember|important|crucial|unlike|whereas|however|"
    r"formula|rule|percent|rate|example|for instance|because|therefore|in short|key takeaway)\b",
    re.IGNORECASE,
)


def _expand_concept_terms(raw_terms: list[str]) -> list[str]:
    terms: list[str] = []
    seen: set[str] = set()
    for raw in raw_terms:
        s = str(raw or "").strip()
        if not s:
            continue
        candidates = [s]
        for inner in re.findall(r"\(([^)]+)\)", s):
            for part in re.split(r"[,;/]", inner):
                candidates.append(part.strip())
        base = re.sub(r"\s*\([^)]*\)", "", s).strip()
        if base:
            candidates.append(base)
        for cand in candidates:
            clean = re.sub(r"\s+", " ", cand).strip(" .,:;")
            low = clean.lower()
            if len(clean) < 3 or low in seen:
                continue
            if len(clean) == 3 and not clean.isupper():
                continue
            seen.add(low)
            terms.append(clean)
    terms.sort(key=len, reverse=True)
    return terms[:36]


def enrich_radio_episode(
    raw_turns: list[dict[str, Any]],
    *,
    concept_terms: list[str] | None = None,
) -> dict[str, Any]:
    """Normalize full podcast turns and select untruncated key highlights with matched terms."""
    terms = _expand_concept_terms(concept_terms or [])
    normalized: list[dict[str, Any]] = []
    scored: list[tuple[float, int]] = []

    for idx, t in enumerate(raw_turns or []):
        text = re.sub(r"\s+", " ", str(t.get("text") or "")).strip()
        if not text:
            continue
        sp_raw = str(t.get("speaker") or "").strip().lower()
        speaker = "Guest" if sp_raw in ("2", "guest") else "Host"
        t_sec = int(round(float(t.get("startTime") if t.get("startTime") is not None else (t.get("time_sec") or 0))))
        matched: list[str] = []
        low_text = text.lower()
        for term in terms:
            if len(term) <= 4 and term.isupper():
                hit = re.search(rf"\b{re.escape(term)}\b", text)
            else:
                hit = re.search(rf"(?<!\w){re.escape(term.lower())}(?!\w)", low_text)
            if hit and not any(term.lower() in m.lower() or m.lower() in term.lower() for m in matched):
                matched.append(term)
            if len(matched) >= 4:
                break

        normalized.append({
            "turn_index": len(normalized),
            "speaker": speaker,
            "time_sec": t_sec,
            "text": text,
            "is_key": False,
            "matched_terms": matched,
        })
        cur_idx = len(normalized) - 1
        if len(text) >= 90 and not _PODCAST_INTRO_OUTRO_RX.search(text):
            score = (
                3.0 * len(matched)
                + (2.0 if speaker == "Guest" else 0.0)
                + 1.5 * min(3, len(_PODCAST_SIGNAL_RX.findall(text)))
                + (1.0 if len(text) >= 165 else 0.0)
                + min(1.5, len(text) / 400.0)
            )
            scored.append((score, cur_idx))

    # Pick up to 8 high-signal turns distributed across the episode
    chosen_indices: list[int] = []
    target_count = min(8, max(5, len(normalized) // 9)) if normalized else 0
    if scored and target_count:
        n_turns = max(1, len(normalized))
        bucket_count = min(target_count, n_turns)
        bucket_size = n_turns / bucket_count
        used_buckets: set[int] = set()
        # First pass: highest-scoring turn per bucket for broad episode coverage
        for _, t_idx in sorted(scored, key=lambda x: (-x[0], x[1])):
            b = min(bucket_count - 1, int(t_idx / bucket_size))
            if b not in used_buckets:
                used_buckets.add(b)
                chosen_indices.append(t_idx)
                if len(chosen_indices) >= target_count:
                    break
        # Second pass: fill remaining slots with top global scores (avoiding immediate duplicates)
        if len(chosen_indices) < target_count:
            chosen_set = set(chosen_indices)
            for _, t_idx in sorted(scored, key=lambda x: (-x[0], x[1])):
                if t_idx not in chosen_set:
                    chosen_indices.append(t_idx)
                    chosen_set.add(t_idx)
                    if len(chosen_indices) >= target_count:
                        break
    elif normalized:
        chosen_indices = [i for i in range(len(normalized)) if len(normalized[i]["text"]) >= 75][:6]

    chosen_set = set(chosen_indices)
    highlights: list[dict[str, Any]] = []
    for t_idx in sorted(chosen_set):
        turn = normalized[t_idx]
        turn["is_key"] = True
        highlights.append({
            "turn_index": turn["turn_index"],
            "speaker": turn["speaker"],
            "time_sec": turn["time_sec"],
            "text": turn["text"],
            "matched_terms": list(turn["matched_terms"]),
        })

    return {
        "turns": normalized,
        "highlights": highlights,
        "key_insights": [h["text"] for h in highlights],
    }


def _enrich_radio_podcasts(
    analysis_dir: Path | None,
    radio_meta: dict[str, Any],
    sections: list[dict[str, Any]],
    questions: list[dict[str, Any]],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Attach full untruncated turns & highlighted important parts from radio_transcripts.json."""
    raw_by_ep: dict[int, list[dict[str, Any]]] = {}
    if analysis_dir is not None:
        rt_path = analysis_dir / "analytics" / "radio_transcripts.json"
        if rt_path.is_file():
            try:
                rt = json.loads(rt_path.read_text(encoding="utf-8"))
                for ep in rt.get("episodes", []):
                    if isinstance(ep, dict) and ep.get("episodeNumber") is not None:
                        raw_by_ep[int(ep["episodeNumber"])] = ep.get("turns") or []
            except (OSError, ValueError):
                pass

    terms_by_sec: dict[str, list[str]] = {}
    for sec in sections:
        gs = str(sec.get("guide_section_number") or "")
        bucket = terms_by_sec.setdefault(gs, [])
        if sec.get("guide_section_title"):
            bucket.append(str(sec["guide_section_title"]))
        for f in sec.get("top_formulas") or []:
            if isinstance(f, dict) and f.get("name"):
                bucket.append(str(f["name"]))
    for q in questions:
        gs = str(q.get("guide_section_number") or "")
        bucket = terms_by_sec.setdefault(gs, [])
        for field in (q.get("guide_formula_name"), q.get("highlight_query")):
            if field:
                bucket.append(str(field))
        rub = q.get("open_ended_rubric")
        if isinstance(rub, dict):
            for kw in (rub.get("required_keywords") or [])[:6]:
                if kw:
                    bucket.append(str(kw))

    def _upgrade_ep(ep: dict[str, Any], *, keep_turns: bool) -> dict[str, Any]:
        out = dict(ep)
        ep_num = int(ep.get("episode_number") or 0)
        gs = str(ep.get("guide_section_number") or "")
        raw_turns = raw_by_ep.get(ep_num) or ep.get("turns") or []
        if raw_turns:
            enriched = enrich_radio_episode(raw_turns, concept_terms=terms_by_sec.get(gs, []))
            out["highlights"] = enriched["highlights"]
            out["key_insights"] = enriched["key_insights"]
            out["turn_count"] = len(enriched["turns"])
            if keep_turns:
                out["turns"] = enriched["turns"]
            else:
                out.pop("turns", None)
        return out

    meta_out = dict(radio_meta or {})
    if isinstance(meta_out.get("episodes"), list):
        meta_out["episodes"] = [
            _upgrade_ep(ep, keep_turns=True) for ep in meta_out["episodes"] if isinstance(ep, dict)
        ]

    sections_out: list[dict[str, Any]] = []
    for sec in sections:
        s_copy = dict(sec)
        if isinstance(s_copy.get("radio_podcasts"), list):
            s_copy["radio_podcasts"] = [
                _upgrade_ep(ep, keep_turns=False) for ep in s_copy["radio_podcasts"] if isinstance(ep, dict)
            ]
        sections_out.append(s_copy)
    return meta_out, sections_out


def _sync_downloadable_materials(src_dir: Path, dst_dir: Path, *, dry_run: bool = False) -> int:
    """Copy non-radio PDFs, datasets, and analysis docs into app runtime exam_prep_materials."""
    if not src_dir.is_dir():
        return 0
    copied = 0
    allowed_exts = {".pdf", ".md", ".txt", ".csv", ".tsv", ".json"}
    for src in sorted(src_dir.rglob("*")):
        if src.is_symlink() or not src.is_file() or src.stat().st_size == 0:
            continue
        rel = src.relative_to(src_dir)
        if any(p.startswith(".") for p in rel.parts):
            continue
        if rel.parts and rel.parts[0] in ("radio_transcripts", ".staging"):
            continue
        if src.suffix.lower() not in allowed_exts:
            continue
        if src.suffix.lower() == ".pdf" and not _is_valid_pdf(src):
            continue
        dst = dst_dir / rel
        if dst.is_file() and _sha256_file(dst) == _sha256_file(src):
            continue
        copied += 1
        if not dry_run:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    return copied


def import_course_analysis(
    analysis_dir: Path,
    course_slug: str,
    repo_root: Path,
    *,
    sync_materials: bool = True,
    trigger_factory: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Validate and import a Syntea Courses Analysis directory into Learning Hub."""
    if course_slug not in course_catalog.COURSE_TITLES:
        raise ValueError(f"Unknown course slug: {course_slug!r}")

    qb, ui = validate_analysis_dir(analysis_dir)
    materials_summary = {"copied": 0, "skipped": 0, "invalid": 0, "target_dir": None}
    if sync_materials:
        materials_summary = sync_materials_to_learning_protocol(
            analysis_dir / "materials", course_slug, repo_root, dry_run=dry_run
        )

    questions = qb.get("questions", [])
    units = ui.get("units", [])
    raw_sections = qb.get("sections") or ui.get("sections") or []
    radio_meta, sections = _enrich_radio_podcasts(
        analysis_dir, qb.get("radio_podcasts", {}), raw_sections, questions
    )
    meta = {
        "course_name": qb.get("course_name", ""),
        "course_code": qb.get("course_code", ""),
        "generated_at": qb.get("generated_at", ""),
        "total_runs": qb.get("total_runs", {}),
        "saturation": qb.get("saturation", {}),
        "pz_rules_inferred": qb.get("pz_rules_inferred", {}),
        "evaluation_and_portfolio": qb.get("evaluation_and_portfolio", {}),
        "radio_podcasts": radio_meta,
        "study_loop_5_phases": qb.get("study_loop_5_phases", {}),
    }

    if dry_run:
        store_summary = {
            "dry_run": True,
            "would_process": len(questions),
            "open_ended_with_rubric": sum(1 for q in questions if isinstance(q.get("open_ended_rubric"), dict)),
        }
    else:
        store_summary = practice.upsert_syntea_course_bank(
            course_slug, questions, meta, units=units, sections=sections
        )
        # Also write syntea_exam_bank.json into learning-protocol/input/<folder>/sources/syntea/
        # so the course generator (aion course factory / intake / brief) ingests the empirical exam signals.
        folder = COURSE_SOURCE_FOLDERS.get(course_slug, course_slug.replace("-", "_"))
        syntea_src_dir = repo_root / "learning-protocol" / "input" / folder / "sources" / "syntea"
        if syntea_src_dir.parent.is_dir():
            syntea_src_dir.mkdir(parents=True, exist_ok=True)
            analysis_md = analysis_dir / "analytics" / "COURSE_ANALYSIS.md"
            if analysis_md.is_file():
                shutil.copy2(analysis_md, syntea_src_dir / "SYNTEA_COURSE_ANALYSIS.md")
        # Sync downloadable PDFs/datasets into data/tutor/exam_prep_materials/<course>/
        app_mat_dir = practice.exam_prep_materials_dir(course_slug)
        mat_source = syntea_src_dir if syntea_src_dir.is_dir() else (analysis_dir / "materials")
        store_summary["materials_synced"] = _sync_downloadable_materials(mat_source, app_mat_dir)
        # Mirror exam_prep store & materials into installed ~/.kiro/crew/apps/learning-hub/data/tutor/ if running on the real repo
        real_repo = Path(__file__).resolve().parents[1]
        installed_tutor = Path.home() / ".kiro" / "crew" / "apps" / "learning-hub" / "data" / "tutor"
        installed_data = installed_tutor / "exam_prep"
        local_store_file = practice.exam_prep_path(course_slug)
        if repo_root.resolve() == real_repo and local_store_file.is_file() and installed_tutor.is_dir():
            try:
                installed_data.mkdir(parents=True, exist_ok=True)
                shutil.copy2(local_store_file, installed_data / local_store_file.name)
                _sync_downloadable_materials(app_mat_dir, installed_tutor / "exam_prep_materials" / course_slug)
                store_summary["mirrored_to_installed_app"] = True
            except OSError:
                store_summary["mirrored_to_installed_app"] = False

    factory_result = None
    if trigger_factory and not dry_run:
        folder = COURSE_SOURCE_FOLDERS.get(course_slug, course_slug.replace("-", "_"))
        cmd = [sys.executable, str(repo_root / "learning-protocol" / "aion.py"), "course", "intake", folder]
        proc = subprocess.run(cmd, cwd=repo_root / "learning-protocol", capture_output=True, text=True)
        factory_result = {"returncode": proc.returncode, "command": " ".join(cmd)}

    return {
        "status": "ok",
        "dry_run": dry_run,
        "course_slug": course_slug,
        "materials": materials_summary,
        "store": store_summary,
        "factory": factory_result,
    }
