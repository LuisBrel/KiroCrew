"""Render a privacy-minimized learning dashboard from one canonical state revision."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from .state_store import StateStore, StateStoreError, bounded_path, read_json, utc_now
except ImportError:
    from state_store import StateStore, StateStoreError, bounded_path, read_json, utc_now  # type: ignore


def _items(value: Any, names: tuple[str, ...] = ("items",)) -> list[dict[str, Any]]:
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    if not isinstance(value, dict):
        return []
    for name in names:
        if isinstance(value.get(name), list):
            return [item for item in value[name] if isinstance(item, dict)]
    files = value.get("files")
    if isinstance(files, dict):
        return [item for item in files.values() if isinstance(item, dict)]
    return []


def _display(value: Any, fallback: str = "Not recorded") -> str:
    text = str(value).strip() if value is not None else ""
    return text.replace("\n", " ")[:500] or fallback


def _is_due(item: dict[str, Any], now: datetime) -> bool:
    due = item.get("due_at") or item.get("next_review_at")
    if not isinstance(due, str):
        return False
    try:
        return datetime.fromisoformat(due.replace("Z", "+00:00")) <= now
    except ValueError:
        return False


def build_dashboard_markdown(store: StateStore) -> str:
    current = store.read_current()
    domains = {domain: store.get_object(digest) for domain, digest in current["objects"].items()}
    integrity = store.verify()
    now = datetime.now(timezone.utc)
    roadmap = domains["roadmap"] if isinstance(domains["roadmap"], dict) else {}
    progress = domains["progress"] if isinstance(domains["progress"], dict) else {}
    milestones = _items(roadmap, ("milestones",))
    active_milestone = next((item for item in milestones if item.get("status") in {"active", "in-progress", "current"}), None)
    topics = progress.get("topics", {}) if isinstance(progress.get("topics"), dict) else {}
    reviews = _items(domains["reviews"], ("items", "reviews"))
    due_reviews = [item for item in reviews if _is_due(item, now)]
    misconceptions = [
        item for item in _items(domains["misconceptions"], ("items", "misconceptions"))
        if item.get("status", "active") in {"active", "monitoring", "open"}
    ]
    projects = [
        item for item in _items(domains["projects"], ("items", "projects"))
        if item.get("status", "planned") in {"planned", "active", "blocked", "review"}
    ]
    provisional = store.list_records("provisional")
    accepted_ids = {path.stem for path in store.list_records("accepted")}
    open_provisional = [path for path in provisional if path.stem not in accepted_ids]
    conflicts = store.list_records("conflicts")
    open_handoffs = max(0, len(store.list_records("handoffs-open")) - len(store.list_records("handoffs-closed")))
    mastered = sum(1 for topic in topics.values() if isinstance(topic, dict) and topic.get("status") == "mastered")
    review_required = sum(1 for topic in topics.values() if isinstance(topic, dict) and topic.get("review_required"))

    lines = [
        "# Learning Status",
        "",
        f"Generated: `{utc_now()}`  ",
        f"Canonical revision: `{current['revision']}`  ",
        f"Integrity: `{'PASS' if integrity['ok'] else 'FAIL'}`",
        "",
        "## Current position",
        "",
        "| Field | Current value |",
        "|---|---|",
        f"| Active track | {_display(progress.get('active_track_id'))} |",
        f"| Roadmap | {_display(roadmap.get('roadmap_id') or roadmap.get('title'))} |",
        f"| Roadmap version | {_display(roadmap.get('version'))} |",
        f"| Active milestone | {_display((active_milestone or {}).get('title'))} |",
        f"| Active topic | {_display(roadmap.get('active_topic_id'))} |",
        f"| Exact next action | {_display(progress.get('exact_next_action'))} |",
        "",
        "## Progress",
        "",
        f"Topics tracked: **{len(topics)}**  ",
        f"Topics mastered with governed evidence: **{mastered}**  ",
        f"Topics requiring review: **{review_required}**",
        "",
        "| Topic | Status | Highest confirmed stage | Review required |",
        "|---|---|---|---|",
    ]
    for topic_id, item in list(sorted(topics.items()))[:100]:
        item = item if isinstance(item, dict) else {}
        lines.append(
            f"| {_display(topic_id)} | {_display(item.get('status'))} | "
            f"{_display(item.get('highest_evidence_stage'))} | {'yes' if item.get('review_required') else 'no'} |"
        )
    if not topics:
        lines.append("| None | Not started | None | no |")

    lines.extend([
        "",
        "## Reviews",
        "",
        f"Due or overdue: **{len(due_reviews)}** of **{len(reviews)}** scheduled reviews.",
        "",
        "| Topic | Stage | Due | Status |",
        "|---|---|---|---|",
    ])
    for item in sorted(due_reviews, key=lambda row: str(row.get("due_at", "")))[:50]:
        lines.append(
            f"| {_display(item.get('topic_id'))} | {_display(item.get('stage'))} | "
            f"{_display(item.get('due_at'))} | {_display(item.get('status'), 'due')} |"
        )
    if not due_reviews:
        lines.append("| None | - | - | clear |")

    lines.extend(["", "## Active misconceptions", ""])
    if misconceptions:
        lines.extend(["| Topic | Status | Summary |", "|---|---|---|"])
        for item in misconceptions[:50]:
            summary = item.get("summary") or item.get("description") or item.get("pattern")
            lines.append(f"| {_display(item.get('topic_id'))} | {_display(item.get('status'))} | {_display(summary)} |")
    else:
        lines.append("No active or monitoring misconceptions are recorded.")

    lines.extend(["", "## Projects", ""])
    if projects:
        lines.extend(["| Project | Status | Current milestone or blocker |", "|---|---|---|"])
        for item in projects[:50]:
            detail = item.get("current_milestone") or item.get("blocker") or item.get("objective")
            lines.append(f"| {_display(item.get('title') or item.get('project_id'))} | {_display(item.get('status'))} | {_display(detail)} |")
    else:
        lines.append("No planned, active, blocked, or review-stage projects are recorded.")

    lines.extend([
        "",
        "## External tutor handoffs",
        "",
        "| Signal | Count |",
        "|---|---:|",
        f"| Open handoffs | {open_handoffs} |",
        f"| Provisional reports awaiting decision | {len(open_provisional)} |",
        f"| Conflicts requiring review | {len(conflicts)} |",
        "",
        "## Governance and integrity",
        "",
        f"- State object hashes checked: {integrity['objects_checked']}",
        f"- Last canonical transaction: {_display(current.get('last_transaction_id'))}",
        f"- Integrity problems: {len(integrity['problems'])}",
    ])
    for problem in integrity["problems"][:20]:
        lines.append(f"- WARNING: {_display(problem)}")
    lines.extend([
        "",
        "> External tutor reports are proposals. A report cannot confirm evidence or change this dashboard until a revision-bound local decision is applied.",
        "",
    ])
    return "\n".join(lines)


def _render_docx(markdown: str, path: Path) -> None:
    try:
        from docx import Document  # type: ignore
    except ImportError as exc:
        raise StateStoreError("Optional DOCX output requires python-docx") from exc
    document = Document()
    for line in markdown.splitlines():
        if line.startswith("# "):
            document.add_heading(line[2:], level=0)
        elif line.startswith("## "):
            document.add_heading(line[3:], level=1)
        elif line.startswith("- "):
            document.add_paragraph(line[2:], style="List Bullet")
        elif line.startswith("> "):
            document.add_paragraph(line[2:])
        elif line.startswith("|"):
            document.add_paragraph(line)
        elif line:
            document.add_paragraph(line.replace("**", "").replace("`", ""))
    path.parent.mkdir(parents=True, exist_ok=True)
    document.save(path)


def render_dashboard(
    workspace: str | Path,
    *,
    output_path: str | Path = "reports/learning-status.md",
    docx_path: str | Path | None = None,
) -> dict[str, Any]:
    store = StateStore(workspace)
    markdown = build_dashboard_markdown(store)
    output = bounded_path(store.workspace, output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(markdown, encoding="utf-8")
    docx_output = None
    if docx_path is not None:
        docx_output = bounded_path(store.workspace, docx_path)
        _render_docx(markdown, docx_output)
    current = store.read_current()
    return {
        "ok": True,
        "workspace_revision": current["revision"],
        "markdown": str(output),
        "docx": str(docx_output) if docx_output else None,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--output", default="reports/learning-status.md")
    parser.add_argument("--docx")
    args = parser.parse_args(argv)
    try:
        print(json.dumps(render_dashboard(args.workspace, output_path=args.output, docx_path=args.docx), indent=2))
        return 0
    except (OSError, StateStoreError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
