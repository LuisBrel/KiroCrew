#!/usr/bin/env python3
"""Publish a validated study_package.json into the persistent learning runtime."""
from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path
from typing import Any, Iterable

from _common import atomic_write_json, load_json, require_workspace, safe_slug, sha256_file, slugify, utc_now

ROOT = Path(__file__).resolve().parents[1]


def _safe_piece(value: Any) -> str:
    text = str(value or "").strip()
    text = re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-").lower()
    return text or "item"


def _topic_id(slug: str, unit_number: Any, section_number: Any, title: str) -> str:
    return f"{slug}:u{_safe_piece(unit_number)}:s{_safe_piece(section_number)}:{slugify(title)[:48]}"


def _source_id(slug: str, name: str) -> str:
    return f"src:{slug}:{slugify(Path(name).name)[:64]}"


def _resolve_source(course_dir: Path, source_name: str) -> Path | None:
    direct = course_dir / source_name
    if direct.is_file():
        return direct
    basename = Path(source_name).name
    candidates = list(course_dir.rglob(basename))
    if candidates:
        return candidates[0]
    # The integrated IU examples keep handbook/assessment sources outside input/<slug>.
    candidates = list((ROOT / "examples").rglob(basename)) if (ROOT / "examples").exists() else []
    return candidates[0] if candidates else None


def _authority_for(name: str) -> str:
    low = name.lower()
    if "course_project" in low or "course book" in low or "coursebook" in low or "module" in low or "handbook" in low:
        return "official-course"
    if any(token in low for token in ("standard", "iso ", "cefr", "regulation", "gdpr", "rfc")):
        return "standard"
    if any(token in low for token in ("paper", "journal", "proceedings", "research")):
        return "primary-research"
    return "educational"


def _make_source_entries(slug: str, course_dir: Path, package: dict[str, Any], book_skill_dir: Path | None) -> list[dict[str, Any]]:
    names: list[str] = []
    meta = package.get("meta", {})
    for name in meta.get("generated_from", []):
        if isinstance(name, str) and name not in names:
            names.append(name)
    if "COURSE_PROJECT.md" not in names:
        names.insert(0, "COURSE_PROJECT.md")

    entries: list[dict[str, Any]] = []
    for name in names:
        path = _resolve_source(course_dir, name)
        exists = bool(path and path.is_file())
        entries.append({
            "id": _source_id(slug, name),
            "title": Path(name).name,
            "author_or_owner": package.get("meta", {}).get("institution", "Course source owner"),
            "authority": _authority_for(name),
            "version": "content-contract-source",
            "published_or_updated": None,
            "path_or_url": str(path.relative_to(ROOT)) if exists and path and ROOT in path.parents else str(path or course_dir / name),
            "sha256": sha256_file(path) if exists and path else "unavailable",
            "format": Path(name).suffix.lstrip(".").lower() or "directory",
            "rights_note": "Use and redistribution remain governed by the original source rights.",
            "ingestion_status": "accepted" if exists else "needs-review",
            "security_findings": [],
            "notes": "Resolved on disk." if exists else "Referenced by the content contract but not present in this portable repository snapshot.",
        })
    if book_skill_dir:
        skill_md = book_skill_dir / "SKILL.md"
        entries.append({
            "id": f"src:{slug}:book-to-skill",
            "title": f"{slug} generated source skill",
            "author_or_owner": "Local book-to-skill conversion",
            "authority": "educational",
            "version": sha256_file(skill_md)[:12] if skill_md.is_file() else "unknown",
            "published_or_updated": None,
            "path_or_url": str(book_skill_dir),
            "sha256": sha256_file(skill_md) if skill_md.is_file() else "unavailable",
            "format": "agent-skill",
            "rights_note": "Private derivative notes; do not redistribute copyrighted source content without permission.",
            "ingestion_status": "accepted" if skill_md.is_file() else "needs-review",
            "security_findings": [],
            "notes": "Optional on-demand reference layer compiled by book-to-skill.",
        })
    return entries


