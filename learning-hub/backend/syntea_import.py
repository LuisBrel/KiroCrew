"""Offline, idempotent importer from Syntea Courses Analysis into Learning Hub."""
from __future__ import annotations

import hashlib
import json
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
    "cloud-computing": "cloud_computing",
    "german": "german_a1_b2_researched",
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
    meta = {
        "course_name": qb.get("course_name", ""),
        "course_code": qb.get("course_code", ""),
        "generated_at": qb.get("generated_at", ""),
        "total_runs": qb.get("total_runs", {}),
        "saturation": qb.get("saturation", {}),
        "pz_rules_inferred": qb.get("pz_rules_inferred", {}),
        "evaluation_and_portfolio": qb.get("evaluation_and_portfolio", {}),
        "radio_podcasts": qb.get("radio_podcasts", {}),
        "study_loop_5_phases": qb.get("study_loop_5_phases", {}),
    }
    units = ui.get("units", [])
    sections = qb.get("sections") or ui.get("sections") or []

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
        # Mirror exam_prep store into installed ~/.kiro/crew/apps/learning-hub/data/tutor/exam_prep/ if running on the real repo
        real_repo = Path(__file__).resolve().parents[1]
        installed_data = Path.home() / ".kiro" / "crew" / "apps" / "learning-hub" / "data" / "tutor" / "exam_prep"
        local_store_file = practice.exam_prep_path(course_slug)
        if repo_root.resolve() == real_repo and local_store_file.is_file() and installed_data.parents[1].is_dir():
            try:
                installed_data.mkdir(parents=True, exist_ok=True)
                shutil.copy2(local_store_file, installed_data / local_store_file.name)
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
