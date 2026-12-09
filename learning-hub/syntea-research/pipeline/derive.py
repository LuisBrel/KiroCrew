"""Derived files of a harvested Syntea course (idempotent; safe to re-run after every harvest).

- rubric_probes/oe_probe_<hash>.json     one file per open question, the probe tiers Syntea graded
- materials/radio_transcripts/*.md       readable Radio Syntea transcripts (one per episode + one combined)
- materials/<stem>.pdf                   a PDF of every .docx document (LibreOffice headless, when installed)
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from pipeline.schemas import question_hash


def _load(path: Path, default: Any) -> Any:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else default


def write_probe_files(course_root: Path) -> int:
    raw = course_root / "raw_runs"
    probes = _load(raw / "open_ended_probes.json", {}).get("probes", {})
    keys = {k["id"]: k for k in _load(raw / "answer_keys.json", {}).get("keys", [])}
    if not probes or not keys:
        return 0
    cycle = _load(raw / "cycle_quiz_saturation.json", {})
    where = {c["cycle_id"]: (c["unit_index"], c["cycle_index"]) for c in cycle.get("cycles", [])}
    unit_of = {c["unit_id"]: c["unit_index"] for c in cycle.get("cycles", [])}
    pools = {q["id"]: q for q in cycle.get("questions", [])}
    pools.update({q["id"]: q for q in _load(raw / "mock_exam_saturation.json", {}).get("questions", [])})
    out = course_root / "rubric_probes"
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for qid, tiers in probes.items():
        key = keys.get(qid)
        if not key:
            continue
        q = pools.get(qid, {})
        u, c = where.get(q.get("cycle_id"), (unit_of.get(q.get("unit_id")), None))
        record = {
            "question_id": question_hash(key["question"]), "syntea_id": qid, "stem": key["question"],
            "unit_id": f"Unit {u}" if u else None, "cycle_id": f"{u}.{c}" if u and c else None,
            "probes": [{"tier": p.get("tier"), "submitted_answer": p.get("submitted_answer", ""),
                        "syntea_feedback": p.get("syntea_feedback") or "", "score_pct": p.get("score_pct"),
                        "passed": bool(p.get("passed")), "captured_at": p.get("captured_at", ""),
                        "mode": p.get("mode", "mock_exam")} for p in tiers],
        }
        path = out / f"oe_probe_{record['question_id']}.json"
        text = json.dumps(record, indent=2, ensure_ascii=False)
        if not path.is_file() or path.read_text(encoding="utf-8") != text:
            path.write_text(text, encoding="utf-8")
        n += 1
    return n


def write_radio_markdown(course_root: Path) -> int:
    radio = _load(course_root / "analytics" / "radio_transcripts.json", {})
    episodes = radio.get("episodes") or []
    if not episodes:
        return 0
    out = course_root / "materials" / "radio_transcripts"
    out.mkdir(parents=True, exist_ok=True)

    def ts(sec: Any) -> str:
        s = int(float(sec or 0))
        return f"{s // 60:02d}:{s % 60:02d}"

    def dur(sec: Any) -> str:
        s = int(sec or 0)
        return f"{s // 60}m {s % 60:02d}s"

    name = radio.get("courseName") or ""
    code = radio.get("courseCode") or ""
    combined = [f"# Radio Syntea Podcast Transcripts: {name} ({code})",
                f"- **Total Episodes**: **{len(episodes)}** (**{sum(1 for e in episodes if e.get('turns'))}** with full timed host/guest transcripts)", ""]
    for e in episodes:
        body = [f"## Episode {e['episodeNumber']} (§{e['unitNumber']}.{e['cycleNumber']} {e.get('cycleTitle') or ''}): {e.get('title') or ''}",
                f"- **Duration**: {dur(e.get('durationSeconds'))} · **Turns**: {e.get('turnCount') or len(e.get('turns') or [])}", ""]
        body += [f"- **[{ts(t.get('startTime'))}] {'Guest' if str(t.get('speaker')) == '2' else 'Host'}**: {str(t.get('text') or '').strip()}"
                 for t in e.get("turns") or []]
        slug = re.sub(r"[^A-Za-z0-9]+", "_", str(e.get("title") or "episode")).strip("_")
        (out / f"Episode_{int(e['episodeNumber']):02d}_U{e['unitNumber']}C{e['cycleNumber']}_{slug}.md").write_text(
            "\n".join(body) + "\n", encoding="utf-8")
        combined += body + [""]
    (out / "00_ALL_RADIO_PODCAST_TRANSCRIPTS.md").write_text("\n".join(combined) + "\n", encoding="utf-8")
    return len(episodes)


def convert_docx(course_root: Path) -> dict[str, Any]:
    """PDF next to every .docx in materials/ (same stem). Skipped, and reported, without LibreOffice."""
    materials = course_root / "materials"
    docs = [p for p in materials.rglob("*.docx") if ".staging" not in p.parts]
    todo = [p for p in docs if not p.with_suffix(".pdf").is_file()]
    if not todo:
        return {"docx": len(docs), "converted": 0}
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        return {"docx": len(docs), "converted": 0, "skipped": "LibreOffice (soffice) not installed"}
    converted = 0
    for doc in todo:
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", tmp, str(doc)],
                           capture_output=True, timeout=300, check=False)
            made = Path(tmp) / f"{doc.stem}.pdf"
            if made.is_file() and made.read_bytes()[:5] == b"%PDF-":
                shutil.move(str(made), doc.with_suffix(".pdf"))
                converted += 1
    return {"docx": len(docs), "converted": converted}


def derive_all(course_root: Path) -> dict[str, Any]:
    return {"probe_files": write_probe_files(course_root), "radio_markdown": write_radio_markdown(course_root),
            "documents": convert_docx(course_root)}