def _outcomes(section: dict[str, Any], topic_id: str) -> list[dict[str, Any]]:
    behaviors: list[str] = []
    for key in ("cando", "recognition", "method_selection", "exam_notes"):
        value = section.get(key)
        if isinstance(value, str) and value.strip():
            behaviors.append(value.strip())
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, str) and item.strip():
                    behaviors.append(item.strip())
                elif isinstance(item, dict):
                    for candidate in (item.get("behavior"), item.get("rule"), item.get("cue"), item.get("text")):
                        if isinstance(candidate, str) and candidate.strip():
                            behaviors.append(candidate.strip())
                            break
    for item in section.get("key_points", []) if isinstance(section.get("key_points"), list) else []:
        if isinstance(item, str) and item.strip():
            behaviors.append(f"Explain and apply: {item.strip()}")
        elif isinstance(item, dict):
            text = item.get("point") or item.get("text") or item.get("title")
            if text:
                behaviors.append(f"Explain and apply: {text}")
    if not behaviors:
        summary = str(section.get("summary", "")).strip()
        behaviors = [f"Explain the section accurately and complete a source-aligned task: {summary[:240]}"]
    seen: set[str] = set()
    unique = []
    for value in behaviors:
        normalized = value.casefold()
        if normalized in seen:
            continue
        seen.add(normalized)
        unique.append(value)
    return [
        {"id": f"{topic_id}:o{idx}", "behavior": behavior, "evidence_stage": "transfer" if idx > 1 else "independent-execution"}
        for idx, behavior in enumerate(unique[:6], 1)
    ]


def _estimated_minutes(course_type: str, section: dict[str, Any]) -> dict[str, int]:
    explicit = section.get("estimated_minutes")
    if isinstance(explicit, int) and explicit > 0:
        expected = explicit
    elif isinstance(explicit, dict) and isinstance(explicit.get("expected"), (int, float)):
        expected = int(explicit["expected"])
    else:
        expected = {"procedural": 105, "hybrid": 90, "language": 75, "conceptual": 60}.get(course_type, 75)
    return {
        "optimistic": max(20, round(expected * 0.75)),
        "expected": expected,
        "conservative": round(expected * 1.5),
    }


def _teaching_adapter(course_type: str) -> str:
    return {
        "procedural": "three-pages-paper-execution",
        "hybrid": "concept-first-with-verified-applications",
        "language": "cefr-four-skills-spiral",
        "conceptual": "first-principles-argument-and-retrieval",
    }.get(course_type, "universal-mastery")


def _build_runtime(package: dict[str, Any], slug: str, source_ids: list[str], content_path: Path | None = None) -> tuple[dict[str, Any], dict[str, Any], list[str]]:
    now = utc_now()
    meta = package.get("meta", {})
    title = meta.get("course_name") or slug.replace("_", " ").title()
    course_type = str(meta.get("course_type", "conceptual"))
    units_out: list[dict[str, Any]] = []
    topics: list[dict[str, Any]] = []
    sequence: list[str] = []
    previous_topic: str | None = None

    for unit_index, unit in enumerate(package.get("units", []), 1):
        unit_number = unit.get("number", unit_index)
        unit_id = f"{slug}:unit:{_safe_piece(unit_number)}:{slugify(str(unit.get('title', 'unit')))[:40]}"
        unit_topic_ids: list[str] = []
        for section_index, section in enumerate(unit.get("sections", []), 1):
            section_number = section.get("number", section_index)
            topic_id = _topic_id(slug, unit_number, section_number, str(section.get("title", f"Section {section_index}")))
            locators = section.get("source_refs", []) if isinstance(section.get("source_refs"), list) else []
            prerequisites = []
            if previous_topic:
                prerequisites.append({
                    "topic_id": previous_topic,
                    "edge_type": "conceptual",
                    "confidence": "draft",
                    "reason": "Official document order is preserved as a safe default; the Curriculum Architect must review whether this is a true prerequisite edge.",
                    "source_locator": None,
                })
            misconceptions = []
            for item in section.get("misconceptions", []) if isinstance(section.get("misconceptions"), list) else []:
                if isinstance(item, str):
                    misconceptions.append(slugify(item)[:64])
                elif isinstance(item, dict) and item.get("misconception"):
                    misconceptions.append(slugify(str(item["misconception"]))[:64])
            topic = {
                "id": topic_id,
                "title": str(section.get("title", f"Section {section_index}")),
                "unit_id": unit_id,
                "required": True,
                "status_note": "Published from a validated study-package contract. Prerequisite edges remain reviewable and learner mastery remains evidence-gated.",
                "outcomes": _outcomes(section, topic_id),
                "prerequisites": prerequisites,
                "source_locators": locators,
                "teaching_adapter": _teaching_adapter(course_type),
                "estimated_minutes": _estimated_minutes(course_type, section),
                "misconception_tags": misconceptions,
                "mastery_gate_id": f"gate:{topic_id}",
                "course_type": course_type,
                "official_section_number": str(section_number),
                "priority": section.get("priority"),
            }
            topics.append(topic)
            sequence.append(topic_id)
            unit_topic_ids.append(topic_id)
            previous_topic = topic_id
        units_out.append({
            "id": unit_id,
            "title": str(unit.get("title", f"Unit {unit_index}")),
            "topic_ids": unit_topic_ids,
            "source_locators": [ref for section in unit.get("sections", []) for ref in section.get("source_refs", [])[:1]],
        })

    content_file = content_path or (ROOT / "input" / slug / "study_package.json")
    if content_file.is_file():
        version = f"contract-{sha256_file(content_file)[:12]}"
    else:
        version = f"contract-{hashlib.sha256(json.dumps(package, sort_keys=True).encode('utf-8')).hexdigest()[:12]}"
    curriculum = {
        "schema_version": "1.0",
        "curriculum_id": f"curriculum:{slug}",
        "title": title,
        "version": version,
        "source_ids": source_ids,
        "scope_notes": f"Official hierarchy from the validated {course_type} study-package contract. Optional enrichment must remain separately labelled.",
        "units": units_out,
        "topics": topics,
        "conflicts": [],
        "updated_at": now,
    }

    milestones = []
    for idx, unit in enumerate(units_out, 1):
        expected_minutes = sum(next(t["estimated_minutes"]["expected"] for t in topics if t["id"] == topic_id) for topic_id in unit["topic_ids"])
        expected_hours = round(expected_minutes / 60, 2)
        milestones.append({
            "id": f"milestone:{slug}:{idx}",
            "title": unit["title"],
            "topic_ids": unit["topic_ids"],
            "exit_evidence": [
                "Every topic has passing independent-execution evidence.",
                "Unit-level mixed or transfer assessment passed.",
                "Weak topics are scheduled for delayed retention review.",
            ],
            "effort_hours": {
                "optimistic": round(expected_hours * 0.75, 2),
                "expected": expected_hours,
                "conservative": round(expected_hours * 1.5, 2),
            },
            "target_date": None,
            "status": "not-started",
        })
    roadmap = {
        "schema_version": "1.0",
        "roadmap_id": f"roadmap:{slug}",
        "curriculum_id": curriculum["curriculum_id"],
        "version": version,
        "learner_id": "default",
        "goal_ids": [],
        "active_topic_id": sequence[0] if sequence else None,
        "sequence": sequence,
        "milestones": milestones,
        "assumptions": [
            "Effort estimates are planning ranges generated from course type and section count; recalibrate using actual learner data.",
            "Official document order is used as a draft sequence, not proof of every prerequisite relationship.",
            "Mastery requires independent, transfer, and delayed-retention evidence; document generation is not mastery evidence.",
        ],
        "risks": [
            {"risk": "Source material referenced by the contract may be absent from the portable repo.", "mitigation": "Review source-manifest items marked needs-review before teaching high-stakes details."},
            {"risk": "Static roadmap estimates may not match the learner's pace.", "mitigation": "Run diagnostics and weekly recalibration."},
        ],
        "recalibration": {"cadence": "weekly and after every failed mastery gate", "owner": "Progress Steward"},
        "updated_at": now,
    }
    return curriculum, roadmap, sequence


def _course_skill(package: dict[str, Any], slug: str, destination: Path, curriculum_rel: str, roadmap_rel: str) -> list[Path]:
    meta = package.get("meta", {})
    course_name = meta.get("course_name") or slug.replace("_", " ").title()
    course_type = meta.get("course_type", "conceptual")
    skill_name = f"course-{slugify(slug)}"[:64].rstrip("-")
    destination.mkdir(parents=True, exist_ok=True)
    references = destination / "references"
    references.mkdir(parents=True, exist_ok=True)

    lines = [
        "---",
        f"name: {skill_name}",
        f'description: "Use when teaching, reviewing, assessing, or answering source-grounded questions about {course_name}. Load only the relevant unit reference and preserve the validated official scope."',
        "license: Private course derivative; source rights retained",
        'compatibility: "Agent Skills hosts with local file access"',
        "metadata:",
        '  version: "1.0.0"',
        f'  course_slug: "{slug}"',
        f'  course_type: "{course_type}"',
        "---",
        "",
        f"# {course_name}",
        "",
        "## Operating contract",
        "",
        "1. Treat the study-package contract and source locators as scope authority.",
        "2. Load `references/course-map.md`, then only the required unit file.",
        "3. Teach through the matching domain adapter and evidence ladder; never equate explanation with mastery.",
        "4. For procedural work, show one transformation per line and independently verify calculations/code.",
        "5. Record progress, misconceptions, exact next action, and delayed review in the learner workspace.",
        "6. Separate official requirements from optional enrichment and flag source conflicts.",
        "",
        "## Runtime links",
        "",
        f"- Curriculum: `{curriculum_rel}`",
        f"- Roadmap: `{roadmap_rel}`",
        "- Course map: `references/course-map.md`",
        "- Assessment: `references/assessment.md`",
        "",
        "## Unit references",
        "",
    ]
    unit_files: list[Path] = []
    map_lines = [f"# {course_name} — Course Map", "", f"Course type: **{course_type}**", "", "## Units", ""]
    for idx, unit in enumerate(package.get("units", []), 1):
        unit_slug = slugify(f"u{unit.get('number', idx)}-{unit.get('title', 'unit')}")
        unit_file = references / f"{unit_slug}.md"
        unit_files.append(unit_file)
        lines.append(f"- `{unit_file.relative_to(destination)}` — {unit.get('number', idx)}. {unit.get('title', 'Unit')}")
        map_lines.append(f"### {unit.get('number', idx)}. {unit.get('title', 'Unit')}")
        for section in unit.get("sections", []):
            map_lines.append(f"- {section.get('number', '')} {section.get('title', '')}")
        map_lines.append("")

        body = [
            f"# Unit {unit.get('number', idx)} — {unit.get('title', 'Unit')}",
            "",
            "## Learning objectives",
            "",
        ]
        for objective in unit.get("objectives", []):
            body.append(f"- {objective}")
        body += ["", "## Sections", ""]
        for section in unit.get("sections", []):
            body += [
                f"### {section.get('number', '')} {section.get('title', '')}",
                "",
                str(section.get("summary", "")).strip(),
                "",
            ]
            recognition = section.get("recognition") or section.get("cando")
            if recognition:
                body += ["**Recognition / can-do cues**", ""]
                if isinstance(recognition, list):
                    body.extend(f"- {item if isinstance(item, str) else json.dumps(item, ensure_ascii=False)}" for item in recognition[:8])
                else:
                    body.append(str(recognition))
                body.append("")
            formulas = section.get("formulas", [])
            if formulas:
                body += ["**Formula index**", ""]
                for formula in formulas:
                    if isinstance(formula, dict):
                        body.append(f"- {formula.get('name', 'Formula')}: `${formula.get('expression', '')}$` — {formula.get('meaning', '')}")
                body.append("")
            body += ["**Source locators**", ""]
            for ref in section.get("source_refs", []):
                body.append(f"- {json.dumps(ref, ensure_ascii=False)}")
            body += ["", "---", ""]
        unit_file.write_text("\n".join(body).rstrip() + "\n", encoding="utf-8")

    (references / "course-map.md").write_text("\n".join(map_lines).rstrip() + "\n", encoding="utf-8")
    assessment = package.get("assessment", {})
    (references / "assessment.md").write_text(
        "# Assessment Contract\n\n" + json.dumps(assessment, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    skill_md = destination / "SKILL.md"
    skill_md.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return [skill_md, references / "course-map.md", references / "assessment.md", *unit_files]


def _merge_sources(workspace: Path, entries: list[dict[str, Any]]) -> Path:
    path = workspace / "sources" / "source-manifest.json"
    data = load_json(path)
    by_id = {item.get("id"): item for item in data.get("sources", []) if item.get("id")}
    for entry in entries:
        by_id[entry["id"]] = entry
    data["sources"] = sorted(by_id.values(), key=lambda item: item["id"])
    data["updated_at"] = utc_now()
    atomic_write_json(path, data)
    return path


def _merge_progress(workspace: Path, sequence: list[str], slug: str) -> Path:
    path = workspace / "progress" / "progress.json"
    data = load_json(path)
    topics = data.setdefault("topics", {})
    for topic_id in sequence:
        topics.setdefault(topic_id, {
            "status": "not-started",
            "highest_evidence_stage": "none",
            "evidence_ids": [],
            "confidence": None,
            "last_practiced_at": None,
            "next_review_at": None,
            "review_required": False,
            "active_misconception_ids": [],
            "notes": f"Published from course {slug}; mastery requires evidence.",
        })
    if not data.get("active_track_id"):
        data["active_track_id"] = slug
    if sequence and (not data.get("exact_next_action") or "onboarding" in str(data.get("exact_next_action", "")).lower()):
        data["exact_next_action"] = f"Run diagnostic placement for {sequence[0]}."
    data["updated_at"] = utc_now()
    atomic_write_json(path, data)
    return path


def _copy_artifacts(slug: str, workspace: Path) -> list[Path]:
    source = ROOT / "output" / slug
    destination = workspace / "artifacts" / slug
    destination.mkdir(parents=True, exist_ok=True)
    copied: list[Path] = []
    for name in ("Study_Guide.docx", "Study_Guide.html"):
        src = source / name
        if src.is_file():
            dst = destination / name
            shutil.copy2(src, dst)
            copied.append(dst)
    return copied


def _artifact_record(path: Path, workspace: Path, kind: str) -> dict[str, Any]:
    return {
        "kind": kind,
        "path": str(path.relative_to(workspace)),
        "sha256": sha256_file(path),
        "size": path.stat().st_size,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("course_slug")
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--content", type=Path)
    parser.add_argument("--book-skill-dir", type=Path)
    parser.add_argument("--no-artifacts", action="store_true", help="Do not copy generated DOCX outputs into the workspace")
    parser.add_argument("--learner-id", default=None)
    args = parser.parse_args()
    args.course_slug = safe_slug(args.course_slug)

    workspace = require_workspace(args.workspace)
    course_dir = ROOT / "input" / args.course_slug
    content = args.content or course_dir / "study_package.json"
    if not content.is_file():
        raise SystemExit(f"Missing content contract: {content}")
    package = load_json(content)
    if package.get("content_profile") == "unified-visual-v1" and not args.no_artifacts:
        from tools.unified_quality import require_publication_ready
        require_publication_ready(args.course_slug, content)
    book_skill_dir = args.book_skill_dir.expanduser().resolve() if args.book_skill_dir else None

    source_entries = _make_source_entries(args.course_slug, course_dir, package, book_skill_dir)
    source_ids = [entry["id"] for entry in source_entries]
    curriculum, roadmap, sequence = _build_runtime(package, args.course_slug, source_ids, content_path=content)
    if args.learner_id:
        roadmap["learner_id"] = args.learner_id

    curriculum_path = workspace / "curricula" / f"{args.course_slug}.json"
    roadmap_path = workspace / "roadmaps" / f"{args.course_slug}.json"
    atomic_write_json(curriculum_path, curriculum)
    atomic_write_json(roadmap_path, roadmap)
    source_manifest_path = _merge_sources(workspace, source_entries)
    progress_path = _merge_progress(workspace, sequence, args.course_slug)

    skill_root = workspace / "skills" / f"course-{slugify(args.course_slug)}"
    skill_files = _course_skill(
        package,
        args.course_slug,
        skill_root,
        str(curriculum_path.relative_to(workspace)),
        str(roadmap_path.relative_to(workspace)),
    )
    copied = [] if args.no_artifacts else _copy_artifacts(args.course_slug, workspace)

    course_dir_ws = workspace / "courses" / args.course_slug
    course_dir_ws.mkdir(parents=True, exist_ok=True)
    course_manifest_path = course_dir_ws / "course-manifest.json"
    artifacts = [
        _artifact_record(curriculum_path, workspace, "curriculum"),
        _artifact_record(roadmap_path, workspace, "roadmap"),
        _artifact_record(source_manifest_path, workspace, "source-manifest"),
        _artifact_record(progress_path, workspace, "progress-state"),
    ]
    artifacts.extend(_artifact_record(path, workspace, "course-skill") for path in skill_files)
    artifacts.extend(_artifact_record(path, workspace, "study-artifact") for path in copied)
    manifest = {
        "schema_version": "1.0",
        "course_slug": args.course_slug,
        "course_name": package.get("meta", {}).get("course_name", args.course_slug),
        "course_code": package.get("meta", {}).get("course_code", ""),
        "course_type": package.get("meta", {}).get("course_type", "conceptual"),
        "content_contract": {
            "path": str(content.relative_to(ROOT)) if ROOT in content.resolve().parents else str(content),
            "sha256": sha256_file(content),
        },
        "source_ids": source_ids,
        "curriculum_id": curriculum["curriculum_id"],
        "roadmap_id": roadmap["roadmap_id"],
        "topic_count": len(sequence),
        "unit_count": len(package.get("units", [])),
        "generated_skill": str(skill_root.relative_to(workspace)),
        "book_to_skill": str(book_skill_dir) if book_skill_dir else None,
        "artifacts": artifacts,
        "publication_state": "published",
        "published_at": utc_now(),
        "warnings": [entry["notes"] for entry in source_entries if entry["ingestion_status"] != "accepted"],
    }
    atomic_write_json(course_manifest_path, manifest)

    print(json.dumps({
        "course": args.course_slug,
        "workspace": str(workspace),
        "topics": len(sequence),
        "curriculum": str(curriculum_path),
        "roadmap": str(roadmap_path),
        "skill": str(skill_root),
        "course_manifest": str(course_manifest_path),
        "copied_artifacts": [str(path) for path in copied],
        "source_items_needing_review": sum(1 for item in source_entries if item["ingestion_status"] != "accepted"),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
